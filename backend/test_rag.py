import re
import zlib

from qdrant_client import QdrantClient

import rag


def fake_embed(texts):
    """A simple word-count vector, only for the tests."""
    vectors = []
    for text in texts:
        vector = [0.0] * 256
        for word in re.findall(r"[a-z0-9]+", text.lower()):
            vector[zlib.crc32(word.encode()) % 256] += 1.0
        vectors.append(vector)
    return vectors


def test_a_file_is_split_into_sections():
    text = "# Title\n\nIntro text.\n\n## One\n\nBody one.\n\n## Two\n\nBody two."
    chunks = rag.split_file("a.md", text)
    assert [chunk["heading"] for chunk in chunks] == ["Overview", "One", "Two"]
    assert chunks[1]["source"] == "a.md"
    assert chunks[1]["text"].startswith("Title - One")
    assert "Body one." in chunks[1]["text"]


def test_the_knowledge_files_give_chunks():
    chunks = rag.load_chunks()
    assert len(chunks) >= 6
    assert {chunk["source"] for chunk in chunks} == {
        "grade-conversion.md",
        "document-requirements.md",
        "validity-rules.md",
        "recognized-institutions.md",
        "language-requirements.md",
        "document-templates.md",
    }


def test_search_finds_the_right_section(monkeypatch):
    monkeypatch.setattr(rag, "embed", fake_embed)
    client = QdrantClient(":memory:")
    assert rag.build_index(client) >= 6

    grades = rag.search(client, "formula Nmax Nmin German grade")
    assert grades[0]["source"] == "grade-conversion.md"
    assert grades[0]["heading"] == "Formula"

    documents = rag.search(client, "required documents optional document type missing reported")
    assert documents[0]["source"] == "document-requirements.md"