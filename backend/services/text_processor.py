
import re


def clean_text(text):
    """
    Clean extracted PDF text.
    """

    # Normalize line endings
    text = text.replace("\r\n", "\n").replace("\r", "\n")

    # Remove excessive spaces and tabs
    text = re.sub(r"[ \t]+", " ", text)

    # Remove excessive blank lines
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()


def create_chunks(pages, chunk_size=500, overlap=80):
    """
    Divide PDF pages into overlapping word-based chunks.
    Each chunk retains its original page number.
    """

    if overlap >= chunk_size:
        raise ValueError("Overlap must be smaller than chunk size")

    chunks = []
    chunk_index = 0

    for page in pages:

        page_number = page["page_number"]
        cleaned_text = clean_text(page["text"])

        words = cleaned_text.split()

        if not words:
            continue

        start = 0

        while start < len(words):

            end = min(start + chunk_size, len(words))

            chunk_text = " ".join(words[start:end])

            chunks.append({
                "chunk_index": chunk_index,
                "page_number": page_number,
                "text": chunk_text,
                "word_count": len(words[start:end])
            })

            chunk_index += 1

            if end == len(words):
                break

            start = end - overlap

    return chunks
