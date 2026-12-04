"""Ingestion: turns each input source into normalized documents and stores them."""

from app.models import Document
from app.storage import DocumentStore


def ingest_document(document: Document, store: DocumentStore) -> None:
    """Store one normalized document; the single entry point for every source. Idempotent by id."""
    store.save_document(document)
