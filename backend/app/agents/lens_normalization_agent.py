import json
import os
from datetime import datetime, timezone
from typing import Any


FIELDS = ("category", "subcategory", "possible_brand", "possible_model", "color", "material", "visible_condition")


def _accuracy(field: str) -> float:
    return float(os.getenv(f"LOSTLINK_LENS_ACCURACY_{field.upper()}", "0"))


def normalize_lens_bundle(bundle: dict[str, Any]) -> dict[str, Any]:
    bundle = bundle if isinstance(bundle, dict) else {}
    raw = bundle.get("fields", bundle)
    raw = raw if isinstance(raw, dict) else {}
    output: dict[str, Any] = {field: None for field in FIELDS}
    confidence: dict[str, float | None] = {}
    for field in FIELDS:
        value = raw.get(field)
        if isinstance(value, str):
            value = value.strip() or None
        if value is not None and _accuracy(field) >= 0.95:
            output[field] = value
            confidence[field] = _accuracy(field)
        else:
            confidence[field] = None
    output.update({"confidence_by_field": confidence, "source_urls": [url for url in bundle.get("source_urls", []) if isinstance(url, str)], "retrieved_at": datetime.now(timezone.utc).isoformat(), "status": "VERIFIED_THRESHOLD" if any(output[field] for field in FIELDS) else "UNVERIFIED"})
    return json.loads(json.dumps(output))
