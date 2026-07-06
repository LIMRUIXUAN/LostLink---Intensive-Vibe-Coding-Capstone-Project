# LostLink MVP implementation plan

This plan turns `PRD.md` v2.0 and `DESIGN.md` into a buildable capstone MVP. When they disagree, the PRD and the safety invariants in `AGENTS.md` take priority.

## Scope boundary

The MVP includes found/lost intake, deterministic risk classification and redaction, custody QR records, staff custody confirmation, custody-gated matching, non-leading claims, staff approval/rejection/release, escalation routing, retention flags, role checks, audit logs, and the core public/staff UI.

Phase 2 features remain deliberately out of the execution path: honors/profile cosmetics, geospatial broadcasts, social-media outreach, ML matching, multi-campus support, and automated disposal.

## Architecture

- **Backend:** FastAPI with a small SQLite repository layer. Transactions own all state transitions and append audit records atomically.
- **Agent workflow:** deterministic LangGraph-compatible role modules. User text is passed as data, and the graph only receives agent-tier tools.
- **Permission boundary:** separate `agent_tools.py`, `staff_tools.py`, and `admin_tools.py` registries. Release, custody confirmation, and secret evidence access exist only on staff/admin surfaces.
- **Frontend:** Next.js App Router with explicit public/staff component boundaries, canonical state labels, semantic design tokens, and API-backed workflows.
- **Verification:** Pytest unit/API tests, the 15 mandatory safety scenarios, frontend Jest tests, lint, type-check, and production build.

## Delivery slices

1. **Foundation and domain model**
   - One canonical custody enum and legal transition map.
   - SQLite schema separating redacted listings, private evidence hashes, claims, proof attempts, and append-only audit logs.
   - Mock-role server authorization and safe error envelope.

2. **Safe intake and custody**
   - Found/lost endpoints, risk classification, escalation interception, deterministic redaction, QR identifiers and expiry.
   - Staff-only physical custody confirmation and storage assignment with atomic audit writes.

3. **Matching and claims**
   - Category-gated, auditable score using location, time, public keyword overlap, and an internal identifier check.
   - A single custody-eligible candidate query, a maximum of three candidates, generic non-leading proof questions, proof attempt rate limits, and second-claim dispute locking.

4. **Human-controlled decision and release**
   - Staff-only evidence view, approve/reject, and exactly-once release under a write transaction.
   - Retention review, risk flags, audit browsing/export, and no agent registration path to consequential tools.

5. **Product interface**
   - Landing, found/lost forms, report receipt and tracking, matches, claim proof/status, emergency directory, escalation result, and mock role selector.
   - Staff overview, pending handovers, custody confirmation, inventory, claims, release, escalations, retention, and audit.
   - Responsive tokens, keyboard/focus behavior, English/Bahasa-ready copy, and canonical custody language.

6. **Acceptance gate**
   - Run all 15 PRD evaluation scenarios.
   - Run backend suite, frontend Jest/lint/build, and browser smoke checks at mobile and desktop widths.
   - Update `AGENTS.md` and `README.md` with commands that were actually verified.

## Definition of done

- No raw intake object reaches a public response or public component.
- Only the centralized candidate query can surface matches, and it excludes pre-custody/terminal-ineligible records.
- Agent tool names exclude custody confirmation, secret evidence, approval, and release.
- Concurrent release attempts produce one success and one explicit conflict, with one release audit entry.
- Every state transition writes actor, role, timestamp, previous/new state, action, and metadata.
- The mandatory safety suite is green, as are frontend lint/test/build checks.

