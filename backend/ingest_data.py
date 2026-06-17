"""
One-time ingestion script. Run this ONCE before starting the FastAPI server.

    cd backend
    python ingest_data.py

What it does:
  - Loops through all 5 document collections in data/
  - DoclingLoader parses each PDF/MD with structure-aware HybridChunker
  - Metadata (collection, access_roles, section_title, chunk_type) is stamped on every chunk
  - All chunks are indexed into a single Qdrant collection with dense + BM25 sparse vectors
"""

import os
import sys

# Allow imports from app/ without installing the package
sys.path.insert(0, os.path.dirname(__file__))

from app.config import settings
from app.rag.ingest import build_vectorstore, load_collection_docs

# Maps each collection folder name → Qdrant collection tag
COLLECTIONS = {
    "general":   os.path.join(settings.DATA_PATH, "general"),
    "clinical":  os.path.join(settings.DATA_PATH, "clinical"),
    "nursing":   os.path.join(settings.DATA_PATH, "nursing"),
    "billing":   os.path.join(settings.DATA_PATH, "billing"),
    "equipment": os.path.join(settings.DATA_PATH, "equipment"),
}


def main():
    all_docs = []

    for collection_name, folder_path in COLLECTIONS.items():
        print(f"\nProcessing collection: [{collection_name}] → {folder_path}")
        docs = load_collection_docs(folder_path, collection_name)
        all_docs.extend(docs)

    print(f"\nTotal chunks across all collections: {len(all_docs)}")
    print("Building Qdrant vectorstore with hybrid (dense + BM25) vectors...")

    build_vectorstore(all_docs)
    print("\nIngestion complete. You can now start the server:")
    print("  uvicorn app.main:app --reload")


if __name__ == "__main__":
    main()
