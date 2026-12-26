
import json
import sys
from pathlib import Path, PureWindowsPath
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import torch

# --------------------------------------------------
# PROJECT PATHS (UBUNTU / WSL)
# --------------------------------------------------

EXPERIMENTAL_ROOT = Path(
    "/mnt/c/3sem Project/disaster-response-ai"
).resolve()

MAIN_UPLOADS = Path(
    "/mnt/c/AI_Disaster_Response/uploads"
).resolve()

MODEL_DIR = EXPERIMENTAL_ROOT / "models"

# --------------------------------------------------
# IMPORT EXISTING MODEL CLASSES
# --------------------------------------------------

if str(EXPERIMENTAL_ROOT) not in sys.path:
    sys.path.insert(0, str(EXPERIMENTAL_ROOT))

from src.image_model import ImageClassifier
from src.damage_model import ImageDamageClassifier

# --------------------------------------------------
# GPU CONFIGURATION
# --------------------------------------------------

HOST = "0.0.0.0"
PORT = 8765
DEVICE = "cuda"

if not torch.cuda.is_available():
    raise RuntimeError("CUDA unavailable. Worker startup cancelled.")

RELEVANCE_WEIGHTS = MODEL_DIR / "image_mobilenetv2.pth"
DAMAGE_WEIGHTS = MODEL_DIR / "image_damage_mobilenetv2.pth"

for weight_file in [RELEVANCE_WEIGHTS, DAMAGE_WEIGHTS]:
    if not weight_file.is_file():
        raise FileNotFoundError(f"Model weights missing: {weight_file}")

if not MAIN_UPLOADS.is_dir():
    raise FileNotFoundError(f"Uploads directory missing: {MAIN_UPLOADS}")

# --------------------------------------------------
# LOAD TRAINED MODELS
# --------------------------------------------------

print("GPU:", torch.cuda.get_device_name(0))

print("Loading image relevance model...")
relevance_model = ImageClassifier.load(
    RELEVANCE_WEIGHTS,
    device=DEVICE
)

print("Loading image damage model...")
damage_model = ImageDamageClassifier.load(
    filepath=DAMAGE_WEIGHTS,
    device=DEVICE
)

relevance_model.model.eval()
damage_model.model.eval()

print("Relevance model device:",
      next(relevance_model.model.parameters()).device)

print("Damage model device:",
      next(damage_model.model.parameters()).device)

print("Both trained models loaded successfully.")

# --------------------------------------------------
# WINDOWS PATH TO UBUNTU PATH
# --------------------------------------------------

def resolve_image_path(raw_path):

    if not isinstance(raw_path, str) or not raw_path.strip():
        raise ValueError("image_path is required")

    raw_path = raw_path.strip()

    # Convert Windows C:\ paths to Ubuntu /mnt/c/ paths.
    if len(raw_path) >= 2 and raw_path[1] == ":":
        windows_path = PureWindowsPath(raw_path)

        if not windows_path.is_absolute():
            raise ValueError("Image path must be absolute")

        if windows_path.drive.lower() != "c:":
            raise ValueError("Only C: drive paths are permitted")

        image_path = Path("/mnt/c", *windows_path.parts[1:])

    else:
        image_path = Path(raw_path)

    image_path = image_path.resolve(strict=True)

    # Allow access only inside Flask uploads.
    if not image_path.is_relative_to(MAIN_UPLOADS):
        raise PermissionError("Image path is not permitted")

    if not image_path.is_file():
        raise ValueError("Image file not found")

    if image_path.suffix.lower() not in {
        ".jpg", ".jpeg", ".png", ".webp"
    }:
        raise ValueError("Unsupported image format")

    if image_path.stat().st_size > 10 * 1024 * 1024:
        raise ValueError("Image exceeds 10 MB")

    return image_path

# --------------------------------------------------
# HTTP REQUEST HANDLER
# --------------------------------------------------

class RequestHandler(BaseHTTPRequestHandler):

    def send_json(self, status, payload):
        body = json.dumps(payload).encode("utf-8")

        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()

        self.wfile.write(body)

    def do_GET(self):

        if self.path != "/health":
            self.send_json(404, {"error": "Endpoint not found"})
            return

        self.send_json(200, {
            "status": "ready",
            "device": DEVICE,
            "gpu": torch.cuda.get_device_name(0),
            "relevance_model": "loaded",
            "damage_model": "loaded"
        })

    def do_POST(self):

        if self.path != "/predict":
            self.send_json(404, {"error": "Endpoint not found"})
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))

            if length <= 0 or length > 8192:
                self.send_json(400, {"error": "Invalid request size"})
                return

            data = json.loads(self.rfile.read(length))

            image_path = resolve_image_path(
                data.get("image_path")
            )

            with torch.inference_mode():
                relevance = relevance_model.predict_single(
                    str(image_path)
                )

                damage = damage_model.predict_single(
                    str(image_path)
                )

            self.send_json(200, {
                "success": True,
                "relevance": relevance,
                "damage": damage
            })

        except json.JSONDecodeError:
            self.send_json(400, {"error": "Invalid JSON"})

        except FileNotFoundError:
            self.send_json(400, {"error": "Image file does not exist"})

        except PermissionError:
            self.send_json(403, {"error": "Image path is not permitted"})

        except ValueError as exc:
            self.send_json(400, {"error": str(exc)})

        except Exception as exc:
            print("Prediction error:", repr(exc))
            self.send_json(500, {"error": "Prediction failed"})

    def log_message(self, format, *args):
        print("[GPU Worker]", format % args)


# --------------------------------------------------
# START GPU SERVER
# --------------------------------------------------

if __name__ == "__main__":

    print(f"GPU worker starting on port {PORT}")

    server = ThreadingHTTPServer(
        (HOST, PORT),
        RequestHandler
    )

    print("Waiting for Flask requests...")

    try:
        server.serve_forever()

    except KeyboardInterrupt:
        print("\nStopping GPU worker...")

    finally:
        server.server_close()
        print("GPU worker stopped.")
