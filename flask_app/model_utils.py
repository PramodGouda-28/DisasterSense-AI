
from pathlib import Path
import json
import re
import html
import unicodedata
import joblib
import numpy as np
import tensorflow as tf
import time

from PIL import Image
from scipy.sparse import hstack


# Resolve project paths independently of the current working directory
PROJECT_ROOT = Path(__file__).resolve().parent.parent
MODEL_DIR = PROJECT_ROOT / "models"

MODELS = None



def clean_tweet(text):
    text = str(text)
    text = html.unescape(text)

    replacements = {
        "â€™": "'",
        "â€œ": '"',
        "â€\x9d": '"',
        "â€“": "-",
        "â€”": "-",
        "Â": ""
    }

    for old, new in replacements.items():
        text = text.replace(old, new)

    text = re.sub(r'https?://\S+|www\.\S+', ' ', text)
    text = re.sub(r'@\w+', ' ', text)
    text = re.sub(r'^RT\s+', ' ', text, flags=re.IGNORECASE)
    text = re.sub(r'#(\w+)', r'\1', text)
    text = unicodedata.normalize("NFKC", text)
    text = text.lower()
    text = re.sub(r'[^a-z0-9\s]', ' ', text)
    text = re.sub(r'\s+', ' ', text).strip()

    return text




def load_models():
    """Load existing trained models with diagnostic checkpoints."""

    global MODELS

    if MODELS is not None:
        print("[DIAG] Models already loaded.", flush=True)
        return MODELS

    total_start = time.perf_counter()

    print("\n[DIAG] Starting model loading...", flush=True)

    print("[DIAG] Loading fusion configuration...", flush=True)
    with open(MODEL_DIR / "disastersense_fusion_config.json", "r") as file:
        fusion_config = json.load(file)
    print("[DIAG] Fusion configuration loaded.", flush=True)

    print("[DIAG] Loading EfficientNetB0...", flush=True)
    stage_start = time.perf_counter()

    image_model = tf.keras.models.load_model(
        MODEL_DIR / "efficientnetb0_frozen_best.keras"
    )

    print(
        f"[DIAG] EfficientNetB0 loaded in "
        f"{time.perf_counter() - stage_start:.2f} seconds.",
        flush=True
    )

    print("[DIAG] Loading text model...", flush=True)
    stage_start = time.perf_counter()

    text_model = joblib.load(
        MODEL_DIR / "disastersense_text_model.pkl"
    )

    print(
        f"[DIAG] Text model loaded in "
        f"{time.perf_counter() - stage_start:.2f} seconds.",
        flush=True
    )

    print("[DIAG] Loading text vectorizer...", flush=True)
    stage_start = time.perf_counter()

    text_vectorizer = joblib.load(
        MODEL_DIR / "disastersense_tfidf_vectorizer.pkl"
    )

    print(
        f"[DIAG] Text vectorizer loaded in "
        f"{time.perf_counter() - stage_start:.2f} seconds.",
        flush=True
    )

    print("[DIAG] Loading humanitarian package...", flush=True)
    stage_start = time.perf_counter()

    humanitarian_package = joblib.load(
        MODEL_DIR / "humanitarian_classifier_combined_svm.joblib"
    )

    print(
        f"[DIAG] Humanitarian package loaded in "
        f"{time.perf_counter() - stage_start:.2f} seconds.",
        flush=True
    )

    MODELS = {
        "image_model": image_model,
        "text_model": text_model,
        "text_vectorizer": text_vectorizer,
        "humanitarian_model": humanitarian_package["model"],
        "word_vectorizer": humanitarian_package["word_vectorizer"],
        "char_vectorizer": humanitarian_package["char_vectorizer"],
        "fusion_config": fusion_config
    }

    print(
        f"[DIAG] All models loaded successfully in "
        f"{time.perf_counter() - total_start:.2f} seconds.",
        flush=True
    )

    return MODELS


def predict_disaster(image_path, text):
    """
    Generate image, text, fused damage and humanitarian predictions.
    Includes temporary diagnostic checkpoints.
    """

    total_start = time.perf_counter()

    print("\n[DIAG] Starting predict_disaster()...", flush=True)

    if not text or not text.strip():
        raise ValueError("Please provide a disaster description.")

    # Load existing models
    print("[DIAG] Starting model loading stage...", flush=True)

    models = load_models()

    print("[DIAG] Model loading stage completed.", flush=True)

    class_names = models["fusion_config"]["classes"]

    # Process image
    print("[DIAG] Starting image preprocessing...", flush=True)
    stage_start = time.perf_counter()

    with Image.open(image_path) as image:
        image = image.convert("RGB")
        image = image.resize((224, 224), Image.Resampling.BICUBIC)

        image_array = np.asarray(image, dtype=np.float32)
        image_array = np.expand_dims(image_array, axis=0)

    print(
        f"[DIAG] Image preprocessing completed in "
        f"{time.perf_counter() - stage_start:.2f} seconds.",
        flush=True
    )

    # Image prediction
    print("[DIAG] Starting image prediction...", flush=True)
    stage_start = time.perf_counter()

    image_probabilities = models["image_model"].predict(
        image_array, verbose=0
    )[0]

    print(
        f"[DIAG] Image prediction completed in "
        f"{time.perf_counter() - stage_start:.2f} seconds.",
        flush=True
    )

    # Text prediction
    print("[DIAG] Starting text prediction...", flush=True)
    stage_start = time.perf_counter()

    cleaned_text = clean_tweet(text)
    text_features = models["text_vectorizer"].transform([cleaned_text])

    text_probabilities = models["text_model"].predict_proba(
        text_features
    )[0]

    print(
        f"[DIAG] Text prediction completed in "
        f"{time.perf_counter() - stage_start:.2f} seconds.",
        flush=True
    )

    # Probability-level fusion
    print("[DIAG] Starting probability-level fusion...", flush=True)

    image_weight = models["fusion_config"]["image_weight"]
    text_weight = models["fusion_config"]["text_weight"]

    fused_probabilities = (
        image_weight * image_probabilities
        + text_weight * text_probabilities
    )

    image_prediction = class_names[int(np.argmax(image_probabilities))]
    text_prediction = class_names[int(np.argmax(text_probabilities))]
    fusion_prediction = class_names[int(np.argmax(fused_probabilities))]

    print("[DIAG] Probability-level fusion completed.", flush=True)

    # Humanitarian classification
    print("[DIAG] Starting humanitarian classification...", flush=True)
    stage_start = time.perf_counter()

    word_features = models["word_vectorizer"].transform([text])
    char_features = models["char_vectorizer"].transform([text])

    combined_features = hstack([word_features, char_features])

    humanitarian_prediction = models["humanitarian_model"].predict(
        combined_features
    )[0]

    print(
        f"[DIAG] Humanitarian classification completed in "
        f"{time.perf_counter() - stage_start:.2f} seconds.",
        flush=True
    )

    print(
        f"[DIAG] Complete prediction pipeline finished in "
        f"{time.perf_counter() - total_start:.2f} seconds.",
        flush=True
    )

    return {
    "image_prediction": image_prediction,
    "image_probabilities": {
        name: float(probability)
        for name, probability in zip(
            class_names, image_probabilities
        )
    },
        "text_prediction": text_prediction,
    "text_probabilities": {
        name: float(probability)
        for name, probability in zip(
            class_names, text_probabilities
        )
    },
    "fusion_prediction": fusion_prediction,
    "fusion_probabilities": {
        name: float(probability)
        for name, probability in zip(
            class_names, fused_probabilities
        )
    },
    "humanitarian_category": str(humanitarian_prediction)
}