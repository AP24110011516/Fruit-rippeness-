from __future__ import annotations

from pathlib import Path
import os

from ml.download_datasets import build_fruit_classifier_dataset, download_kaggle_datasets


def has_kaggle_credentials() -> bool:
    return bool(
        (os.getenv("KAGGLE_USERNAME") and os.getenv("KAGGLE_KEY"))
        or (Path.home() / ".kaggle" / "kaggle.json").exists()
    )


if __name__ == "__main__":
    if not has_kaggle_credentials():
        print(
            {
                "status": "skipped",
                "reason": "Set KAGGLE_USERNAME/KAGGLE_KEY or add ~/.kaggle/kaggle.json to download Kaggle datasets.",
            }
        )
    else:
        print(download_kaggle_datasets(force=False))
    print(build_fruit_classifier_dataset(auto_download=False))
