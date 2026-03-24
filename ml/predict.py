from __future__ import annotations

from pathlib import Path
from typing import Any
import json

import cv2
import joblib
import numpy as np
import pandas as pd

from ml.download_datasets import SUPPORTED_FRUITS, fruit_profiles

try:
    from tensorflow.keras.models import load_model
    from tensorflow.keras.applications.mobilenet_v2 import preprocess_input
except Exception:  # pragma: no cover - optional at runtime
    load_model = None
    preprocess_input = None


BASE_DIR = Path(__file__).resolve().parent.parent
MODELS_DIR = BASE_DIR / "models"
REGRESSION_MODEL_PATH = MODELS_DIR / "ripen_model.pkl"
LEGACY_STAGE_MODEL_PATH = MODELS_DIR / "fruit_classifier.h5"
LEGACY_STAGE_LABELS_PATH = MODELS_DIR / "class_labels.json"
FRUIT_MODEL_PATH = MODELS_DIR / "fruit_classifier_v2.h5"
FRUIT_LABELS_PATH = MODELS_DIR / "fruit_classifier_v2_labels.json"
STAGE_LABELS = ["unripe", "ripe", "overripe"]
STORAGE_OFFSETS = {"room_temp": 0.0, "fridge": 2.8, "controlled": 1.6}
FACE_CASCADE_PATH = Path(cv2.data.haarcascades) / "haarcascade_frontalface_default.xml"

_regression_bundle: dict[str, Any] | None = None
_legacy_stage_model = None
_legacy_stage_labels = STAGE_LABELS
_legacy_load_attempted = False
_fruit_model = None
_fruit_labels = SUPPORTED_FRUITS
_fruit_load_attempted = False
_face_cascade = cv2.CascadeClassifier(str(FACE_CASCADE_PATH)) if FACE_CASCADE_PATH.exists() else None


def _normalize_fruit(fruit_type: str | None) -> str:
    fruit = str(fruit_type or "").lower().strip()
    return fruit if fruit in SUPPORTED_FRUITS else "banana"


def _effective_stage(current_stage: int, image_stage: int | None) -> int:
    current = int(np.clip(current_stage, 0, 2))
    if image_stage is None:
        return current
    return int(np.clip(image_stage, 0, 2))


def _profile(fruit_type: str) -> dict[str, float | str]:
    return fruit_profiles()[_normalize_fruit(fruit_type)]


def _default_ripeness(stage: int) -> float:
    if stage <= 0:
        return 22.0
    if stage == 1:
        return 78.0
    return 95.0


def _stage_from_percentage(ripeness_percentage: float) -> int:
    if ripeness_percentage >= 88:
        return 2
    if ripeness_percentage >= 55:
        return 1
    return 0


def _mask_and_contour(image: np.ndarray) -> tuple[np.ndarray, np.ndarray | None]:
    hsv = cv2.cvtColor(image, cv2.COLOR_RGB2HSV)
    mask = cv2.inRange(hsv, np.array([0, 20, 20]), np.array([179, 255, 255]))
    kernel = np.ones((5, 5), np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    contour = max(contours, key=cv2.contourArea) if contours else None
    return mask, contour


def _image_quality_signals(image: np.ndarray) -> dict[str, float]:
    mask, contour = _mask_and_contour(image)
    total_area = float(image.shape[0] * image.shape[1])
    contour_area = float(cv2.contourArea(contour)) if contour is not None else 0.0

    hsv = cv2.cvtColor(image, cv2.COLOR_RGB2HSV)
    gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
    faces = ()
    if _face_cascade is not None:
        faces = _face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(24, 24))
    face_area = float(sum(w * h for (_, _, w, h) in faces))

    return {
        "contour_area_ratio": contour_area / max(total_area, 1.0),
        "mean_saturation": float(np.mean(hsv[:, :, 1])),
        "face_count": float(len(faces)),
        "face_area_ratio": face_area / max(total_area, 1.0),
        "mask_coverage": float(np.count_nonzero(mask)) / max(total_area, 1.0),
    }


