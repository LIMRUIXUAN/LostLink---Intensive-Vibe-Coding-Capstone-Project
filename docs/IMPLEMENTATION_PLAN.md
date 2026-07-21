# LostLink implementation plan

This plan turns `PRD.md` v2.2 and `DESIGN.md` into a buildable capstone MVP. When they disagree, the PRD and the safety invariants in `AGENTS.md` take priority. For an honest inventory of working code and gaps, read `docs/WORKFLOW_ALIGNMENT_AUDIT.md` first.

## Scope boundary

The current build includes taxonomy-governed found/lost intake, deterministic risk classification and redaction, custody QR records, staff custody confirmation, custody-gated matching, non-leading claims, staff approval/rejection/release, escalation routing, retention flags, OIDC-ready server sessions, encrypted staff-only attachment APIs, audit logs, the core public/staff UI, and a generic consent-gated external intake contract.

Live platform adapters, secure evidence upload, two-photo Lens retrieval, benchmark-approved Lens scoring, staff-operated online research, institutional authentication, and notifications are delivery work. Honors/profile cosmetics, geospatial broadcasts, social-media outreach, ML matching, multi-campus support, and automated disposal remain deferred.

## Architecture

- **Backend:** FastAPI with a small SQLite repository layer. Transactions own all state transitions and append audit records atomically.
- **Agent workflow:** deterministic role modules. User text is passed as data, and agent-tier tools are separate; LangGraph is an architectural target rather than a current runtime dependency.
- **Permission boundary:** separate `agent_tools.py`, `staff_tools.py`, and `admin_tools.py` registries. Release, custody confirmation, and secret evidence access exist only on staff/admin surfaces.
- **Frontend:** Next.js App Router with explicit public/staff component boundaries, canonical state labels, semantic design tokens, and API-backed workflows.
- **Verification:** fifteen backend safety scenarios, frontend Jest tests, lint, and production build. The missing connector/evidence implementation needs its own provider and browser-extension tests before activation.

## Delivery slices

1. **Foundation and domain model**
   - One canonical custody enum and legal transition map.
   - SQLite schema separating redacted listings, private evidence hashes, claims, proof attempts, and append-only audit logs.
   - Demo-role server authorization and safe error envelope; replace with school SSO before real data.

2. **Safe intake and custody**
   - Found/lost endpoints, risk classification, escalation interception, deterministic redaction, QR identifiers and expiry.
   - Staff-only physical custody confirmation and storage assignment with atomic audit writes.

3. **Matching and claims**
   - Category-gated, auditable score using location, time, and public keyword overlap. Private identifiers are never score inputs.
   - A single custody-eligible candidate query, a maximum of three candidates, generic non-leading proof questions, proof attempt rate limits, and second-claim dispute locking.

4. **Human-controlled decision and release**
   - Staff-only claim decision and exactly-once release under a write transaction. A full evidence-view/upload surface remains required.
   - Retention review, risk flags, audit browsing/export, and no agent registration path to consequential tools.

5. **Product interface**
   - Landing, found/lost forms, report receipt and tracking, matches, claim proof/status, emergency directory, escalation result, and school OIDC sign-in entry point.
   - Staff overview, pending handovers, custody confirmation, inventory, claims, external-intake queue, release, escalations, retention, and audit. The external queue and connector console need full operational review UX.
   - Responsive tokens, keyboard/focus behavior, English/Bahasa-ready copy, and canonical custody language.

6. **Acceptance gate**
   - Run all 15 PRD evaluation scenarios.
   - Run backend suite, frontend Jest/lint/build, and browser smoke checks at mobile and desktop widths.
   - Do not describe a connector, Lens task, or research action as live until its actual provider/browser path is manually tested with a school-owned test asset.
   - Update `AGENTS.md` and `README.md` with commands that were actually verified.

## Definition of done

- No raw intake object reaches a public response or public component.
- Only the centralized candidate query can surface matches, and it excludes pre-custody/terminal-ineligible records.
- Agent tool names exclude custody confirmation, secret evidence, approval, and release.
- Concurrent release attempts produce one success and one explicit conflict, with one release audit entry.
- Every state transition writes actor, role, timestamp, previous/new state, action, and metadata.
- The mandatory safety suite is green, as are frontend lint/test/build checks.

