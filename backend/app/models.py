from pydantic import BaseModel


class LoginRequest(BaseModel):
    username: str
    password: str


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str
    username: str
    display_name: str


class ChatRequest(BaseModel):
    question: str


class Source(BaseModel):
    source_document: str
    section_title: str
    collection: str


class ChatResponse(BaseModel):
    answer: str
    sources: list[Source]
    retrieval_type: str          # "hybrid_rag" | "sql_rag"
    role: str


class CollectionsResponse(BaseModel):
    role: str
    collections: list[str]


class HealthResponse(BaseModel):
    status: str = "ok"
