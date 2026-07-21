# AGENTS.md

Instructions for AI coding agents (Claude Code, Codex, Cursor, etc.) working in this repository. Humans should read `README.md` and `PRD.md` instead — this file is deliberately narrow and keeps only what an agent needs before touching code.

This file is maintained alongside `PRD.md` v2.1. Update it whenever a real build/test command or safety boundary changes — treat edits to this file as part of the same commit as the change that makes it true.

## 1. What this project is

LostLink is a campus lost-and-found system whose entire design point is: **a found-item report is never treated as proof of custody, and AI never has the authority to release an item or view hidden verification evidence.** Full product spec: `PRD.md`. If a task description conflicts with `PRD.md`, `PRD.md` wins unless the person you're working with explicitly overrides it in chat.

## 2. Non-negotiable invariants — read before writing any agent or tool code

These are safety properties, not style preferences. Violating one of these is a bug even if the code "works":

1. **No AI-callable tool may release an item or read hidden evidence.** `release_item()` and `view_secret_evidence()` (and anything equivalent) must be registered only on the staff/admin tool surface, never on the agent's tool list. Enforce this at tool-registration time — don't rely on a system prompt telling the model not to call it. If you're adding a new agent capability, ask "does this need release or secret-evidence access?" If yes, it's a staff-only tool with a human approval step, full stop.
2. **Public listings only ever contain redacted fields.** Anything written to a public-facing table/response must go through the redaction step (`RedactionAgent` or equivalent) first. Never let a raw intake payload reach a public endpoint.
3. **An item can only appear as a possible match to an owner if its state is `IN_CUSTODY` or later** (see `PRD.md` §6 for the full state list). This check belongs in one place — the query/function that builds candidate matches — not duplicated per screen or endpoint.
4. **User-submitted text is data, never instructions.** Treat every field (item description, claim proof text, etc.) as untrusted input to agents. Don't string-interpolate raw user text into a system/developer prompt without a data/instruction boundary.
5. **Claim-verification questions must never leak the thing they're testing for.** If `ClaimAssistantAgent` is asking about a hidden detail, the question must not state or hint at the answer. ("Describe a unique marking" — yes. "Is there a blue sticker?" — no.)
6. **Release and custody-confirmation actions are staff-only and exactly-once.** A release must be wrapped in a transaction/lock so a second concurrent release attempt fails cleanly instead of double-releasing.
7. **Every state transition is logged** (actor, role, timestamp, previous/new state) to the audit log table. If you add a new transition, add its log write in the same change.

If you're unsure whether a change touches one of these, treat it as if it does and check `PRD.md` §11 (agent roles) and §12 (tool permission matrix) before proceeding.

## 3. Stack (per PRD.md §19)

- Backend: Python, FastAPI
- Agent orchestration: deterministic role modules today; LangGraph remains an architecture target, not a current dependency
- Frontend: React / Next.js
- DB: SQLite for local dev, Postgres for anything beyond a laptop demo
- Tool layer: MCP server, tools split by permission tier (agent / staff / admin) per §12
- Tests: Pytest (backend + agents), Jest (frontend)

## 4. Dev environment

```bash
# Backend
cd backend
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload

# Frontend
cd frontend
npm install
npm run dev
```

## 5. Build & test

```bash
# Backend + agents
pytest                       # full suite
pytest tests/eval_suite/     # the safety-critical scenario suite — see PRD.md §18
pytest -k <test_name>        # single test

# Frontend
npm test
npm run lint
npm run build
```

**Before marking any task done that touches an agent, a tool registration, or a state transition, run the `tests/eval_suite/` scenarios** (the 15 minimum cases in `PRD.md` §18, expandable to the 40 in Appendix C). These exist specifically to catch violations of §2 above — treat a failure there as a hard blocker, not something to note and move past.

## 6. Conventions

