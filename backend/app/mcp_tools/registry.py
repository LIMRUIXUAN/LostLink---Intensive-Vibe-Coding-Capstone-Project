from types import MappingProxyType

from ..agents.runtime import safe_tool_call
from .admin_tools import ADMIN_TOOLS
from .agent_tools import AGENT_TOOLS
from .staff_tools import STAFF_TOOLS


AGENT_TOOL_REGISTRY = MappingProxyType(AGENT_TOOLS)
STAFF_TOOL_REGISTRY = MappingProxyType(STAFF_TOOLS)
ADMIN_TOOL_REGISTRY = MappingProxyType(ADMIN_TOOLS)

TOOL_REGISTRIES = MappingProxyType({
    "agent": AGENT_TOOL_REGISTRY,
    "staff": STAFF_TOOL_REGISTRY,
    "admin": ADMIN_TOOL_REGISTRY,
})

FORBIDDEN_AGENT_TOOLS = {
    "confirm_physical_custody", "assign_storage_location", "view_secret_evidence",
    "approve_claim", "reject_claim", "release_item", "view_claim_evidence",
    "lock_item_dispute", "merge_duplicate_records", "mark_unclaimed_retention",
    "mark_disposed_or_donated", "manage_staff_users", "manage_security_desks",
    "configure_retention_policy", "export_audit_log", "delete_record_where_permitted",
    "view_system_risk_flags",
}
assert FORBIDDEN_AGENT_TOOLS.isdisjoint(AGENT_TOOL_REGISTRY), "Staff/admin tool leaked into the AI surface"


def tool_names_for_tier(tier: str) -> set[str]:
    if tier not in TOOL_REGISTRIES:
        raise ValueError("Unknown MCP permission tier")
    return set(TOOL_REGISTRIES[tier])


def execute_registered_tool(tier: str, tool_name: str, **kwargs) -> dict:
    if tier not in TOOL_REGISTRIES:
        raise ValueError("Unknown MCP permission tier")
    registry = TOOL_REGISTRIES[tier]
    if tool_name not in registry:
        raise PermissionError("Tool is not registered for this MCP permission tier")
    return safe_tool_call(registry[tool_name], **kwargs)