def _invalid_image_reason(signals: dict[str, float], confidence: float) -> str | None:
    if signals["face_count"] >= 1 and signals["face_area_ratio"] > 0.04:
        return "No fruit detected. Please upload a clear photo of one fruit only, not a selfie or person."
    if signals["contour_area_ratio"] < 0.02:
        return "No fruit detected. Please move the camera closer and capture one fruit clearly."
    if signals["contour_area_ratio"] > 0.92:
        return "Image is too cluttered or too close. Please capture one fruit with a cleaner background."
    if signals["mean_saturation"] < 28 and confidence < 0.72:
        return "No fruit detected. Please use better light and upload a clear fruit image."
    if signals["mask_coverage"] < 0.08 and confidence < 0.72:
        return "No fruit detected. Please upload a single fruit image with less background."
    return None


def _masked_hsv_pixels(image: np.ndarray) -> np.ndarray:
    mask, _ = _mask_and_contour(image)
    pixels = image[mask > 0]
    if pixels.size == 0:
        pixels = image.reshape(-1, 3)
    return cv2.cvtColor(pixels.reshape(-1, 1, 3), cv2.COLOR_RGB2HSV).reshape(-1, 3)


def _color_ratios(hsv_pixels: np.ndarray) -> dict[str, float]:
    if len(hsv_pixels) == 0:
        return {"green": 0.0, "yellow": 0.0, "orange": 0.0, "brown": 0.0}

    hue = hsv_pixels[:, 0]
    sat = hsv_pixels[:, 1]
    val = hsv_pixels[:, 2]
    strong = sat > 50
    total = max(float(len(hsv_pixels)), 1.0)
    return {
        "green": float(np.sum((hue >= 35) & (hue <= 85) & strong) / total),
        "yellow": float(np.sum((hue >= 18) & (hue < 35) & strong & (val > 120)) / total),
        "orange": float(np.sum((hue >= 8) & (hue < 18) & strong & (val > 110)) / total),
        "brown": float(np.sum((val < 95) | ((hue < 16) & (sat < 130))) / total),
    }


def _color_ripeness_percentage(image: np.ndarray, fruit_type: str) -> float:
    fruit = _normalize_fruit(fruit_type)
    ratios = _color_ratios(_masked_hsv_pixels(image))
    base = 28.0

    if ratios["yellow"] > 0.12 or ratios["orange"] > 0.10:
        base += 34.0
    if ratios["brown"] > 0.12:
        base += 28.0
    if ratios["green"] > 0.24:
        base -= 18.0

    if fruit == "pineapple":
        if ratios["yellow"] > 0.18 or ratios["orange"] > 0.12:
            base = max(base, 82.0)
        if ratios["green"] > 0.28:
            base = min(base, 34.0)
    elif fruit == "banana":
        if ratios["green"] > 0.25:
            base = min(base, 22.0)
        if ratios["yellow"] > 0.18:
            base = max(base, 76.0)
        if ratios["brown"] > 0.16:
            base = max(base, 92.0)
    elif fruit == "mango":
        if ratios["green"] > 0.16 and ratios["yellow"] > 0.10:
            base = max(base, 68.0)
        elif ratios["yellow"] > 0.18 or ratios["orange"] > 0.12:
            base = max(base, 80.0)
    elif fruit == "guava":
        if ratios["green"] > 0.22:
            base = min(base, 48.0)
        if ratios["yellow"] > 0.1:
            base = max(base, 65.0)

    return float(np.clip(base, 5.0, 98.0))


def _heuristic_stage_from_color(image: np.ndarray, fruit_type: str) -> tuple[int, float, float]:
    ripeness_percentage = _color_ripeness_percentage(image, fruit_type)
    stage_id = _stage_from_percentage(ripeness_percentage)
    confidence = 0.78 if stage_id == 0 else 0.82 if stage_id == 1 else 0.80
    return stage_id, confidence, ripeness_percentage


def _ripeness_percent(stage: int, confidence: float) -> int:
    if stage == 0:
        return int(np.clip(12 + (confidence * 20), 0, 45))
    if stage == 1:
        return int(np.clip(60 + (confidence * 22), 55, 88))
    return int(np.clip(88 + (confidence * 12), 88, 100))


