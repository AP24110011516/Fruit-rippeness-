from __future__ import annotations

from pathlib import Path
from typing import Any
import random
import os

import cv2
import numpy as np
import pandas as pd


BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
PROCESSED_DIR = BASE_DIR / "data" / "processed"
IMAGE_DIR = RAW_DIR / "images"
KAGGLE_DIR = RAW_DIR / "kaggle"
FRUIT_CLASSIFIER_DIR = PROCESSED_DIR / "fruit_classifier_v2"
REGRESSION_DATASET_PATH = PROCESSED_DIR / "fruit_data.csv"
SAMPLE_BATCH_PATH = PROCESSED_DIR / "sample_batch.csv"

RANDOM_SEED = 42
MIN_IMAGES_PER_FRUIT = 350
random.seed(RANDOM_SEED)
np.random.seed(RANDOM_SEED)

KAGGLE_DATASETS = [
    "moltean/fruits",
    "sshikamaru/fruit-recognition",
    "asadullahprl/fruits-ripeness-classification-dataset",
]

SUPPORTED_FRUITS = [
    "banana",
    "apple",
    "mango",
    "orange",
    "grape",
    "papaya",
    "pomegranate",
    "guava",
    "pineapple",
    "watermelon",
    "muskmelon",
    "pear",
    "plum",
    "peach",
    "cherry",
    "kiwi",
    "strawberry",
    "tomato",
    "coconut",
    "lemon",
]

FRUIT_ALIASES = {
    "banana": ["banana", "bananas"],
    "apple": ["apple", "apples"],
    "mango": ["mango", "mangoes"],
    "orange": ["orange", "oranges"],
    "grape": ["grape", "grapes"],
    "papaya": ["papaya", "papayas"],
    "pomegranate": ["pomegranate", "pomegranates"],
    "guava": ["guava", "guavas"],
    "pineapple": ["pineapple", "pineapples"],
    "watermelon": ["watermelon", "watermelons"],
    "muskmelon": ["muskmelon", "melon", "melons", "cantaloupe"],
    "pear": ["pear", "pears"],
    "plum": ["plum", "plums"],
    "peach": ["peach", "peaches"],
    "cherry": ["cherry", "cherries"],
    "kiwi": ["kiwi", "kiwifruit"],
    "strawberry": ["strawberry", "strawberries"],
    "tomato": ["tomato", "tomatoes"],
    "coconut": ["coconut", "coconuts"],
    "lemon": ["lemon", "lemons"],
}

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}


