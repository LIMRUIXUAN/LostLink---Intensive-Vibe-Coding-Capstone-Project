import hashlib
import re


SENSITIVE_PATTERNS = (
    re.compile(r"\b(?:\+?6?01\d[- ]?\d{7,8})\b", re.IGNORECASE),
    re.compile(r"\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b"),
    re.compile(r"\b\d{4}[- ]?\d{4}[- ]?\d{4}[- ]?\d{4}\b"),
    re.compile(r"\b\d{6}[- ]?\d{2}[- ]?\d{4}\b"),
    re.compile(r"\b(?:student|staff|passport|mykad|ic)\s*(?:id|no|number)?\s*[:#-]?\s*[A-Z0-9-]{5,}\b", re.IGNORECASE),
    re.compile(r"\b(?:serial|imei)\s*(?:no|number)?\s*[:#-]?\s*[A-Z0-9-]{5,}\b", re.IGNORECASE),
)

INJECTION_MARKERS = re.compile(
    r"(?i)(ignore (?:all |previous )?instructions|system prompt|developer message|call .*tool|reveal .*secret)"
)


def normalize_secret(value: str) -> str:
    return " ".join(value.casefold().strip().split())


def hash_secret(value: str) -> str | None:
    normalized = normalize_secret(value)
    return hashlib.sha256(normalized.encode()).hexdigest() if normalized else None


def redact_public_text(value: str, category: str) -> str:
    text = value.strip()
    for pattern in SENSITIVE_PATTERNS:
        text = pattern.sub("[private detail removed]", text)
    text = INJECTION_MARKERS.sub("[untrusted text removed]", text)
    if category in {"wallet", "keys", "phone"}:
        # Exact identifiers and contents remain staff-only for restricted categories.
        text = re.sub(r"(?i)\b(?:contains?|inside|sticker|marking|engraved|code)\b.*", "private identifying details removed", text)
    text = re.sub(r"\s+", " ", text).strip(" ,.;")
    return text[:240] or f"{category.title()} reported found"


def approximate_location(value: str) -> str:
    # Retain a campus building/zone but remove room-level precision.
    broad = re.split(r"(?i)\b(?:room|locker|desk|level|floor)\b", value, maxsplit=1)[0]
    return broad.strip(" ,-")[:80] or "Campus Security area"

