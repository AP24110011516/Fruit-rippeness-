from __future__ import annotations

from datetime import datetime
from pathlib import Path
import json

try:
    import tensorflow as tf
    from tensorflow import keras
    from tensorflow.keras import layers
    from tensorflow.keras.applications import MobileNetV2
    from tensorflow.keras.applications.mobilenet_v2 import preprocess_input
except Exception as exc:  # pragma: no cover - runtime dependency
    tf = None
    keras = None
    layers = None
    MobileNetV2 = None
    preprocess_input = None
    IMPORT_ERROR = exc
else:
    IMPORT_ERROR = None

from ml.download_datasets import FRUIT_CLASSIFIER_DIR, build_fruit_classifier_dataset


BASE_DIR = Path(__file__).resolve().parent.parent
MODEL_PATH = BASE_DIR / "models" / "fruit_classifier_v2.h5"
LABELS_PATH = BASE_DIR / "models" / "fruit_classifier_v2_labels.json"
METRICS_PATH = BASE_DIR / "models" / "fruit_classifier_v2_metrics.json"


def build_model(num_classes: int):
    base_model = MobileNetV2(
        weights="imagenet",
        include_top=False,
        input_shape=(224, 224, 3),
    )
    base_model.trainable = False

    inputs = keras.Input(shape=(224, 224, 3))
    x = layers.Lambda(preprocess_input, name="mobilenetv2_preprocess")(inputs)
    x = base_model(x, training=False)
    x = layers.GlobalAveragePooling2D()(x)
    x = layers.BatchNormalization()(x)
    x = layers.Dense(256, activation="relu")(x)
    x = layers.Dropout(0.3)(x)
    outputs = layers.Dense(num_classes, activation="softmax")(x)
    return keras.Model(inputs, outputs), base_model


def train_cnn(
    data_dir: Path = FRUIT_CLASSIFIER_DIR,
    model_path: Path = MODEL_PATH,
    epochs: int = 25,
    batch_size: int = 32,
) -> dict[str, float | bool | str]:
    if tf is None or keras is None or MobileNetV2 is None:
        raise RuntimeError(f"TensorFlow is not available: {IMPORT_ERROR}")

    dataset_info = build_fruit_classifier_dataset(destination=data_dir, auto_download=True)
    tf.random.set_seed(42)

    train_ds = keras.utils.image_dataset_from_directory(
        data_dir,
        validation_split=0.2,
        subset="training",
        seed=42,
        image_size=(224, 224),
        batch_size=batch_size,
    )
    val_ds = keras.utils.image_dataset_from_directory(
        data_dir,
        validation_split=0.2,
        subset="validation",
        seed=42,
        image_size=(224, 224),
        batch_size=batch_size,
    )

    class_names = list(train_ds.class_names)
    model_path.parent.mkdir(parents=True, exist_ok=True)
    LABELS_PATH.write_text(json.dumps(class_names, indent=2), encoding="utf-8")
    augmentation = keras.Sequential(
        [
            layers.RandomRotation(0.069),
            layers.RandomZoom(0.2),
            layers.RandomFlip("horizontal"),
            layers.RandomTranslation(0.1, 0.1),
            layers.RandomBrightness(0.3),
        ],
        name="augmentation",
    )

    autotune = tf.data.AUTOTUNE
    train_ds = train_ds.map(lambda x, y: (augmentation(x, training=True), y), num_parallel_calls=autotune)
    train_ds = train_ds.prefetch(autotune)
    val_ds = val_ds.prefetch(autotune)

    model, base_model = build_model(len(class_names))
    callbacks = [
        keras.callbacks.EarlyStopping(monitor="val_accuracy", patience=5, restore_best_weights=True),
        keras.callbacks.ReduceLROnPlateau(monitor="val_loss", factor=0.5, patience=2, min_lr=1e-6),
        keras.callbacks.ModelCheckpoint(
            filepath=str(model_path),
            monitor="val_accuracy",
            save_best_only=True,
            save_weights_only=False,
        ),
    ]

    model.compile(
        optimizer=keras.optimizers.Adam(learning_rate=1e-4),
        loss="sparse_categorical_crossentropy",
        metrics=["accuracy"],
    )
    history = model.fit(train_ds, validation_data=val_ds, epochs=max(epochs // 2, 8), callbacks=callbacks, verbose=1)

    base_model.trainable = True
    for layer in base_model.layers[:-30]:
        layer.trainable = False

    model.compile(
        optimizer=keras.optimizers.Adam(learning_rate=1e-5),
        loss="sparse_categorical_crossentropy",
        metrics=["accuracy"],
    )
    fine_history = model.fit(train_ds, validation_data=val_ds, epochs=epochs, initial_epoch=len(history.history.get("loss", [])), callbacks=callbacks, verbose=1)

    loss, accuracy = model.evaluate(val_ds, verbose=0)
    best_val_accuracy = max(history.history.get("val_accuracy", [0.0]) + fine_history.history.get("val_accuracy", [0.0]))

    metrics = {
        "validation_accuracy": round(float(accuracy), 4),
        "validation_loss": round(float(loss), 4),
        "best_val_accuracy": round(float(best_val_accuracy), 4),
        "target_achieved": bool(best_val_accuracy >= 0.94),
        "trained_at": datetime.utcnow().isoformat(),
        "dataset_dir": str(data_dir),
        "dataset_ready": bool(min(dataset_info["counts"].values()) >= 350 if dataset_info["counts"] else False),
    }

    model.save(model_path)
    METRICS_PATH.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    return metrics


if __name__ == "__main__":
    print(json.dumps(train_cnn(), indent=2))
