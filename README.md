# MarketForge AI

**Autonomous Multi-Agent Marketing Platform** built with **CrewAI**, **FastAPI**, **React + TypeScript**, **Tailwind CSS v4**, and **SQLAlchemy (SQLite)**.

MarketForge AI coordinates three specialized AI agents — a **Marketing Strategist**, a **Marketing Copywriter**, and an **SEO Reviewer** — inside a stateful **CrewAI Flow** with duration-aware content calendars, a bounded SEO revision loop with best-draft retention, background execution, real-time Server-Sent Events (SSE), sequential agent execution logs, editable Markdown deliverables, a read-only live Kanban task board, JWT authentication, and **Stripe Checkout** usage-based token billing.

---

## Multi-Agent Workflow Architecture

```text
User Campaign Brief (including exact campaign duration, e.g. 30 days)
        |
        v
Marketing Strategist  (strategy.md + content_calendar.md covering Day 1..N)
        |
        v
Marketing Copywriter  (Instagram, Facebook, Google Ads, Product Desc, Emails)
        |
        v
SEO Reviewer          (Deterministic keyword + readability + heuristic quality audit)
        |
        v
Quality Evaluation (CrewAI @router)
        |
        +--- needs_revision (up to MAX_REVISION_ATTEMPTS) ---> Copywriter ---> SEO Reviewer
        |                                                       (keeps highest-scoring draft)
        +--- approved (or max revisions reached) -------------> Render 8 Markdown Files & Finalize
                                                                         |
                                                                         v
                                                                 Studio Desk Workspace
```

### Generated Campaign Deliverables (8 Markdown Files)
Every completed campaign creates editable Markdown files mapped to the exact requested duration:
- `strategy.md` — positioning, audience segments, objectives, phased rollout, channel allocation, messaging pillars, SEO keywords
- `content_calendar.md` — complete Day 1–N schedule with strictly phase-aligned rows linked to each deliverable file
- `instagram_captions.md` — duration-scaled captions mapped to scheduled Instagram days
- `facebook_ads.md` — ad copy variations mapped to scheduled Facebook days
- `google_ads.md` — responsive search ad sets sanitized to remove emojis/hashtags and enforce `<= 30` char headlines / `<= 90` char descriptions
- `product_description.md` — structured SEO-aware product page copy with brand voice notes
- `marketing_emails.md` — lifecycle email sequence mapped to scheduled Email days
- `seo_audit.md` — full audit report grounded in deterministic keyword/readability scoring

> **Transparency Notice**
> - SEO quality scores are **internally calculated content-quality heuristics** (keyword coverage, heading/opening placement, Flesch Reading Ease, CTA presence, and structure) — **not** live search engine ranking measurements.
> - Token counts and estimated costs in `UsageLedger` are recorded **only when reported by the LLM provider**. Missing values remain `NULL` and display as `—` rather than fabricated numbers.

---

## Project Structure

