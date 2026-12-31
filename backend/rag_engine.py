"""
RAG Engine for Portfolio Assistant
Handles document retrieval from ChromaDB vector store and provides
helper functions for querying portfolio data.

Embeddings and answers both come from the Gemini API, so no model is loaded
into the server's memory.
"""

import asyncio
import os
import re
import threading
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

from embeddings import EMBEDDING_MODEL, embed_documents, embed_query

# Load environment variables
load_dotenv()

# Using Google Gemini API (free tier)
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")  # Free tier model
GEMINI_TIMEOUT_SECONDS = 40

# Configuration
CHROMA_DB_DIR = Path(__file__).parent / "chroma_db"
COLLECTION_NAME = "portfolio_data"

# Global instances (created once for efficiency)
_init_lock = threading.Lock()
_chroma_client = None
_collection = None
_gemini_model = None


def initialize_rag_engine(force_reingest=False):
    """
    Initialize the RAG engine: configure Gemini, connect to ChromaDB, and make
    sure the portfolio_data collection exists, building it from the data folder
    if it's missing, out of date, or force_reingest is requested.

    Safe to call from several threads: the first call does the work and the
    others wait for it.

    Args:
        force_reingest: If True, delete the existing collection and rebuild it
    """
    global _chroma_client, _collection, _gemini_model

    with _init_lock:
        if _collection is not None and not force_reingest:
            return

        # Lazy imports — keeps startup fast so uvicorn opens the port immediately
        import chromadb
        import google.generativeai as genai
        from chromadb.config import Settings

        if _gemini_model is None and GEMINI_API_KEY:
            genai.configure(api_key=GEMINI_API_KEY)
            _gemini_model = genai.GenerativeModel(GEMINI_MODEL)
            print("✓ Gemini API configured")

        if _chroma_client is None:
            print("🔧 Connecting to ChromaDB...")
            _chroma_client = chromadb.PersistentClient(
                path=str(CHROMA_DB_DIR), settings=Settings(anonymized_telemetry=False)
            )

        if not force_reingest:
            existing_names = {c.name for c in _chroma_client.list_collections()}
            if COLLECTION_NAME in existing_names:
                existing = _chroma_client.get_collection(name=COLLECTION_NAME)
                # A store built with another embedding model can't be searched
                if (existing.metadata or {}).get("embedding_model") == EMBEDDING_MODEL:
                    _collection = existing
                    print(f"✓ Connected to collection: {COLLECTION_NAME}")
                    return

        print("📥 Building vector store from data folder...")
        _rebuild_collection()


def _rebuild_collection():
    """Build the portfolio_data collection from scratch using the data folder."""
    global _collection

    from build_vector_store import load_all_documents, store_documents

    documents = load_all_documents()
    if not documents:
        print("⚠️ No documents found in the data folder — vector store will be empty")
        _collection = None
        return

    # Embed first, so a failed request leaves any existing collection in place
    embeddings = embed_documents([doc["content"] for doc in documents])
    _collection = store_documents(_chroma_client, documents, embeddings)
    print(f"✓ Built vector store with {len(documents)} document chunks")


def _keyword_search(query: str, top_k: int) -> list[dict[str, Any]]:
    """
    Rank documents by how many of the query's words they contain.
    Used when the vector store or the embedding API is unavailable.
    """
    from build_vector_store import load_all_documents

    words = {w for w in re.findall(r"[a-z0-9+#]+", query.lower()) if len(w) > 2}
    scored = []
    for doc in load_all_documents():
        content_words = set(re.findall(r"[a-z0-9+#]+", doc["content"].lower()))
        scored.append((len(words & content_words), doc))
    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [{**doc, "distance": None} for _, doc in scored[:top_k]]


