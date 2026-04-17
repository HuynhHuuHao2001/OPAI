# Frontend Migration Task List — OPIA → Reference Repo Structure

## Task Status Legend
- [ ] Not started
- [ ] In progress
- [x] Completed
- [ ] Blocked

## Phase 1: Foundation Setup

- [x] **Task 1.1**: Initialize App Router Structure
  - Scope: S
  - Dependencies: None
  - Deliverable: `app/layout.tsx`, `(chat)/layout.tsx`, `(auth)/layout.tsx`, pages deleted

- [x] **Task 1.2**: Setup NextAuth v5
  - Scope: M
  - Dependencies: Task 1.1
  - Deliverable: NextAuth config with JWT, credentials provider, role in session

- [x] **Task 1.3**: Setup shadcn/ui Components
  - Scope: M
  - Dependencies: Task 1.1
  - Deliverable: button, input, tooltip components

### Checkpoint: Foundation
- [x] App Router compiles
- [x] NextAuth config created
- [x] UI components with OPIA theme

---

## Phase 2: Chat Interface

- [x] **Task 2.1**: Migrate Chat Page
  - Scope: M
  - Dependencies: Task 1.2, Task 1.3
  - Deliverable: Chat home with greeting, message list, streaming

- [ ] **Task 2.2**: Integrate AI SDK with RAG Backend
  - Scope: M
  - Dependencies: Task 2.1
  - Deliverable: AI SDK calls existing `/api/v1/rag/query`, model selector

- [x] **Task 2.3**: Migrate Login Page
  - Scope: S
  - Dependencies: Task 1.2
  - Deliverable: Login page with NextAuth signIn

### Checkpoint: Chat Interface
- [x] Chat page displays messages
- [x] Auth protected routes
- [ ] Model selector functional (deferred - UI only)

---

## Phase 3: Document Management

- [x] **Task 3.1**: Migrate Documents Page
  - Scope: M
  - Dependencies: Task 1.2, Task 1.3
  - Deliverable: `/documents` with list, pagination, filters

- [ ] **Task 3.2**: Create API Proxy Routes
  - Scope: S
  - Dependencies: Task 3.1
  - Deliverable: Proxies to backend RAG and Documents APIs

### Checkpoint: Document Management
- [x] Document list with pagination
- [ ] RBAC enforced (upload hidden for viewer) - deferred
- [ ] API proxies working

---

## Phase 4: Polish

- [ ] **Task 4.1**: Preserve i18n
  - Scope: S
  - Dependencies: Task 2.1
  - Deliverable: EN/JP with language switcher in sidebar

- [ ] **Task 4.2**: Sidebar & Navigation
  - Scope: M
  - Dependencies: Task 2.1, Task 3.1
  - Deliverable: Collapsible sidebar with history, user menu

### Checkpoint: Polish
- [ ] i18n EN/JP working
- [ ] Responsive at all breakpoints
- [ ] Ready for production

---

## Progress Summary

| Phase | Tasks | Status |
|-------|-------|--------|
| Foundation | 1.1-1.3 | ✅ 3/3 |
| Chat | 2.1-2.3 | ✅ 2/3 |
| Documents | 3.1-3.2 | ✅ 1/2 |
| Polish | 4.1-4.2 | ⏳ 0/2 |

**Overall: 6/10 tasks completed (60%)**
