from .admin_tools import ADMIN_ONLY_TOOLS
from .agent_tools import AGENT_TOOLS
from .staff_tools import STAFF_ONLY_TOOLS


def registered_tools(surface: str) -> frozenset[str]:
    if surface == "agent":
        return AGENT_TOOLS
    if surface == "staff":
        return STAFF_ONLY_TOOLS
    if surface == "admin":
        return ADMIN_ONLY_TOOLS
    raise ValueError("Unknown tool surface")