def get_relevant_docs(query: str, top_k: int = 3) -> list[dict[str, Any]]:
    """
    Retrieve the most relevant documents for a given query.

    Args:
        query: The search query string
        top_k: Number of top results to return (default: 3)

    Returns:
        List of dictionaries containing:
        - content: The document text
        - metadata: Document metadata (source, type, etc.)
        - distance: Similarity distance (lower is better)

    Example:
        >>> docs = get_relevant_docs("Tell me about your AI projects", top_k=3)
        >>> for doc in docs:
        ...     print(f"Source: {doc['metadata']['source']}")
        ...     print(f"Content: {doc['content'][:100]}...")
    """
    try:
        if _collection is None:
            initialize_rag_engine()

        if _collection is None:
            print("⚠️ Vector store not available")
            return []

        results = _collection.query(
            query_embeddings=[embed_query(query)], n_results=top_k
        )

        documents = []
        for idx, content in enumerate(results["documents"][0]):
            documents.append(
                {
                    "content": content,
                    "metadata": results["metadatas"][0][idx],
                    "distance": results["distances"][0][idx],
                }
            )
        return documents

    except Exception as e:
        print(f"Error during vector search, using keyword search instead: {e}")
        return _keyword_search(query, top_k)


def get_docs_by_type(doc_type: str, limit: int = 10) -> list[dict[str, Any]]:
    """
    Retrieve documents by type (e.g., 'project', 'skills', 'timeline').

    Args:
        doc_type: Type of documents to retrieve
        limit: Maximum number of documents to return

    Returns:
        List of documents matching the type
    """
    if _collection is None:
        initialize_rag_engine()

    if _collection is None:
        return []

    try:
        results = _collection.get(where={"type": doc_type}, limit=limit)

        documents = []
        if results["documents"]:
            for idx in range(len(results["documents"])):
                doc = {
                    "content": results["documents"][idx],
                    "metadata": results["metadatas"][idx],
                }
                documents.append(doc)

        return documents

    except Exception as e:
        print(f"Error retrieving documents by type: {e}")
        return []


def search_by_metadata(
    metadata_filters: dict[str, Any], limit: int = 10
) -> list[dict[str, Any]]:
    """
    Search documents using metadata filters.

    Args:
        metadata_filters: Dictionary of metadata key-value pairs to filter by
        limit: Maximum number of documents to return

    Returns:
        List of matching documents

    Example:
        >>> docs = search_by_metadata({"type": "project", "source": "ai_portfolio.md"})
    """
    if _collection is None:
        initialize_rag_engine()

    if _collection is None:
        return []

    try:
        results = _collection.get(where=metadata_filters, limit=limit)

        documents = []
        if results["documents"]:
            for idx in range(len(results["documents"])):
                doc = {
                    "content": results["documents"][idx],
                    "metadata": results["metadatas"][idx],
                }
                documents.append(doc)

        return documents

    except Exception as e:
        print(f"Error searching by metadata: {e}")
        return []


def format_docs_for_context(docs: list[dict[str, Any]], max_length: int = 2000) -> str:
    """
    Format retrieved documents into a single context string for LLM prompting.

    Args:
        docs: List of documents from get_relevant_docs()
        max_length: Maximum character length for the context

    Returns:
        Formatted context string
    """
    if not docs:
        return "No relevant information found."

    context_parts = []
    total_length = 0

    for idx, doc in enumerate(docs, 1):
        source = doc["metadata"].get("source", "Unknown")
        content = doc["content"]

        # Add document with source attribution
        doc_text = f"[Source: {source}]\n{content}\n"

        # Check length limit
        if total_length + len(doc_text) > max_length:
            # Truncate content to fit
            remaining = max_length - total_length
            if remaining > 100:  # Only add if there's meaningful space
                doc_text = doc_text[:remaining] + "...\n"
                context_parts.append(doc_text)
            break

        context_parts.append(doc_text)
        total_length += len(doc_text)

    return "\n".join(context_parts)


