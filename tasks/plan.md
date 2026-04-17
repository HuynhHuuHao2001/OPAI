# Plan: OPIA Frontend Migration from Reference Chatbot

## Overview

Replace current frontend with a copy of the reference chatbot repo, adapted to use OPIA backend APIs. **Priority: Backend APIs remain unchanged for 3rd party callers.**

## Architecture Analysis

### Reference Chatbot Stack
- Next.js 16.2.0 App Router
- Vercel AI SDK + AI Gateway
- Neon Serverless Postgres (chat history)
- Redis (stream resumption)
- NextAuth v5
- shadcn/ui + Radix UI

### OPIA Backend APIs (to preserve)
| Endpoint | Purpose |
|----------|---------|
| `POST /api/v1/auth/login` | Login with email/password |
| `POST /api/v1/auth/logout` | Logout |
| `GET /api/v1/auth/me` | Get current user |
| `POST /api/v1/rag/query` | RAG query for printer support |
| `GET /api/v1/documents` | List documents |
| `POST /api/v1/documents` | Upload document |
| `DELETE /api/v1/documents/{id}` | Delete document |

## Migration Strategy

**Key Decision**: Adapt reference frontend to call OPIA APIs instead of its native backend.

### What to KEEP from Reference
- UI/UX patterns and styling
- Component structure
- Responsive design
- Accessibility patterns
- App Router structure

### What to MODIFY in Reference
1. **Auth**: Replace NextAuth DB queries → call `/api/v1/auth/*`
2. **Chat**: Replace AI SDK streaming → call `/api/v1/rag/query`
3. **Documents**: Replace DB queries → call `/api/v1/documents/*`
4. **Text**: "Chatbot" → "OPIA", printer-related content
5. **Remove**: Vercel-specific features (AI Gateway, Redis, etc.)

## Task List

### Phase 1: Setup & Copy

- [ ] **Task 1.1**: Backup and copy reference chatbot
  - Backup current `frontend/` if needed
  - Copy `REFERENCES/chatbot` to new `frontend/`
  - Install dependencies with pnpm
  - Verify dev server runs

### Phase 2: Auth Integration

- [ ] **Task 2.1**: Replace NextAuth to use OPIA backend
  - Modify `app/(auth)/auth.ts` to call `/api/v1/auth/login`
  - Update session to handle OPIA user roles (admin/editor/viewer/guest)
  - Test login/logout flow

### Phase 3: RAG Chat Integration

- [ ] **Task 3.1**: Replace AI SDK with RAG API
  - Create `lib/api/rag.ts` to call `/api/v1/rag/query`
  - Adapt chat UI to use RAG responses
  - Handle streaming responses

- [ ] **Task 3.2**: Update chat UI text
  - Change "Chatbot" → "OPIA"
  - Update greeting for printer support
  - Update suggestions for printer issues

### Phase 4: Documents Integration

- [ ] **Task 4.1**: Replace document queries with OPIA API
  - Create `lib/api/documents.ts` to call `/api/v1/documents/*`
  - Update document list UI
  - Add upload component (or mark as deferred)

### Phase 5: Polish

- [ ] **Task 5.1**: Update metadata and branding
  - Change app title to "OPIA - OKI Printer AI Assistant"
  - Update favicon if needed
  - Update meta descriptions

- [ ] **Task 5.2**: Verify end-to-end flow
  - Login → Chat → RAG query → Response
  - Documents list, delete

### Phase 6: Cleanup (if needed)

- [ ] **Task 6.1**: Remove unused reference features
  - Remove Vercel-specific dependencies
  - Remove Neon/Redis integrations
  - Clean up unused components

## Files to Modify

### Auth
```
app/(auth)/auth.ts                    # Replace DB queries with OPIA API
app/(auth)/login/page.tsx            # Update text
```

### Chat
```
app/(chat)/actions.ts               # Replace with RAG API calls
components/chat/greeting.tsx         # Update text for printer
components/chat/messages.tsx        # Adapt to RAG response format
```

### Documents
```
app/(chat)/api/document/route.ts     # Proxy to OPIA Documents API
```

### Config
```
lib/api/rag.ts                      # New: RAG API client
lib/api/documents.ts                # New: Documents API client
.env.example                        # Update for OPIA backend URL
```

## Verification

1. `pnpm dev` starts without errors
2. Login page loads and authenticates via `/api/v1/auth/*`
3. Chat sends to `/api/v1/rag/query` and displays response
4. Documents page loads from `/api/v1/documents`
5. Build passes: `pnpm build`

## Risks & Mitigations

| Risk | Mitigation |
|------|------------|
| Reference uses complex Vercel features | Remove unused deps; keep core UI |
| OPIA API format differs from expected | Adapt response handling |
| Auth session format differs | Map OPIA user to NextAuth session |

## Open Questions

1. Should we keep chat history (reference uses Postgres)?
2. Should we implement document upload UI or defer?
3. Do we need to support guest users like reference?

---

**Plan created**: 2026-04-17
**Status**: Ready for review
