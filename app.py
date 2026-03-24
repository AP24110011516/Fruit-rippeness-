from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any
import os
import shutil
import uuid

from dotenv import load_dotenv
import requests
from fastapi import Depends, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import Column, DateTime, Float, Integer, String, create_engine
from sqlalchemy.orm import Session, declarative_base, sessionmaker

from backend.chatbot import ask_grok
from ml.download_datasets import SUPPORTED_FRUITS, ensure_datasets
from ml.predict import analyze_image, build_iot_predictions, predict_days_to_ripe


BASE_DIR = Path(__file__).resolve().parent
ENV_PATH = BASE_DIR / ".env"
load_dotenv(ENV_PATH)

UPLOAD_DIR = BASE_DIR / "static" / "uploads"
SAMPLE_BATCH_PATH = BASE_DIR / "data" / "processed" / "sample_batch.csv"
FRONTEND_DIST_DIR = BASE_DIR / "frontend" / "dist"
FRONTEND_INDEX_PATH = FRONTEND_DIST_DIR / "index.html"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

DATABASE_URL = "sqlite:///./database.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class PredictionHistory(Base):
    __tablename__ = "prediction_history"

    id = Column(Integer, primary_key=True, index=True)
    fruit_type = Column(String, index=True)
    temp_c = Column(Float)
    humidity_pct = Column(Float)
    storage_method = Column(String)
    current_stage = Column(Integer)
    days_to_ripe = Column(Float)
    confidence = Column(Float)
    alert = Column(String)
    source = Column(String, default="farmer")
    timestamp = Column(DateTime, default=datetime.utcnow)


class IoTData(Base):
    __tablename__ = "iot_data"

    id = Column(Integer, primary_key=True, index=True)
    sensor_id = Column(String, index=True)
    temp_c = Column(Float)
    humidity_pct = Column(Float)
    timestamp = Column(DateTime, default=datetime.utcnow)


Base.metadata.create_all(bind=engine)


class PredictionRequest(BaseModel):
    fruit_type: str | None = None
    fruit: str | None = None
    temp_c: float
    humidity_pct: float
    storage_method: str = "room_temp"
    current_stage: int | None = Field(default=None, ge=0, le=2)
    stage: int | None = Field(default=None, ge=0, le=2)
    image_stage: int | None = Field(default=None, ge=0, le=2)
    ripeness_percentage: float | None = Field(default=None, ge=0, le=100)


class WeatherRequest(BaseModel):
    latitude: float
    longitude: float


class ChatRequest(BaseModel):
    message: str | None = None
    question: str | None = None
    language: str = "en"
    fruit_type: str | None = None
    stage: int | None = Field(default=None, ge=0, le=2)
    temp_c: float | None = None
    humidity_pct: float | None = None

    @model_validator(mode="after")
    def validate_message(self) -> "ChatRequest":
        if not (self.message or self.question):
            raise ValueError("message is required")
        return self

    @property
    def prompt(self) -> str:
        return (self.message or self.question or "").strip()


class IoTDataRequest(BaseModel):
    sensor_id: str
    temp_c: float
    humidity_pct: float


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _serialize_prediction(record: PredictionHistory) -> dict[str, Any]:
    return {
        "id": record.id,
        "fruit_type": record.fruit_type,
        "temp_c": record.temp_c,
        "humidity_pct": record.humidity_pct,
        "storage_method": record.storage_method,
        "current_stage": record.current_stage,
        "days_to_ripen": record.days_to_ripe,
        "confidence": record.confidence,
        "alert": record.alert,
        "source": record.source,
        "timestamp": record.timestamp.isoformat(),
    }


def _normalize_language(language: str | None) -> str:
    code = (language or "en").strip().lower()
    return code if code in {"en", "hi", "te"} else "en"


def _fallback_weather(latitude: float, longitude: float) -> dict[str, Any]:
    return {
        "temp_c": 25.0,
        "humidity_pct": 70.0,
        "source": "fallback-default",
        "latitude": latitude,
        "longitude": longitude,
    }


def fetch_weather(latitude: float, longitude: float) -> dict[str, Any]:
    api_key = os.getenv("OPENWEATHER_API_KEY")
    if api_key:
        try:
            response = requests.get(
                "https://api.openweathermap.org/data/2.5/weather",
                params={"lat": latitude, "lon": longitude, "appid": api_key, "units": "metric"},
                timeout=15,
            )
            response.raise_for_status()
            payload = response.json()
            main = payload.get("main", {})
            return {
                "temp_c": round(float(main.get("temp", 25.0)), 1),
                "humidity_pct": round(float(main.get("humidity", 70.0)), 1),
                "source": "openweather",
                "latitude": latitude,
                "longitude": longitude,
                "observed_at": payload.get("dt"),
            }
        except Exception:
            pass

    try:
        response = requests.get(
            "https://api.open-meteo.com/v1/forecast",
            params={
                "latitude": latitude,
                "longitude": longitude,
                "current": "temperature_2m,relative_humidity_2m",
                "timezone": "auto",
                "forecast_days": 1,
            },
            timeout=15,
        )
        response.raise_for_status()
        payload = response.json()
        current = payload.get("current", {})
        return {
            "temp_c": round(float(current.get("temperature_2m", 25.0)), 1),
            "humidity_pct": round(float(current.get("relative_humidity_2m", 70.0)), 1),
            "source": "open-meteo",
            "latitude": round(float(payload.get("latitude", latitude)), 4),
            "longitude": round(float(payload.get("longitude", longitude)), 4),
            "timezone": payload.get("timezone"),
            "observed_at": current.get("time"),
        }
    except Exception:
        return _fallback_weather(latitude, longitude)


