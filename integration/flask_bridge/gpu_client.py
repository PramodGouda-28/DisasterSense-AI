import json
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError

GPU_WORKER_URL = "http://127.0.0.1:8765"
UPLOADS_DIR = (Path(__file__).resolve().parents[2] / "uploads").resolve()
REQUEST_TIMEOUT = 60


class GPUWorkerError(Exception):
    """Raised when the local GPU inference worker is unavailable or fails."""


def check_gpu_worker():
    """Check whether both GPU models are loaded and ready."""
    try:
        with urlopen(
            f"{GPU_WORKER_URL}/health",
            timeout=5
        ) as response:
            result = json.loads(response.read().decode("utf-8"))

        if result.get("status") != "ready":
            raise GPUWorkerError("GPU worker is not ready.")

        return result

    except (URLError, HTTPError, TimeoutError) as exc:
        raise GPUWorkerError(f"GPU worker health check failed: {exc}") from exc


def predict_image(image_path):
    """
    Request image relevance and damage predictions.

    Only accepts image files stored inside the main Flask uploads folder.
    """
    try:
        path = Path(image_path).resolve(strict=True)

        if not path.is_relative_to(UPLOADS_DIR):
            raise ValueError("Image must be inside the Flask uploads directory.")

        if not path.is_file():
            raise ValueError("Image file does not exist.")

        if path.suffix.lower() not in {".jpg", ".jpeg", ".png", ".webp"}:
            raise ValueError("Unsupported image format.")

        if path.stat().st_size > 10 * 1024 * 1024:
            raise ValueError("Image exceeds the 10 MB limit.")

        payload = json.dumps({"image_path": str(path)}).encode("utf-8")

        request = Request(
            f"{GPU_WORKER_URL}/predict",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST"
        )

        with urlopen(request, timeout=REQUEST_TIMEOUT) as response:
            result = json.loads(response.read().decode("utf-8"))

        if not result.get("success"):
            raise GPUWorkerError("GPU worker returned an unsuccessful prediction.")

        if "relevance" not in result or "damage" not in result:
            raise GPUWorkerError("GPU worker response is missing model outputs.")

        return result

    except (URLError, HTTPError, TimeoutError) as exc:
        raise GPUWorkerError(f"GPU prediction request failed: {exc}") from exc