def _farmer_tip(fruit: str, temp_c: float, humidity_pct: float, days_to_ripen: float, stage: int) -> str:
    if stage == 1:
        return "Ready for market selling. Keep it in shade and handle gently."
    if stage >= 2:
        return "Fruit is overripe. Do not sell or eat it if it smells bad, leaks juice, or has mold."
    if days_to_ripen <= 2:
        return "Transport carefully and check again tomorrow."
    if fruit in {"mango", "banana", "papaya", "guava"}:
        if temp_c < 22:
            return "To ripen faster, keep it in a warm room and wrap it with paper or cloth."
        return "To ripen faster, keep it with ripe bananas in a basket."
    if humidity_pct > 80:
        return "Humidity is high. Spread fruits in one layer and allow air flow."
    return "Store in shade, avoid water on the skin, and check once every day."


def _alert_message(stage: int, days_to_ripen: float) -> str:
    if stage == 1:
        return "Ready for market selling"
    if stage >= 2:
        return "Do not sell spoiled fruit"
    if days_to_ripen <= 2:
        return f"Transport carefully. Ready in about {int(np.ceil(max(days_to_ripen, 1)))} days"
    return f"Wait before harvest. Ready in about {round(days_to_ripen, 1)} days"


def rule_based_days(
    fruit_type: str,
    temp_c: float,
    humidity_pct: float,
    storage_method: str,
    current_stage: int,
    image_stage: int | None = None,
    ripeness_percentage: float | None = None,
) -> float:
    stage = _effective_stage(current_stage, image_stage)
    if stage >= 1:
        return 0.0

    fruit = _normalize_fruit(fruit_type)
    profile = _profile(fruit)
    ripeness = float(np.clip(ripeness_percentage if ripeness_percentage is not None else _default_ripeness(stage), 0.0, 100.0))

    base_days = float(profile["base"]) * (1.0 - (ripeness / 100.0))
    temp_adjustment = float(profile["temp"]) * (temp_c - float(profile["ref_temp"]))
    humidity_adjustment = float(profile["humidity"]) * max(humidity_pct - 65.0, 0.0)
    days = base_days - temp_adjustment - humidity_adjustment + STORAGE_OFFSETS.get(storage_method, 0.0)
    return float(np.clip(days, 0.0, 14.0))


def load_regression_bundle() -> dict[str, Any] | None:
    global _regression_bundle
    if _regression_bundle is None and REGRESSION_MODEL_PATH.exists():
        artifact = joblib.load(REGRESSION_MODEL_PATH)
        _regression_bundle = artifact if isinstance(artifact, dict) and "model" in artifact else {"model": artifact}
    return _regression_bundle


def load_legacy_stage_bundle():
    global _legacy_stage_model, _legacy_stage_labels, _legacy_load_attempted
    if not _legacy_load_attempted:
        _legacy_load_attempted = True
        if LEGACY_STAGE_MODEL_PATH.exists() and load_model is not None:
            try:
                _legacy_stage_model = load_model(LEGACY_STAGE_MODEL_PATH, compile=False)
            except Exception:
                _legacy_stage_model = None
        if LEGACY_STAGE_LABELS_PATH.exists():
            _legacy_stage_labels = json.loads(LEGACY_STAGE_LABELS_PATH.read_text(encoding="utf-8"))
    return _legacy_stage_model


def load_fruit_classifier_bundle():
    global _fruit_model, _fruit_labels, _fruit_load_attempted
    if not _fruit_load_attempted:
        _fruit_load_attempted = True
        if FRUIT_MODEL_PATH.exists() and load_model is not None:
            try:
                _fruit_model = load_model(FRUIT_MODEL_PATH, compile=False)
            except Exception:
                _fruit_model = None
        if FRUIT_LABELS_PATH.exists():
            _fruit_labels = json.loads(FRUIT_LABELS_PATH.read_text(encoding="utf-8"))
    return _fruit_model


