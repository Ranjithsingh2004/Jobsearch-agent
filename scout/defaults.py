"""Default configuration written to Blob on first save, plus admin-password
hashing. Everything here is editable later from the web UI."""
import hashlib
import hmac
import secrets as pysecrets

SECRET_FIELDS = [
    "openrouter_api_key",
    "nvidia_api_key",
    "adzuna_app_id",
    "adzuna_app_key",
    "jooble_api_key",
    "smtp_user",
    "smtp_password",
    "email_to",
]

DEFAULT_RESUME = """# Ranjith
Bangalore, India | B.Tech Computer Science (AI/ML), Jain University, 2026

## Summary
Applied AI engineer with about 1 year of combined internship experience
building production agentic AI, RAG, and LLM systems in Python and FastAPI.

## Experience

### Spinabot - AI Developer Intern (~9 months)
- Built ChatbotBuilder, a production chatbot platform with agentic AI
  workflows, a Convex backend, and FastAPI services.
- Integrated Salesforce CRM into the platform for enterprise workflows.
- Implemented RAG pipelines and LLM orchestration with LangChain and LangGraph.

### Vidal Health - Applied AI Engineer Intern (~3 months)
- Built healthcare preauthorization automation: OCR pipeline (PaddleOCR),
  document intake, and validation for clinical workflows.
- Wrote ICD-10 code validation and expansion scripts for medical coding.
- Developed a claims fraud-scoring model using a 3x3 risk lookup matrix
  with min-max normalization.
- Built an RPA claims-processing pipeline with pandas/openpyxl reporting.

## Projects
- DocuMind (capstone): RAG-based document question-answering system with
  vector search and LLM answer synthesis.

## Skills
Python, FastAPI, LangChain, LangGraph, CrewAI, RAG, vector databases,
prompt engineering, agentic AI systems, OCR (PaddleOCR), pandas, openpyxl;
working exposure to Next.js/React, Convex, AWS.

## Education
B.Tech Computer Science (AI/ML), Jain University, Bangalore - 2026
"""

DEFAULT_CONFIG = {
    "admin": {},  # {"salt": ..., "hash": ...} set on first save
    "secrets": {k: "" for k in SECRET_FIELDS},
    "models": {
        "openrouter_model": "meta-llama/llama-3.3-70b-instruct:free",
        "nvidia_model": "meta/llama-3.3-70b-instruct",
    },
    "smtp": {"host": "smtp.gmail.com", "port": 465},
    "profile": {
        "name": "Ranjith",
        "resume": DEFAULT_RESUME,
        "experience_hint": (
            "Final-year B.Tech CS (AI/ML) at Jain University, Bangalore, graduating "
            "2026. About 1 year of combined AI internships (Spinabot, Vidal Health). "
            "Targeting entry-level or junior (0-2 years) Agentic AI, RAG, LLM, "
            "Applied AI, GenAI, or Python AI backend roles. Bangalore, Hyderabad, "
            "or remote. Internship-to-full-time offers also acceptable."
        ),
    },
    "search": {
        "search_terms": [
            "agentic ai engineer", "ai engineer", "llm engineer",
            "machine learning engineer", "generative ai engineer",
            "rag", "langchain", "applied ai engineer",
        ],
        "locations": ["Bangalore", "Bengaluru", "Hyderabad", "India", "Remote"],
        "adzuna_country": "in",
        "min_score": 65,
        "top_n": 10,
        "maybe_n": 8,
        "pitch_top_n": 5,
        "max_jobs_to_llm": 32,   # Vercel-tuned: 4 scoring calls + 1 pitch call
        "llm_batch_size": 8,
        "send_empty_digest": True,
        "include_keywords": [
            "ai", "ml", "machine learning", "llm", "langchain", "langgraph",
            "crewai", "rag", "retrieval", "genai", "generative", "agent",
            "agentic", "nlp", "python", "fastapi", "chatbot", "prompt engineering",
        ],
        "exclude_keywords": [
            "senior", "staff", "principal", "director", "vp", "architect",
            "manager", "recruiter", "staffing", "bench sales", "sales", "marketing",
        ],
        "sources": {
            "remotive": True, "remoteok": True, "arbeitnow": True,
            "adzuna": True, "jooble": True, "greenhouse": True, "lever": True,
        },
        "greenhouse_boards": ["openai", "anthropic", "scaleai", "perplexityai", "cohere"],
        "lever_companies": ["mistral"],
    },
}


def hash_password(password: str, salt_hex: str | None = None) -> tuple[str, str]:
    salt_hex = salt_hex or pysecrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), 200_000
    ).hex()
    return salt_hex, digest


def verify_password(password: str, salt_hex: str, expected_hex: str) -> bool:
    if not (password and salt_hex and expected_hex):
        return False
    _, candidate = hash_password(password, salt_hex)
    return hmac.compare_digest(candidate, expected_hex)
