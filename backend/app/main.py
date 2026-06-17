from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware

from app.auth import create_access_token, get_current_user, verify_credentials
from app.config import ANALYTICAL_KEYWORDS, ROLE_ACCESS, SQL_PERMITTED_ROLES, settings
from app.models import (
    ChatRequest, ChatResponse, CollectionsResponse,
    HealthResponse, LoginRequest, LoginResponse, Source,
)
from app.rag.retriever import get_rag_chain, load_vectorstore
from app.rag.sql_rag import sql_rag_chain


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Runs once when the server starts.
    Loads the Qdrant vectorstore into app.state so every request
    can reuse it without reconnecting each time.
    """
    app.state.vectorstore = load_vectorstore()
    print("Vectorstore loaded and ready.")
    yield
    # cleanup (if needed) goes here


app = FastAPI(title="MediBot API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],   # Next.js frontend
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", response_model=HealthResponse)
def health():
    """Simple liveness check — confirms the server is running."""
    return HealthResponse(status="ok")


@app.post("/login", response_model=LoginResponse)
def login(request: LoginRequest):
    """
    Accepts username + password, returns a JWT token with the role embedded.
    The token is passed as a Bearer header on all subsequent requests.
    """
    user = verify_credentials(request.username, request.password)
    token = create_access_token(username=request.username, role=user["role"])
    return LoginResponse(
        access_token=token,
        role=user["role"],
        username=request.username,
        display_name=user["display_name"],
    )


@app.get("/collections/{role}", response_model=CollectionsResponse)
def get_collections(role: str, current_user: dict = Depends(get_current_user)):
    """
    Returns the document collections the given role can access.
    Used by the frontend to display the role badge and accessible collections.
    A user can only query their own role — not someone else's.
    """
    if role not in ROLE_ACCESS:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Role '{role}' does not exist.",
        )

    if current_user["role"] != role and current_user["role"] != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only view collections for your own role.",
        )

    return CollectionsResponse(role=role, collections=ROLE_ACCESS[role])


def is_analytical(question: str) -> bool:
    """Checks if the question is about numbers/stats → route to SQL RAG."""
    q = question.lower()
    return any(keyword in q for keyword in ANALYTICAL_KEYWORDS)


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest, current_user: dict = Depends(get_current_user)):
    """
    Main RAG endpoint. Flow:
      1. Extract role from JWT token
      2. If analytical question AND role is permitted → SQL RAG
      3. Otherwise → Hybrid RAG (RBAC filter + reranking + LLM)
      4. Return answer + sources + retrieval_type
    """
    role = current_user["role"]
    question = request.question

    # Route to SQL RAG for analytical questions
    if is_analytical(question) and role in SQL_PERMITTED_ROLES:
        answer = sql_rag_chain(question)
        return ChatResponse(
            answer=answer,
            sources=[],
            retrieval_type="sql_rag",
            role=role,
        )

    # Hybrid RAG — build chain with role-scoped RBAC filter
    chain = get_rag_chain(app.state.vectorstore, role)
    result = chain.invoke({"input": question})

    # Extract source citations from retrieved documents
    sources = [
        Source(
            source_document=doc.metadata.get("source_document", "Unknown"),
            section_title=doc.metadata.get("section_title", "Unknown Section"),
            collection=doc.metadata.get("collection", "Unknown"),
        )
        for doc in result.get("context", [])
    ]

    return ChatResponse(
        answer=result["answer"],
        sources=sources,
        retrieval_type="hybrid_rag",
        role=role,
    )
