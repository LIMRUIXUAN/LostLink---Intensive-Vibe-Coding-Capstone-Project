import re
from urllib.parse import urlparse


ALLOWED_HOSTS = ("apple.com", "samsung.com", "sony.com", "microsoft.com", "google.com", "support.google.com", "support.apple.com")
BLOCKED_FIELD_NAMES = {"name", "phone", "email", "gps", "serial", "imei", "proof", "group", "private", "address", "exact_location"}
PRIVATE_VALUE_PATTERN = re.compile(r"(?:\b[\w.+-]+@[\w-]+\.[\w.-]+\b|\b(?:\+?\d[\d\s().-]{7,}\d)\b|\b(?:imei|serial(?:\s+number)?|latitude|longitude)\b)", re.IGNORECASE)


def sanitize_research_input(payload: dict) -> dict:
    allowed = {key: payload.get(key) for key in ("category", "possible_brand", "possible_model", "color", "material")}
    allowed["source_urls"] = [url for url in payload.get("source_urls", []) if _is_allowed_url(url)]
    return {key: value for key, value in allowed.items() if value not in (None, "", [])}


def _is_allowed_url(value: str) -> bool:
    try:
        host = (urlparse(value).hostname or "").casefold()
        return any(host == allowed or host.endswith("." + allowed) for allowed in ALLOWED_HOSTS)
    except ValueError:
        return False


def has_private_term(payload: dict) -> bool:
    if any(str(key).casefold() in BLOCKED_FIELD_NAMES for key in payload):
        return True
    return any(PRIVATE_VALUE_PATTERN.search(str(value)) for value in payload.values())
