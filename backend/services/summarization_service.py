
import os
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


def split_into_chunks(text, chunk_size=1200):
    """
    Split document text into manageable word-based chunks.
    """

    words = text.split()

    chunks = []

    for i in range(0, len(words), chunk_size):
        chunk = " ".join(words[i:i + chunk_size])
        chunks.append(chunk)

    return chunks


def summarize_text(text, max_tokens=700):
    """
    Generate a summary for a given text section using Groq.
    """

    completion = client.chat.completions.create(
        model=GROQ_MODEL,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are an expert document summarization assistant. "
                    "Summarize only the supplied content. "
                    "Preserve important facts and do not invent information."
                )
            },
            {
                "role": "user",
                "content": (
                    "Summarize this document section. "
                    "Identify its main ideas, important details, "
                    "and key findings:\n\n" + text
                )
            }
        ],
        temperature=0.3,
        max_completion_tokens=max_tokens
    )

    summary = completion.choices[0].message.content

    if not summary:
        raise ValueError("Groq returned an empty summary")

    return summary.strip()


def generate_document_summary(document_id):

    # -----------------------------------------
    # STEP 1: Find document in MongoDB
    # -----------------------------------------

    document = documents_collection.find_one(
        {"document_id": document_id}
    )

    if not document:
        raise ValueError("Document not found")

    # -----------------------------------------
    # STEP 2: Retrieve extracted chunks
    # -----------------------------------------

    stored_chunks = list(
        chunks_collection.find(
            {"document_id": document_id}
        ).sort("chunk_index", 1)
    )

    if not stored_chunks:
        raise ValueError(
            "No extracted text found in MongoDB chunks collection"
        )

    # -----------------------------------------
    # STEP 3: Reconstruct document text
    # -----------------------------------------

    document_text = "\n\n".join(
        chunk["text"]
        for chunk in stored_chunks
        if chunk.get("text")
    )

    if not document_text.strip():
        raise ValueError(
            "Document contains no extractable text"
        )

    # -----------------------------------------
    # STEP 4: Split document into sections
    # -----------------------------------------

    chunks = split_into_chunks(
        document_text,
        chunk_size=1200
    )

    if not chunks:
        raise ValueError("Unable to create document chunks")

    # -----------------------------------------
    # STEP 5: Summarize individual sections
    # -----------------------------------------

    section_summaries = []

    for index, chunk in enumerate(chunks, start=1):

        print(
            f"Summarizing section {index} of {len(chunks)}..."
        )

        section_summary = summarize_text(
            chunk,
            max_tokens=700
        )

        section_summaries.append(
            f"Section {index}:\n{section_summary}"
        )

    # -----------------------------------------
    # STEP 6: Combine section summaries
    # -----------------------------------------

    combined_text = "\n\n".join(
        section_summaries
    )

    # -----------------------------------------
    # STEP 7: Generate final structured summary
    # -----------------------------------------

    final_prompt = f"""
Create a comprehensive final summary using the
following section summaries.

Organize the result using these headings:

1. Document Overview
2. Main Topics
3. Important Key Points
4. Major Findings
5. Conclusion

Instructions:
- Use only the supplied information.
- Avoid unnecessary repetition.
- Preserve important facts.
- Do not invent information.
- Write clearly and professionally.

SECTION SUMMARIES:

{combined_text}
"""

    final_summary = summarize_text(
        final_prompt,
        max_tokens=1200
    )

    # -----------------------------------------
    # STEP 8: Save summary in MongoDB
    # -----------------------------------------

    documents_collection.update_one(
        {"document_id": document_id},
        {
            "$set": {
                "summary": final_summary,
                "summary_model": GROQ_MODEL,
                "summary_method": "chunk_based",
                "total_summary_chunks": len(chunks)
            }
        }
    )

    # -----------------------------------------
    # STEP 9: Return result
    # -----------------------------------------

    return {
        "document_id": document_id,
        "summary": final_summary,
        "model": GROQ_MODEL,
        "total_chunks": len(chunks)
    }