app = FastAPI(
    title="FruitRipen Farmer App API",
    description="Farmer-friendly fruit ripening API with weather, image analysis, and Gemini chatbot support.",
    version="2.2.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/uploads", StaticFiles(directory=str(UPLOAD_DIR)), name="uploads")


@app.on_event("startup")
def startup_tasks() -> None:
    ensure_datasets()


@app.get("/")
def root():
    if FRONTEND_INDEX_PATH.exists():
        return FileResponse(FRONTEND_INDEX_PATH)
    return {
        "status": "FruitRipen Farmer App backend active",
        "supported_fruits": SUPPORTED_FRUITS,
        "languages": ["en", "hi", "te"],
    }


@app.get("/health")
def healthcheck():
    return {"status": "ok", "timestamp": datetime.utcnow().isoformat()}


@app.get("/sample-batch")
def sample_batch():
    if not SAMPLE_BATCH_PATH.exists():
        ensure_datasets()
    return FileResponse(SAMPLE_BATCH_PATH, filename="fruitripen_farmer_sample.csv")


@app.post("/weather")
def weather(req: WeatherRequest):
    return fetch_weather(req.latitude, req.longitude)


@app.post("/image-analyze")
async def image_analyze_endpoint(file: UploadFile = File(...), fruitType: str | None = Form(None)):
    filename = f"{uuid.uuid4().hex}_{file.filename}"
    filepath = UPLOAD_DIR / filename

    with filepath.open("wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    result = analyze_image(filepath, fruit_hint=fruitType)
    if result.get("error"):
        filepath.unlink(missing_ok=True)
        raise HTTPException(status_code=422, detail=result["error"])

    result["image_url"] = f"/uploads/{filename}"
    return result


@app.post("/predict")
def predict(req: PredictionRequest, db: Session = Depends(get_db)):
    fruit_type = req.fruit_type or req.fruit or "banana"
    current_stage = req.current_stage if req.current_stage is not None else (req.stage or 0)

    result = predict_days_to_ripe(
        fruit_type=fruit_type,
        temp_c=req.temp_c,
        humidity_pct=req.humidity_pct,
        storage_method=req.storage_method,
        current_stage=current_stage,
        image_stage=req.image_stage,
        ripeness_percentage=req.ripeness_percentage,
    )

    record = PredictionHistory(
        fruit_type=result["fruit_type"],
        temp_c=req.temp_c,
        humidity_pct=req.humidity_pct,
        storage_method=req.storage_method,
        current_stage=result["stage_id"],
        days_to_ripe=result["days_to_ripen"],
        confidence=result["confidence"],
        alert=result["alert"],
        source=result["model_source"],
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    return {**result, "history_id": record.id}


@app.post("/chat")
def chat(req: ChatRequest):
    language = _normalize_language(req.language)
    reply = ask_grok(
        req.prompt,
        language=language,
        context={
            "fruit_type": req.fruit_type,
            "stage": req.stage,
            "temp_c": req.temp_c,
            "humidity_pct": req.humidity_pct,
        },
    )
    return {**reply, "language": language}

@app.post("/iot-data")
def receive_iot_data(req: IoTDataRequest, db: Session = Depends(get_db)):
    record = IoTData(sensor_id=req.sensor_id, temp_c=req.temp_c, humidity_pct=req.humidity_pct)
    db.add(record)
    db.commit()
    db.refresh(record)

    return {
        "status": "success",
        "sensor_id": req.sensor_id,
        "predictions": build_iot_predictions(req.sensor_id, req.temp_c, req.humidity_pct),
    }


@app.get("/history")
def get_history(limit: int = 30, db: Session = Depends(get_db)):
    rows = db.query(PredictionHistory).order_by(PredictionHistory.timestamp.desc()).limit(limit).all()
    return {"items": [_serialize_prediction(row) for row in rows]}


@app.get("/{full_path:path}", include_in_schema=False)
def frontend_spa(full_path: str):
    if not FRONTEND_INDEX_PATH.exists():
        return {
            "status": "frontend build not found",
            "detail": "Run the frontend build to serve the UI from FastAPI.",
        }

    candidate = (FRONTEND_DIST_DIR / full_path).resolve()
    try:
        candidate.relative_to(FRONTEND_DIST_DIR.resolve())
    except ValueError:
        return FileResponse(FRONTEND_INDEX_PATH)

    if candidate.is_file():
        return FileResponse(candidate)

    return FileResponse(FRONTEND_INDEX_PATH)
