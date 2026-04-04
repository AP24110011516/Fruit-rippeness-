from __future__ import annotations

from datetime import datetime
from pathlib import Path
import json

import joblib
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from ml.download_datasets import REGRESSION_DATASET_PATH, ensure_datasets


BASE_DIR = Path(__file__).resolve().parent.parent
MODEL_PATH = BASE_DIR / "models" / "ripen_model.pkl"
METRICS_PATH = BASE_DIR / "models" / "regression_metrics.json"


def train_regression_model(
    data_path: Path = REGRESSION_DATASET_PATH,
    model_path: Path = MODEL_PATH,
) -> dict[str, float]:
    ensure_datasets()
    dataframe = pd.read_csv(data_path)

    feature_columns = [
        "fruit_type",
        "temp_c",
        "humidity_pct",
        "storage_method",
        "current_stage",
        "ripeness_percentage",
    ]
    target_column = "days_to_ripe"

    X = dataframe[feature_columns]
    y = dataframe[target_column]

    numeric_features = ["temp_c", "humidity_pct", "current_stage", "ripeness_percentage"]
    categorical_features = ["fruit_type", "storage_method"]

    preprocessor = ColumnTransformer(
        transformers=[
            ("num", StandardScaler(), numeric_features),
            ("cat", OneHotEncoder(handle_unknown="ignore"), categorical_features),
        ]
    )

    model = Pipeline(
        steps=[
            ("preprocessor", preprocessor),
            (
                "regressor",
                RandomForestRegressor(
                    n_estimators=460,
                    max_depth=20,
                    min_samples_leaf=2,
                    random_state=42,
                    n_jobs=-1,
                ),
            ),
        ]
    )

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=X["fruit_type"]
    )

    model.fit(X_train, y_train)
    predictions = model.predict(X_test)

    metrics = {
        "r2_score": round(float(r2_score(y_test, predictions)), 4),
        "mae": round(float(mean_absolute_error(y_test, predictions)), 4),
        "trained_at": datetime.utcnow().isoformat(),
    }

    artifact = {
        "model": model,
        "metrics": metrics,
        "feature_columns": feature_columns,
    }

    model_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(artifact, model_path)
    METRICS_PATH.write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    print(json.dumps(metrics, indent=2))
    return metrics


if __name__ == "__main__":
    metrics = train_regression_model()
    print(
        "Regression target achieved:",
        metrics["r2_score"] > 0.87 and metrics["mae"] < 1.2,
    )
