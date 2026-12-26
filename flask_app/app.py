
# PURPOSE: Main Flask application for DisasterSense AI
# Includes persistent human verification using SQLite.

from pathlib import Path
import uuid
import sys
import os
import sqlite3
from datetime import datetime, timezone

from flask import Flask, render_template, request, jsonify
from werkzeug.exceptions import RequestEntityTooLarge
from PIL import Image, UnidentifiedImageError

from model_utils import predict_disaster
from response_engine import emergency_response_engine


app = Flask(__name__)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
UPLOAD_FOLDER = PROJECT_ROOT / "uploads"
DATABASE_PATH = PROJECT_ROOT / "review_records.sqlite3"

UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)

app.config["UPLOAD_FOLDER"] = str(UPLOAD_FOLDER)
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024


# GPU WORKER BRIDGE

GPU_BRIDGE_DIR = PROJECT_ROOT / "integration" / "flask_bridge"

if str(GPU_BRIDGE_DIR) not in sys.path:
    sys.path.insert(0, str(GPU_BRIDGE_DIR))

from gpu_client import predict_image


# IMAGE VALIDATION CONFIGURATION

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}

EXPECTED_FORMATS = {
    ".jpg": "JPEG",
    ".jpeg": "JPEG",
    ".png": "PNG",
    ".webp": "WEBP"
}


# HUMAN REVIEW DATABASE

