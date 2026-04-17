# OKI Printer AI Assistant — Product Specification

## 1. Objective & Vision

**Tên hệ thống:** OKI Printer AI Assistant (OPIA)

**Mục tiêu:** Cung cấp hệ thống AI hỗ trợ tra cứu lỗi và bảo trì máy in cho OKI, kết hợp:
- **RAG-powered Troubleshooting**: Người dùng (kỹ thuật viên nội bộ & khách hàng) tra lỗi máy in → nhận hướng dẫn sửa chi tiết từ tài liệu kỹ thuật
- **Document Management**: Quản lý tài liệu kỹ thuật (manual, troubleshooting guide) với phân quyền người dùng
- **Printer Resource Alerts**: (Phase 2) API giám sát tài nguyên máy in → cảnh báo lỗi

**Target Users:**
- **Internal**: OKI maintenance technicians, support engineers
- **External**: Customers using OKI printer products

**Ngôn ngữ:** English + Japanese (i18n)

**Môi trường:** On-premise (hiện tại), Cloud-ready architecture

---

## 2. Core Features

### 2.1 RAG Troubleshooting System

#### 2.1.1 Document Ingestion Pipeline
- **Input**: Tài liệu kỹ thuật (PDF, HTML, DOCX, TXT, Markdown)
- **Processing**:
  1. Parse document → extract text + metadata (title, section, page)
  2. Chunk text (configurable chunk size: default 512 tokens, overlap 64)
  3. Generate embeddings using configured model
  4. Store in Vector DB with metadata filter support
- **Supported Formats**: PDF, HTML, DOCX, TXT, MD
- **Batch Ingestion**: API endpoint for bulk processing

#### 2.1.2 Query Interface
- **AI Chat Frontend**: Web UI cho demo và testing
  - Input: câu hỏi tự nhiên (EN/JP)
  - Output: câu trả lời + references (source documents, page numbers)
  - Streaming response support
- **RAG API**: REST API cho 3rd-party integration
  - Single question → answer + sources
  - Conversation history support (session-based)

#### 2.1.3 Hybrid Retrieval Pipeline (QMD-inspired)
Based on QMD architecture patterns with hybrid search:
1. **BM25 probe** — Fast keyword matching, clear match detection
2. **Vector search** — Semantic similarity using configured embedding model
3. **RRF Fusion** — Reciprocal Rank Fusion to combine ranked lists
4. **Reranking** — LLM reranker scores top chunks (optional, configurable)
5. **Chunk selection** — Best chunk per document selected by fused score

#### 2.1.4 Provider Abstraction Architecture

Inspired by QMD's pluggable provider pattern:

```
┌─────────────────────────────────────────────────────────────┐
│                      Provider Interface                       │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────┐ │
│  │   OpenAI    │  │  Anthropic  │  │  Azure OpenAI       │ │
│  │    SDK      │  │    SDK      │  │  (OpenAI-compatible)│ │
│  └─────────────┘  └─────────────┘  └─────────────────────┘ │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                    LLM Provider Abstraction                   │
│  interface LLMProvider {                                     │
│    embed(text: str, options?) -> EmbeddingResult           │
│    generate(prompt: str, options?) -> GenerateResult         │
│    rerank(query: str, docs: Doc[]) -> RerankResult         │
│  }                                                          │
└─────────────────────────────────────────────────────────────┘
```

**Supported LLM Providers:**
| Provider | SDK | API Compatible |
|----------|-----|----------------|
| OpenAI | `openai` | ✅ |
| Anthropic | `anthropic` | ✅ (via messages API) |
| Azure OpenAI | `openai` + `api_base` | ✅ |
| Cohere | `cohere` | ✅ |
| Local (Ollama) | `openai` (compatible) | ✅ |
| Local (llama.cpp) | `llama-cpp-python` | ❌ (separate interface) |

