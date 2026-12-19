"""CLI command to build or incrementally rebuild the public-safe RAG knowledge index."""
from __future__ import annotations

from backend.app import create_app
from backend.services.rag_ingestion import reindex_knowledge_base


def main() -> None:
    app = create_app()
    with app.extensions["database"].begin() as conn:
        summary = reindex_knowledge_base(conn)
    app.extensions["database"].dispose()
    print("RAG reindex summary:", summary)


if __name__ == "__main__":
    main()