def get_db_connection():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_review_database():
    with get_db_connection() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS assessment_reviews (
                assessment_id TEXT PRIMARY KEY,
                review_status TEXT NOT NULL DEFAULT 'Pending Review',
                created_at TEXT NOT NULL,
                reviewed_at TEXT
            )
        """)


initialize_review_database()


def create_pending_review(assessment_id):
    timestamp = datetime.now(timezone.utc).isoformat()

    with get_db_connection() as connection:
        connection.execute("""
            INSERT INTO assessment_reviews (
                assessment_id,
                review_status,
                created_at,
                reviewed_at
            )
            VALUES (?, ?, ?, NULL)
        """, (
            assessment_id,
            "Pending Review",
            timestamp
        ))


# FILE VALIDATION

def allowed_file(filename):
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS
    )


# HOME PAGE

@app.route("/")
def home():
    return render_template("index.html")


# DISASTER PREDICTION

@app.route("/predict", methods=["POST"])
def predict():

    image_path = None

    try:

        if "image" not in request.files:
            return jsonify({
                "error": "Please upload a disaster image."
            }), 400

        image = request.files["image"]
        text = request.form.get("description", "").strip()

        if image.filename == "":
            return jsonify({
                "error": "No image selected."
            }), 400

        if not allowed_file(image.filename):
            return jsonify({
                "error": "Unsupported image format."
            }), 400

        if not text:
            return jsonify({
                "error": "Please enter a disaster description."
            }), 400

        extension = Path(image.filename).suffix.lower()

        # Validate actual image content

        try:

            image.stream.seek(0)

            with Image.open(image.stream) as uploaded_image:

                actual_format = uploaded_image.format

                if actual_format != EXPECTED_FORMATS.get(extension):
                    return jsonify({
                        "error": (
                            "Invalid image file. Please upload "
                            "a valid JPG, PNG or WEBP image."
                        )
                    }), 400

                uploaded_image.verify()

            image.stream.seek(0)

            with Image.open(image.stream) as uploaded_image:
                uploaded_image.load()

        except (UnidentifiedImageError, OSError, ValueError):

            return jsonify({
                "error": (
                    "Invalid image file. Please upload "
                    "a valid JPG, PNG or WEBP image."
                )
            }), 400

        # Save validated image

        image.stream.seek(0)

        image_path = UPLOAD_FOLDER / f"{uuid.uuid4().hex}{extension}"

        image.save(image_path)

        # EXISTING ML PIPELINE — UNCHANGED

        predictions = predict_disaster(str(image_path), text)

        # ADDITIONAL GPU ASSESSMENT — UNCHANGED

        try:

            gpu_assessment = predict_image(str(image_path))

            predictions["gpu_image_assessment"] = gpu_assessment

            app.logger.info(
                "GPU image assessment completed successfully."
            )

        except Exception:

            app.logger.exception(
                "GPU worker unavailable or GPU prediction failed."
            )

            predictions["gpu_image_assessment"] = {
                "success": False,
                "error": "Additional GPU assessment is unavailable."
            }

        # EXISTING EMERGENCY RESPONSE ENGINE — UNCHANGED

        response = emergency_response_engine(
            predictions["fusion_prediction"],
            predictions["fusion_probabilities"],
            predictions["humanitarian_category"]
        )

        # CREATE HUMAN REVIEW RECORD

        assessment_id = str(uuid.uuid4())

        create_pending_review(assessment_id)

        # RETURN RESULTS

        return jsonify({
            "success": True,
            "assessment_id": assessment_id,
            "review_status": "Pending Review",
            "predictions": predictions,
            "emergency_response": response
        })

    except RequestEntityTooLarge:

        return jsonify({
            "error": "Image size must be below 10 MB."
        }), 413

    except Exception:

        app.logger.exception("Prediction failed")

        return jsonify({
            "error": (
                "An unexpected error occurred during prediction. "
                "Please try again."
            )
        }), 500

    finally:

        # Delete temporary uploaded image

        if image_path is not None and image_path.exists():

            try:
                image_path.unlink()

                app.logger.info(
                    "Temporary uploaded image deleted."
                )

            except OSError:

                app.logger.exception(
                    "Failed to delete temporary uploaded image."
                )

# UPDATE HUMAN REVIEW STATUS

@app.route("/review/<assessment_id>", methods=["POST"])
def update_review(assessment_id):

    data = request.get_json(silent=True) or {}
    action = data.get("action")

    status_map = {
        "confirm": "Confirmed",
        "flag": "Flagged for Review"
    }

    if action not in status_map:
        return jsonify({
            "success": False,
            "error": "Invalid review action."
        }), 400

    new_status = status_map[action]
    reviewed_at = datetime.now(timezone.utc).isoformat()

    try:
        with get_db_connection() as connection:

            cursor = connection.execute("""
                UPDATE assessment_reviews
                SET review_status = ?, reviewed_at = ?
                WHERE assessment_id = ?
            """, (
                new_status,
                reviewed_at,
                assessment_id
            ))

            if cursor.rowcount == 0:
                return jsonify({
                    "success": False,
                    "error": "Assessment not found."
                }), 404

        return jsonify({
            "success": True,
            "assessment_id": assessment_id,
            "review_status": new_status,
            "reviewed_at": reviewed_at,
            "message": "Review decision saved successfully."
        })

    except sqlite3.Error:
        app.logger.exception("Failed to update human review.")

        return jsonify({
            "success": False,
            "error": "Unable to save review decision."
        }), 500

# HUMAN REVIEW DASHBOARD API

@app.route("/api/reviews", methods=["GET"])
def get_review_dashboard():

    try:
        with get_db_connection() as connection:

            summary = connection.execute("""
                SELECT
                    COUNT(*) AS total,
                    SUM(CASE WHEN review_status = 'Confirmed'
                        THEN 1 ELSE 0 END) AS confirmed,
                    SUM(CASE WHEN review_status = 'Flagged for Review'
                        THEN 1 ELSE 0 END) AS flagged,
                    SUM(CASE WHEN review_status = 'Pending Review'
                        THEN 1 ELSE 0 END) AS pending
                FROM assessment_reviews
            """).fetchone()

            records = connection.execute("""
                SELECT
                    assessment_id,
                    review_status,
                    created_at,
                    reviewed_at
                FROM assessment_reviews
                ORDER BY created_at DESC
            """).fetchall()

        return jsonify({
            "success": True,
            "summary": {
                "total": summary["total"] or 0,
                "confirmed": summary["confirmed"] or 0,
                "flagged": summary["flagged"] or 0,
                "pending": summary["pending"] or 0
            },
            "records": [
                dict(record) for record in records
            ]
        })

    except sqlite3.Error:

        app.logger.exception(
            "Could not retrieve human review dashboard."
        )

        return jsonify({
            "success": False,
            "error": "Unable to retrieve review records."
        }), 500


# FILE SIZE ERROR HANDLER

@app.errorhandler(413)
def file_too_large(error):

    return jsonify({
        "error": "Image size must be below 10 MB."
    }), 413


# RUN FLASK APPLICATION

if __name__ == "__main__":

    DEBUG_MODE = os.getenv("FLASK_DEBUG", "false").lower() in (
        "1", "true", "yes"
    )

    app.run(
        host="0.0.0.0",
        port=5000,
        debug=DEBUG_MODE
    )
