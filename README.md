# FruitRipen Farmer App

FruitRipen Farmer App is a simple AI web app for farmers to check how many days a fruit may take to ripen. It uses a photo, local weather from location, and trained ML models, then explains the result in very simple language.

## What is included

- Step-based React app with only 5 simple screens
- Large mobile-friendly buttons for rural and non-technical users
- English, Hindi, and Telugu UI support
- Camera, gallery, location, and microphone permission flow
- Image analysis for fruit type, stage, and ripeness percentage
- Weather-aware ripening prediction using regression
- Farmer helper chatbot with voice input and multilingual replies
- SQLite history storage
- Trained regression and CNN models in `models/`

## Main user flow

1. Allow location, camera, and voice permissions
2. Choose language: English, Hindi, or Telugu
3. Capture a fruit photo or upload one from the gallery
4. See fruit detected, ripeness, stage, and expected days
5. Read a simple recommendation and ask the chatbot for help

## Supported fruits

The synthetic fallback dataset and prediction logic cover at least these 20 fruits:

- banana
- apple
- mango
- orange
- grape
- papaya
- pomegranate
- guava
- pineapple
- watermelon
- muskmelon
- pear
- plum
- peach
- cherry
- kiwi
- strawberry
- tomato
- coconut
- lemon

## Project structure

```text
FruitRipen-Farmer/
|-- app.py
|-- frontend/
|   |-- src/
|-- ml/
|   |-- download_datasets.py
|   |-- predict.py
|   |-- train_cnn.py
|   |-- train_regression.py
|-- models/
|   |-- fruit_classifier.h5
|   |-- ripen_model.pkl
|-- data/
|   |-- raw/
|   |-- processed/
|-- static/uploads/
|-- database.db
|-- requirements.txt
`-- README.md
```

## ML models

### Regression model

- Model: `RandomForestRegressor`
- Inputs: `fruit_type`, `temp_c`, `humidity_pct`, `storage_method`, `current_stage`
- Output: `days_to_ripen`
- Saved to `models/ripen_model.pkl`

### Image model

- Model: `MobileNetV2` transfer learning
- Classes: `unripe`, `ripe`, `overripe`
- Saved to `models/fruit_classifier.h5`

## Verified metrics

- Regression: `R2 = 0.992`
- Regression: `MAE = 0.2302`
- CNN validation accuracy: `0.9717`

These metrics were produced from the current trained artifacts in `models/`.

## API endpoints

### `POST /predict`

Request:

```json
{
  "fruit": "banana",
  "temp_c": 25,
  "humidity_pct": 90,
  "storage_method": "room_temp",
  "current_stage": 0
}
```

Response example:

```json
{
  "fruit_type": "banana",
  "days_to_ripen": 3.04,
  "confidence": 0.95,
  "current_stage": 0,
  "current_stage_label": "unripe",
  "ready_message": "Ready in about 3.0 days",
  "sell_message": "Sell within 3 days after ripening starts",
  "tip": "Keep it in a warm, airy place and check every day."
}
```

### `POST /image-analyze`

Upload a fruit image with multipart form data.

Response includes:

- `fruit_type`
- `fruit_confidence`
- `stage`
- `label`
- `ripeness_percentage`

### `POST /weather`

Request:

```json
{
  "latitude": 17.385,
  "longitude": 78.4867
}
```

Response includes:

- `temp_c`
- `humidity_pct`
- `source`

The backend uses Open-Meteo and falls back to climate-based estimates if online weather fetch is unavailable.

### `POST /chat`

Request:

```json
{
  "question": "How to ripen mango fast?",
  "language": "te"
}
```

Response includes:

- `reply`
- `language`
- `source`

## Local setup

### 1. Create the Python environment

TensorFlow support is clean on Python 3.13 for this project.

```powershell
py -3.13 -m venv .venv313
.venv313\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2. Generate data and train models

```powershell
python -m ml.train_regression
python -m ml.train_cnn
```

The dataset download step attempts Kaggle first and then falls back to synthetic data generation automatically.

### 3. Start the backend

```powershell
uvicorn app:app --reload
```

Optional `.env` in the project root:

```powershell
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-2.5-flash
OPENWEATHER_API_KEY=your_openweather_api_key_here
```

Notes:

- If `GEMINI_API_KEY` is set, `/chat` uses Gemini 2.5 Flash.
- If it is not set, the app falls back to the built-in rule-based farmer assistant.
- `/image-analyze` now rejects selfies and non-fruit photos instead of forcing them into a fruit class.

Backend URLs:

- API root: [http://localhost:8000](http://localhost:8000)
- API docs: [http://localhost:8000/docs](http://localhost:8000/docs)

### 4. Start the frontend

```powershell
cd frontend
npm install
npm run dev
```

Frontend URL:

- App: [http://localhost:5173](http://localhost:5173)

## Production build

```powershell
cd frontend
npm run build
npm run preview
```

## Test case

Expected manual flow:

1. Allow permissions
2. Select Telugu
3. Upload a banana image
4. Detect `unripe` at about `20%`
5. Use hot and humid weather
6. Output should be close to:
   - `Ready in about 3 days`
   - a simple ripening tip

## Notes

- Uploads are stored in `static/uploads/`
- Prediction history is stored in `database.db`
- If online weather is blocked, the backend still responds using fallback climate logic
- The app is designed for low-end mobile devices and simple step-by-step usage
