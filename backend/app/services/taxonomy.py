"""Deterministic, reviewed category policy.

The workbook is a human review artifact.  This checked-in export is the runtime
source of truth so the API never depends on an office-file parser at startup.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path


POLICY_PATH = Path(__file__).resolve().parents[1] / "policies" / "item_taxonomy.json"


@dataclass(frozen=True)
class CategoryPolicy:
    id: str
    label: str
    aliases: tuple[str, ...]
    risk: str
    acceptance: str
    lens_rule: str
    photo_allowed: bool
    safe_matching_fields: tuple[str, ...]
    never_expose: tuple[str, ...]
    proof_prompt: str

    @property
    def matchable(self) -> bool:
        return self.acceptance == "ACCEPT" and bool(self.safe_matching_fields)


def _normalise(value: str) -> str:
    return " ".join(value.casefold().replace("_", " ").replace("/", " ").split())


@lru_cache(maxsize=1)
def _load() -> tuple[str, tuple[CategoryPolicy, ...]]:
    payload = json.loads(POLICY_PATH.read_text(encoding="utf-8"))
    policies = tuple(
        CategoryPolicy(
            id=entry["id"],
            label=entry["label"],
            aliases=tuple(entry.get("aliases", ())),
            risk=entry["risk"],
            acceptance=entry["acceptance"],
            lens_rule=entry["lens_rule"],
            photo_allowed=bool(entry["photo_allowed"]),
            safe_matching_fields=tuple(entry.get("safe_matching_fields", ())),
            never_expose=tuple(entry.get("never_expose", ())),
            proof_prompt=entry["proof_prompt"],
        )
        for entry in payload["categories"]
    )
    return payload["version"], policies


def taxonomy_version() -> str:
    return _load()[0]


def all_categories() -> tuple[CategoryPolicy, ...]:
    return _load()[1]


def resolve_category(value: str | None) -> CategoryPolicy | None:
    if not value:
        return None
    needle = _normalise(value)
    for policy in all_categories():
        if needle in {_normalise(policy.id), _normalise(policy.label), *(_normalise(alias) for alias in policy.aliases)}:
            return policy
    return None


def require_category(value: str) -> CategoryPolicy:
    policy = resolve_category(value)
    if policy is None:
        raise ValueError("Choose a supported LostLink item category.")
    return policy


def display_category(value: str | None) -> str:
    policy = resolve_category(value)
    return policy.label if policy else "Unclassified item"


def public_categories() -> list[dict[str, object]]:
    return [
        {
            "id": policy.id,
            "label": policy.label,
            "acceptance": policy.acceptance,
            "finder_instruction": "Use the official staff route." if policy.acceptance == "ESCALATE" else "This item is not accepted into ordinary inventory." if policy.acceptance == "EXCLUDE" else "Use the handover code and do not expose private evidence.",
        }
        for policy in all_categories()
    ]
