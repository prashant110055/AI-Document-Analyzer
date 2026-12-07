
from flask import Blueprint, request, jsonify, current_app

from services.rag_service import answer_document_question
from database.mongodb import documents_collection

chat_bp = Blueprint("chat", __name__)


# ==================================================
# ASK A QUESTION ABOUT AN UPLOADED DOCUMENT
# ==================================================

@chat_bp.route("/ask", methods=["POST"])
def ask_question():

    data = request.get_json(silent=True) or {}

    document_id = data.get("document_id", "").strip()
    question = data.get("question", "").strip()

    # Validate document ID
    if not document_id:
        return jsonify({
            "error": "Document ID is required"
        }), 400

    # Validate question
    if not question:
        return jsonify({
            "error": "Please enter a question"
        }), 400

    try:

        # Check whether document exists
        document = documents_collection.find_one({
            "document_id": document_id
        })

        if not document:
            return jsonify({
                "error": "Document not found"
            }), 404

        # Generate RAG answer
        result = answer_document_question(
            document_id=document_id,
            question=question
        )

        return jsonify({
            "message": "Answer generated successfully",
            "document_id": document_id,
            "filename": document["filename"],
            "question": question,
            "answer": result["answer"],
            "sources": result["sources"],
            "model": result["model"]
        }), 200

    except FileNotFoundError:
        return jsonify({
            "error": "Vector index not found. Please upload the document again."
        }), 404

    except ValueError as error:
        return jsonify({
            "error": str(error)
        }), 400

    except Exception as error:

     current_app.logger.exception(
        "Question answering failed"
     )

     return jsonify({
        "error": str(error)
     }), 500
