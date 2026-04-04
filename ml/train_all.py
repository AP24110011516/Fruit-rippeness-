from __future__ import annotations

import json

from ml.download_datasets import build_fruit_classifier_dataset, download_kaggle_datasets, ensure_datasets
from ml.train_cnn import train_cnn
from ml.train_regression import train_regression_model


if __name__ == "__main__":
    assets = ensure_datasets()
    kaggle = download_kaggle_datasets(force=False)
    classifier_dataset = build_fruit_classifier_dataset()
    regression_metrics = train_regression_model()
    cnn_metrics = train_cnn()
    print(
        json.dumps(
            {
                "assets": assets,
                "kaggle": kaggle,
                "classifier_dataset": classifier_dataset,
                "regression": regression_metrics,
                "cnn": cnn_metrics,
            },
            indent=2,
        )
    )
