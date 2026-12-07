
from flask import Blueprint, jsonify, current_app

from services.keypoints_service import generate_document_keypoints

keypoints_bp = Blueprint("keypoints", __name__)


@keypoints_bp.route("/<document_id>", methods=["POST"])
def extract_document_keypoints(document_id):

    try:
        result = generate_document_keypoints(document_id)

        return jsonify({
            "message": "Key points extracted successfully",
            "document_id": result["document_id"],
            "key_points": result["key_points"],
            "keywords": result["keywords"],
            "major_findings": result["major_findings"],
            "total_sections_processed": result["total_sections_processed"],
            "model": result["model"]
        }), 200

    except ValueError as error:
        return jsonify({
            "error": str(error)
        }), 400

    except Exception as error:
        current_app.logger.exception(
            "Key-point extraction failed"
        )

        return jsonify({
            "error": str(error)
        }), 500
