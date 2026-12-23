"""Search the knowledge base: split the files into chunks, embed them, store them in Qdrant."""

import json
import os
import urllib.request
from pathlib import Path

from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams

from llm import LLM_TIMEOUT, LLM_URL, LLMError

EMBED_MODEL = os.getenv("EMBED_MODEL", "nomic-embed-text")
# Empty means: keep the index in memory inside the app (no Qdrant server needed).
QDRANT_URL = os.getenv("QDRANT_URL", "")
KNOWLEDGE_DIR = Path(
    os.getenv("KNOWLEDGE_DIR", Path(__file__).resolve().parent.parent / "knowledge")
)
COLLECTION = "knowledge"


def split_file(source: str, text: str) -> list[dict]:
    """Split one Markdown file into one chunk per '## ' section."""
    title = ""
    heading = "Overview"
    lines: list[str] = []
    chunks: list[dict] = []

    def finish() -> None:
        body = "\n".join(lines).strip()
        if body:
            chunks.append(
                {"source": source, "heading": heading, "text": f"{title} - {heading}\n{body}"}
            )

    for line in text.splitlines():
        if line.startswith("## "):
            finish()
            heading, lines = line[3:].strip(), []
        elif line.startswith("# "):
            title = line[2:].strip()
        else:
            lines.append(line)
    finish()
    return chunks


def load_chunks() -> list[dict]:
    """Read every knowledge file and return all its chunks."""
    chunks = []
    for path in sorted(KNOWLEDGE_DIR.glob("*.md")):
        if path.name.lower() != "readme.md":
            chunks.extend(split_file(path.name, path.read_text(encoding="utf-8")))
    return chunks


def embed(texts: list[str]) -> list[list[float]]:
    """Turn texts into vectors with the embedding model."""
    body = json.dumps({"model": EMBED_MODEL, "input": texts}).encode()
    request = urllib.request.Request(
        f"{LLM_URL}/api/embed", data=body, headers={"Content-Type": "application/json"}
    )
    try:
        with urllib.request.urlopen(request, timeout=LLM_TIMEOUT) as response:
            return json.load(response)["embeddings"]
    except (OSError, KeyError, ValueError) as error:
        raise LLMError(f"The embedding model did not answer: {error}") from error


def make_client() -> QdrantClient:
    """Connect to the Qdrant server, or use an in-memory index when no address is set."""
    return QdrantClient(url=QDRANT_URL) if QDRANT_URL else QdrantClient(":memory:")


def build_index(client: QdrantClient) -> int:
    """Embed all chunks and store them in Qdrant. Returns the number of chunks."""
    chunks = load_chunks()
    vectors = embed([f"search_document: {chunk['text']}" for chunk in chunks])
    if client.collection_exists(COLLECTION):
        client.delete_collection(COLLECTION)
    client.create_collection(
        collection_name=COLLECTION,
        vectors_config=VectorParams(size=len(vectors[0]), distance=Distance.COSINE),
    )
    client.upsert(
        collection_name=COLLECTION,
        points=[
            PointStruct(id=number, vector=vector, payload=chunk)
            for number, (chunk, vector) in enumerate(zip(chunks, vectors, strict=True))
        ],
    )
    return len(chunks)


def search(client: QdrantClient, query: str, limit: int = 3) -> list[dict]:
    """Return the chunks that fit the question best, each with its source and score."""
    vector = embed([f"search_query: {query}"])[0]
    hits = client.query_points(COLLECTION, query=vector, limit=limit).points
    return [{**hit.payload, "score": round(hit.score, 3)} for hit in hits]


_client = None


def search_knowledge(query: str, limit: int = 3) -> list[dict]:
    """Search the knowledge base. The index is built the first time it is needed."""
    global _client
    if _client is None:
        client = make_client()
        build_index(client)
        _client = client
    return search(_client, query, limit)