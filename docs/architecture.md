## AskDocs Architecture Overview

### High-Level Components

- **Ingestion Pipeline**: Handles document upload, parsing, chunking, and embedding. Supports PDF, TXT, and structured EHR documents.
- **Retrieval Engine**: Provides hybrid retrieval using Supabase (PostgreSQL + Vector) or local FAISS. Offers similarity search and metadata filtering APIs.
- **Agent Workflow (Google ADK)**: Medical-focused agent orchestrated via Google ADK `Agent.run()`, combining Gemini 1.5 Pro for reasoning with LangChain tools for retrieval and summarization.
- **Evaluation Loop**: Measures response quality (BLEU, ROUGE, semantic similarity) and latency per session. Stores metrics in PostgreSQL.
- **Interfaces**: FastAPI backend exposing REST endpoints and websocket stream, plus a React/Next.js UI integrating ADK Web SDK for interactive chat and document previews.
- **Observability**: Centralized logging, latency metrics, and retry instrumentation persisted in PostgreSQL and surfaced via a lightweight dashboard (Streamlit or Next.js route).

### Data Flow (Upload → Answer)

1. **Upload**: Client calls `POST /upload` with file metadata. Backend stores file, enqueues ingestion task.
2. **Parse & Chunk**: `DocumentIngestionPipeline` normalizes text using format-specific parsers, then splits into semantic chunks (LangChain `RecursiveCharacterTextSplitter`).
3. **Embed**: Text chunks embedded via Gemini Embeddings or Open-source fallback. Vectors stored either:
   - Supabase: via `supabase-py` RPC (`pgvector` schema), or
   - Local FAISS index persisted on disk.
4. **Metadata Tracking**: `documents` table in PostgreSQL tracks lifecycle fields (`doc_id`, `source`, `upload_time`, `embedding_status`, checksum).
5. **Query**: `/query` endpoint triggers `MedicalDocAgent.run()`. Agent retrieves top-k chunks, assembles adaptive prompt (clinical summary vs QA), invokes Gemini model for grounded response.
6. **Evaluation**: Response + references piped into evaluation loop (BLEU/ROUGE/BERTScore). Metrics stored in `sessions` + `responses` tables.

### Key Modules

- `askdocs/ingestion/parsers.py`: Format-specific text extraction utilities.
- `askdocs/ingestion/pipeline.py`: `DocumentIngestionPipeline` orchestrates upload → chunk → embed.
- `askdocs/retrieval/vector_store.py`: Abstraction for SupabaseVectorStore and FAISS-based fallback.
- `askdocs/retrieval/rag_chain.py`: LangChain `RetrievalQA` chain with adaptive prompting.
- `askdocs/agent.py`: Defines `MedicalDocAgent` leveraging Google ADK `Agent` + tooling.
- `askdocs/evaluation/metrics.py`: BLEU, ROUGE, sentence-transformer similarity metrics.
- `askdocs/interfaces/api.py`: FastAPI router definitions (`/upload`, `/query`, `/evaluate`).
- `backend/app/main.py`: FastAPI application entrypoint with dependency wiring.
- `backend/dashboard/app.py`: Minimal Streamlit dashboard for observability.

### Persistence Layer

- **Supabase**: Vector storage (`documents_embeddings`), metadata tables, session logs. Communicated via `supabase-py` client.
- **PostgreSQL**: Managed by Supabase or standalone deployment. SQLAlchemy async engine for ORM.
- **Local Cache**: Optional disk-based FAISS index for offline usage.

### Configuration & Secrets

- `.env` managed by `python-dotenv`. Key variables: `GEMINI_API_KEY`, `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `DATABASE_URL`, `VECTOR_BACKEND`.
- `askdocs/utils/settings.py` contains Pydantic-based settings loader.

### Reliability Patterns

- Retries with exponential backoff around network calls (Gemini, Supabase).
- Circuit breaker (fail-fast) for repeated upstream failures.
- Structured logging (JSON) using `structlog`.

### Evaluation & Monitoring

- Automatic logging of request/response pairs with latency metrics.
- Offline replay harness via `askdocs/evaluation/replay.py` for regression testing.
- Dashboard charts latency distributions, accuracy trends, ingestion status.

### Deployment Modes

- **Local**: Supabase stubbed with SQLite + FAISS; FastAPI served via Uvicorn; Streamlit dashboard optional.
- **Hybrid Cloud**: Supabase-hosted Postgres/vector; frontline backend remains local or containerized.