def _heuristic_fruit_predictions(image: np.ndarray, fruit_hint: str | None = None) -> list[dict[str, float | str]]:
    mask, contour = _mask_and_contour(image)
    if contour is None:
        seed = _normalize_fruit(fruit_hint)
        return [
            {"fruit": seed, "probability": 0.72},
            {"fruit": "guava", "probability": 0.16},
            {"fruit": "mango", "probability": 0.12},
        ]

    x, y, w, h = cv2.boundingRect(contour)
    aspect = max(w, h) / max(1.0, min(w, h))
    hsv_pixels = _masked_hsv_pixels(image)
    mean_hue = float(np.mean(hsv_pixels[:, 0])) if len(hsv_pixels) else 28.0

    scored: list[tuple[str, float]] = []
    for fruit in SUPPORTED_FRUITS:
        profile = _profile(fruit)
        hue_score = min(abs(mean_hue - float(profile["hue"])), 180 - abs(mean_hue - float(profile["hue"])))
        aspect_score = abs(aspect - float(profile["aspect"])) * 18
        score = hue_score + aspect_score
        scored.append((fruit, score))

    ranked = sorted(scored, key=lambda item: item[1])[:3]
    best_score = ranked[0][1]
    top_probability = float(np.clip(1.0 - (best_score / 90.0), 0.72, 0.93))
    second_probability = round((1.0 - top_probability) * 0.6, 3)
    third_probability = round(max(0.02, 1.0 - top_probability - second_probability), 3)
    predictions = [
        {"fruit": ranked[0][0], "probability": round(top_probability, 3)},
        {"fruit": ranked[1][0], "probability": second_probability},
        {"fruit": ranked[2][0], "probability": third_probability},
    ]

    normalized_hint = _normalize_fruit(fruit_hint) if fruit_hint else None
    if normalized_hint and normalized_hint not in {item["fruit"] for item in predictions}:
        predictions = [
            {"fruit": normalized_hint, "probability": 0.79},
            {"fruit": predictions[0]["fruit"], "probability": 0.13},
            {"fruit": predictions[1]["fruit"], "probability": 0.08},
        ]
    return predictions


def _model_fruit_predictions(image: np.ndarray) -> list[dict[str, float | str]]:
    model = load_fruit_classifier_bundle()
    if model is None or preprocess_input is None:
        return []

    resized = cv2.resize(image, (224, 224)).astype("float32")
    tensor = preprocess_input(np.expand_dims(resized, axis=0))
    probabilities = model.predict(tensor, verbose=0)[0]
    top_indices = np.argsort(probabilities)[::-1][:3]
    return [
        {
            "fruit": _fruit_labels[index] if index < len(_fruit_labels) else "banana",
            "probability": round(float(probabilities[index]), 3),
        }
        for index in top_indices
    ]


def _apply_color_corrections(
    predictions: list[dict[str, float | str]],
    color_ratios: dict[str, float],
) -> list[dict[str, float | str]]:
    corrected = [dict(item) for item in predictions]
    if not corrected:
        return corrected

    if corrected[0]["fruit"] == "pineapple" and (color_ratios["yellow"] + color_ratios["orange"]) < 0.10 and color_ratios["green"] > 0.18:
        if len(corrected) > 1:
            corrected[0], corrected[1] = corrected[1], corrected[0]

    for item in corrected:
        if item["fruit"] == "guava" and color_ratios["green"] > 0.22:
            item["probability"] = round(min(0.99, float(item["probability"]) + 0.08), 3)

    corrected = sorted(corrected, key=lambda item: float(item["probability"]), reverse=True)
    total = sum(float(item["probability"]) for item in corrected[:3]) or 1.0
    return [
        {"fruit": item["fruit"], "probability": round(float(item["probability"]) / total, 3)}
        for item in corrected[:3]
    ]


def _normalize_predictions(predictions: list[dict[str, float | str]]) -> list[dict[str, float | str]]:
    if not predictions:
        return []
    normalized = sorted(predictions, key=lambda item: float(item["probability"]), reverse=True)[:3]
    total = sum(float(item["probability"]) for item in normalized) or 1.0
    return [
        {"fruit": str(item["fruit"]), "probability": round(float(item["probability"]) / total, 3)}
        for item in normalized
    ]