**Supported Embedding Providers:**
| Provider | Notes |
|----------|-------|
| `local` | Self-hosted model (multilingual-e5-small, GGUF via llama-cpp) |
| `openai` | text-embedding-3-small, text-embedding-3 |
| `cohere` | embed-multilingual-v3 (recommended for EN/JP) |
| `jina` | jina-embeddings-v3 (from QMD reference) |

#### 2.1.5 RAG Configuration (config.yaml)
```yaml
rag:
  embedding_model:
    provider: "cohere"  # "local", "openai", "cohere", "jina"
    model: "embed-multilingual-v3"
    dimension: 1024
    api_key: "${COHERE_API_KEY}"  # Not required for local
    local_path: "./models/multilingual-e5-small"  # For local provider
  chunking:
    chunk_size: 512
    chunk_overlap: 64
  retrieval:
    hybrid_search: true        # BM25 + vector (QMD pattern)
    rrf_k: 60                  # RRF k parameter
    top_k: 10                  # Retrieved chunks before rerank
    final_k: 5                 # Final chunks after rerank
    similarity_threshold: 0.7
  generation:
    provider: "openai"        # "openai", "anthropic", "azure", "cohere"
    model: "gpt-4o-mini"
    api_key: "${OPENAI_API_KEY}"
    api_base: "https://api.openai.com/v1"  # For Azure/custom endpoints
    temperature: 0.3
    max_tokens: 2048
```

### 2.2 Document Management System

#### 2.2.1 Document CRUD
| Operation | Endpoint | Description |
|-----------|----------|-------------|
| Upload | `POST /api/v1/documents` | Upload document with metadata |
| List | `GET /api/v1/documents` | List documents (paginated, filterable) |
| Get | `GET /api/v1/documents/{id}` | Get document metadata |
| Update | `PUT /api/v1/documents/{id}` | Update metadata |
| Delete | `DELETE /api/v1/documents/{id}` | Soft delete (mark as deleted, remove from vector store) |

#### 2.2.2 Document Metadata
```json
{
  "id": "uuid",
  "title": "string",
  "description": "string",
  "category": "troubleshooting|manual|spec|guide",
  "printer_models": ["model-a", "model-b"],
  "language": "en|ja",
  "file_type": "pdf|html|docx|txt|md",
  "file_size": 12345,
  "content_hash": "sha256:abc123...",
  "storage_path": "/storage/documents/xxx.pdf",
  "created_at": "ISO8601",
  "updated_at": "ISO8601",
  "created_by": "user_id",
  "status": "active|deleted|processing"
}
```

#### 2.2.3 Storage Abstraction Layer

Following QMD's content-addressable storage pattern with abstraction for future cloud migration:

```python
# Pattern: Storage Provider Interface
class StorageProvider(ABC):
    @abstractmethod
    async def upload(self, content: bytes, path: str) -> str:
        """Upload file, return storage path/URL"""
        pass

    @abstractmethod
    async def download(self, path: str) -> bytes:
        """Download file by path/URL"""
        pass

    @abstractmethod
    async def delete(self, path: str) -> None:
        """Delete file"""
        pass

    @abstractmethod
    def exists(self, path: str) -> bool:
        """Check if file exists"""
        pass

# Implementations:
class LocalStorageProvider(StorageProvider):
    """Local filesystem storage (Phase 1)"""
    base_path: Path

class S3StorageProvider(StorageProvider):
    """S3-compatible storage (Phase 2+)"""
    bucket: str
    client: boto3.Client
```

**Phase 1:** LocalStorageProvider
**Phase 2 (planned):** S3StorageProvider with same interface

#### 2.2.4 Role-Based Access Control (RBAC)

**Roles:**
| Role | Description | Permissions |
|------|-------------|-------------|
| `admin` | System administrator | All operations |
| `editor` | Technical writer | Upload, update, delete own documents |
| `viewer` | Regular user | Read-only access |
| `guest` | External customer | Read-only, limited documents |

