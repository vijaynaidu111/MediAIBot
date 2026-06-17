from langchain_classic.chains import create_retrieval_chain
from langchain_classic.chains.combine_documents import create_stuff_documents_chain
from langchain_classic.retrievers import ContextualCompressionRetriever
from langchain_classic.retrievers.document_compressors import CrossEncoderReranker
from langchain_community.cross_encoders import HuggingFaceCrossEncoder
from langchain_core.prompts import ChatPromptTemplate
from langchain_groq import ChatGroq
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_qdrant import FastEmbedSparse, QdrantVectorStore, RetrievalMode
from qdrant_client.models import FieldCondition, Filter, MatchAny

from app.config import ROLE_ACCESS, settings


def load_vectorstore() -> QdrantVectorStore:
    """
    Connects to the already-ingested Qdrant collection on disk.
    Uses the same dense + sparse models as ingest.py so vectors are compatible.
    Called once at server startup via FastAPI lifespan.
    """
    dense_embeddings = HuggingFaceEmbeddings(model_name=settings.DENSE_MODEL)
    sparse_embeddings = FastEmbedSparse(model_name=settings.SPARSE_MODEL)

    return QdrantVectorStore.from_existing_collection(
        embedding=dense_embeddings,
        sparse_embedding=sparse_embeddings,
        collection_name=settings.COLLECTION_NAME,
        retrieval_mode=RetrievalMode.HYBRID,
        path=settings.QDRANT_PATH,
    )


def get_rbac_filter(role: str) -> Filter:
    """
    Builds a Qdrant metadata filter that restricts retrieval to only the
    collections the role is permitted to access.

    LangChain stores metadata under a 'metadata' key in Qdrant payload,
    so the filter key is 'metadata.collection' (not just 'collection').

    Example — nurse role:
        allowed = ["nursing", "general"]
        Filter: metadata.collection must be one of ["nursing", "general"]
        → billing, clinical, equipment chunks are NEVER returned
    """
    allowed_collections = ROLE_ACCESS[role]

    return Filter(
        must=[
            FieldCondition(
                key="metadata.collection",
                match=MatchAny(any=allowed_collections),
            )
        ]
    )


def get_hybrid_retriever(vectorstore: QdrantVectorStore, role: str):
    """
    Creates a LangChain retriever from the Qdrant vectorstore with:
    - RBAC filter applied at query time (role-based collection restriction)
    - Fetches top-10 candidates (broad net before reranking narrows it down)
    - Hybrid mode (dense + BM25) is already set on the vectorstore itself
    """
    rbac_filter = get_rbac_filter(role)

    return vectorstore.as_retriever(
        search_kwargs={
            "filter": rbac_filter,
            "k": settings.INITIAL_RETRIEVAL_K,   # fetch 10 candidates
        }
    )


def get_reranking_retriever(base_retriever) -> ContextualCompressionRetriever:
    """
    Wraps the hybrid retriever with a CrossEncoder reranker.

    Flow for every query:
      1. base_retriever fetches top-10 chunks (hybrid search + RBAC filter)
      2. CrossEncoder scores each (query, chunk) pair TOGETHER — not independently
      3. CrossEncoderReranker keeps only top-3 highest scoring chunks
      4. Those 3 chunks go to the LLM as context

    HuggingFaceCrossEncoder loads the model from sentence-transformers.
    CrossEncoderReranker is LangChain's document compressor wrapper around it.
    """
    cross_encoder = HuggingFaceCrossEncoder(model_name=settings.RERANKER_MODEL)

    compressor = CrossEncoderReranker(
        model=cross_encoder,
        top_n=settings.RERANK_TOP_N,     # narrows top-10 → top-3
    )

    return ContextualCompressionRetriever(
        base_compressor=compressor,
        base_retriever=base_retriever,
    )


_SYSTEM_PROMPT = """You are MediBot, an intelligent assistant for MediAssist Health Network.
Answer the question using ONLY the information in the context below.
Always mention which source document your answer comes from.
If the context does not contain the answer, say:
"I wasn't able to find relevant information for this query in your available documents. Please consult your department lead, refer to an external clinical reference, or contact the MediAssist knowledge team to get this added to the system."

Context:
{context}"""


def get_rag_chain(vectorstore: QdrantVectorStore, role: str):
    """
    Builds the full LangChain RAG chain for a given role:
      1. get_hybrid_retriever   → Qdrant hybrid search + RBAC filter (top-10)
      2. get_reranking_retriever → CrossEncoder narrows to top-3
      3. create_stuff_documents_chain → formats top-3 chunks into LLM prompt
      4. create_retrieval_chain → wires retriever + stuff chain together

    ChatGroq connects to Groq's API using GROQ_API_KEY from .env.
    Returns a chain you call with: chain.invoke({"input": question})
    Response keys: "answer" (str) and "context" (list of Documents)
    """
    llm = ChatGroq(
        model=settings.LLM_MODEL,
        api_key=settings.GROQ_API_KEY,
        temperature=0,
    )

    prompt = ChatPromptTemplate.from_messages([
        ("system", _SYSTEM_PROMPT),
        ("human", "{input}"),
    ])

    base_retriever = get_hybrid_retriever(vectorstore, role)
    reranking_retriever = get_reranking_retriever(base_retriever)

    combine_docs_chain = create_stuff_documents_chain(llm, prompt)
    return create_retrieval_chain(reranking_retriever, combine_docs_chain)
