from enum import StrEnum


class ExternalClassification(StrEnum):
    FOUND_SIGNAL = "FOUND_SIGNAL"
    LOST_SIGNAL = "LOST_SIGNAL"
    NOISE = "NOISE"


def classify_external_text(text: str) -> ExternalClassification:
    data = text.casefold()
    if any(term in data for term in ("found", "picked up", "left behind", "handed in")):
        return ExternalClassification.FOUND_SIGNAL
    if any(term in data for term in ("lost", "missing", "can’t find", "cannot find")):
        return ExternalClassification.LOST_SIGNAL
    return ExternalClassification.NOISE