**Permission Matrix:**
| Resource | admin | editor | viewer | guest |
|----------|-------|--------|--------|-------|
| Documents:Read | ✓ | ✓ | ✓ | ✓ (own org) |
| Documents:Write | ✓ | ✓ (own) | ✗ | ✗ |
| Documents:Delete | ✓ | ✗ | ✗ | ✗ |
| Users:Manage | ✓ | ✗ | ✗ | ✗ |
| Settings:Manage | ✓ | ✗ | ✗ | ✗ |

**Organization-based isolation:** Guests can only access documents tagged for their organization.

### 2.3 User Management

#### 2.3.1 User Model
```json
{
  "id": "uuid",
  "email": "string",
  "name": "string",
  "role": "admin|editor|viewer|guest",
  "organization": "string",
  "language_preference": "en|ja",
  "created_at": "ISO8601",
  "last_login": "ISO8601",
  "is_active": true
}
```

#### 2.3.2 Authentication
- **Method**: JWT tokens with refresh token rotation
- **Session**: 24h access token, 7d refresh token
- **Password**: Hashed with bcrypt (cost factor 12)

#### 2.3.3 API Endpoints
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/auth/register` | Register new user (admin only for admin/editor) |
| POST | `/api/v1/auth/login` | Login, returns JWT |
| POST | `/api/v1/auth/refresh` | Refresh access token |
| POST | `/api/v1/auth/logout` | Invalidate refresh token |
| GET | `/api/v1/users/me` | Get current user profile |
| PUT | `/api/v1/users/me` | Update own profile |

### 2.4 Printer Resource Alert API (Phase 2 — Deferred)

**Notes:** Deferred. When resumed, will define:
- SNMP/MQTT polling for printer status
- Webhook notification system
- Alert rules engine

---

## 3. Technical Architecture

### 3.1 System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        Frontend (Next.js)                        │
│                     AI Chat + Document UI                        │
└─────────────────────────────────────────────────────────────────┘
                                  │
                                  ▼
┌─────────────────────────────────────────────────────────────────┐
│                      Backend (FastAPI + Python)                  │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────────────┐ │
│  │   Auth   │  │ Document │  │   RAG    │  │    Alert API     │ │
│  │  Module  │  │  Module  │  │  Module  │  │   (Phase 2)     │ │
│  └──────────┘  └──────────┘  └──────────┘  └──────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
         │                   │                    │
         ▼                   ▼                    ▼
┌──────────────────┐ ┌──────────────────┐ ┌─────────────────────┐
│   PostgreSQL      │ │    ChromaDB      │ │   Storage Provider  │
│  (Users, Docs     │ │  (Vector Store)  │ │  (Local → S3)      │
│   Metadata)       │ │                  │ │                     │
└──────────────────┘ └──────────────────┘ └─────────────────────┘
```

### 3.2 Tech Stack

| Component | Technology | Rationale |
|-----------|------------|-----------|
| Backend | Python 3.11+ / FastAPI | Strong AI ecosystem, async performance |
| Database | PostgreSQL 15+ | Structured data, ACID compliance |
| Vector DB | ChromaDB | Simple, embedded, good for demo |
| Embedding | Configurable (local/Cohere/OpenAI) | Multi-provider support |
| LLM | OpenAI SDK + Anthropic SDK | Dual SDK support for flexibility |
| Frontend | Next.js 14 + React | i18n support, streaming UI |
| Auth | JWT (PyJWT) | Stateless, industry standard |
| Document Parse | PyMuPDF (PDF), python-docx, BeautifulSoup | Multi-format support |
| Storage | Abstracted (LocalStorage → S3) | Migration-ready |

### 3.3 Provider Interface Architecture (QMD-inspired)