```text
Marketforge-AI/
├── .env.example
├── .gitignore
├── docker-compose.yml
├── start.sh                         # Starts backend + frontend (unsets stale shell exports & frees :8000)
├── README.md
├── backend/
│   ├── .env                         # Backend environment configuration (local Ollama, Stripe, Resend, JWT)
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── app/
│   │   ├── main.py                  # FastAPI entry point & route registration
│   │   ├── core/
│   │   │   ├── config.py            # Pydantic settings (LLM, Stripe, JWT, Resend/SMTP, CrewAI controls)
│   │   │   ├── database.py          # SQLAlchemy ORM engine (SQLite w/ FK enforcement)
│   │   │   ├── security.py          # bcrypt hashing, JWT access tokens, hashed reset tokens
│   │   │   ├── llm.py               # Extensible CrewAI LLM factory (Ollama, OpenAI, Gemini) & usage helpers
│   │   │   └── logging.py           # Structured logging, noisy 3P suppression, & ?token= redaction filter
│   │   ├── models/
│   │   │   └── entities.py          # 9 ORM tables w/ UTCDateTime decorator (Users, PasswordResetTokens, Campaigns, Tasks, CampaignFiles, SEOReports, ChatMessages, UsageLedger, BillingTransactions)
│   │   ├── schemas/
│   │   │   ├── auth.py              # Auth request/response schemas
│   │   │   ├── campaign.py          # Campaign, Task, File, SEO, Chat, Usage, & Billing schemas
│   │   │   └── crew_outputs.py      # Pydantic structured outputs for all 3 CrewAI agents (+ phases & calendar)
│   │   ├── agents/
│   │   │   ├── strategist.py        # Agent 1: Senior Marketing Strategist
│   │   │   ├── copywriter.py        # Agent 2: Professional Marketing Copywriter
│   │   │   ├── seo_reviewer.py      # Agent 3: SEO and Content Quality Specialist
│   │   │   └── tools.py             # Deterministic keyword, readability, & heuristic SEO tools
│   │   ├── tasks/
│   │   │   └── marketing_tasks.py   # Duration-aware, brief-grounded CrewAI Task builders
│   │   ├── crews/
│   │   │   ├── calendar.py          # Duration parser, phase anchoring, Day 1..N calendar normalizer & renderer
│   │   │   ├── crew.py              # CrewAI sequential runners, Google Ads sanitizer, & Markdown renderers
│   │   │   └── flow.py              # Stateful CrewAI Flow w/ bounded revision cycle & best-draft retention
│   │   ├── services/
│   │   │   ├── auth_service.py      # Registration, login, password reset logic
│   │   │   ├── email_service.py     # Resend / SMTP delivery (+ dev preview fallback)
│   │   │   ├── billing_service.py   # Token balance (200k/200k free), Stripe Checkout packs, idempotent verification
│   │   │   ├── campaign_service.py  # CRUD, file registry, Kanban tasks, SEO serialization
│   │   │   ├── execution_service.py # Background thread runner, step-by-step agent logs, & SSE broker
│   │   │   ├── chat_service.py      # Backend chat service (Revision Notes UI currently runs in read-only log mode)
│   │   │   ├── usage_service.py     # UsageLedger recording & summary aggregation
│   │   │   └── pdf_service.py       # Editorial-themed ReportLab PDF campaign export
│   │   └── api/
│   │       ├── deps.py              # JWT auth dependencies & IP sliding-window rate limiter
│   │       └── routes/
│   │           ├── auth.py          # /api/auth/*
│   │           ├── billing.py       # /api/billing/* (balance, checkout, verify, webhook)
│   │           ├── campaigns.py     # /api/campaigns/* (+ generate, status, stream, tasks, files, seo-report, chat, export)
│   │           ├── files.py         # /api/files/*
│   │           ├── usage.py         # /api/usage
│   │           └── health.py        # /api/health, /api/settings/llm
│   └── tests/
│       ├── conftest.py
│       ├── test_auth.py
│       ├── test_billing.py
│       ├── test_campaigns.py
│       ├── test_chat.py
│       ├── test_seo_tools.py
│       └── test_workflow.py
└── frontend/
    ├── .env                         # VITE_API_URL=http://localhost:8000/api
    ├── Dockerfile
    ├── index.html
    ├── package.json
    ├── vite.config.ts
    └── src/
        ├── App.tsx
        ├── main.tsx
        ├── index.css                # Tailwind v4 editorial Paper (light) / Charcoal (dark) tokens + vermilion accent
        ├── types/index.ts
        ├── lib/
        │   ├── api.ts               # Axios client (JWT interceptor, URL normalization, typed endpoints, SSE helper)
        │   └── utils.ts             # UTC→local date parsing, formatting, status badges, error extraction
        ├── contexts/
        │   ├── AuthContext.tsx
        │   ├── ThemeContext.tsx
        │   └── ToastContext.tsx
        ├── components/
        │   ├── BrandMark.tsx        # Custom geometric monogram logo
        │   ├── Layout.tsx           # Editorial sidebar rail (6 main views + live token reserve meter)
        │   ├── ProtectedRoute.tsx
        │   ├── CampaignForm.tsx
        │   ├── FileRegistry.tsx     # Campaign Markdown file browser (create, edit, save, delete)
        │   ├── MarkdownEditor.tsx   # Live split Markdown editor & preview
        │   ├── KanbanBoard.tsx      # Read-only live workflow task board
        │   ├── SEODashboard.tsx     # Recharts keyword & revision history charts + heuristic disclaimer
        │   └── ChatPanel.tsx        # Read-only sequential agent execution log (grouped by Run #)
        └── pages/
            ├── Landing.tsx          # Editorial landing page w/ interactive tabbed Studio Specimen
            ├── Login.tsx / Register.tsx / ForgotPassword.tsx / ResetPassword.tsx
            ├── Dashboard.tsx        # Overview metrics & recent campaigns
            ├── Campaigns.tsx        # Campaign list & actions
            ├── NewCampaign.tsx      # Campaign brief intake form
            ├── Workspace.tsx        # Studio Desk (Deliverables, Revision Notes, Task Board, SEO Audit)
            ├── SEOAnalytics.tsx     # Cross-campaign audit analytics & pass comparison
            ├── UsageBilling.tsx     # Input/output token balances, Stripe packs, & paid purchase history
            └── Settings.tsx         # Profile & Appearance (Paper/Charcoal theme)
```

