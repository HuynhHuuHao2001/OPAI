# Task List: OPIA Frontend from Chatbot Reference

## Task Status Legend
- [x] Not started
- [ ] In progress
- [ ] Completed
- [ ] Blocked

---

## Phase 1: Copy & Setup

- [ ] **Task 1.1**: Copy chatbot reference to frontend
  - Copy `REFERENCES/chatbot/*` → `frontend/`
  - Run `pnpm install`
  - Verify `pnpm dev` starts
  - Update `.env.example` for backend URL

---

## Phase 2: Auth Layer

- [ ] **Task 2.1**: Replace NextAuth with custom JWT auth
  - Create `lib/api/auth.ts` — login, logout, refresh, me calls to `/api/v1/auth/*`
  - Create `lib/api/client.ts` — base API client with JWT cookie handling
  - Update `app/(auth)/auth.ts` and `app/(auth)/actions.ts`
  - Add route protection middleware

---

## Phase 3: Chat → RAG

- [ ] **Task 3.1**: Replace AI SDK with RAG API calls
  - Create `lib/api/rag.ts` — calls to `/api/v1/rag/query` and `/api/v1/rag/query/stream`
  - Update `app/(chat)/actions.ts` — replace AI SDK with RAG calls
  - Adapt SSE streaming handler for FastAPI SSE format

- [ ] **Task 3.2**: Adapt chat UI for RAG response format
  - Update message display for RAG answer + sources
  - Show source documents with relevance scores
  - Update `components/chat/greeting.tsx` — printer support greeting

---

## Phase 4: Document Pages

- [ ] **Task 4.1**: Document list page
  - Create `app/[locale]/documents/page.tsx`
  - Paginated list with filters (category, language, search)
  - Call `GET /api/v1/documents`

- [ ] **Task 4.2**: Document upload page
  - Create `app/[locale]/documents/upload/page.tsx`
  - ADMIN/EDITOR role required — hide for VIEWER/GUEST
  - Call `POST /api/v1/documents` with multipart

- [ ] **Task 4.3**: Document detail & download
  - Document metadata display
  - Download via `GET /api/v1/documents/{id}/download`

---

## Phase 5: i18n

- [ ] **Task 5.1**: Add locale routing
  - Add `[locale]` route group (en, ja)
  - Create `app/[locale]/layout.tsx`
  - Messages files for EN/JP

---

## Phase 6: Polish

- [ ] **Task 6.1**: Branding update
  - Title: "OPIA - OKI Printer AI Assistant"
  - Update favicon, metadata
  - Update text: "chatbot" → "OPIA"

- [ ] **Task 6.2**: Build verification
  - `pnpm build` succeeds
  - Playwright E2E test passes

---

## Progress Summary

| Phase | Tasks | Done |
|-------|-------|------|
| 1. Copy & Setup | 1.1 | 0/1 |
| 2. Auth Layer | 2.1 | 0/1 |
| 3. Chat → RAG | 3.1–3.2 | 0/2 |
| 4. Document Pages | 4.1–4.3 | 0/3 |
| 5. i18n | 5.1 | 0/1 |
| 6. Polish | 6.1–6.2 | 0/2 |

**Overall: 0/10 tasks completed (0%)**
