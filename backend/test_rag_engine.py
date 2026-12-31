"""
Offline tests for the RAG engine. ChromaDB and Gemini are replaced with small
fakes, so no network, API key or model download is needed.

Usage:
    python -m pytest test_rag_engine.py
"""

import asyncio
import importlib
import re
import sys
import threading
import types

import pytest


class FakeCollection:
    def __init__(self, name, metadata):
        self.name, self.metadata, self.rows = name, metadata, []

    def add(self, ids, embeddings, metadatas, documents):
        self.rows = list(zip(embeddings, metadatas, documents, strict=True))

    def query(self, query_embeddings, n_results):
        query = query_embeddings[0]
        ranked = sorted(
            (1 - sum(a * b for a, b in zip(query, row[0], strict=True)), i)
            for i, row in enumerate(self.rows)
        )[:n_results]
        return {
            "documents": [[self.rows[i][2] for _, i in ranked]],
            "metadatas": [[self.rows[i][1] for _, i in ranked]],
            "distances": [[distance for distance, _ in ranked]],
        }


class FakeClient:
    def __init__(self):
        self.collections = {}

    def list_collections(self):
        return list(self.collections.values())

    def get_collection(self, name):
        return self.collections[name]

    def create_collection(self, name, metadata):
        self.collections[name] = FakeCollection(name, metadata)
        return self.collections[name]

    def delete_collection(self, name):
        if name not in self.collections:
            raise ValueError(name)
        del self.collections[name]


VOCABULARY = ["fastapi", "intrusion", "news", "biofuel", "certificate", "autocomplete"]


def _vector(text):
    counts = [len(re.findall(word, text.lower())) + 0.01 for word in VOCABULARY]
    length = sum(c * c for c in counts) ** 0.5
    return [c / length for c in counts]


@pytest.fixture
def engine(monkeypatch):
    """The rag_engine module with fake ChromaDB and Gemini behind it."""
    state = types.SimpleNamespace(
        client=FakeClient(), embed_calls=0, embed_fails=False, answer="An answer"
    )

    def embed_content(content, **kwargs):
        state.embed_calls += 1
        if state.embed_fails:
            raise RuntimeError("quota exceeded")
        if isinstance(content, list):
            return {"embedding": [_vector(text) for text in content]}
        return {"embedding": _vector(content)}

    class Model:
        def __init__(self, name):
            self.name = name

        def generate_content(self, prompt, **kwargs):
            if state.answer is None:
                raise RuntimeError("model unavailable")
            return types.SimpleNamespace(text=state.answer)

    genai = types.ModuleType("google.generativeai")
    genai.configure = lambda **kwargs: None
    genai.embed_content = embed_content
    genai.GenerativeModel = Model
    genai.types = types.SimpleNamespace(GenerationConfig=lambda **kwargs: kwargs)
    google = types.ModuleType("google")
    google.generativeai = genai
    chromadb = types.ModuleType("chromadb")
    chromadb.PersistentClient = lambda **kwargs: state.client
    config = types.ModuleType("chromadb.config")
    config.Settings = lambda **kwargs: kwargs

    for name, module in {
        "google": google,
        "google.generativeai": genai,
        "chromadb": chromadb,
        "chromadb.config": config,
    }.items():
        monkeypatch.setitem(sys.modules, name, module)
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    for name in ("embeddings", "build_vector_store", "rag_engine"):
        monkeypatch.delitem(sys.modules, name, raising=False)

    module = importlib.import_module("rag_engine")
    module.state = state
    yield module
    for name in ("embeddings", "build_vector_store", "rag_engine"):
        sys.modules.pop(name, None)


def test_no_local_model_is_loaded(engine):
    engine.get_relevant_docs("fastapi")
    assert "torch" not in sys.modules
    assert "sentence_transformers" not in sys.modules


def test_search_finds_the_right_document(engine):
    docs = engine.get_relevant_docs("intrusion", top_k=3)
    assert len(docs) == 3
    assert docs[0]["metadata"]["source"] == "network-intrusion-detection.md"


def test_store_is_built_once_when_requests_arrive_together(engine):
    threads = [threading.Thread(target=engine.initialize_rag_engine) for _ in range(5)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert engine.state.embed_calls == 1


def test_store_from_another_embedding_model_is_rebuilt(engine):
    engine.state.client.create_collection("portfolio_data", {"description": "old"})
    engine.initialize_rag_engine()
    assert engine._collection.metadata["embedding_model"] == engine.EMBEDDING_MODEL
    assert engine._collection.rows


def test_keyword_search_when_embeddings_fail(engine):
    engine.state.embed_fails = True
    docs = engine.get_relevant_docs("network intrusion detection", top_k=1)
    assert docs[0]["metadata"]["source"] == "network-intrusion-detection.md"


def test_answer_falls_back_to_documents_when_gemini_fails(engine):
    docs = engine.get_relevant_docs("intrusion")
    assert asyncio.run(engine.generate_answer("intrusion", docs)) == "An answer"
    engine.state.answer = None
    answer = asyncio.run(engine.generate_answer("intrusion", docs))
    assert "network-intrusion-detection.md" in answer
    assert "unavailable" not in answer


def test_work_experience_is_part_of_the_data(engine):
    engine.state.embed_fails = True
    docs = engine.get_relevant_docs("What's his work experience?", top_k=3)
    assert "timeline.json" in [doc["metadata"]["source"] for doc in docs]
