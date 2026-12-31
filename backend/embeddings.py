"""
Text embeddings through the Gemini API.

The embedding model runs on Google's side, so the backend does not have to load
PyTorch and sentence-transformers. Those alone can use more memory than a small
(512 MB) server has.
"""

import os

from dotenv import load_dotenv

load_dotenv()

EMBEDDING_MODEL = os.getenv("GEMINI_EMBEDDING_MODEL", "models/gemini-embedding-001")
EMBEDDING_DIMENSIONS = 768
REQUEST_TIMEOUT_SECONDS = 20


def _embed(content, task_type: str):
    api_key = os.getenv("GEMINI_API_KEY", "")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is not set")

    import google.generativeai as genai

    genai.configure(api_key=api_key)
    result = genai.embed_content(
        model=EMBEDDING_MODEL,
        content=content,
        task_type=task_type,
        output_dimensionality=EMBEDDING_DIMENSIONS,
        request_options={"timeout": REQUEST_TIMEOUT_SECONDS},
    )
    return result["embedding"]


def embed_documents(texts: list[str]) -> list[list[float]]:
    """Embed all documents in one request."""
    return _embed(texts, "retrieval_document")


def embed_query(text: str) -> list[float]:
    """Embed a single search query."""
    return _embed(text, "retrieval_query")
