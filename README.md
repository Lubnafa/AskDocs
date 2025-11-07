# AskDocs

AskDocs is an AI-powered medical documentation assistant that ingests clinical artifacts (PDFs, EHR exports, encounter notes) and provides retrieval-augmented answers using Google ADK, Gemini 1.5 Pro, and LangChain. The system supports fully-local or hybrid Supabase deployments with persistent storage across PostgreSQL and vector indices.

## Features

- Agentic workflow powered by Google ADK with Gemini 1.5 Pro for clinical summarization.
- Document ingestion pipeline (PDF/TXT/JSON) with chunking, embedding, and metadata tracking.
- Pluggable vector backends (Supabase pgvector or local FAISS).
- FastAPI backend (`/upload`, `/query`, `/evaluate`) and Next.js playground with ADK Web SDK integration.
- Evaluation loop with BLEU, ROUGE, and semantic similarity metrics.
- Structured logging, latency instrumentation, retry logic, and circuit breaker safeguards.
- Streamlit dashboard stub for observability.

## Repository Layout

- `askdocs/` — Core Python package
  - `ingestion/` — Parsing, chunking, and ingestion pipeline
  - `retrieval/` — Embedding helpers, vector store adapters, RAG chain
  - `evaluation/` — Metrics and evaluation runner
  - `interfaces/api.py` — FastAPI routers
  - `agent.py` — Google ADK agent definition and tools
  - `utils/` — Settings, logging, database, instrumentation helpers
- `backend/app/main.py` — FastAPI application entrypoint
- `backend/dashboard/app.py` — Streamlit observability stub
- `frontend/` — Next.js 14 app with chat/upload playground
- `docs/` — Architecture overview

## Prerequisites

- Python 3.11+
- Node.js 18+
- (Optional) Supabase project with PostgreSQL + pgvector
- Google Gemini API access and ADK credentials

## Python Environment

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### Environment Variables

Create a `.env` file at the repository root:

```
GEMINI_API_KEY=your_gemini_key
GEMINI_MODEL=models/gemini-1.5-pro-latest
VECTOR_BACKEND=faiss  # or supabase
DATABASE_URL=postgresql+asyncpg://user:pass@localhost:5432/askdocs

# Supabase (optional)
SUPABASE_URL=https://<project>.supabase.co
SUPABASE_SERVICE_ROLE_KEY=your_service_role_key
SUPABASE_ANON_KEY=your_anon_key

# Google ADK (optional)
GOOGLE_ADK_PROJECT_ID=projects/<project-id>
GOOGLE_ADK_LOCATION=us-central1
```

> For local testing without PostgreSQL, you can point `DATABASE_URL` to a Supabase-hosted instance or run Postgres locally (ensure `asyncpg` compatibility). The default vector backend is FAISS, which stores an index under `storage/faiss/`.

## Database Migration

SQLAlchemy models are defined in `askdocs/utils/models.py`. Generate tables via Alembic or a simple bootstrap script:

```bash
python -c "from askdocs.utils.models import Base; from askdocs.utils.database import get_engine; import asyncio; async def main(): engine = get_engine(); async with engine.begin() as conn: await conn.run_sync(Base.metadata.create_all); asyncio.run(main())"
```

## Running the Backend

```bash
uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 8000
```

Endpoints:

- `POST /api/upload`: multipart form upload (`file`) + optional `metadata` JSON string.
- `POST /api/query`: `{ "question": "..." }`
- `POST /api/evaluate`: `{ "session_id": "...", "references": [...], "predictions": [...], "latencies": [...] }`
- `GET /health`: service health check.

## Frontend Playground

```bash
cd frontend
npm install
npm run dev
```

Environment variables (create `.env.local`):

```
NEXT_PUBLIC_API_BASE=http://localhost:8000/api
NEXT_PUBLIC_ADK_URL=http://localhost:8000
```

Visit `http://localhost:3000` for the chat/upload interface. The component initializes the ADK Web SDK (if configured) to allow local experimentation with the agent.

## Observability Dashboard

```bash
streamlit run backend/dashboard/app.py
```

This stub currently displays recorded evaluation metrics once persisted; extend with SQLAlchemy queries to surface document ingestion status and latency distributions.

## Evaluation Workflow

1. Capture reference answers and model outputs via the FastAPI `/evaluate` endpoint or batch scripts.
2. `EvaluationRunner` computes BLEU, ROUGE-L, and semantic similarity scores while logging latency statistics.
3. Persist results to custom tables and visualize in the dashboard.

## Extending the System

- **Authentication/Authorization**: Add API keys or OAuth around FastAPI routes.
- **Background Tasks**: Offload ingestion to Celery or Google Cloud Tasks for large documents.
- **Multi-modal Inputs**: Extend parsers to handle DICOM, HL7, or FHIR bundles.
- **Advanced Prompting**: Customize `CLINICAL_PROMPT` with role-specific templates (scribe vs. clinician).
- **Caching**: Add request caching for repeated questions using Redis or Supabase Edge Functions.

## Testing

- Unit tests can be added under `tests/` (not yet included). Focus on ingestion parsing, vector store integration, and API contracts.
- Use `pytest-asyncio` for async components.

## Roadmap

- Implement database persistence for evaluation metrics and integrate metrics into dashboard UI.
- Build production-ready deployment manifests (Docker, Terraform) for hybrid Supabase setups.
- Harden security (PHI redaction, audit logging, HIPAA compliance review).


