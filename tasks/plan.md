# Plan: OPIA Frontend — Copy & Adapt Chatbot Reference

## Overview

Copy `REFERENCES/chatbot` into `frontend/`, then adapt auth and chat to call OPIA backend APIs (JWT auth at `/api/v1/auth/*`, RAG at `/api/v1/rag/*`). Keep the UX/UI theme unchanged. Add document management pages.

**Priority**: Backend APIs remain unchanged for 3rd party callers.

## Architecture

### Reference Chatbot Stack (to copy & adapt)
- Next.js 16.2.0 App Router + shadcn/ui
- AI SDK + AI Gateway (remove — replace with direct backend calls)
- NextAuth v5 (replace with custom JWT auth)
- Postgres + Redis (remove — use backend DB)

### OPIA Backend APIs to Use
| Endpoint | Purpose |
|----------|---------|
| `POST /api/v1/auth/login` | Login with email/password → JWT |
| `POST /api/v1/auth/logout` | Logout |
| `GET /api/v1/auth/me` | Get current user |
| `POST /api/v1/auth/refresh` | Refresh access token |
| `POST /api/v1/rag/query` | RAG query (non-streaming) |
| `POST /api/v1/rag/query/stream` | RAG query (SSE streaming) |
| `GET /api/v1/rag/providers` | List LLM/embed providers |
| `GET /api/v1/documents` | List documents (paginated) |
| `POST /api/v1/documents` | Upload document |
| `GET /api/v1/documents/{id}` | Get document details |
| `PATCH /api/v1/documents/{id}` | Update document |
| `DELETE /api/v1/documents/{id}` | Delete document |
| `GET /api/v1/documents/{id}/download` | Download document file |
| `GET /api/v1/users/me` | Get own profile |
| `PUT /api/v1/users/me` | Update own profile |

## What to KEEP from Reference Chatbot
- OKlch design system with dark/light mode
- shadcn/ui component library
- App Router structure
- Chat UI component hierarchy (shell, messages, multimodal input)
- Sidebar with history, user nav
- Responsive layout

## What to CHANGE
1. **Auth**: Replace NextAuth → custom JWT cookie auth calling `/api/v1/auth/*`
2. **Chat**: Replace AI SDK → `/api/v1/rag/query` and `/api/v1/rag/query/stream`
3. **Documents**: New pages calling `/api/v1/documents/*`
4. **Text/branding**: "chatbot" → "OPIA", printer support content
5. **Remove**: AI Gateway, Redis, Neon dependencies

## Phases

### Phase 1: Copy & Setup
- Copy `REFERENCES/chatbot` → `frontend/`
- Install: `pnpm install`
- Verify: `pnpm dev` starts
- Update `.env.example` with OPIA backend URL

### Phase 2: Auth Layer
- Replace NextAuth with custom JWT auth in `app/(auth)/`
- `lib/api/auth.ts` — login, logout, refresh, me calls
- HTTP-only cookie for JWT storage
- Middleware to protect routes

### Phase 3: Chat → RAG
- Replace AI SDK routes with backend RAG calls
- `POST /api/v1/rag/query` (non-streaming)
- `POST /api/v1/rag/query/stream` (SSE)
- Adapt message format to match RAG response with sources

### Phase 4: Document Pages
- `app/[locale]/documents/page.tsx` — list with filters (category, language, search)
- `app/[locale]/documents/upload/page.tsx` — upload (ADMIN/EDITOR only)
- Document detail/download

### Phase 5: i18n
- Add `[locale]` route group (en, ja)
- Update messages
- Locale switcher in sidebar

### Phase 6: Polish & Verify
- Branding: "OPIA - OKI Printer AI Assistant"
- `pnpm build` succeeds

## Verification
1. `pnpm install` — no errors
2. `pnpm dev` — dev server starts
3. Login → JWT stored in cookie, redirected to chat
4. Send message → RAG response with sources displayed
5. Navigate `/documents` → paginated list loads
6. Upload document (as ADMIN) → document in list
7. Language toggle → UI text changes
8. `pnpm build` — production build passes

## Risks and Mitigations

