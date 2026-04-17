<!-- AUTO-GENERATED from package.json and .env.example -->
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
| `npm run dev` | Start Next.js dev server with Turbopack |
| `npm run build` | Production build with type checking |
| `npm run start` | Start production server |
| `npm run check` | Run Biome linter and type checker |
| `npm run fix` | Auto-fix linting issues |
| `npm test` | Run Playwright E2E tests |
| `npm run db:migrate` | Run database migrations (if using local DB) |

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

### Frontend (.env)

| Variable | Required | Description |
|----------|----------|-------------|
| `AUTH_SECRET` | Yes | NextAuth session secret (min 32 chars) |
| `NEXTAUTH_URL` | Yes | Public URL for NextAuth |
| `NEXT_PUBLIC_API_URL` | Yes | OPIA backend API URL |

## Code Style

- Backend: Follow PEP 8, use type hints, run `ruff check .`
- Frontend: Biome handles linting, run `npm run check`

<!-- AUTO-GENERATED END -->