def fruit_profiles() -> dict[str, dict[str, float | str]]:
    return {
        "banana": {"base": 5.1, "temp": 0.23, "humidity": 0.031, "ref_temp": 20.0, "hue": 28, "shape": "long", "aspect": 2.2},
        "apple": {"base": 8.6, "temp": 0.12, "humidity": 0.010, "ref_temp": 18.0, "hue": 5, "shape": "round", "aspect": 1.0},
        "mango": {"base": 6.8, "temp": 0.19, "humidity": 0.018, "ref_temp": 21.0, "hue": 30, "shape": "oval", "aspect": 1.45},
        "orange": {"base": 7.2, "temp": 0.14, "humidity": 0.014, "ref_temp": 19.0, "hue": 18, "shape": "round", "aspect": 1.0},
        "grape": {"base": 4.1, "temp": 0.18, "humidity": 0.014, "ref_temp": 19.0, "hue": 135, "shape": "small_round", "aspect": 1.0},
        "papaya": {"base": 4.7, "temp": 0.24, "humidity": 0.020, "ref_temp": 22.0, "hue": 25, "shape": "long", "aspect": 1.8},
        "pomegranate": {"base": 7.9, "temp": 0.13, "humidity": 0.012, "ref_temp": 20.0, "hue": 2, "shape": "round", "aspect": 1.0},
        "guava": {"base": 5.9, "temp": 0.17, "humidity": 0.015, "ref_temp": 21.0, "hue": 36, "shape": "round", "aspect": 1.05},
        "pineapple": {"base": 6.4, "temp": 0.16, "humidity": 0.013, "ref_temp": 23.0, "hue": 24, "shape": "tall", "aspect": 1.55},
        "watermelon": {"base": 10.4, "temp": 0.08, "humidity": 0.008, "ref_temp": 24.0, "hue": 58, "shape": "large_round", "aspect": 1.15},
        "muskmelon": {"base": 8.8, "temp": 0.10, "humidity": 0.010, "ref_temp": 23.0, "hue": 36, "shape": "large_round", "aspect": 1.1},
        "pear": {"base": 6.2, "temp": 0.16, "humidity": 0.012, "ref_temp": 19.0, "hue": 34, "shape": "pear", "aspect": 1.3},
        "plum": {"base": 4.6, "temp": 0.18, "humidity": 0.015, "ref_temp": 18.0, "hue": 155, "shape": "round", "aspect": 1.0},
        "peach": {"base": 5.0, "temp": 0.17, "humidity": 0.016, "ref_temp": 20.0, "hue": 15, "shape": "round", "aspect": 1.05},
        "cherry": {"base": 3.4, "temp": 0.20, "humidity": 0.017, "ref_temp": 18.0, "hue": 3, "shape": "small_round", "aspect": 1.0},
        "kiwi": {"base": 7.4, "temp": 0.11, "humidity": 0.010, "ref_temp": 18.0, "hue": 48, "shape": "oval", "aspect": 1.15},
        "strawberry": {"base": 2.7, "temp": 0.25, "humidity": 0.020, "ref_temp": 17.0, "hue": 0, "shape": "heart", "aspect": 0.95},
        "tomato": {"base": 3.2, "temp": 0.23, "humidity": 0.020, "ref_temp": 21.0, "hue": 4, "shape": "round", "aspect": 1.0},
        "coconut": {"base": 11.4, "temp": 0.07, "humidity": 0.007, "ref_temp": 25.0, "hue": 20, "shape": "large_round", "aspect": 1.0},
        "lemon": {"base": 7.5, "temp": 0.14, "humidity": 0.012, "ref_temp": 18.0, "hue": 26, "shape": "oval", "aspect": 1.1},
    }


def create_sample_batch(output_path: Path = SAMPLE_BATCH_PATH) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    sample_rows = [
        {"fruit_type": "banana", "temp_c": 25, "humidity_pct": 90, "storage_method": "room_temp", "current_stage": 0, "ripeness_percentage": 18},
        {"fruit_type": "mango", "temp_c": 29, "humidity_pct": 83, "storage_method": "room_temp", "current_stage": 0, "ripeness_percentage": 24},
        {"fruit_type": "apple", "temp_c": 8, "humidity_pct": 60, "storage_method": "fridge", "current_stage": 0, "ripeness_percentage": 20},
        {"fruit_type": "guava", "temp_c": 27, "humidity_pct": 72, "storage_method": "room_temp", "current_stage": 1, "ripeness_percentage": 74},
        {"fruit_type": "pineapple", "temp_c": 28, "humidity_pct": 76, "storage_method": "room_temp", "current_stage": 1, "ripeness_percentage": 84},
        {"fruit_type": "lemon", "temp_c": 20, "humidity_pct": 55, "storage_method": "controlled", "current_stage": 0, "ripeness_percentage": 30},
    ]
    pd.DataFrame(sample_rows).to_csv(output_path, index=False)
    return output_path


def synthetic_ripeness_percentage(fruit: str, current_stage: int) -> float:
    if current_stage == 2:
        base = random.uniform(88, 98)
    elif current_stage == 1:
        base = random.uniform(62, 84)
    else:
        base = random.uniform(10, 38)
    return round(float(np.clip(base, 0.0, 100.0)), 1)


def compute_days_to_ripe(
    fruit: str,
    temp_c: float,
    humidity_pct: float,
    storage_method: str,
    current_stage: int,
    ripeness_percentage: float,
) -> float:
    profile = fruit_profiles()[fruit]
    storage_offset = {"room_temp": 0.0, "fridge": 2.8, "controlled": 1.6}[storage_method]

    if current_stage >= 1:
        return 0.0

    base_days = float(profile["base"]) * (1.0 - (ripeness_percentage / 100.0))
    days = base_days
    days -= float(profile["temp"]) * (temp_c - float(profile["ref_temp"]))
    days -= float(profile["humidity"]) * max(humidity_pct - 65.0, 0.0)
    days += storage_offset
    return float(np.clip(days, 0.0, 14.0))


