
from flask import Blueprint, request, jsonify
from werkzeug.utils import secure_filename

from services.pdf_extractor import extract_pdf_text
from services.text_processor import create_chunks
from services.vector_store import (
    build_and_save_index,
    search_document
)

from database.mongodb import (
    documents_collection,
    chunks_collection
)

from datetime import datetime, timezone
import os
import uuid


# ==================================================
# BLUEPRINT CONFIGURATION
# ==================================================

document_bp = Blueprint("documents", __name__)

UPLOAD_FOLDER = os.path.abspath(
    os.path.join(
        os.path.dirname(__file__),
        "../../uploads"
    )
)

os.makedirs(UPLOAD_FOLDER, exist_ok=True)


# ==================================================
# 1. UPLOAD AND PROCESS PDF DOCUMENT
# ==================================================

@document_bp.route("/upload", methods=["POST"])
def upload_document():

    # Check whether file was submitted
    if "file" not in request.files:
        return jsonify({
            "error": "No file provided"
        }), 400

    file = request.files["file"]

    # Check whether a file was selected
    if file.filename == "":
        return jsonify({
            "error": "Please select a PDF file"
        }), 400

    # Validate file extension
    if not file.filename.lower().endswith(".pdf"):
        return jsonify({
            "error": "Only PDF files are supported"
        }), 400

    # Secure filename
    filename = secure_filename(file.filename)

    if not filename:
        return jsonify({
            "error": "Invalid filename"
        }), 400

    # Generate unique document ID
    document_id = str(uuid.uuid4())

    # Generate stored filename
    stored_filename = document_id + ".pdf"

    file_path = os.path.join(
        UPLOAD_FOLDER,
        stored_filename
    )

    chunks_inserted = False
    document_inserted = False

    try:

        # ------------------------------------------
        # STEP 1: SAVE PDF
        # ------------------------------------------

        file.save(file_path)

        # ------------------------------------------
        # STEP 2: EXTRACT PDF TEXT
        # ------------------------------------------

        pages = extract_pdf_text(file_path)

        if not pages or not any(page["text"] for page in pages):

            if os.path.exists(file_path):
                os.remove(file_path)

            return jsonify({
                "error": "No extractable text found in PDF"
            }), 422

        # Combine extracted text
        full_text = "\n".join(
            page["text"] for page in pages
        )

        # ------------------------------------------
        # STEP 3: CREATE TEXT CHUNKS
        # ------------------------------------------

        chunks = create_chunks(
            pages,
            chunk_size=500,
            overlap=80
        )

        if not chunks:
            raise ValueError("No text chunks were generated")

        # Attach document ID to every chunk
        for chunk in chunks:
            chunk["document_id"] = document_id

        # ------------------------------------------
        # STEP 4: GENERATE EMBEDDINGS
        # AND CREATE FAISS INDEX
        # ------------------------------------------

        total_vectors = build_and_save_index(
            document_id,
            chunks
        )

        # ------------------------------------------
        # STEP 5: STORE CHUNKS IN MONGODB
        # ------------------------------------------

        chunks_collection.insert_many(chunks)
        chunks_inserted = True

        # ------------------------------------------
        # STEP 6: STORE DOCUMENT METADATA
        # ------------------------------------------

        document_record = {
            "document_id": document_id,
            "filename": filename,
            "stored_filename": stored_filename,
            "total_pages": len(pages),
            "total_characters": len(full_text),
            "total_chunks": len(chunks),
            "total_vectors": total_vectors,
            "upload_date": datetime.now(timezone.utc),
            "status": "processed"
        }

        documents_collection.insert_one(document_record)
        document_inserted = True

        # ------------------------------------------
        # STEP 7: RETURN SUCCESS RESPONSE
        # ------------------------------------------

        return jsonify({
            "message": "PDF uploaded and processed successfully",
            "document_id": document_id,
            "filename": filename,
            "total_pages": len(pages),
            "total_characters": len(full_text),
            "total_chunks": len(chunks),
            "total_vectors": total_vectors
        }), 200

    except Exception:

        # ------------------------------------------
        # CLEANUP IF PROCESSING FAILS
        # ------------------------------------------

        if chunks_inserted:
            chunks_collection.delete_many({
                "document_id": document_id
            })

        if document_inserted:
            documents_collection.delete_one({
                "document_id": document_id
            })

        # Remove FAISS index and metadata files
        vector_folder = os.path.abspath(
            os.path.join(
                os.path.dirname(__file__),
                "../../vector_storage"
            )
        )

        for extension in [".index", ".json"]:

            vector_path = os.path.join(
                vector_folder,
                document_id + extension
            )

            if os.path.exists(vector_path):
                os.remove(vector_path)

        # Remove uploaded PDF
        if os.path.exists(file_path):
            os.remove(file_path)

        return jsonify({
            "error": "PDF processing or database operation failed"
        }), 500


# ==================================================
# 2. GET ALL UPLOADED DOCUMENTS
# ==================================================

@document_bp.route("/", methods=["GET"])
def get_documents():

    try:

        documents = list(
            documents_collection.find(
                {},
                {"_id": 0}
            ).sort("upload_date", -1)
        )

        # Convert datetime to JSON-compatible format
        for document in documents:

            if document.get("upload_date"):
                document["upload_date"] = (
                    document["upload_date"].isoformat()
                )

        return jsonify({
            "total_documents": len(documents),
            "documents": documents
        }), 200

    except Exception:

        return jsonify({
            "error": "Unable to retrieve documents"
        }), 500


# ==================================================
# 3. GET CHUNKS FOR A DOCUMENT
# ==================================================

@document_bp.route(
    "/<document_id>/chunks",
    methods=["GET"]
)
def get_document_chunks(document_id):

    try:

        chunks = list(
            chunks_collection.find(
                {"document_id": document_id},
                {"_id": 0}
            ).sort("chunk_index", 1)
        )

        return jsonify({
            "document_id": document_id,
            "total_chunks": len(chunks),
            "chunks": chunks
        }), 200

    except Exception:

        return jsonify({
            "error": "Unable to retrieve document chunks"
        }), 500


# ==================================================
# 4. SEMANTIC SEARCH USING FAISS
# ==================================================

@document_bp.route(
    "/<document_id>/search",
    methods=["GET"]
)
def search_document_route(document_id):

    question = request.args.get(
        "q",
        ""
    ).strip()

    if not question:
        return jsonify({
            "error": "Please provide a search question using the q parameter"
        }), 400

    try:

        results = search_document(
            document_id=document_id,
            question=question,
            top_k=5
        )

        return jsonify({
            "document_id": document_id,
            "question": question,
            "total_results": len(results),
            "results": results
        }), 200

    except FileNotFoundError:

        return jsonify({
            "error": "Vector index not found. Upload the document again."
        }), 404

    except Exception:

        return jsonify({
            "error": "Document search failed"
        }), 500