| Risk | Impact | Mitigation |
|------|--------|------------|
| Reference uses NextAuth v5 — large refactor | High | Phase 2 is isolated; swap NextAuth for `lib/api/auth.ts` without touching UI |
| RAG SSE streaming from FastAPI may differ from AI SDK format | Medium | Task 16 handles stream parsing; adapt `data-stream-handler.tsx` if needed |
| `pnpm build` may surface TypeScript errors from reference patterns | Medium | Fix type errors in each phase, don't defer |
| shadcn/ui components may have peer dep conflicts with Next.js 16 | Low | Resolve in Phase 1 install step |

## Open Questions

- Should guest/anonymous chat be supported before login? (Currently RAG endpoints require auth — plan assumes login required)
- Should the document upload page use client-side file preview or direct POST? (Direct POST is simpler — follow FastAPI multipart form)
- Does `[locale]` routing already exist in the reference? (No — plan assumes it's not yet implemented)

## Task List

### Phase 1: Copy & Setup

- [ ] **Task 1**: Copy `REFERENCES/chatbot/` → `frontend/`, preserving file structure
- [ ] **Task 2**: Install dependencies (`pnpm install`) with no errors
- [ ] **Task 3**: Create `.env.example` with `NEXT_PUBLIC_API_URL=http://localhost:8000`
- [ ] **Task 4**: Verify `pnpm dev` starts without errors (may show runtime errors, but server should start)
- [ ] **Task 5**: Run `pnpm build` to verify compilation (expected to fail on auth/chat — that's fine)

**Checkpoint: After Phase 1** — `pnpm dev` starts, `pnpm build` compiles (runtime auth errors expected)

---

### Phase 2: Auth Layer (Replace NextAuth → JWT Cookie Auth)

- [ ] **Task 6**: Create `frontend/lib/api/auth.ts` — `login()`, `logout()`, `refresh()`, `getMe()` calling `/api/v1/auth/*`
- [ ] **Task 7**: Create `frontend/lib/api/client.ts` — base fetch wrapper with JWT cookie handling and 401 retry with refresh
- [ ] **Task 8**: Update `frontend/app/(auth)/actions.ts` — replace NextAuth `signIn()` calls with `lib/api/auth.ts` calls
- [ ] **Task 9**: Update `frontend/app/(auth)/login/page.tsx` — adapt to new auth response format and client-side routing
- [ ] **Task 10**: Create `frontend/middleware.ts` — protect routes, redirect unauthenticated users to `/login`
- [ ] **Task 11**: Update `frontend/components/chat/sidebar-user-nav.tsx` — use `getMe()` instead of NextAuth session
- [ ] **Task 12**: Remove NextAuth config — delete `auth.config.ts`, `auth.ts`, `app/(auth)/api/auth/[...nextauth]/route.ts`

**Checkpoint: After Phase 2** — Login form submits to backend, JWT stored in HTTP-only cookie, chat page protected by middleware

---

### Phase 3: Chat → RAG (Replace AI SDK → Backend RAG API)

- [ ] **Task 13**: Create `frontend/lib/api/rag.ts` — `queryRag()` and `queryRagStream()` calling `/api/v1/rag/query` and `/api/v1/rag/query/stream`
- [ ] **Task 14**: Update `frontend/app/(chat)/actions.ts` — remove AI SDK `generateText()`, wire chat actions to RAG API
- [ ] **Task 15**: Update `frontend/app/(chat)/api/chat/route.ts` — replace AI SDK route handler with `queryRag()` call
- [ ] **Task 16**: Update `frontend/app/(chat)/api/chat/[id]/stream/route.ts` — replace AI SDK stream with SSE from `/api/v1/rag/query/stream`
- [ ] **Task 17**: Update `frontend/components/chat/message.tsx` — adapt to RAG response format `{answer, sources}`, display sources
- [ ] **Task 18**: Remove AI SDK — uninstall `ai`, `@ai-sdk/provider`, `@ai-sdk/react`, `streamdown`, `resumable-stream`

**Checkpoint: After Phase 3** — Send message → RAG response appears with sources in chat UI

---

### Phase 4: Document Pages (New, built on auth foundation)

- [ ] **Task 19**: Create `frontend/app/[locale]/documents/page.tsx` — document list with category/language filters, pagination
- [ ] **Task 20**: Create `frontend/app/[locale]/documents/upload/page.tsx` — file upload form (ADMIN/EDITOR only)
- [ ] **Task 21**: Create `frontend/lib/api/documents.ts` — CRUD API client for `/api/v1/documents/*`
- [ ] **Task 22**: Update `frontend/components/chat/app-sidebar.tsx` — add "Documents" nav link
- [ ] **Task 23**: Create `frontend/components/documents/document-list.tsx` — reusable document table with filters
- [ ] **Task 24**: Create `frontend/components/documents/document-upload-form.tsx` — reusable upload form

**Checkpoint: After Phase 4** — `/documents` lists docs, ADMIN/EDITOR can upload at `/documents/upload`

---

### Phase 5: i18n (Locale Routing)

- [ ] **Task 25**: Wrap `frontend/app/` routes in `[locale]` route group (en, ja)
- [ ] **Task 26**: Create `frontend/messages/en.json` and `frontend/messages/ja.json` — UI strings
- [ ] **Task 27**: Update `frontend/middleware.ts` — detect locale from cookie/header, inject into route
- [ ] **Task 28**: Create `frontend/components/ui/locale-switcher.tsx` — en/ja toggle in sidebar
- [ ] **Task 29**: Update `frontend/app/(chat)/page.tsx` greeting and `frontend/app/(auth)/login/page.tsx` to use i18n strings

**Checkpoint: After Phase 5** — `/en/chat` and `/ja/chat` both work, locale switcher changes UI language

---

### Phase 6: Polish & Verify

- [ ] **Task 30**: Branding — update app title, sidebar brand, favicon to "OPIA - OKI Printer AI Assistant"
- [ ] **Task 31**: Cleanup — remove unused AI SDK imports, `lib/ai/`, `lib/db/` references, NextAuth artifacts
- [ ] **Task 32**: Run `pnpm build` — must succeed with zero errors
- [ ] **Task 33**: Run `pnpm check` — must pass Biome linter and TypeScript checker

**Checkpoint: After Phase 6** — `pnpm build` passes, all phases complete

---

## Dependency Graph

```
Task 1  (copy files)
Task 2  (pnpm install)     ← Task 1
Task 3  (.env.example)    ← Task 1
Task 4  (pnpm dev)        ← Task 2
Task 5  (pnpm build)      ← Task 2
   ── Checkpoint 1 ──

Task 6  (lib/api/auth.ts)           ← Task 5
Task 7  (lib/api/client.ts)          ← Task 6
Task 8  ((auth)/actions.ts update)   ← Task 7
Task 9  (login page update)          ← Task 8
Task 10 (middleware.ts)              ← Task 6
Task 11 (sidebar-user-nav update)    ← Task 6
Task 12 (remove NextAuth)            ← Task 8, 9, 10, 11
   ── Checkpoint 2 ──

Task 13 (lib/api/rag.ts)             ← Task 7
Task 14 ((chat)/actions.ts update)   ← Task 13
Task 15 (chat/route.ts update)       ← Task 13
Task 16 (chat/stream route update)   ← Task 13
Task 17 (message.tsx update)         ← Task 14
Task 18 (remove AI SDK)              ← Task 14, 15, 16, 17
   ── Checkpoint 3 ──

Task 19 (documents page)             ← Task 7
Task 20 (documents upload page)      ← Task 7
Task 21 (lib/api/documents.ts)      ← Task 7
Task 22 (app-sidebar nav update)    ← Task 21
Task 23 (document-list component)    ← Task 19
Task 24 (document-upload-form)       ← Task 20
   ── Checkpoint 4 ──

Task 25 ([locale] route group)      ← Task 5
Task 26 (messages en/ja json)       ← Task 25
Task 27 (middleware locale)         ← Task 25
Task 28 (locale-switcher component) ← Task 26
Task 29 (i18n string usage)         ← Task 26, 28
   ── Checkpoint 5 ──

Task 30 (branding)                  ← Task 12, 18
Task 31 (cleanup)                   ← Task 12, 18
Task 32 (pnpm build)               ← Task 31
Task 33 (pnpm check)               ← Task 32
   ── Final Checkpoint ──
```

---

**Plan created**: 2026-04-17
**Status**: Tasks Defined — Ready for Implementation