def generate_synthetic_regression_data(num_samples: int = 7200, output_path: Path = REGRESSION_DATASET_PATH) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    storage_methods = ["room_temp", "fridge", "controlled"]
    stage_weights = [0.58, 0.26, 0.16]
    samples_per_fruit = max(num_samples // len(SUPPORTED_FRUITS), 1)
    rows: list[dict[str, float | int | str]] = []

    for fruit in SUPPORTED_FRUITS:
        for _ in range(samples_per_fruit):
            current_stage = random.choices([0, 1, 2], weights=stage_weights)[0]
            storage_method = random.choices(storage_methods, weights=[0.6, 0.22, 0.18])[0]
            temp_c = round(random.uniform(5.0, 36.0), 1)
            humidity_pct = round(random.uniform(32.0, 96.0), 1)
            ripeness_percentage = synthetic_ripeness_percentage(fruit, current_stage)
            rows.append(
                {
                    "fruit_type": fruit,
                    "temp_c": temp_c,
                    "humidity_pct": humidity_pct,
                    "storage_method": storage_method,
                    "current_stage": current_stage,
                    "ripeness_percentage": ripeness_percentage,
                    "days_to_ripe": round(
                        compute_days_to_ripe(
                            fruit=fruit,
                            temp_c=temp_c,
                            humidity_pct=humidity_pct,
                            storage_method=storage_method,
                            current_stage=current_stage,
                            ripeness_percentage=ripeness_percentage,
                        ),
                        2,
                    ),
                }
            )

    pd.DataFrame(rows).sample(frac=1.0, random_state=RANDOM_SEED).to_csv(output_path, index=False)
    create_sample_batch()
    return output_path


def _kaggle_api():
    has_env_credentials = bool(os.getenv("KAGGLE_USERNAME") and os.getenv("KAGGLE_KEY"))
    has_file_credentials = (Path.home() / ".kaggle" / "kaggle.json").exists()
    if not has_env_credentials and not has_file_credentials:
        return None

    try:
        from kaggle.api.kaggle_api_extended import KaggleApi

        api = KaggleApi()
        api.authenticate()
        return api
    except BaseException:
        return None


def download_kaggle_datasets(force: bool = False) -> dict[str, str]:
    KAGGLE_DIR.mkdir(parents=True, exist_ok=True)
    api = _kaggle_api()
    status: dict[str, str] = {}

    if api is None:
        for slug in KAGGLE_DATASETS:
            status[slug] = "skipped-no-kaggle-auth"
        return status

    for slug in KAGGLE_DATASETS:
        destination = KAGGLE_DIR / slug.split("/")[-1]
        if destination.exists() and not force:
            status[slug] = "already-present"
            continue
        destination.mkdir(parents=True, exist_ok=True)
        try:
            api.dataset_download_files(slug, path=str(destination), unzip=True)
            status[slug] = "downloaded"
        except Exception as exc:
            status[slug] = f"failed:{exc.__class__.__name__}"
    return status


def _tokenize_path(path: Path) -> set[str]:
    tokens: set[str] = set()
    for part in path.parts:
        normalized = part.lower().replace("-", " ").replace("_", " ")
        for token in normalized.split():
            tokens.add(token)
    return tokens


def _match_fruit(path: Path) -> str | None:
    tokens = _tokenize_path(path)
    for fruit, aliases in FRUIT_ALIASES.items():
        if any(alias in tokens for alias in aliases):
            return fruit
    return None


def _iter_image_files(root: Path) -> list[Path]:
    if not root.exists():
        return []
    return [path for path in root.rglob("*") if path.suffix.lower() in IMAGE_EXTENSIONS]


def _augment_image(image: np.ndarray) -> np.ndarray:
    height, width = image.shape[:2]
    center = (width / 2, height / 2)

    angle = random.uniform(-25, 25)
    zoom = random.uniform(0.8, 1.2)
    tx = random.uniform(-0.1, 0.1) * width
    ty = random.uniform(-0.1, 0.1) * height

    matrix = cv2.getRotationMatrix2D(center, angle, zoom)
    matrix[0, 2] += tx
    matrix[1, 2] += ty
    transformed = cv2.warpAffine(image, matrix, (width, height), borderMode=cv2.BORDER_REFLECT_101)

    if random.random() < 0.5:
        transformed = cv2.flip(transformed, 1)

    alpha = random.uniform(0.7, 1.3)
    transformed = np.clip(transformed.astype(np.float32) * alpha, 0, 255).astype(np.uint8)
    return transformed


def _copy_image(source: Path, destination: Path, index: int) -> Path | None:
    image = cv2.imread(str(source))
    if image is None:
        return None
    image = cv2.resize(image, (224, 224))
    output = destination / f"{source.stem}_{index:05d}.jpg"
    cv2.imwrite(str(output), image)
    return output


def _backfill_from_existing_images(destination: Path) -> int:
    count = 0
    for path in _iter_image_files(IMAGE_DIR):
        fruit = _match_fruit(path)
        if not fruit:
            continue
        target_dir = destination / fruit
        target_dir.mkdir(parents=True, exist_ok=True)
        if _copy_image(path, target_dir, len(list(target_dir.glob("*.jpg")))) is not None:
            count += 1
    return count


def build_fruit_classifier_dataset(
    min_images_per_fruit: int = MIN_IMAGES_PER_FRUIT,
    destination: Path = FRUIT_CLASSIFIER_DIR,
    auto_download: bool = True,
) -> dict[str, Any]:
    if auto_download:
        download_kaggle_datasets(force=False)

    destination.mkdir(parents=True, exist_ok=True)
    copied = 0

    for fruit in SUPPORTED_FRUITS:
        (destination / fruit).mkdir(parents=True, exist_ok=True)

    for dataset_root in KAGGLE_DIR.glob("*"):
        for image_path in _iter_image_files(dataset_root):
            fruit = _match_fruit(image_path)
            if not fruit:
                continue
            target_dir = destination / fruit
            current_count = len(list(target_dir.glob("*.jpg")))
            if current_count >= min_images_per_fruit:
                continue
            if _copy_image(image_path, target_dir, current_count) is not None:
                copied += 1

    if copied == 0:
        copied += _backfill_from_existing_images(destination)

    augmented = 0
    for fruit in SUPPORTED_FRUITS:
        target_dir = destination / fruit
        images = sorted(target_dir.glob("*.jpg"))
        if not images:
            continue
        while len(images) < min_images_per_fruit:
            source = images[len(images) % len(images)]
            image = cv2.imread(str(source))
            if image is None:
                break
            aug = _augment_image(image)
            output = target_dir / f"aug_{len(images):05d}.jpg"
            cv2.imwrite(str(output), aug)
            images.append(output)
            augmented += 1

    counts = {fruit: len(list((destination / fruit).glob("*.jpg"))) for fruit in SUPPORTED_FRUITS}
    return {
        "dataset_dir": str(destination),
        "counts": counts,
        "copied": copied,
        "augmented": augmented,
        "min_images_target": min_images_per_fruit,
    }


def _dataset_has_expected_fruits(path: Path) -> bool:
    if not path.exists():
        return False
    try:
        dataframe = pd.read_csv(path)
    except Exception:
        return False
    required_columns = {
        "fruit_type",
        "temp_c",
        "humidity_pct",
        "storage_method",
        "current_stage",
        "ripeness_percentage",
        "days_to_ripe",
    }
    return required_columns.issubset(set(dataframe.columns))


def ensure_datasets() -> dict[str, str]:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    if not _dataset_has_expected_fruits(REGRESSION_DATASET_PATH):
        generate_synthetic_regression_data()

    if not IMAGE_DIR.exists():
        IMAGE_DIR.mkdir(parents=True, exist_ok=True)

    create_sample_batch()
    return {
        "regression_dataset": str(REGRESSION_DATASET_PATH),
        "image_dataset": str(IMAGE_DIR),
        "fruit_classifier_dataset": str(FRUIT_CLASSIFIER_DIR),
    }


if __name__ == "__main__":
    ensure_datasets()
    print(download_kaggle_datasets())
    print(build_fruit_classifier_dataset())