```
backend/app/
├── providers/
│   ├── __init__.py
│   ├── base.py              # Abstract base classes
│   │   ├── llm_provider.py  # LLMProvider ABC
│   │   ├── embed_provider.py # EmbedProvider ABC
│   │   └── storage_provider.py # StorageProvider ABC
│   ├── openai_provider.py   # OpenAI + compatible
│   ├── anthropic_provider.py # Anthropic SDK
│   ├── cohere_provider.py   # Cohere (embed + generate)
│   ├── local_embed_provider.py # Self-hosted (GGUF/local)
│   └── storage/
│       ├── local.py         # Local filesystem
│       └── s3.py            # S3-compatible (Phase 2)
├── services/
│   ├── embedding_service.py  # Uses EmbedProvider
│   ├── llm_service.py        # Uses LLMProvider
│   ├── rerank_service.py     # Optional reranking
│   └── retrieval_service.py   # Hybrid search (BM25 + vector)
```

### 3.4 Directory Structure

```
C:\FDAI\
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                 # FastAPI application entry
│   │   ├── config.py               # Configuration loader
│   │   ├── dependencies.py         # Dependency injection
│   │   ├── api/
│   │   │   ├── __init__.py
│   │   │   ├── v1/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── router.py       # API v1 routes
│   │   │   │   ├── auth.py         # Auth endpoints
│   │   │   │   ├── documents.py    # Document CRUD
│   │   │   │   ├── rag.py          # RAG query endpoints
│   │   │   │   └── users.py        # User management
│   │   │   └── health.py           # Health check
│   │   ├── core/
│   │   │   ├── __init__.py
│   │   │   ├── security.py         # JWT, password hashing
│   │   │   ├── database.py         # PostgreSQL connection
│   │   │   └── exceptions.py       # Custom exceptions
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   ├── user.py
│   │   │   ├── document.py
│   │   │   └── conversation.py
│   │   ├── schemas/
│   │   │   ├── __init__.py
│   │   │   ├── user.py
│   │   │   ├── document.py
│   │   │   └── rag.py
│   │   ├── services/
│   │   │   ├── __init__.py
│   │   │   ├── auth_service.py
│   │   │   ├── document_service.py
│   │   │   ├── rag_service.py     # Main RAG orchestration
│   │   │   └── retrieval_service.py # Hybrid search
│   │   ├── providers/
│   │   │   ├── __init__.py
│   │   │   ├── base.py            # Abstract interfaces
│   │   │   ├── openai_provider.py  # OpenAI SDK
│   │   │   ├── anthropic_provider.py # Anthropic SDK
│   │   │   ├── cohere_provider.py  # Cohere (embed + generate)
│   │   │   ├── local_embed_provider.py # Self-hosted
│   │   │   └── storage/
│   │   │       ├── __init__.py
│   │   │       ├── base.py
│   │   │       ├── local.py        # Local filesystem
│   │   │       └── s3.py           # S3 (Phase 2)
│   │   └── infrastructure/
│   │       ├── __init__.py
│   │       ├── chromadb_client.py  # ChromaDB connection
│   │       └── document_parser.py  # Multi-format parser
│   ├── tests/
│   │   ├── __init__.py
│   │   ├── conftest.py
│   │   ├── test_auth.py
│   │   ├── test_documents.py
│   │   └── test_rag.py
│   ├── config.yaml                 # Main configuration
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── app/
│   │   ├── [locale]/               # i18n routing (en, ja)
│   │   │   ├── page.tsx           # AI Chat page
│   │   │   ├── documents/
│   │   │   │   └── page.tsx       # Document list
│   │   │   └── layout.tsx
│   │   ├── api/
│   │   │   └── [...nextauth].ts   # Auth API routes
│   │   ├── components/
│   │   │   ├── ChatInterface.tsx
│   │   │   ├── DocumentUploader.tsx
│   │   │   └── ui/
│   │   └── lib/
│   │       ├── api.ts
│   │       └── i18n.ts
│   ├── public/
│   ├── next.config.js
│   ├── package.json
│   └── Dockerfile
├── storage/
│   ├── documents/                  # Local document storage
│   └── chromadb/                   # ChromaDB persist directory
├── models/                        # Local embedding models
│   └── multilingual-e5-small/
├── config.yaml                    # Root configuration
├── docker-compose.yml
└── README.md
```

