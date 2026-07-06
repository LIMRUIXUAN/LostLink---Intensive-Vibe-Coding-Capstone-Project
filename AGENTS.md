# AGENTS.md

Instructions for AI coding agents (Claude Code, Codex, Cursor, etc.) working in this repository. Humans should read `README.md` and `PRD.md` instead — this file is deliberately narrow and keeps only what an agent needs before touching code.

This file is written pre-implementation, alongside `PRD.md` v2.0. Update it as soon as real build/test commands exist — treat edits to this file as part of the same commit as the change that makes it true. Don't let it drift.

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
- Agent orchestration: LangGraph
- Frontend: React / Next.js
- DB: SQLite for local dev, Postgres for anything beyond a laptop demo
- Tool layer: MCP server, tools split by permission tier (agent / staff / admin) per §12
- Tests: Pytest (backend + agents), Jest (frontend)

## 4. Dev environment

```bash
# Backend
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt --break-system-packages   # if using the sandboxed environment
uvicorn app.main:app --reload

# Frontend
cd frontend
npm install
npm run dev
```

(Placeholder until the actual scaffold exists — update this block the moment `requirements.txt`/`package.json` are real, and delete this parenthetical.)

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
- State enum values live in exactly one place (`backend/models/states.py` or equivalent) and are imported everywhere else, including the frontend's generated types. Do not hand-copy the enum into another file — that's exactly the schema/state-model mismatch `PRD.md` v1.0 shipped with and v2.0 fixed.
- Prefer explicit, boring code over cleverness in anything touching custody state or release — this system's value proposition is auditability, not elegance.

## 7. Security

- Never commit `.env` values or real API keys — `.env.example` only, per `PRD.md` §19.3.
- All staff/admin endpoints require role-based auth checks server-side, not just UI hiding.
- Rate-limit claim-proof submission attempts (brute-force guessing is an explicit threat model item — `PRD.md` Appendix C #13).
- Any new external MCP server connection should be scoped to the minimum tool set it needs — don't wire a broad external integration into the agent-facing tool list.

## 8. Git / PR workflow

- Title format: `[lostlink] <short description>`
- Run `pytest` and `npm run lint` before opening a PR.
- If a change adds or modifies a state transition, tool permission, or redaction rule, update the corresponding section of `PRD.md` in the same PR — spec and code should not diverge.

## 9. Where to look for more detail

- Full product spec, state machine, data model, matching methodology: `PRD.md`
- Deferred/Phase 2+ scope: `PRD.md` Appendix A — don't build these into the MVP path without checking with the team first, scope creep is the documented risk (`PRD.md` §21).s