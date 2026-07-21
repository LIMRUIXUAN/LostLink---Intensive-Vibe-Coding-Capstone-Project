# LostLink workflow alignment audit

**Reviewed:** 2026-07-21  
**Scope:** the existing FastAPI backend, Next.js frontend, browser extension, tests, `PRD.md`, and the requested campus workflow.

## The workflow that LostLink should enforce

Use these names consistently:

| Product term | Meaning |
|---|---|
| **Owner (loster)** | The person who lost an item and submits a verified LostLink report. |
| **Finder (founder)** | The person who finds an item and hands it to the HEP/Campus Security lost-and-found office. |
| **Staff/admin** | HEP, Campus Security, and school administrators who control custody, verification, and release. |

```text
Owner reports a loss + optional staff-only proof
Finder reports an item + at least two photos + broad campus location
          │
          ├─ official, consented connector message -> untrusted intake only
          └─ direct web report -> handover code
          │
Staff-only preliminary leads may be created, but no owner is notified
          │
Finder physically hands the item to HEP/Campus Security
          │
Staff confirms custody -> IN_CUSTODY
          │
Owner can see up to three redacted possible matches
          │
Owner completes a non-leading proof check and visits the office
          │
Staff checks identity and evidence, then releases once
```

There is never a finder–owner contact card, chat, phone-number exchange, or private meeting arranged by LostLink.

## What works now

| Area | Current code status | Important boundary |
|---|---|---|
| Campus access | OIDC authorization-code/session boundary and server-side staff/admin group mapping are implemented. | School OIDC registration, group IDs, PostgreSQL, and secret deployment are still required before activation. |
| Found/lost reports | Working. The report wizard collects category, description, place, and a time window. | The typed place is a Google Maps search link, not embedded Maps or geocoding. |
| Custody and release | Working and tested. A QR handover must be staff-confirmed before owner matching; release is transactional and staff-only. | An item report is not proof of custody or ownership. |
| Owner matching and claims | Working and tested. Match detail is now bound to the owner's actual lost report rather than a demo report. | Only `IN_CUSTODY`-eligible candidates can be opened or claimed. |
| Consented external intake | A generic, redacted webhook intake proof of concept works for four named platforms. It verifies a local HMAC, consent record, and message idempotency. | It is **not** a live Telegram/Meta provider adapter yet. |
| External found signal | Working for the generic envelope. A found signal creates a private handover-pending report and up to three staff-only pre-custody leads. | Leads do not change owner status, notify owners, create a claim, or appear in owner matches. |
| Lens normalization | Working as an abstaining task/result contract. Fewer than two selected photos are rejected; unmeasured fields return `null`. | The bridge is disabled outside isolated tests until task-bound selected-photo download exists. |
| Research request | Working only as input scrubbing, allowlist validation, and structured-result recording. | It does not independently browse or verify the web yet. |

## Gaps that must not be described as complete

1. **Platform adapters:** `POST /api/webhooks/{platform}` expects LostLink's internal envelope and a generic signature header. It does not parse official Telegram updates, Meta webhook payloads, or Meta's verification challenge. Do not activate a school connector until provider-specific adapters and live test assets exist.
2. **Private photos and device evidence:** staff-only encrypted image upload/stream/delete APIs, retention metadata, and audit actions now exist. A staff evidence-review UI, photo selection, and task-bound image-download endpoint are still missing, so the browser extension cannot fetch a real selected photo.
3. **Lens-to-match signal:** result normalization is implemented, but validated Lens metadata is not yet added as a transparent, capped matching signal.
4. **Online research:** the current code never runs a browser search. It only accepts official source URLs submitted by staff and stores the resulting structured record.
5. **Authentication and notifications:** the role selector has been replaced by an OIDC-ready session flow and server-side group mapping. There is no active school registration, real notification service, or staff invitation workflow for an external `LOST_SIGNAL`.
6. **Privacy hardening:** production startup now requires PostgreSQL; encrypted S3/KMS evidence storage is supported and local encryption is development/test only. A scheduled retention job, full evidence-review UX, and a real data-protection review are still required.
7. **User interface completion:** the staff external-intake page is a queue shell, not a full evidence-review or connector-activation console.

