
import os
import json
from dotenv import load_dotenv
from groq import Groq

from database.mongodb import documents_collection, chunks_collection

# Load environment variables
load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_MODEL = os.getenv(
    "GROQ_MODEL",
    "openai/gpt-oss-120b"
)

if not GROQ_API_KEY:
    raise ValueError("GROQ_API_KEY is missing from .env")

client = Groq(api_key=GROQ_API_KEY)


def extract_keypoints_from_text(text):
    """
    Extract important key points from a document section.
    """

    completion = client.chat.completions.create(
        model=GROQ_MODEL,
        messages=[
            {
                "role": "system",
                "content": """
You are an expert document analysis assistant.

Extract the most important information from the supplied text.

Return ONLY valid JSON using this structure:

{
    "key_points": [
        "Important point 1",
        "Important point 2"
    ],
    "keywords": [
        "Keyword 1",
        "Keyword 2"
    ],
    "major_findings": [
        "Finding 1",
        "Finding 2"
    ]
}

Instructions:
- Extract factual information only.
- Do not invent information.
- Avoid duplicate points.
- Use clear and concise language.
- Include relevant technical terms.
- Return valid JSON without Markdown code fences.
"""
            },
            {
                "role": "user",
                "content": "Analyze this document section:\n\n" + text
            }
        ],
        temperature=0.2,
        max_completion_tokens=1200
    )

    response = completion.choices[0].message.content

    if not response:
        raise ValueError("Groq returned an empty key-point response")

    # Parse JSON response
    try:
        return json.loads(response)
    except json.JSONDecodeError:
        # Handle accidental Markdown code fences
        cleaned_response = response.strip()

        if cleaned_response.startswith("```"):
            cleaned_response = cleaned_response.replace(
                "```json", "", 1
            ).replace("```", "")

        return json.loads(cleaned_response.strip())


def generate_document_keypoints(document_id):

    # Find document
    document = documents_collection.find_one(
        {"document_id": document_id}
    )

    if not document:
        raise ValueError("Document not found")

    # Retrieve document chunks
    stored_chunks = list(
        chunks_collection.find(
            {"document_id": document_id}
        ).sort("chunk_index", 1)
    )

    if not stored_chunks:
        raise ValueError("No extracted document text found")

    # Reconstruct document text
    document_text = "\n\n".join(
        chunk["text"]
        for chunk in stored_chunks
        if chunk.get("text")
    )

    if not document_text.strip():
        raise ValueError("Document contains no extractable text")

    # Split into manageable sections
    words = document_text.split()

    chunk_size = 1200

    text_chunks = [
        " ".join(words[i:i + chunk_size])
        for i in range(0, len(words), chunk_size)
    ]

    all_key_points = []
    all_keywords = []
    all_findings = []

    # Extract key information from each section
    for index, chunk in enumerate(text_chunks, start=1):

        print(
            f"Extracting key points from section "
            f"{index} of {len(text_chunks)}..."
        )

        result = extract_keypoints_from_text(chunk)

        all_key_points.extend(
            result.get("key_points", [])
        )

        all_keywords.extend(
            result.get("keywords", [])
        )

        all_findings.extend(
            result.get("major_findings", [])
        )

    # Remove duplicate entries while preserving order
    all_key_points = list(dict.fromkeys(all_key_points))
    all_keywords = list(dict.fromkeys(all_keywords))
    all_findings = list(dict.fromkeys(all_findings))

    # Save extracted information in MongoDB
    keypoints_data = {
        "key_points": all_key_points,
        "keywords": all_keywords,
        "major_findings": all_findings,
        "total_sections_processed": len(text_chunks),
        "model": GROQ_MODEL
    }

    documents_collection.update_one(
        {"document_id": document_id},
        {
            "$set": {
                "keypoints": keypoints_data
            }
        }
    )

    return {
        "document_id": document_id,
        **keypoints_data
    }