---

## 4. API Contracts

### 4.1 Authentication

#### POST /api/v1/auth/login
**Request:**
```json
{
  "email": "user@example.com",
  "password": "string"
}
```
**Response 200:**
```json
{
  "access_token": "eyJ...",
  "refresh_token": "eyJ...",
  "token_type": "Bearer",
  "expires_in": 86400
}
```

### 4.2 Documents

#### POST /api/v1/documents
**Headers:** `Authorization: Bearer <token>`
**Request:** `multipart/form-data`
- `file`: binary
- `title`: string
- `description`: string
- `category`: "troubleshooting|manual|spec|guide"
- `printer_models`: string[] (optional)
- `language`: "en|ja"

**Response 201:**
```json
{
  "id": "uuid",
  "title": "string",
  "status": "processing",
  "message": "Document uploaded, processing started"
}
```

#### GET /api/v1/documents
**Query Params:** `page=1&limit=20&category=&language=&search=`
**Response 200:**
```json
{
  "items": [...],
  "total": 100,
  "page": 1,
  "limit": 20,
  "pages": 5
}
```

### 4.3 RAG Query

#### POST /api/v1/rag/query
**Headers:** `Authorization: Bearer <token>`
**Request:**
```json
{
  "question": "How to fix paper jam error on C824?",
  "language": "en",
  "session_id": "uuid",
  "use_rerank": true
}
```
**Response 200:**
```json
{
  "answer": "To fix paper jam on C824...",
  "sources": [
    {
      "document_id": "uuid",
      "title": "C824 Service Manual",
      "page": 42,
      "chunk_id": "chunk-xxx",
      "relevance_score": 0.95,
      "excerpt": "Paper jam can be caused by..."
    }
  ],
  "session_id": "uuid",
  "provider": "openai",
  "model": "gpt-4o-mini"
}
```

#### POST /api/v1/rag/query/stream
Same as above but with Server-Sent Events (SSE) for streaming response.

#### GET /api/v1/rag/providers
Returns available LLM and embedding providers:
```json
{
  "llm_providers": ["openai", "anthropic", "azure", "cohere"],
  "embed_providers": ["local", "openai", "cohere", "jina"],
  "current": {
    "llm": "openai",
    "embed": "cohere"
  }
}
```

---

## 5. Code Style

### 5.1 Python Backend (FastAPI)

**Style Guide:** Google Python Style Guide + PEP 484 (type hints)

```python
# Example: Provider abstraction (QMD-inspired pattern)
from abc import ABC, abstractmethod
from typing import Protocol, runtime_checkable

@runtime_checkable
class LLMProvider(Protocol):
    """LLM provider interface - all providers must implement this"""

    async def embed(self, text: str, **options) -> list[float]:
        """Generate embedding for text"""
        ...

    async def generate(
        self,
        prompt: str,
        **options
    ) -> str:
        """Generate text from prompt"""
        ...

    async def rerank(
        self,
        query: str,
        documents: list[str],
        **options
    ) -> list[tuple[int, float]]:
        """Rerank documents for query, return (index, score) pairs"""
        ...


class OpenAIProvider:
    """OpenAI implementation of LLMProvider"""

    def __init__(
        self,
        api_key: str,
        model: str = "gpt-4o-mini",
        api_base: str | None = None,
    ):
        from openai import AsyncOpenAI
        self.client = AsyncOpenAI(api_key=api_key, base_url=api_base)
        self.model = model

    async def embed(self, text: str, **options) -> list[float]:
        response = await self.client.embeddings.create(
            model="text-embedding-3-small",
            input=text
        )
        return response.data[0].embedding

    async def generate(self, prompt: str, **options) -> str:
        response = await self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            **options
        )
        return response.choices[0].message.content


class AnthropicProvider:
    """Anthropic implementation using Anthropic SDK"""

    def __init__(self, api_key: str, model: str = "claude-3-5-sonnet-20241022"):
        from anthropic import AsyncAnthropic
        self.client = AsyncAnthropic(api_key=api_key)
        self.model = model

    async def embed(self, text: str, **options) -> list[float]:
        # Anthropic doesn't have embeddings - use fallback
        raise NotImplementedError("Anthropic does not provide embeddings")

    async def generate(self, prompt: str, **options) -> str:
        response = await self.client.messages.create(
            model=self.model,
            max_tokens=options.get("max_tokens", 2048),
            messages=[{"role": "user", "content": prompt}]
        )
        return response.content[0].text
```

