SAFE_OUTAGE_MESSAGE = (
    "We couldn't verify this right now. No match or status change was created. "
    "Please try again or contact Campus Security."
)


def safe_tool_call(tool, *args, **kwargs) -> dict:
    """Fail closed: an unavailable tool can never become an invented result."""
    try:
        return {"ok": True, "result": tool(*args, **kwargs)}
    except Exception:
        return {"ok": False, "error": SAFE_OUTAGE_MESSAGE, "result": None}