## Device-evidence policy

Apple Find My screenshots, Bluetooth connection history, serial/IMEI, a phone number shown in Lost Mode, IDs, payment cards, and exact coordinates are not searchable item descriptions. They are high-risk, staff-only evidence.

| Evidence | Allowed use | Never send to Lens/research/matching |
|---|---|---|
| Find My map or Lost Mode screenshot | Optional staff review to support a device claim; capture only after explicit owner consent. Ask the owner to redact contact number and exact map location where possible. | Raw screenshot, exact GPS, Apple account data, shown phone number. |
| Bluetooth / device-connection history | Optional corroborating staff evidence for earbuds, trackers, or wearables. | Raw logs, device identifiers, account names. |
| Serial/IMEI/device ID | Staff may compare it manually against the physical item. | Any agent prompt, Lens task, research request, public listing, or owner-visible match. |
| Student ID, wallet/card, passport | Immediate restricted-item route; staff/security custody and an in-person ID check. | Images, numbers, account data, or proof text. |
| Owner contact phone/email | Separate contact record for campus staff only. | Matching score, external search, public or finder-facing UI. |

One screenshot never establishes ownership by itself. Staff should combine physical-item inspection, a non-leading proof answer, and an in-person identity check. Apple says Find My can show an approximate/last-known location and supports Lost Mode; it is not evidence for arranging a confrontation or a direct meetup. [Apple Find My support](https://support.apple.com/en-us/104978)

## Connector decision

| Platform | Approved first use | Hard limitation | Implementation prerequisite |
|---|---|---|---|
| Telegram | A school-owned bot added to a consented school group; show the monitoring notice before activation. | A normal privacy-mode bot sees only relevant messages. Admin or privacy-disabled visibility is broader and needs a stronger notice. | Parse Telegram update JSON; validate `X-Telegram-Bot-Api-Secret-Token`; fetch media only when needed; run one group test. |
| WhatsApp | School-owned WhatsApp Business Platform number for direct/reporting intake. | Do not assume arbitrary group-message access. Do not scrape WhatsApp Web. | Meta GET challenge and `X-Hub-Signature-256` verification, Cloud API payload adapter, business/app review, capability confirmation. |
| Facebook | School-owned Page Messenger messages. | Official APIs do not grant monitoring of arbitrary personal/private Facebook groups. | Page token, approved permissions, Meta webhook adapter, test Page asset. |
| Instagram | School-owned Professional account messaging. | Do not assume access to arbitrary personal accounts or group chats. | Professional account/Page link, permissions/app review, Meta webhook adapter, test asset. |

Telegram documents that bot admins or privacy-disabled bots can receive broader group messages and supports a webhook secret-token header. Meta's WhatsApp webhook tooling requires the verification challenge and an `x-hub-signature-256` check. See [Telegram Bot API](https://core.telegram.org/bots/api), [Telegram bot FAQ](https://core.telegram.org/bots/faq), and [WhatsApp webhook reference](https://whatsapp.github.io/WhatsApp-Nodejs-SDK/api-reference/webhooks/start/).

## Recommended delivery order

1. Replace demo role headers with school SSO and staff permissions.
2. Build encrypted, staff-only attachment upload and selected-photo endpoint; require two distinct found-item photos before a Lens task.
3. Implement and live-test the Telegram adapter first. Keep WhatsApp, Facebook, and Instagram disabled until their provider-specific capability checks pass.
4. Add a staff review action for `LOST_SIGNAL` that sends an approved LostLink-report invitation without copying raw group text into an owner report.
5. Add the capped Lens signal only after publishing a labeled benchmark report. Until then, fields remain `unknown`.
6. Implement staff-requested browser research with allowlisted manufacturer/manual sources, citations, and a visible staff approval step.
7. Complete the retention policy, notification design, privacy notice, and campus legal/security review before any real student data is used.

## Taxonomy companion

`lostlink-common-item-taxonomy.xlsx` is the practical category and evidence reference. It is based on official campus and transport lost-property inventories, not an unsupported claim that every campus has the same prevalence. It separates restricted/special-handling items from ordinary low-risk items.
