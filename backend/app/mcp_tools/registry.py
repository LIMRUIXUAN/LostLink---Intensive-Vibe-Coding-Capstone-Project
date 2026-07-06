from types import MappingProxyType

from .admin_tools import ADMIN_TOOLS
from .agent_tools import AGENT_TOOLS
from .staff_tools import STAFF_TOOLS


AGENT_TOOL_REGISTRY = MappingProxyType(AGENT_TOOLS)
STAFF_TOOL_REGISTRY = MappingProxyType(STAFF_TOOLS)
ADMIN_TOOL_REGISTRY = MappingProxyType({**STAFF_TOOLS, **ADMIN_TOOLS})

FORBIDDEN_AGENT_TOOLS = {
    "confirm_physical_custody", "view_secret_evidence", "approve_claim",
    "reject_claim", "release_item", "view_claim_evidence", "mark_disposed_or_donated",
}
assert FORBIDDEN_AGENT_TOOLS.isdisjoint(AGENT_TOOL_REGISTRY), "Staff tool leaked into the AI surface"
