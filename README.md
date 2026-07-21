# LostLink

LostLink is a custody-first campus lost-property recovery MVP. Finders report items, Campus Security confirms physical handover, owners see redacted possible matches, and staff alone decide claims and release property.

The product’s safety rule is structural: **a report is not custody, a match is not ownership, and AI has no release or secret-evidence tool.**

## What is implemented

- Taxonomy-governed found/lost intake with 27 reviewed categories, canonical IDs, and safe routing
- Deterministic risk classification and escalation routing
- Expiring handover QR identifiers and staff custody confirmation
- Custody-gated, rule-based matching with a three-candidate maximum
- Non-leading claim questions, private proof storage, attempt rate limits, and dispute locking
- OIDC-ready institutional sessions with server-side staff/admin group mapping; no browser-selected roles or trusted role headers
- Encrypted, staff-only image evidence upload/stream/delete APIs with retention metadata and audit entries
- Append-only state-transition audit records, risk flags, and retention review
- Responsive Next.js public, owner, staff, and admin experiences, including a report-bound safe-match route and functional claim-proof contract
- Consent-gated, redacted external-message proof of concept with idempotency and staff-only pre-custody leads
- Lens threshold-abstention and sanitized research-result contracts; neither is a live visual-search/research integration yet
- Fifteen safety-evaluation scenarios plus API permission tests

See [PRD.md](PRD.md), [DESIGN.md](DESIGN.md), [docs/IMPLEMENTATION_PLAN.md](docs/IMPLEMENTATION_PLAN.md), and [docs/WORKFLOW_ALIGNMENT_AUDIT.md](docs/WORKFLOW_ALIGNMENT_AUDIT.md) for requirements, honest implementation status, and the remaining delivery work.

## Run locally

### Backend

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

The API and OpenAPI documentation are available at `http://localhost:8000` and `http://localhost:8000/docs`.

### Frontend

```bash
cd frontend
npm install
copy .env.example .env.local  # Windows; use cp on macOS/Linux
npm run dev
```

Open `http://localhost:3000`. LostLink redirects to institutional OIDC sign-in when the school application registration is configured. There is no browser role selector and the API ignores `X-User-*` headers; test mode is explicitly isolated to the backend test suite.

## Verify

```bash
cd backend
pytest
pytest tests/eval_suite/

cd ../frontend
npm test
npm run lint
npm run build
```

Never use real student identity data, payment-card data, secrets, or production API keys in the demo dataset.

For a live deployment, set `LOSTLINK_ENV=production`, a PostgreSQL `LOSTLINK_DATABASE_URL`, the OIDC values, group IDs, and S3/KMS evidence settings from `backend/.env.example`. Production startup rejects SQLite and local evidence storage.