---

## Navigation & UI Design

MarketForge AI uses an editorial **Paper (light) / Charcoal (dark)** palette with a vermilion accent (`Newsreader` serif headings, `DM Sans` UI text, `IBM Plex Mono` data labels).

Main sidebar views:
1. **Overview** — campaign count, Markdown file count, average quality score, and recent campaigns
2. **Campaigns** — manage briefs, status, and launch new campaigns
3. **Studio Desk** — active campaign workspace with four tabs:
   - **Deliverables**: editable Markdown file registry with live preview
   - **Revision Notes**: read-only sequential agent execution log grouped by run (start, completion, revision loop, best-draft retention, and errors)
   - **Task Board**: read-only Kanban board synced live via SSE
   - **SEO Audit**: heuristic score, keyword coverage bar chart, readability trend, issues, and recommendations
4. **SEO Audits** — cross-campaign audit comparison and approval rate
5. **Usage & Billing** — input/output token balance (`200,000` input / `200,000` output free allowance), Stripe Checkout top-up packs (`Starter` 300k/300k `$9`, `Growth` 1M/1M `$24`, `Studio` 3M/3M `$59`), and completed purchase history (hidden when only pending checkouts exist)
6. **Settings** — profile management and theme switcher

---

## Quickstart (Local Development)

### 1. Configure Environment Variables

- **Backend** (`backend/.env` — copy from `.env.example` if setting up fresh):
  ```env
  DATABASE_URL=sqlite:///./marketforge.db
  JWT_SECRET_KEY=<generate-a-long-random-secret>

  # Local Ollama (active setup)
  LLM_PROVIDER=ollama
  LLM_FALLBACK_PROVIDERS=[]
  OLLAMA_BASE_URL=http://localhost:11434
  OLLAMA_MODEL=qwen3:8b

  # Optional future fallback providers (not required for Ollama-only)
  # OPENAI_API_KEY=...
  # GEMINI_API_KEY=...

  # Token allowance & Stripe Checkout billing
  FREE_INPUT_TOKENS=200000
  FREE_OUTPUT_TOKENS=200000
  STRIPE_SECRET_KEY=sk_test_...
  STRIPE_PUBLISHABLE_KEY=pk_test_...
  STRIPE_WEBHOOK_SECRET=

  # CrewAI workflow controls
  MAX_REVISION_ATTEMPTS=3
  SEO_APPROVAL_THRESHOLD=75

  # Email (Resend or SMTP for password resets)
  RESEND_API_KEY=
  EMAIL_FROM=MarketForge AI <onboarding@resend.dev>
  ```
- **Frontend** (`frontend/.env`):
  ```env
  VITE_API_URL=http://localhost:8000/api
  ```

> Never commit `.env` files or expose API keys to the frontend. Ensure Ollama is running locally (`ollama list` should include `qwen3:8b`).

### 2. Run Both Servers Together (Recommended)

From the repository root:

```bash
./start.sh
```

`start.sh` clears stale shell environment overrides (so `backend/.env` is always the single source of truth), frees port `8000` if needed, starts FastAPI on `http://localhost:8000` (OpenAPI docs: `http://localhost:8000/docs`), and starts Vite on `http://localhost:5173`.

### 3. Or Run Manually in Two Terminals

Backend (Python 3.11+):
```bash
cd backend
source venv/bin/activate
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Frontend:
```bash
cd frontend
npm run dev
```

---

## Running with Docker Compose

```bash
cp .env.example backend/.env
# Configure JWT_SECRET_KEY and your LLM provider (and optional Stripe keys) in backend/.env
docker compose up --build
```

- Frontend: `http://localhost:3000`
- Backend API: `http://localhost:8000/docs`

