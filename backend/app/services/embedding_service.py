"""Service for generating OpenAI embeddings for clinical notes.

Provides:
- flatten_note_body(body: dict) -> str: deterministic text extraction from JSONB body
- generate_embedding(text: str) -> list[float]: calls OpenAI text-embedding-3-small API

Embedding model: text-embedding-3-small, 1536 dimensions
Cost: $0.00002/1K tokens (~$0.0001/note for typical clinical notes)
"""

import openai
import os
from typing import List

MODULE_EMBEDDING = "text-embedding-3-small"
EMBEDDING_DIMENSIONS = 1536


def flatten_note_body(body: dict) -> str:
    """Extract deterministic text from JSONB note body for embedding.

    Iterates sorted keys, concatenates all string values,
    recursively handles nested dicts and lists.

    Args:
        body: JSONB clinical note body (dict with arbitrary structure)

    Returns:
        Single deterministic string for embedding input
    """
    parts = []
    for key in sorted(body.keys()):
        value = body[key]
        if isinstance(value, str):
            parts.append(value)
        elif isinstance(value, list):
            parts.extend(str(v) for v in value)
        elif isinstance(value, dict):
            parts.append(flatten_note_body(value))
    return " ".join(parts)


def generate_embedding(text: str) -> List[float]:
    """Generate a 1536-dim vector embedding from text using OpenAI.

    Args:
        text: Input text to embed (use flatten_note_body() for JSONB bodies)

    Returns:
        List of 1536 float values representing the text embedding
    """
    if not os.getenv("OPENAI_API_KEY"):
        raise RuntimeError(
            "OPENAI_API_KEY not configured for embedding generation. "
            "Set the OPENAI_API_KEY environment variable."
        )

    response = openai.embeddings.create(
        model=MODULE_EMBEDDING,
        input=text,
        dimensions=EMBEDDING_DIMENSIONS
    )
    return response.data[0].embedding