def _apply_fruit_hint(
    predictions: list[dict[str, float | str]],
    fruit_hint: str | None,
    color_ratios: dict[str, float],
) -> list[dict[str, float | str]]:
    normalized_hint = _normalize_fruit(fruit_hint) if fruit_hint else None
    if not normalized_hint or not predictions:
        return predictions

    boosted = [dict(item) for item in predictions]
    top_probability = float(boosted[0]["probability"])
    second_probability = float(boosted[1]["probability"]) if len(boosted) > 1 else 0.0
    ambiguous = top_probability < 0.84 or (top_probability - second_probability) < 0.12

    hint_bonus = 0.0
    if normalized_hint == "guava" and color_ratios["green"] > 0.18:
        hint_bonus = 0.16
    elif normalized_hint == "pineapple" and (color_ratios["yellow"] + color_ratios["orange"]) > 0.14:
        hint_bonus = 0.14
    elif normalized_hint == "banana" and color_ratios["yellow"] > 0.14:
        hint_bonus = 0.12
    elif normalized_hint == "mango" and (color_ratios["yellow"] + color_ratios["orange"]) > 0.12:
        hint_bonus = 0.12
    elif ambiguous:
        hint_bonus = 0.10

    if hint_bonus <= 0:
        return predictions

    found = False
    for item in boosted:
        if item["fruit"] == normalized_hint:
            item["probability"] = round(float(item["probability"]) + hint_bonus, 3)
            found = True
            break

    if not found and ambiguous:
        boosted.append({"fruit": normalized_hint, "probability": round(min(0.92, top_probability + hint_bonus), 3)})

    return _normalize_predictions(boosted)


def _ambiguous_prediction_reason(predictions: list[dict[str, float | str]]) -> str | None:
    if len(predictions) < 2:
        return None
    top_probability = float(predictions[0]["probability"])
    runner_up_probability = float(predictions[1]["probability"])
    if top_probability < 0.82 and (top_probability - runner_up_probability) < 0.08:
        return "Image is unclear between two fruits. Please retake the photo closer to one fruit."
    return None


def _legacy_stage_prediction(image: np.ndarray) -> tuple[int, float]:
    model = load_legacy_stage_bundle()
    if model is None:
        return 0, 0.0

    resized = cv2.resize(image, (160, 160)).astype("float32")
    predictions = model.predict(np.expand_dims(resized, axis=0), verbose=0)[0]
    class_index = int(np.argmax(predictions))
    label = _legacy_stage_labels[class_index] if class_index < len(_legacy_stage_labels) else "unripe"
    return STAGE_LABELS.index(label) if label in STAGE_LABELS else 0, float(predictions[class_index])


def _confidence_from_forest(model, features: pd.DataFrame) -> float:
    try:
        preprocessed = model.named_steps["preprocessor"].transform(features)
        estimator_predictions = np.asarray([tree.predict(preprocessed)[0] for tree in model.named_steps["regressor"].estimators_], dtype=float)
        spread = float(np.std(estimator_predictions))
        return float(np.clip(0.98 - (spread / 4.5), 0.55, 0.99))
    except Exception:
        return 0.82


def predict_days_to_ripe(
    fruit_type: str,
    temp_c: float,
    humidity_pct: float,
    storage_method: str = "room_temp",
    current_stage: int = 0,
    image_stage: int | None = None,
    ripeness_percentage: float | None = None,
) -> dict[str, Any]:
    fruit = _normalize_fruit(fruit_type)
    effective_stage = _effective_stage(current_stage, image_stage)
    effective_ripeness = float(np.clip(ripeness_percentage if ripeness_percentage is not None else _default_ripeness(effective_stage), 0.0, 100.0))
    effective_stage = max(effective_stage, _stage_from_percentage(effective_ripeness))

    if effective_stage >= 1:
        days_to_ripen = 0.0
        confidence = 0.96 if effective_stage == 1 else 0.94
        model_source = "stage-rule"
    else:
        features = pd.DataFrame(
            [
                {
                    "fruit_type": fruit,
                    "temp_c": float(temp_c),
                    "humidity_pct": float(humidity_pct),
                    "storage_method": storage_method,
                    "current_stage": int(effective_stage),
                    "ripeness_percentage": round(effective_ripeness, 2),
                }
            ]
        )
        bundle = load_regression_bundle()
        if bundle is not None:
            model = bundle["model"]
            raw_prediction = float(model.predict(features)[0])
            confidence = _confidence_from_forest(model, features)
            model_source = "random-forest"
        else:
            raw_prediction = rule_based_days(fruit, temp_c, humidity_pct, storage_method, current_stage, image_stage, effective_ripeness)
            confidence = 0.72
            model_source = "rule-based-fallback"
        days_to_ripen = round(float(np.clip(raw_prediction, 0.0, 14.0)), 2)

    alert = _alert_message(effective_stage, days_to_ripen)
    return {
        "fruit": fruit,
        "fruit_type": fruit,
        "days_to_ripen": days_to_ripen,
        "days_to_ripe": days_to_ripen,
        "confidence": round(float(confidence), 2),
        "stage": STAGE_LABELS[effective_stage],
        "stage_id": effective_stage,
        "current_stage": effective_stage,
        "current_stage_label": STAGE_LABELS[effective_stage],
        "ripeness_percentage": round(effective_ripeness, 1),
        "alert": alert,
        "ready_message": alert,
        "sell_message": alert,
        "tip": _farmer_tip(fruit, temp_c, humidity_pct, days_to_ripen, effective_stage),
        "model_source": model_source,
    }


