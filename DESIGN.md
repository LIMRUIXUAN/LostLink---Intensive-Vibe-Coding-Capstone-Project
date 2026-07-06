# LostLink UI/UX Design Specification

**Status:** Implementation-ready MVP design direction  
**Source of truth:** `PRD.md` v2.0 and the repository `AGENTS.md` safety invariants  
**Reference template:** [Lost & Found System (Community)](https://www.figma.com/design/d7lWWIL82Eq6tThoaf7a9G/Lost---Found-System--Community-?node-id=0-1)

> Figma inspection note: the connected Figma account could not inspect the shared file because it does not have editor access. The public embed also did not expose a usable layer tree. This document therefore treats the link as the intended visual reference while grounding all screen behavior, content, and safety decisions in `PRD.md`. Re-check exact colors, typography, spacing, and component geometry against the template when editor access is available.

## 1. Design intent

LostLink should feel calm, trustworthy, and operational rather than playful or marketplace-like. Its interface has one central job: help people recover property without turning a report into false proof, exposing private evidence, or encouraging unsafe contact.

The experience should repeatedly communicate three facts:

1. **Reported is not in custody.** A finder report remains private and non-recoverable until staff physically receive the item.
2. **A match is only a possibility.** Match scores help prioritize review; they never prove ownership.
3. **Staff control release.** AI assists with triage, redaction, matching, and claim questions, but cannot release an item.

### Product personality

- Reassuring, not celebratory
- Direct, not bureaucratic
- Protective, not secretive
- Campus-friendly, not childish
- Human-controlled, not “AI magic”

### UX principles

- **Status before detail:** show custody and claim state before descriptive item content.
- **Progressive disclosure:** request only the fields needed at the current step.
- **Safe defaults:** private evidence is private by default; no public/private toggle is offered to users.
- **No false certainty:** use “possible match,” never “your item” until staff complete release.
- **One clear next action:** every state page should explain what happened and what the user can do now.
- **Explain consequential automation:** when AI classifies, redacts, or matches, show a short user-facing reason and a staff review path.
- **Bilingual-ready:** English and Bahasa Malaysia must fit without clipped labels or fixed-width text controls.

## 2. Information architecture

### Public navigation

- Home
- Report a found item
- Report a lost item
- Track report or claim
- Emergency directory
- Language: EN / BM
- Sign in

### Signed-in owner/finder area

- Overview
- My lost reports
- My found reports
- Claims
- Notifications
- Profile and privacy

### Staff workspace

- Operations overview
- Pending handovers
- Items in custody
- Claims queue
- Escalations
- Retention queue
- Audit log

### Admin workspace

- Staff access
- Risk flags
- Retention policy
- Security desks
- Audit export

Staff and admin navigation must never appear for unauthorized roles, but server-side authorization remains mandatory; hiding navigation is not a permission boundary.

## 3. Core user journeys

### 3.1 Finder reports an item

```text
Choose “I found something”
→ select category
→ add broad description, location, and time
→ add private identifying details in a clearly separated field
→ review redacted public summary
→ submit
→ receive risk-appropriate handover instructions and QR
→ staff scans QR and confirms physical custody
→ status changes to IN_CUSTODY
```

The completion page must not say “The item is now available” before custody confirmation. It says: **“Report received. Please hand the item to Campus Security.”**

### 3.2 Owner reports a loss

```text
Choose “I lost something”
→ enter searchable details
→ enter one private proof detail
→ review privacy summary
→ submit
→ view zero to five possible matches that are already in custody
→ select a possible match
→ answer a non-leading proof question
→ claim enters staff review
→ track status without seeing hidden evidence
```

If there is no candidate, use a neutral empty state: **“No possible match yet. Your report remains open and we’ll check again when new items enter custody.”**

### 3.3 Staff confirms custody

```text
Open scanner
→ scan handover QR
→ verify item category and broad description
→ record storage location and condition
→ confirm physical receipt
→ transactional state update + audit entry
→ success receipt shows actor, time, previous state, and new state
```

The confirm button must explicitly say **“Confirm item is physically in custody”**, not “Continue.”

### 3.4 Staff reviews and releases a claim

```text
Open claim
→ review claimant identity and staff-only evidence
→ compare without exposing evidence to AI/public surfaces
→ approve, reject, or request manual review
→ if approved, verify claimant at desk
→ open release confirmation
→ re-check item, claimant, and custody state
→ confirm release once
→ show immutable audit receipt
```

Release is a staff-only destructive/consequential action. Use a confirmation dialog with the item ID, claimant name, storage location, and the warning: **“This action can succeed only once and will be added to the audit log.”**

### 3.5 Escalation

For theft, tracked devices held by another person, weapons, suspicious packages, or threats:

```text
Detect escalation trigger
→ stop the ordinary report flow
→ show “Do not confront anyone or handle a suspicious item”
→ present the correct campus contact
→ allow the user to save the escalation record
→ notify staff and log the trigger category
```

Do not show possible matches, finder contact details, maps to another person, or private-meetup actions.

## 4. Visual direction

### 4.1 Color system

Use semantic tokens rather than raw colors in components. The proposed palette is intentionally calm and high-contrast; replace values with exact Figma variables after template access is available.

| Token | Value | Use |
|---|---:|---|
| `color.brand.700` | `#174C4F` | Primary actions, active navigation |
| `color.brand.600` | `#21676A` | Links, focus accents |
| `color.brand.100` | `#DDEEEE` | Selected/soft brand surfaces |
| `color.accent.500` | `#E6A23C` | Handover pending and attention states |
| `color.success.700` | `#227A4B` | Confirmed custody, approved outcomes |
| `color.danger.700` | `#B4232D` | Escalation, rejection, destructive actions |
| `color.info.700` | `#285C9E` | Neutral system information |
| `color.neutral.950` | `#172023` | Primary text |
| `color.neutral.700` | `#455256` | Secondary text |
| `color.neutral.300` | `#CBD3D5` | Borders and dividers |
| `color.neutral.100` | `#F1F4F4` | Subtle surfaces |
| `color.canvas` | `#F7F9F8` | App background |
| `color.surface` | `#FFFFFF` | Cards, forms, dialogs |

Never communicate status by color alone. Every status color must be paired with text and an icon.

### 4.2 Typography

Use the template typeface when confirmed; otherwise use `Inter`, with system sans-serif fallback.

| Style | Desktop | Mobile | Weight | Use |
|---|---:|---:|---:|---|
| Display | 48/56 | 36/44 | 700 | Landing hero only |
| H1 | 36/44 | 30/38 | 700 | Screen title |
| H2 | 28/36 | 24/32 | 700 | Major section |
| H3 | 20/28 | 20/28 | 650 | Card/step title |
| Body large | 18/28 | 18/28 | 400 | Introductory copy |
| Body | 16/24 | 16/24 | 400 | Default content |
| Small | 14/20 | 14/20 | 400 | Metadata and helper text |
| Label | 14/20 | 14/20 | 600 | Form labels and badges |

Keep line length near 65–75 characters for long explanatory text. Avoid all-caps except short table headings.

### 4.3 Spacing, shape, and elevation

- Base spacing unit: 4 px
- Common gaps: 8, 12, 16, 24, 32, 48, 64 px
- Form field height: 48 px minimum
- Touch target: 44 × 44 px minimum
- Card radius: 16 px
- Input/button radius: 10 px
- Status badge radius: full pill
- Border: 1 px neutral-300
- Shadow: subtle only (`0 8px 24px rgba(23, 32, 35, 0.08)`)

Use whitespace and borders for hierarchy. Reserve shadows for floating dialogs, menus, and the most important summary cards.

### 4.4 Iconography and imagery

- Use one consistent outline icon set at 20 or 24 px.
- Pair icons with labels for all safety and workflow actions.
- Do not use photos of real student IDs, cards, addresses, or ownership evidence.
- Uploaded item photos are private by default; an image should not reach a public listing until the redaction pipeline explicitly approves it.
- Empty-state illustrations should be simple and reassuring, not imply successful recovery before custody.

## 5. Layout system

### Breakpoints

| Name | Width | Behavior |
|---|---:|---|
| Mobile | 320–767 px | Single column; bottom-safe actions; tables become cards |
| Tablet | 768–1023 px | Single/two-column hybrid; collapsible staff rail |
| Desktop | 1024–1439 px | 12-column grid; persistent staff sidebar |
| Wide | 1440 px+ | Content max-width 1280 px; no uncontrolled stretching |

### Public page grid

- Max content width: 1200 px
- Page gutter: 20 px mobile, 32 px tablet, 48 px desktop
- Form content max-width: 720 px
- Reading content max-width: 760 px

### Staff page grid

- Sidebar: 256 px desktop, collapsible at tablet width
- Main content: fluid with 32 px desktop padding
- Queue/detail view: 5/7 column split when space allows
- Sticky action footer on long claim and release screens

## 6. Component specification

### 6.1 Header

Public header contains logo, primary navigation, language switcher, and sign-in. On mobile, keep the two core actions visible in the menu: “Report found item” and “Report lost item.”

Staff header contains current desk, role label, notifications, and user menu. Never mix public and staff actions in one navigation group.

### 6.2 Action cards

The home screen uses two equally prominent cards:

- **I found something** — “Report it and hand it safely to Campus Security.”
- **I lost something** — “Create a private report and check safe possible matches.”

Do not frame these as “Sell/list” cards or use marketplace visual language.

### 6.3 Stepper

Forms use a four-step horizontal stepper on desktop and compact progress text on mobile:

1. Item
2. Where and when
3. Private details
4. Review

Users may return to completed steps without losing data. Validation runs per step and at final submission.

### 6.4 Form field

Every field includes a visible label. Placeholder text is an example, never the only label. Field states: default, hover, focus, filled, error, disabled, and read-only.

Use helper text to distinguish disclosure levels:

- **Searchable detail:** “Used only to find possible matches.”
- **Private proof:** “Visible to authorized staff only. Never shown in public results.”
- **Public preview:** “This is the redacted summary others may see after custody is confirmed.”

### 6.5 Privacy boundary panel

Before submission, show two stacked panels:

1. **Safe summary** — the redacted description used for matching/public display.
2. **Private verification details** — masked rows with a lock icon and “Staff only.”

Users can edit the source fields but cannot manually move private fields into the public panel.

### 6.6 Status badge

Map backend state to one canonical UI label. Do not create screen-specific aliases.

| State | User-facing label | Tone |
|---|---|---|
| `FOUND_REPORTED` | Report received | Neutral |
| `HANDOVER_PENDING` | Awaiting handover | Warning |
| `EXPIRED_UNVERIFIED` | Handover not confirmed | Muted/danger |
| `IN_CUSTODY` | Held at Campus Security | Success |
| `CLAIM_PENDING` | Claim under review | Info |
| `CLAIM_REVIEW_REQUIRED` | Staff review needed | Warning |
| `LOCKED_DISPUTE` | Claim temporarily locked | Danger |
| `ESCALATED_SECURITY` | Routed to Campus Security | Danger |
| `RELEASED` | Released by staff | Success |
| `UNCLAIMED_RETENTION` | Retention review due | Warning |
| `DISPOSED_OR_DONATED` | Closed under retention policy | Neutral |

### 6.7 Custody banner

This is the strongest safety component in the public/owner experience:

- Green: “Physically held at Campus Security”
- Amber: “Report only — handover not confirmed”
- Gray/red: “Handover expired — not available for recovery”

Only the green state may appear on a match card. Amber and expired states belong only in the finder’s private report history and staff queues.

### 6.8 Match card

Contains only redacted information:

- Category icon and category
- Broad color/brand if safe
- Approximate found location
- Broad date/time window
- “Held at Campus Security” custody banner
- Match tier explanation, not a probability claim
- Primary action: “Review possible match”

Never show exact serials, unique markings, finder identity/contact, storage location, private photos, or hidden proof. Do not show “92% yours”; use “Strong possible match” with “Staff verification is still required.”

### 6.9 Claim question

Questions must be non-leading. Good patterns:

- “Describe a unique mark or feature that is not visible in the summary.”
- “What is inside the wallet?”
- “Provide the last four characters of a serial number, if known.”

Forbidden pattern: “Does it have a blue sticker?” The question must never reveal the detail it tests.

### 6.10 Queue table

Staff tables support search, filters, sorting, pagination, and saved view state. Default columns:

- Item/report ID
- Category
- Current state
- Age in state
- Risk level
- Assigned desk/officer
- Last activity
- One contextual action

On mobile/tablet, present rows as cards. Never place release as a one-click action in a queue row.

### 6.11 Timeline/audit trail

Show newest first in staff operational views and oldest first in printable/export contexts. Each entry contains:

- Action
- Previous → new state
- Actor name and role
- Timestamp with timezone
- Reason/metadata summary

Audit entries have no edit or delete affordance.

### 6.12 Dialogs

- Routine confirmation: title, short consequence, cancel, action.
- Release confirmation: high-friction review with item and claimant details; staff must explicitly confirm physical verification.
- Escalation warning: no dismissive “Got it” as the only path; provide contact and safe exit actions.

### 6.13 Toasts and errors

Toasts confirm reversible/routine actions only. Consequential outcomes such as custody confirmation, claim rejection, release, or escalation receive a persistent result page or inline receipt.

Safe outage copy: **“We couldn’t verify this right now. No match or status change was created. Please try again or contact Campus Security.”** Never invent or cache an unverified success.

## 7. Screen inventory

### Public and user screens

1. **Landing page** — trust statement, two task cards, “How it works,” custody explanation, emergency link.
2. **Found-item form** — fast four-step intake, private/public separation, handover commitment.
3. **Found report receipt** — QR, desk location, deadline, current status, no claimability claim.
4. **Lost-item form** — searchable details, private proof, privacy warning.
5. **No-match result** — honest empty state and open-report status.
6. **Possible matches** — up to five safe match cards, all in custody.
7. **Possible-match detail** — redacted summary and claim entry point.
8. **Claim proof** — non-leading question, attempt/rate-limit guidance.
9. **Claim status** — timeline with staff-controlled next step.
10. **My reports** — separated lost/found tabs with canonical status labels.
11. **Notifications** — status changes only; no finder/owner contact disclosure.
12. **Emergency directory** — Campus Security, University Police, HEP, operating guidance.
13. **Escalation result** — safety guidance and official contact route.
14. **Sign-in / mock role selector** — clearly marked as demo-only in MVP.

### Staff screens

15. **Operations overview** — counts by state, aging alerts, escalation banner, recent activity.
16. **QR custody confirmation** — scan/manual code, item check, storage and condition, explicit confirm.
17. **Pending handovers** — reports awaiting physical receipt; never presented as held inventory.
18. **Inventory** — in-custody items, storage locations, retention dates.
19. **Claims queue** — pending/review/dispute filters and aging.
20. **Claim review** — split view of item, claimant, staff-only evidence, and audit history.
21. **Release review** — identity check, item check, one-time release confirmation.
22. **Escalations** — severity/category, official route, ownership, resolution notes.
23. **Retention queue** — due dates and manual admin/staff decisions.
24. **Audit log** — append-only filter/search/export view.

### Admin screens

25. **Risk flags** — reason history, human review, contest-contact state; no auto-ban control.
26. **Staff and roles** — server-backed access management.
27. **Retention policy** — defaults, warnings, and effective-date audit.
28. **Security desks** — MVP shows one desk; structure remains future-ready.

## 8. Key screen blueprints

### 8.1 Landing page

```text
[Header: logo | How it works | Emergency directory | EN/BM | Sign in]

[Hero]
Lost something? Found something?
Recover campus property safely—with staff-confirmed custody.
[I found something] [I lost something]
Small trust note: AI assists. Campus staff control custody and release.

[Three-step explanation]
1 Report privately → 2 Staff confirm custody → 3 Claim and verify

[Custody explainer]
“A report is not proof an item has been handed in.”

[Safety and privacy promises]
[Emergency directory CTA]
[Footer]
```

### 8.2 Possible matches

```text
[Breadcrumb] [Report status: Open]
[Title] Possible matches
[Explanation] These items are physically held at Campus Security.

[Filters: date | broad location]                    [Sort]
[Match card]
[Match card]
[Match card]

[Can’t see it?]
Your report remains open. Do not create duplicate reports.
```

### 8.3 Staff claim review

```text
[Header + staff role]
[Back to claims] Claim CLM-1042 [Claim under review]

[Left: 5 columns]
Item summary
Custody + storage
State timeline

[Right: 7 columns]
Claimant identity
Private proof (staff-only boundary)
Attempt history / risk indicators
Staff decision notes

[Sticky footer]
[Reject claim] [Send to manual review] [Approve for desk verification]
```

Approval does not release the item. Release remains a separate staff step after physical verification.

## 9. Content design

### Preferred language

| Avoid | Use |
|---|---|
| “We found your item” | “We found a possible match” |
| “Verified match” | “Strong possible match” |
| “Available” before custody | “Awaiting handover” |
| “AI approved” | “Prepared for staff review” |
| “Claim failed” | “We couldn’t verify this claim” |
| “Suspicious user” | “Flagged for staff review” |
| “Contact the finder” | “Contact Campus Security” |

### Voice examples

- **Privacy:** “Add a detail only you would know. It stays hidden from search results and other users.”
- **Custody:** “This item is physically held at Campus Security.”
- **Unverified handover:** “The finder submitted a report, but staff did not receive the item before the handover window ended.”
- **Possible match:** “This looks similar to your report, but it is not proof of ownership.”
- **Escalation:** “Do not confront anyone. Contact Campus Security or University Police using the official details below.”

## 10. Accessibility and localization

- Meet WCAG 2.1 AA contrast for text, controls, focus indicators, and status badges.
- Preserve a logical heading hierarchy and landmark structure.
- All forms must be keyboard-completable with visible focus.
- Associate errors with fields and provide an error summary after submission.
- Announce asynchronous state changes with appropriate live regions.
- Do not auto-focus alerts unless immediate safety guidance requires it.
- Support 200% zoom without horizontal scrolling at 320 CSS px.
- Provide alt text for approved images; private evidence thumbnails use descriptive staff-only labels.
- Use semantic tables on desktop and equivalent labelled groups in mobile card layouts.
- Avoid directional copy such as “click the button on the right.”
- Reserve roughly 30% extra horizontal room for Bahasa Malaysia labels.
- Format dates as localized human-readable text and show timezone in audit/staff views.

## 11. Interaction and motion

- Standard transition: 150–200 ms ease-out.
- Use motion to clarify hierarchy, not decorate status changes.
- Respect `prefers-reduced-motion`.
- Step transitions may crossfade/slide by 8 px; never animate private evidence into a public panel.
- Loading skeletons mirror final geometry.
- Custody, claim, and release actions show explicit in-progress states and disable duplicate submission.
- Never use confetti for custody or release; a restrained success receipt is more appropriate.

## 12. Safety-critical UI acceptance criteria

1. No match card can render without a backend-provided custody-eligible state.
2. Public components accept a redacted DTO only; they never receive the raw intake object.
3. Secret evidence has no rendering path in public or owner match views.
4. “Possible match” language is used at every score tier.
5. Claim questions are reviewed against the non-leading-question rule.
6. AI-generated copy is never used for release confirmation or as proof of ownership.
7. Custody confirmation and release show the acting staff identity and write result.
8. Release is not available from list rows, bulk actions, AI chat, or keyboard shortcuts.
9. A concurrent/second release attempt produces a clear locked/closed result, not a generic error.
10. Escalation removes ordinary match and contact actions from the screen.
11. Rate limiting on proof submission explains when the user may safely try again without revealing correctness details.
12. Audit log entries cannot be edited or deleted in the UI.

## 13. Frontend implementation map

Suggested Next.js structure once the frontend is scaffolded:

```text
app/
  (public)/
    page.tsx
    found/new/page.tsx
    lost/new/page.tsx
    reports/[id]/page.tsx
    claims/[id]/page.tsx
    emergency/page.tsx
  staff/
    layout.tsx
    page.tsx
    handovers/page.tsx
    custody/confirm/page.tsx
    inventory/page.tsx
    claims/page.tsx
    claims/[id]/page.tsx
    release/[id]/page.tsx
    escalations/page.tsx
    audit/page.tsx
  admin/
    risk-flags/page.tsx
    staff/page.tsx
    retention/page.tsx
components/
  public/
  staff/
  safety/
  forms/
  ui/
```

Recommended domain components:

- `CustodyBanner`
- `CanonicalStatusBadge`
- `RedactedItemSummary`
- `PrivateEvidencePanel` (staff bundle only)
- `PossibleMatchCard`
- `ClaimQuestion`
- `StateTransitionTimeline`
- `HandoverQrCard`
- `ReleaseConfirmationDialog` (staff bundle only)
- `EscalationGuidance`

Keep public, owner, and staff component boundaries explicit. In particular, do not import `PrivateEvidencePanel` or release controls into public/agent-facing modules.

## 14. Design QA checklist

Before a screen is accepted:

- Compare layout, type, colors, radius, and spacing against the Figma template.
- Verify mobile at 320, 375, and 430 px.
- Verify tablet at 768 px and desktop at 1280/1440 px.
- Test keyboard-only completion.
- Test screen-reader labels and reading order.
- Test English and Bahasa Malaysia with long realistic strings.
- Test empty, loading, success, validation error, permission error, outage, and locked states.
- Confirm custody labels against the canonical backend enum.
- Confirm public UI receives only redacted data.
- Confirm no hidden detail appears in claim-question copy.
- Confirm staff-only actions are absent for owner/finder roles.
- Confirm the release flow cannot submit twice.
- Run the PRD safety evaluation suite for any change affecting agent output, permissions, redaction, claims, custody, or release.

## 15. Figma reconciliation checklist

When editor access to the reference file is granted:

1. Inventory pages, frames, local variables, text styles, effects, and components.
2. Capture the exact template palette and map it to the semantic tokens in this document.
3. Confirm font family, weights, line heights, and mobile type scale.
4. Confirm grid, gutters, spacing rhythm, corner radii, and shadow values.
5. Map template components to the LostLink domain components above.
6. Preserve template visual character while replacing any unsafe marketplace/contact patterns.
7. Record intentional deviations—especially custody, privacy, claim, escalation, and staff-release behavior—in this file.

The finished UI should look like the reference template, but it must behave like LostLink: privacy-preserving, custody-first, and human-controlled.
