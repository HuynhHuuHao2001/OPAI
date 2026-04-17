# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**OPIA** (OKI Printer AI Assistant) is a RAG-powered troubleshooting system for OKI printers. It combines:
- **RAG Troubleshooting**: AI-powered search through technical documentation
- **Document Management**: CRUD for technical manuals with RBAC
- **Multi-Provider LLM/Embedding**: OpenAI, Anthropic, Cohere, and local models

## Commands

### Backend
```bash
cd backend

# Install dependencies
pip install -r requirements.txt

# Run migrations
alembic upgrade head

# Start dev server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Run tests
python -m pytest tests/ -v
python -m pytest tests/ -v --cov=app          # with coverage
python -m pytest tests/test_auth.py -v        # specific file
python -m pytest tests/ -k "auth" -v          # pattern match

# Lint and type check
python -m ruff check app/
python -m ruff check app/ --fix  # auto-fix
python -m mypy app/
```

### Frontend
```bash
cd frontend
npm install
npm run dev      # Start dev server with Turbopack
npm run build    # Production build
npm run check    # Biome linter + type checker
npm run fix      # Auto-fix linting issues
npm test         # Playwright E2E tests (requires dev server)
```

### Common
```bash
# Health check
curl http://localhost:8000/health
```

## Architecture

### Provider Abstraction Pattern

The core design uses pluggable providers for LLM and embedding services. All providers implement abstract interfaces defined in `backend/app/providers/base.py`:

```
backend/app/providers/
├── base.py              # LLMProvider, EmbedProvider, StorageProvider ABCs
├── openai_provider.py    # OpenAI SDK (LLM + embeddings)
├── anthropic_provider.py # Anthropic SDK (LLM only)
├── cohere_provider.py    # Cohere (embed + generate)
├── local_embed_provider.py # Self-hosted models (GGUF)
└── storage/
    ├── local.py          # Local filesystem
    └── s3.py             # S3-compatible (Phase 2)
```

Providers are configured via `config.yaml` (RAG section) and injected via FastAPI dependencies.

### Hybrid Retrieval Pipeline

RAG retrieval uses QMD-inspired hybrid search:
1. **BM25 probe** — keyword matching
2. **Vector search** — semantic similarity via configured embed provider
3. **RRF Fusion** — Reciprocal Rank Fusion to combine ranked lists
4. **Reranking** — LLM reranker (optional, configurable)
5. **Chunk selection** — best chunk per document by fused score

### Storage Abstraction

Document storage uses a `StorageProvider` interface with LocalStorageProvider (Phase 1) and S3StorageProvider (planned). This enables cloud migration without code changes.

### API Structure

```
backend/app/
├── api/v1/
│   ├── auth.py        # /auth/login, /auth/register, /auth/refresh
│   ├── documents.py   # CRUD /documents
│   ├── rag.py         # /rag/query, /rag/query/stream
│   └── users.py       # /users/me
├── core/
│   ├── security.py    # JWT, password hashing (bcrypt)
│   ├── database.py    # PostgreSQL async (SQLAlchemy 2.0 + asyncpg)
│   └── exceptions.py  # Custom HTTP exceptions
├── models/            # SQLAlchemy models
├── schemas/           # Pydantic request/response schemas
├── services/          # Business logic
│   ├── auth_service.py
│   ├── document_service.py
│   ├── embedding_service.py
│   ├── ingestion_service.py
│   ├── parsing_service.py
│   └── retrieval_service.py  # Hybrid search implementation
└── infrastructure/
    ├── chromadb_client.py  # Vector DB connection
    └── document_parser.py  # PDF, DOCX, HTML, TXT parsing
```

### Frontend (Next.js)

Frontend is internationalized with locale-based routing (`/[locale]/`) supporting EN/JP. NextAuth handles session management with the backend JWT.

## Configuration

All configuration is managed via `config.yaml` at the project root. Environment variables are interpolated using `${VAR}` syntax. Required env vars:
- `SECRET_KEY`, `JWT_SECRET` (min 32 chars)
- `DATABASE_URL` (PostgreSQL connection string)
- `OPENAI_API_KEY` (or alternative LLM provider key)

## Key Dependencies

| Component | Library |
|-----------|--------|
| Backend framework | FastAPI + uvicorn |
| Database | SQLAlchemy 2.0 + asyncpg + Alembic |
| Vector DB | ChromaDB |
| Auth | python-jose (JWT) + passlib (bcrypt) |
| Document parsing | PyMuPDF, python-docx, BeautifulSoup4 |
| LLM SDKs | openai, anthropic, cohere |
| Frontend | Next.js 14 |
