from pathlib import Path
from pydantic_settings import BaseSettings

# Absolute paths anchored to the repo root (MediAIBot/)
_REPO_ROOT = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    GROQ_API_KEY: str

    JWT_SECRET_KEY: str = "medibot-secret-key-change-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_HOURS: int = 24

    QDRANT_PATH: str = str(_REPO_ROOT / "qdrant_storage")
    DATA_PATH: str = str(_REPO_ROOT / "data")
    DB_PATH: str = str(_REPO_ROOT / "data" / "db" / "mediassist.db")

    COLLECTION_NAME: str = "medibot"
    DENSE_MODEL: str = "sentence-transformers/all-MiniLM-L6-v2"
    SPARSE_MODEL: str = "Qdrant/bm25"
    LLM_MODEL: str = "openai/gpt-oss-20b"
    RERANKER_MODEL: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"

    # Retrieve 20 candidates so table/body chunks aren't cut before reranking;
    # keep top 5 after reranking to cover multi-part answers (headings + tables)
    INITIAL_RETRIEVAL_K: int = 20
    RERANK_TOP_N: int = 5

    model_config = {"env_file": ".env"}


settings = Settings()

# Which document collections each role may access
ROLE_ACCESS: dict[str, list[str]] = {
    "doctor":            ["clinical", "nursing", "general"],
    "nurse":             ["nursing", "general"],
    "billing_executive": ["billing", "general"],
    "technician":        ["equipment", "general"],
    "admin":             ["general", "clinical", "nursing", "billing", "equipment"],
}

# Inverse map: which roles may see each collection (used at ingest time for metadata)
COLLECTION_ROLES: dict[str, list[str]] = {
    "general":   ["doctor", "nurse", "billing_executive", "technician", "admin"],
    "clinical":  ["doctor", "admin"],
    "nursing":   ["nurse", "doctor", "admin"],
    "billing":   ["billing_executive", "admin"],
    "equipment": ["technician", "admin"],
}

# Only these roles are allowed to use SQL RAG
SQL_PERMITTED_ROLES: set[str] = {"billing_executive", "admin"}

# Demo credential store (plain-text passwords are fine for a demo)
DEMO_USERS: dict[str, dict] = {
    "mehtaDr":   {"password": "doctor123",  "role": "doctor",            "display_name": "Dr. Mehta"},
    "priya":     {"password": "nurse123",   "role": "nurse",             "display_name": "Priya"},
    "ravi":      {"password": "billing123", "role": "billing_executive", "display_name": "Ravi Kumar"},
    "anand":     {"password": "tech123",    "role": "technician",        "display_name": "Anand S"},
    "MediAdmin": {"password": "admin123",   "role": "admin",             "display_name": "System Admin"},
}

# Keywords that indicate an analytical / database question.
# Keep these specific to database/reporting queries so medical terms like
# "platelet count", "blood count", or "total cholesterol" don't false-match.
ANALYTICAL_KEYWORDS: list[str] = [
    "how many", "count of", "total number", "on average", "percentage of",
    "statistics", "last month", "this year", "most common", "least common",
    "sum of", "number of", "how much", "breakdown of", "report",
    "escalated", "pending", "open tickets", "claims", "maintenance tickets",
]
