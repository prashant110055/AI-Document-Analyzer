
from flask import Blueprint, request, jsonify, current_app

from services.summarization_service import generate_document_summary

summary_bp = Blueprint("summary", __name__)


@summary_bp.route("/<document_id>", methods=["POST"])
def summarize_document(document_id):

    try:
        result = generate_document_summary(document_id)

        return jsonify({
            "message": "Document summarized successfully",
            "document_id": result["document_id"],
            "summary": result["summary"],
            "model": result["model"]
        }), 200

    except ValueError as error:
        return jsonify({
            "error": str(error)
        }), 400

    except Exception as error:
        current_app.logger.exception("Document summarization failed")

        return jsonify({
            "error": str(error)
        }), 500