def get_collection_stats() -> dict[str, Any]:
    """
    Get statistics about the vector store collection.

    Returns:
        Dictionary with collection statistics
    """
    if _collection is None:
        initialize_rag_engine()

    if _collection is None:
        return {"error": "Collection not available"}

    try:
        count = _collection.count()

        # Get sample of documents to analyze types
        sample = _collection.get(limit=100)
        types = {}
        if sample["metadatas"]:
            for metadata in sample["metadatas"]:
                doc_type = metadata.get("type", "unknown")
                types[doc_type] = types.get(doc_type, 0) + 1

        return {
            "total_documents": count,
            "document_types": types,
            "collection_name": COLLECTION_NAME,
            "embedding_model": EMBEDDING_MODEL,
        }

    except Exception as e:
        return {"error": str(e)}


# ============================================================================
# LLM Integration - Google Gemini API
# ============================================================================


async def call_gemini_api(prompt: str) -> str | None:
    """
    Call Google Gemini API with the given prompt.

    Args:
        prompt: The prompt to send to the model

    Returns:
        Generated text, or None if Gemini is unavailable or returns nothing
    """
    if not GEMINI_API_KEY:
        print("⚠️ GEMINI_API_KEY is not set")
        return None

    try:
        import google.generativeai as genai

        global _gemini_model
        if _gemini_model is None:
            genai.configure(api_key=GEMINI_API_KEY)
            _gemini_model = genai.GenerativeModel(GEMINI_MODEL)

        # Run in a thread so one slow answer doesn't block other requests
        response = await asyncio.to_thread(
            _gemini_model.generate_content,
            prompt,
            generation_config=genai.types.GenerationConfig(
                temperature=0.7,
                top_p=0.9,
                top_k=40,
                max_output_tokens=2048,
            ),
            request_options={"timeout": GEMINI_TIMEOUT_SECONDS},
        )
        return response.text.strip() or None

    except Exception as e:
        print(f"Error calling Gemini API: {e}")
        return None


def generate_fallback_answer(query: str, docs: list[dict[str, Any]]) -> str:
    """
    Generate a contextual answer from retrieved documents without LLM.
    Used as fallback when LLM is unavailable.
    """
    if not docs:
        return "I don't have enough information to answer that question. Could you ask about my projects, skills, or experience?"

    # Extract key information from documents
    answer_parts = []
    answer_parts.append("Based on the portfolio information, here's what I found:\n")

    for i, doc in enumerate(docs, 1):
        source = doc["metadata"].get("source", "Unknown")
        content = doc["content"][:300]  # Get snippet

        # Clean up the content
        content = content.replace("\n", " ").strip()
        if len(content) > 200:
            content = content[:200] + "..."

        answer_parts.append(f"{i}. From {source}: {content}")

    return "\n\n".join(answer_parts)


async def generate_answer(query: str, docs: list[dict[str, Any]]) -> str:
    """
    Generate a natural language answer using retrieved documents and LLM.

    Args:
        query: The user's question
        docs: List of retrieved documents from vector store

    Returns:
        AI-generated answer based on the context
    """
    if not docs:
        return "I don't have enough information to answer that question. Could you ask about my projects, skills, or experience?"

    # Format context from retrieved documents
    context_parts = []
    for doc in docs:
        content = doc["content"][:4000]
        context_parts.append(content)

    context = "\n\n".join(context_parts)

    # Create prompt optimized for Gemini
    prompt = f"""You are a helpful AI assistant answering questions about a person's professional portfolio. 
Use the provided context to give accurate, conversational, and engaging answers. 
Highlight achievements and provide specific details when available.

Context:
{context}

Question: {query}

Provide a clear, professional, and conversational answer:"""

    answer = await call_gemini_api(prompt)
    return answer or generate_fallback_answer(query, docs)


async def generate_answer_with_sources(
    query: str, docs: list[dict[str, Any]]
) -> dict[str, Any]:
    """
    Generate answer with source attribution.

    Args:
        query: The user's question
        docs: Retrieved documents

    Returns:
        Dictionary with answer and sources
    """
    answer = await generate_answer(query, docs)
    sources = [doc["metadata"]["source"] for doc in docs]

    return {"answer": answer, "sources": sources}


# Initialize on module import (optional - can also be called explicitly)
# initialize_rag_engine()
