
import faiss
import json
import os
import numpy as np

from services.embedding_service import generate_embeddings
from database.mongodb import chunks_collection

BASE_DIR = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "../../vector_storage")
)

os.makedirs(BASE_DIR, exist_ok=True)


def build_and_save_index(document_id, chunks):
    if not chunks:
        raise ValueError("No chunks available for embedding")

    texts = [chunk["text"] for chunk in chunks]

    embeddings = generate_embeddings(texts)
    embeddings = np.asarray(embeddings, dtype="float32")

    dimension = embeddings.shape[1]

    index = faiss.IndexFlatIP(dimension)
    index.add(embeddings)

    index_path = os.path.join(BASE_DIR, f"{document_id}.index")
    metadata_path = os.path.join(BASE_DIR, f"{document_id}.json")

    faiss.write_index(index, index_path)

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


def rebuild_index_from_mongodb(document_id):
    chunks = list(
        chunks_collection.find(
            {"document_id": document_id},
            {"_id": 0}
        ).sort("chunk_index", 1)
    )

    if not chunks:
        raise ValueError(
            "No stored document chunks found in MongoDB"
        )

    build_and_save_index(document_id, chunks)


def search_document(document_id, question, top_k=5):
    index_path = os.path.join(BASE_DIR, f"{document_id}.index")
    metadata_path = os.path.join(BASE_DIR, f"{document_id}.json")

    # Rebuild missing files using MongoDB data
    if not os.path.exists(index_path) or not os.path.exists(metadata_path):
        rebuild_index_from_mongodb(document_id)

    index = faiss.read_index(index_path)

    with open(metadata_path, "r", encoding="utf-8") as file:
        metadata = json.load(file)

    question_embedding = generate_embeddings([question])

    question_embedding = np.asarray(
        question_embedding,
        dtype="float32"
    )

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
