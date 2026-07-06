# LostLink

LostLink is a custody-first campus lost-property recovery MVP. Finders report items, Campus Security confirms physical handover, owners see redacted possible matches, and staff alone decide claims and release property.

The product’s safety rule is structural: **a report is not custody, a match is not ownership, and AI has no release or secret-evidence tool.**

## What is implemented

- Four-step found/lost intake with a server-generated redacted preview
- Deterministic risk classification and escalation routing
- Expiring handover QR identifiers and staff custody confirmation
- Custody-gated, rule-based matching with a three-candidate maximum
- Non-leading claim questions, private proof storage, attempt rate limits, and dispute locking
- Staff-only evidence review, claim decisions, and transactional exactly-once release
- Append-only state-transition audit records, risk flags, and retention review
- Responsive Next.js public, owner, staff, and admin experiences
- The 15 mandatory PRD safety scenarios plus API permission tests

See [PRD.md](PRD.md), [DESIGN.md](DESIGN.md), and [docs/IMPLEMENTATION_PLAN.md](docs/IMPLEMENTATION_PLAN.md) for requirements and delivery decisions.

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

Open `http://localhost:3000`. The MVP uses role headers (`X-User-Id`, `X-User-Role`) through a clearly marked demo selector; it is not production authentication.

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