**Key Conventions:**
- All functions must have type hints and docstrings
- Use `pydantic` for request/response validation
- Dependency injection for providers (LLM, Embedding, Storage)
- Async endpoints where possible
- Structured logging (JSON format for production)

### 5.2 Frontend (Next.js/React)

**Style:** TypeScript strict mode, ESLint + Prettier

---

## 6. Testing Strategy

### 6.1 Backend Tests

| Test Type | Scope | Tools |
|-----------|-------|-------|
| Unit | Providers, services | pytest, pytest-asyncio |
| Integration | API endpoints, DB | pytest, TestClient |
| Provider | Each LLM/Embed provider | pytest with mocked API |

**Test Structure:**
```
backend/tests/
├── conftest.py
├── unit/
│   ├── test_providers/
│   │   ├── test_openai_provider.py
│   │   ├── test_anthropic_provider.py
│   │   └── test_local_embed_provider.py
│   ├── test_rag_pipeline.py
│   └── test_retrieval.py
├── integration/
│   ├── test_auth.py
│   ├── test_documents.py
│   └── test_rag.py
```

### 6.2 Frontend Tests

| Test Type | Scope | Tools |
|-----------|-------|-------|
| Unit | Components, hooks | Vitest, React Testing Library |
| E2E | Critical flows | Playwright |

---

## 7. Boundaries & Constraints

### 7.1 In Scope (Phase 1)

- ✅ RAG system với document ingestion & query
- ✅ Document Management (CRUD)
- ✅ User Authentication & RBAC
- ✅ AI Chat frontend (EN/JP)
- ✅ REST API cho 3rd-party integration
- ✅ **Multi-provider LLM** (OpenAI SDK + Anthropic SDK)
- ✅ **Multi-provider Embedding** (local/Cohere/OpenAI)
- ✅ **Hybrid Retrieval** (BM25 + vector + RRF)
- ✅ **Storage abstraction** (ready for S3 migration)
- ✅ Docker Compose deployment preparation

### 7.2 Out of Scope (Phase 1)

- ❌ Printer Resource Alert API (Phase 2)
- ❌ Document versioning
- ❌ Real-time collaboration
- ❌ Mobile app
- ❌ SSO integration (LDAP, SAML)
- ❌ Multi-tenancy (multiple OKI subsidiaries)

### 7.3 Security Notes (Pre-production)

- JWT secret must be environment variable, minimum 256-bit
- File upload: validate MIME type, size limit 50MB
- SQL injection: use ORM (SQLAlchemy) parameterized queries
- XSS: sanitize user input in frontend
- CORS: restrict to known origins in production
- Rate limiting: 100 req/min per user, 1000 req/min per org
- API keys: never log, store in env vars only

---

## 8. Configuration Schema (config.yaml)