def analyze_image(image_path: str | Path, fruit_hint: str | None = None) -> dict[str, Any]:
    image = cv2.imread(str(image_path))
    if image is None:
        return {
            "fruit": None,
            "fruit_type": None,
            "stage": None,
            "stage_id": None,
            "confidence": 0.0,
            "ripeness_percentage": 0.0,
            "error": "Invalid image supplied.",
        }

    image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    analysis_view = cv2.resize(image, (224, 224))
    quality_signals = _image_quality_signals(analysis_view)

    top3 = _model_fruit_predictions(analysis_view)
    if not top3:
        top3 = _heuristic_fruit_predictions(analysis_view, fruit_hint=fruit_hint)

    color_ratios = _color_ratios(_masked_hsv_pixels(analysis_view))
    top3 = _apply_color_corrections(top3, color_ratios)
    top3 = _apply_fruit_hint(top3, fruit_hint, color_ratios)

    predicted_fruit = _normalize_fruit(top3[0]["fruit"] if top3 else fruit_hint)
    fruit_confidence = float(top3[0]["probability"]) if top3 else 0.45
    invalid_reason = _invalid_image_reason(quality_signals, fruit_confidence)
    if invalid_reason:
        return {
            "fruit": None,
            "fruit_type": None,
            "stage": None,
            "stage_id": None,
            "label": None,
            "confidence": round(fruit_confidence, 2),
            "ripeness_percentage": 0.0,
            "top_predictions": top3,
            "probabilities": {item["fruit"]: item["probability"] for item in top3},
            "alert": invalid_reason,
            "model_source": "quality-rejection",
            "error": invalid_reason,
        }

    if fruit_confidence < 0.70:
        return {
            "fruit": None,
            "fruit_type": None,
            "stage": None,
            "stage_id": None,
            "label": None,
            "confidence": round(fruit_confidence, 2),
            "ripeness_percentage": 0.0,
            "top_predictions": top3,
            "probabilities": {item["fruit"]: item["probability"] for item in top3},
            "alert": "Image unclear. Please capture fruit again.",
            "model_source": "low-confidence-rejection",
            "error": "Image unclear. Please capture fruit again.",
        }

    ambiguous_reason = _ambiguous_prediction_reason(top3)
    if ambiguous_reason:
        return {
            "fruit": None,
            "fruit_type": None,
            "stage": None,
            "stage_id": None,
            "label": None,
            "confidence": round(fruit_confidence, 2),
            "ripeness_percentage": 0.0,
            "top_predictions": top3,
            "probabilities": {item["fruit"]: item["probability"] for item in top3},
            "alert": ambiguous_reason,
            "model_source": "ambiguous-rejection",
            "error": ambiguous_reason,
        }

    color_stage, color_confidence, color_percentage = _heuristic_stage_from_color(analysis_view, predicted_fruit)
    legacy_stage_id, legacy_confidence = _legacy_stage_prediction(analysis_view)
    if legacy_confidence >= 0.7:
        ripeness_percentage = round(float(0.6 * _ripeness_percent(legacy_stage_id, legacy_confidence) + 0.4 * color_percentage), 1)
        stage_id = _stage_from_percentage(ripeness_percentage)
        stage_source = "legacy-stage-cnn+color"
    else:
        ripeness_percentage = round(float(color_percentage), 1)
        stage_id = color_stage
        stage_source = "color-rule"

    alert = (
        "Ready for market selling"
        if stage_id == 1
        else "Do not sell spoiled fruit"
        if stage_id == 2
        else f"Ready in about {max(1, int(np.ceil((100 - ripeness_percentage) / 28)))} days"
    )

    return {
        "fruit": predicted_fruit,
        "fruit_type": predicted_fruit,
        "stage": STAGE_LABELS[stage_id],
        "stage_id": stage_id,
        "label": STAGE_LABELS[stage_id],
        "confidence": round(float((fruit_confidence + max(color_confidence, legacy_confidence)) / 2), 2),
        "ripeness_percentage": round(float(np.clip(ripeness_percentage, 0.0, 100.0)), 1),
        "top_predictions": top3,
        "probabilities": {item["fruit"]: item["probability"] for item in top3},
        "alert": alert,
        "model_source": stage_source,
    }


