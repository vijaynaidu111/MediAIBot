from pathlib import Path

from langchain_docling import DoclingLoader
from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_qdrant import FastEmbedSparse, QdrantVectorStore, RetrievalMode

from app.config import COLLECTION_ROLES, settings


def get_collection_metadata(collection: str) -> list[str]:
    """Return the list of roles permitted to access a given collection."""
    return COLLECTION_ROLES.get(collection, [])


def detect_chunk_type(doc: Document) -> str:
    """
    Reads dl_meta from DoclingLoader output to classify the chunk.
    Falls back to 'text' if metadata is absent.
    """
    dl_meta = doc.metadata.get("dl_meta", {})
    doc_items = dl_meta.get("doc_items", [])

    for item in doc_items:
        label = item.get("label", "") if isinstance(item, dict) else str(item)
        label = label.lower()
        if "table" in label:
            return "table"
        if "section" in label or "heading" in label or "title" in label:
            return "heading"
        if "code" in label:
            return "code"

    return "text"


def get_section_title(doc: Document) -> str:
    """
    DoclingLoader stores parent headings in dl_meta['headings'] as a list.
    We take the last (most specific) heading as the section title.
    """
    dl_meta = doc.metadata.get("dl_meta", {})
    headings = dl_meta.get("headings", [])
    return headings[-1] if headings else "Unknown Section"


def enrich_metadata(
    docs: list[Document],
    collection: str,
    filename: str,
) -> list[Document]:
    """
    Stamps the 5 required metadata fields onto every chunk from DoclingLoader.
    Called right after loading a document, before storing in Qdrant.
    """
    access_roles = get_collection_metadata(collection)

    for doc in docs:
        doc.metadata["source_document"] = filename
        doc.metadata["collection"] = collection
        doc.metadata["access_roles"] = access_roles
        doc.metadata["section_title"] = get_section_title(doc)
        doc.metadata["chunk_type"] = detect_chunk_type(doc)

    return docs


def load_collection_docs(collection_path: str, collection_name: str) -> list[Document]:
    """
    Uses DoclingLoader (langchain-docling) to parse every PDF and MD file
    in the folder, then enriches each chunk with the required metadata.
    DoclingLoader internally uses Docling's HybridChunker for structure-aware chunking.
    """
    folder = Path(collection_path)
    supported = [".pdf", ".md"]
    all_docs: list[Document] = []

    for file in folder.iterdir():
        if file.suffix.lower() not in supported:
            continue

        loader = DoclingLoader(file_path=str(file))
        docs = loader.load()
        docs = enrich_metadata(docs, collection_name, file.name)
        all_docs.extend(docs)
        print(f"  Loaded {len(docs)} chunks from {file.name}")

    return all_docs


def build_vectorstore(all_docs: list[Document]) -> QdrantVectorStore:
    """
    Creates the Qdrant collection with hybrid vectors and indexes all chunks.
    - Dense : HuggingFaceEmbeddings (sentence-transformers/all-MiniLM-L6-v2, 384-dim)
    - Sparse: FastEmbedSparse (Qdrant/bm25)
    - RetrievalMode.HYBRID tells langchain-qdrant to store and query both vectors together.
    Qdrant storage is local on disk (no Docker needed).
    """
    dense_embeddings = HuggingFaceEmbeddings(model_name=settings.DENSE_MODEL)
    sparse_embeddings = FastEmbedSparse(model_name=settings.SPARSE_MODEL)

    vectorstore = QdrantVectorStore.from_documents(
        documents=all_docs,
        embedding=dense_embeddings,
        sparse_embedding=sparse_embeddings,
        collection_name=settings.COLLECTION_NAME,
        retrieval_mode=RetrievalMode.HYBRID,
        path=settings.QDRANT_PATH,
        force_recreate=True,        # wipe and rebuild on every ingestion run
    )

    print(f"\nIndexed {len(all_docs)} chunks into Qdrant collection '{settings.COLLECTION_NAME}'")
    return vectorstore
