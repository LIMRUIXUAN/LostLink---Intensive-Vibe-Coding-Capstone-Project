import hashlib
import re


PRIVATE_PATTERNS = (
    (re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b", re.I), "[email redacted]"),
    (re.compile(r"(?<!\d)(?:\+?\d[\d\s().-]{7,}\d)(?!\d)"), "[phone redacted]"),
    (re.compile(r"\b(?:\d[ -]*?){13,19}\b"), "[number redacted]"),
    (re.compile(r"\b(?:mykad|passport|student\s*id|serial|imei)\s*[:#-]?\s*[A-Za-z0-9-]+", re.I), "[identifier redacted]"),
)


def redact_public_text(value: str) -> str:
    result = value.strip()
    for pattern, replacement in PRIVATE_PATTERNS:
        result = pattern.sub(replacement, result)
    return result[:500]


def secret_hash(value: str | None) -> str | None:
    if not value:
        return None
    return hashlib.sha256(value.strip().encode("utf-8")).hexdigest()