def _prepare_batch_dataframe(csv_path: str | Path) -> pd.DataFrame:
    dataframe = pd.read_csv(csv_path).rename(columns={"fruit": "fruit_type", "stage": "current_stage"})
    required_columns = ["fruit_type", "temp_c", "humidity_pct", "storage_method", "current_stage"]
    missing = [column for column in required_columns if column not in dataframe.columns]
    if missing:
        raise ValueError(f"Missing required columns: {', '.join(missing)}")

    dataframe["fruit_type"] = dataframe["fruit_type"].map(_normalize_fruit)
    dataframe["storage_method"] = dataframe["storage_method"].astype(str)
    dataframe["current_stage"] = dataframe["current_stage"].astype(int).clip(0, 2)
    if "ripeness_percentage" not in dataframe.columns:
        dataframe["ripeness_percentage"] = dataframe["current_stage"].map(lambda stage: _default_ripeness(int(stage)))
    return dataframe


def _build_heatmap(dataframe: pd.DataFrame) -> dict[str, Any]:
    working = dataframe.copy()
    working["temp_band"] = pd.cut(
        working["temp_c"],
        bins=[0, 12, 18, 24, 30, 40],
        labels=["0-12C", "12-18C", "18-24C", "24-30C", "30-40C"],
        include_lowest=True,
    )
    working["humidity_band"] = pd.cut(
        working["humidity_pct"],
        bins=[0, 45, 60, 75, 90, 100],
        labels=["0-45%", "45-60%", "60-75%", "75-90%", "90-100%"],
        include_lowest=True,
    )
    heatmap = (
        working.pivot_table(values="days_to_ripen", index="humidity_band", columns="temp_band", aggfunc="mean", observed=False)
        .fillna(0.0)
        .round(2)
    )
    return {
        "x_labels": [str(value) for value in heatmap.columns.tolist()],
        "y_labels": [str(value) for value in heatmap.index.tolist()],
        "z_values": heatmap.values.tolist(),
    }


def batch_predict(csv_path: str | Path) -> dict[str, Any]:
    dataframe = _prepare_batch_dataframe(csv_path)
    records = []
    for row in dataframe.to_dict(orient="records"):
        prediction = predict_days_to_ripe(
            fruit_type=row["fruit_type"],
            temp_c=float(row["temp_c"]),
            humidity_pct=float(row["humidity_pct"]),
            storage_method=row["storage_method"],
            current_stage=int(row["current_stage"]),
            ripeness_percentage=float(row["ripeness_percentage"]),
        )
        records.append({**row, **prediction})
    prediction_frame = pd.DataFrame(records)
    return {
        "predictions": prediction_frame.round(2).to_dict(orient="records"),
        "summary": {
            "rows_processed": int(len(prediction_frame)),
            "avg_days_to_ripen": round(float(prediction_frame["days_to_ripen"].mean()), 2),
            "near_ripe_count": int((prediction_frame["days_to_ripen"] < 2).sum()),
        },
        "heatmap": _build_heatmap(prediction_frame),
    }


def build_iot_predictions(sensor_id: str, temp_c: float, humidity_pct: float) -> list[dict[str, Any]]:
    results = []
    for fruit in ("banana", "mango", "pineapple"):
        prediction = predict_days_to_ripe(
            fruit_type=fruit,
            temp_c=temp_c,
            humidity_pct=humidity_pct,
            storage_method="room_temp",
            current_stage=0,
        )
        results.append(
            {
                "sensor_id": sensor_id,
                "fruit": fruit,
                "days_to_ripen": prediction["days_to_ripen"],
                "alert": prediction["alert"],
            }
        )
    return results