---

## Testing & Verification

### Backend (`pytest`)

```bash
cd backend
HOME=/tmp ./venv/bin/pytest -v
```

Currently **16 passed** across `test_auth.py`, `test_billing.py`, `test_campaigns.py`, `test_chat.py`, `test_seo_tools.py`, and `test_workflow.py` — covering:
- Registration, login, JWT auth, password reset, and strict per-user data isolation
- Token balance deduction (`200k`/`200k` free allowance), `402` gate, and idempotent Stripe Checkout verification
- LLM provider fallback chain selection
- Duration parsing, phase anchoring, and Day 1–N calendar normalization
- Google Ads emoji/hashtag stripping and character-limit trimming
- Bounded CrewAI Flow revision loop and monotonic best-draft retention
- Deterministic SEO & Flesch readability scoring
- Access-log `?token=` redaction filter

### Frontend (TypeScript + Production Build)

```bash
cd frontend
npm run build
```

---

## REST API Overview

| Group | Endpoints |
| :--- | :--- |
| **Auth** | `POST /api/auth/register`, `POST /api/auth/login`, `POST /api/auth/logout`, `GET /api/auth/me`, `PUT /api/auth/me`, `POST /api/auth/forgot-password`, `POST /api/auth/reset-password` |
| **Campaigns** | `POST /api/campaigns`, `GET /api/campaigns`, `GET /api/campaigns/{id}`, `PUT /api/campaigns/{id}`, `DELETE /api/campaigns/{id}` |
| **Execution** | `POST /api/campaigns/{id}/generate`, `GET /api/campaigns/{id}/status`, `GET /api/campaigns/{id}/stream` (SSE), `GET /api/campaigns/{id}/tasks`, `POST /api/campaigns/{id}/tasks`, `PUT /api/tasks/{task_id}` |
| **Files** | `GET /api/campaigns/{id}/files`, `POST /api/campaigns/{id}/files`, `GET /api/files`, `GET /api/files/{file_id}`, `PUT /api/files/{file_id}`, `DELETE /api/files/{file_id}` |
| **SEO & Logs** | `GET /api/campaigns/{id}/seo-report`, `GET /api/seo-reports`, `GET /api/campaigns/{id}/chat`, `POST /api/campaigns/{id}/chat` |
| **Exports** | `GET /api/campaigns/{id}/export/pdf`, `GET /api/campaigns/{id}/export/zip` |
| **Billing & Usage** | `GET /api/usage`, `GET /api/billing/balance`, `POST /api/billing/checkout`, `GET /api/billing/verify`, `POST /api/billing/webhook` |
| **System** | `GET /api/health`, `GET /api/settings/llm` |

---

## Implementation Status

- [x] **Phase 1**: Clean architecture, Python 3.11 venv, dependencies, consolidated `backend/.env` + `frontend/.env`
- [x] **Phase 2**: CrewAI Strategist, Copywriter, SEO Reviewer, deterministic SEO/readability tools, duration-aware Day 1–N calendar, Google Ads sanitization, stateful Flow with bounded revision loop & best-draft retention
- [x] **Phase 3**: FastAPI backend, SQLite + SQLAlchemy ORM (9 tables w/ UTC timestamps), background execution, SSE streaming, editorial PDF & ZIP exports, access-log token redaction
- [x] **Phase 4**: Editorial React + TypeScript + Tailwind v4 SaaS UI (Landing, Overview, Campaigns, Studio Desk w/ Deliverables, Revision Notes sequential agent log, live read-only Kanban Board, SEO Audits, Usage & Billing, Settings)
- [x] **Phase 5**: JWT authentication, bcrypt hashing, hashed password reset tokens, strict user-level data isolation, rate limiting
- [x] **Phase 6 (Billing)**: Real token allowance (`200k` in / `200k` out free) + Stripe Checkout top-up packs with idempotent verification
- [x] **Phase 7**: Automated backend pytest suite (`16/16` passing), clean frontend TypeScript/Vite production build, Dockerfiles, `docker-compose.yml`, updated README
- [ ] **Future Enhancements**: Interactive Revision Notes chat (with expanded Ollama `num_ctx` & real token metering), brand voice profiles, live web research tools, RAG over uploaded brand docs, and E2E Playwright tests
