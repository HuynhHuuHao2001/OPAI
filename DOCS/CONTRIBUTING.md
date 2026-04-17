<!-- AUTO-GENERATED from package.json, .env.example, and requirements.txt -->
# Contributing to OPIA

## Development Setup

### Prerequisites

- Python 3.10+
- PostgreSQL 15+ (or Docker)
- Node.js 18+ (for frontend)
- pnpm (for frontend, or use npm)

### Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Linux/Mac
# or
.\venv\Scripts\activate   # Windows

# Install dependencies
pip install -r requirements.txt

# Copy environment file
cp ../.env.example .env
# Edit .env with your API keys and secrets

# Run database migrations
alembic upgrade head

# Start development server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Frontend Setup

```bash
cd frontend

# Install dependencies
npm install
# or pnpm install

# Copy environment file
cp .env.example .env
# Edit .env with your AUTH_SECRET and API URLs

# Start development server
npm run dev
```

## Available Commands

### Backend

| Command | Description |
|---------|-------------|
| `uvicorn app.main:app --reload` | Start dev server with hot reload |
| `python -m pytest tests/` | Run test suite |
| `alembic upgrade head` | Run database migrations |
| `python -m ruff check .` | Run linter |
| `python -m mypy app/` | Run type checker |

### Frontend

| Command | Description |
|---------|-------------|
| `pnpm run dev` | Start Next.js dev server with Turbopack |
| `pnpm run build` | Production build (runs db migrate, then next build) |
| `pnpm run start` | Start production server |
| `pnpm run check` | Run Biome linter and type checker (ultracite) |
| `pnpm run fix` | Auto-fix linting issues |
| `pnpm test` | Run Playwright E2E tests (requires dev server) |
| `pnpm run db:generate` | Generate Drizzle ORM migrations |
| `pnpm run db:migrate` | Run Drizzle database migrations |
| `pnpm run db:studio` | Open Drizzle Studio (DB browser) |
| `pnpm run db:push` | Push schema to database |
| `pnpm run db:pull` | Pull schema from database |
| `pnpm run db:check` | Check database schema consistency |

## Testing

### Backend
```bash
python -m pytest tests/ -v
python -m pytest tests/ --cov=app
```

### Frontend
```bash
npm test  # Requires dev server running
```

## Environment Variables

### Backend (.env)

| Variable | Required | Description | Example |
|----------|----------|-------------|---------|
| `SECRET_KEY` | Yes | Application secret (min 32 chars) | `your-secret-key-min-256-bits` |
| `JWT_SECRET` | Yes | JWT signing secret (min 32 chars) | `your-jwt-secret-min-256-bits` |
| `DATABASE_URL` | Yes | PostgreSQL connection string | `postgresql+asyncpg://user:pass@localhost:5432/opia` |
| `OPENAI_API_KEY` | Yes* | OpenAI API key for LLM | `sk-...` |
| `ANTHROPIC_API_KEY` | No | Anthropic API key | `sk-ant-...` |
| `COHERE_API_KEY` | No | Cohere API key | `...` |

*Required based on configured RAG provider

### Frontend (.env)

| Variable | Required | Description | Example |
|----------|----------|-------------|---------|
| `NEXT_PUBLIC_API_URL` | Yes | OPIA backend FastAPI URL | `http://localhost:8000` |
| `NEXT_PUBLIC_APP_URL` | Yes | Frontend URL (for CORS) | `http://localhost:3000` |

## Testing

### Backend
```bash
# Run all tests with verbose output
python -m pytest tests/ -v

# Run with coverage
python -m pytest tests/ --cov=app --cov-report=term-missing

# Run specific test file
python -m pytest tests/test_auth.py -v

# Run tests matching a pattern
python -m pytest tests/ -k "auth" -v
```

### Frontend
```bash
pnpm test  # Requires dev server running
```

## Code Style

- **Backend**: Follow PEP 8, use type hints
  ```bash
  python -m ruff check app/     # Lint
  python -m ruff check app/ --fix  # Auto-fix
  python -m mypy app/           # Type check
  ```
- **Frontend**: Use Biome via ultracite
  ```bash
  pnpm run check   # Lint and type check
  pnpm run fix     # Auto-fix linting issues
  ```

## Pre-commit Hooks

Before committing:
1. Run `pnpm run build` — ensure production build succeeds
2. Run `pnpm run check` — ensure linter and type checker pass

<!-- AUTO-GENERATED END -->