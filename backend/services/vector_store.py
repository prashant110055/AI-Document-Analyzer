
import faiss
import json
import os
import numpy as np

from services.embedding_service import generate_embeddings


# Project-level vector storage folder
BASE_DIR = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "../../vector_storage")
)

os.makedirs(BASE_DIR, exist_ok=True)


def build_and_save_index(document_id, chunks):
    """
    Generate embeddings for document chunks,
    create a FAISS index, and save the index and metadata.
    """

    if not chunks:
        raise ValueError("No chunks available for embedding")

    # Extract chunk text
    texts = [chunk["text"] for chunk in chunks]

    # Generate normalized embeddings
    embeddings = generate_embeddings(texts)

    # Convert embeddings to float32 for FAISS
    embeddings = np.asarray(embeddings, dtype="float32")

    # Create cosine-similarity-compatible index.
    # Vectors are normalized, so inner product = cosine similarity.
    dimension = embeddings.shape[1]

    index = faiss.IndexFlatIP(dimension)

    # Add vectors to the index
    index.add(embeddings)

    # Create paths for this document
    index_path = os.path.join(
        BASE_DIR,
        f"{document_id}.index"
    )

    metadata_path = os.path.join(
        BASE_DIR,
        f"{document_id}.json"
    )

    # Save FAISS index
    faiss.write_index(index, index_path)

    # Save corresponding chunk metadata
    metadata = []

    for chunk in chunks:
        metadata.append({
            "chunk_index": chunk["chunk_index"],
            "page_number": chunk["page_number"],
            "text": chunk["text"],
            "word_count": chunk["word_count"]
        })

    with open(metadata_path, "w", encoding="utf-8") as file:
        json.dump(metadata, file, ensure_ascii=False, indent=4)

    return len(metadata)


def search_document(document_id, question, top_k=5):
    """
    Search a document's FAISS index using a question.
    Returns the most relevant chunks.
    """

    index_path = os.path.join(
        BASE_DIR,
        f"{document_id}.index"
    )

    metadata_path = os.path.join(
        BASE_DIR,
        f"{document_id}.json"
    )

    if not os.path.exists(index_path):
        raise FileNotFoundError("FAISS index not found for this document")

    if not os.path.exists(metadata_path):
        raise FileNotFoundError("Chunk metadata not found for this document")

    # Load saved index and metadata
    index = faiss.read_index(index_path)

    with open(metadata_path, "r", encoding="utf-8") as file:
        metadata = json.load(file)

    # Generate question embedding
    question_embedding = generate_embeddings([question])

    question_embedding = np.asarray(
        question_embedding,
        dtype="float32"
    )

    # Search for nearest vectors
    number_to_search = min(top_k, index.ntotal)

    if number_to_search == 0:
        return []

    scores, indices = index.search(
        question_embedding,
        number_to_search
    )

    results = []

    for score, idx in zip(scores[0], indices[0]):

        if idx == -1:
            continue

        result = metadata[int(idx)].copy()
        result["similarity_score"] = float(score)

        results.append(result)

    return results