```yaml
# Root: C:\FDAI\config.yaml
app:
  name: "OPIA"
  version: "1.0.0"
  host: "0.0.0.0"
  port: 8000
  debug: false
  secret_key: "${SECRET_KEY}"

database:
  url: "postgresql://user:pass@localhost:5432/opia"
  pool_size: 10
  max_overflow: 20

chromadb:
  persist_directory: "./storage/chromadb"
  collection_name: "documents"

storage:
  provider: "local"           # "local", "s3" (Phase 2)
  local:
    documents_path: "./storage/documents"
  s3:                          # Phase 2
    bucket: "opia-documents"
    region: "ap-northeast-1"
    # credentials from env: AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY

rag:
  embedding_model:
    provider: "cohere"         # "local", "openai", "cohere", "jina"
    model: "embed-multilingual-v3"
    dimension: 1024
    api_key: "${COHERE_API_KEY}"
    # For local provider:
    local_path: "./models/multilingual-e5-small"
    # For openai:
    # model: "text-embedding-3"
    # api_key: "${OPENAI_API_KEY}"
  chunking:
    chunk_size: 512
    chunk_overlap: 64
  retrieval:
    hybrid_search: true         # BM25 + vector
    rrf_k: 60                   # RRF fusion parameter
    top_k: 10                   # Chunks before rerank
    final_k: 5                  # Chunks after rerank
    similarity_threshold: 0.7
  generation:
    provider: "openai"          # "openai", "anthropic", "azure", "cohere"
    model: "gpt-4o-mini"       # Model per provider
    api_key: "${OPENAI_API_KEY}"
    api_base: "https://api.openai.com/v1"  # Custom endpoint (Azure, local)
    # For anthropic:
    # provider: "anthropic"
    # model: "claude-3-5-sonnet-20241022"
    # api_key: "${ANTHROPIC_API_KEY}"
    temperature: 0.3
    max_tokens: 2048

auth:
  jwt_secret: "${JWT_SECRET}"
  jwt_algorithm: "HS256"
  access_token_expire_minutes: 1440
  refresh_token_expire_days: 7
  password_bcrypt_rounds: 12

i18n:
  default_locale: "en"
  supported_locales: ["en", "ja"]

logging:
  level: "INFO"
  format: "json"
```

---

## 9. Acceptance Criteria

### 9.1 RAG System
- [ ] Upload 1 PDF (50+ pages) → processed and indexed in < 60s
- [ ] Query "paper jam C824" → returns answer with source references in < 5s
- [ ] Query in Japanese → returns Japanese answer
- [ ] Streaming response works for long answers
- [ ] Conversation history maintains context across 5+ turns
- [ ] Switch embedding provider via config → works without code change
- [ ] Switch LLM provider via config → works without code change
- [ ] Hybrid search (BM25 + vector) returns better results than vector alone

### 9.2 Document Management
- [ ] Upload document → appears in list immediately
- [ ] Delete document → removed from vector search results
- [ ] Filter by category/language works correctly
- [ ] Pagination works for >100 documents

### 9.3 Authentication & RBAC
- [ ] Login → JWT returned, subsequent requests authenticated
- [ ] Invalid token → 401 response
- [ ] Viewer cannot upload documents → 403 response
- [ ] Guest can only see own org documents → filtered results

### 9.4 Provider Abstraction
- [ ] OpenAI provider: generate + embed works
- [ ] Anthropic provider: generate works
- [ ] Cohere provider: embed works
- [ ] Local provider: embed works (self-hosted model)

### 9.5 i18n
- [ ] Frontend switches between EN/JP without reload
- [ ] API accepts `Accept-Language` header and responds appropriately

---

## 10. Reference Architecture (QMD Patterns Adopted)

This spec is inspired by [QMD]( REFERENCES/qmd) architecture with these key adoptions:

| QMD Pattern | OPIA Adoption |
|-------------|---------------|
| Pluggable LLM interface | `LLMProvider` abstract class + implementations |
| Hybrid search (BM25 + vector + RRF) | Implemented in retrieval service |
| Content-addressable storage | Storage abstraction layer |
| Provider URI scheme | Config-driven provider selection |
| Session management with abort | For streaming responses |

---

*Document Version: 1.1*
*Last Updated: 2026-04-17*
*Status: Draft — Pending User Approval*