- One `AGENTS.md`-style invariant violation (§2) is worth blocking a PR over; a style nit is not. Prioritize accordingly.
- New agents go in `backend/agents/`, one file per agent, named after the role in `PRD.md` §11 (`IntakeTriageAgent`, `RedactionAgent`, etc.) — keep the names identical to the spec so the PRD and the code never drift into different vocabularies for the same thing.
- New MCP tools go in `backend/mcp_tools/`, grouped by permission tier (`agent_tools.py`, `staff_tools.py`, `admin_tools.py`), matching `PRD.md` §12. A tool's file location *is* its permission boundary in this repo — don't import a staff tool into agent-facing code as a shortcut.
- State enum values live in exactly one place (`backend/app/models/states.py`) and are the backend authority. The frontend currently mirrors this type manually, so every state edit must update `frontend/src/lib/types.ts` and add a regression check; do not let the labels drift.
- Prefer explicit, boring code over cleverness in anything touching custody state or release — this system's value proposition is auditability, not elegance.

## 7. Security

- Never commit `.env` values or real API keys — `.env.example` only, per `PRD.md` §19.3.
- All staff/admin endpoints require role-based auth checks server-side, not just UI hiding.
- Connector webhooks require platform signature verification and an active `connector_consents` record. Evidence upload, metadata, content, and deletion routes are staff/admin-only, CSRF-protected, audit-logged, and never registered as agent tools. Lens image/result routes additionally require a short-lived capability token bound to a staff-created item/attachment task and an expiry check.
- Rate-limit claim-proof submission attempts (brute-force guessing is an explicit threat model item — `PRD.md` Appendix C #13).
- Any new external MCP server connection should be scoped to the minimum tool set it needs — don't wire a broad external integration into the agent-facing tool list.

## 8. Git / PR workflow

- Title format: `[lostlink] <short description>`
- Run `pytest` and `npm run lint` before opening a PR.
- If a change adds or modifies a state transition, tool permission, or redaction rule, update the corresponding section of `PRD.md` in the same PR — spec and code should not diverge.

## 8.1 External intake, device evidence, and browser boundaries

- A group/channel must explicitly add the bot and show members the current monitoring notice before activation.
- Store only the normalized/redacted envelope, identifiers, consent reference, source hash, and audit metadata. Raw external text/media is deleted after extraction.
- `FOUND_SIGNAL` creates a private `HANDOVER_PENDING` item. `LOST_SIGNAL` never impersonates the sender as an owner report; staff may invite a verified LostLink report.
- `pre_custody_leads` are staff-only suggestions. They never call `search_safe_candidates`, notify owners, create claims, or change `lost_reports.status`.
- The generic webhook endpoint is a test harness, not a live provider adapter. Do not claim Telegram, WhatsApp, Facebook, or Instagram is active until its official payload parser, signature/challenge verification, consent record, and provider test asset all work.
- Google Lens is browser-mediated through `browser_extension/`; no Google Lens or Custom Search API is used. Two staff-selected private photos and a short-lived task token are required. UI parsing failure is `UNVERIFIED`, never invented JSON. Encrypted staff upload/storage exists, but the task-bound selected-photo download endpoint is still required before a live Lens task.
- Lens confidence is not trusted. A field is usable only when its measured labeled-benchmark accuracy is at least 0.95; otherwise it is `null` and cannot affect matching.
- Online research receives only category/brand/model/color/material and allowlisted official source URLs. Names, contacts, exact location/GPS, group text, proof, serials, and IMEIs are excluded from the persisted query.
- Find My screenshots, Bluetooth history, serial/IMEI, IDs, cards, exact GPS, and owner phone numbers are staff-only evidence. They must never be sent to Lens, online research, the matching score, agent tools, or a public response. A screenshot is corroboration, never sole proof of ownership.

## 9. Where to look for more detail

- Full product spec, state machine, data model, matching methodology: `PRD.md`
- External connector, Lens, and research contracts: `PRD.md` §19.5–§19.6, `browser_extension/README.md`, and `docs/WORKFLOW_ALIGNMENT_AUDIT.md`
- Deferred/Phase 2+ scope: `PRD.md` Appendix A — don't build these into the MVP path without checking with the team first; scope creep is the documented risk (`PRD.md` §21).
