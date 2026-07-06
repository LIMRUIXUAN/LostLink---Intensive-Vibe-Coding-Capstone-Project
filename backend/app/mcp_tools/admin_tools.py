from ..services.staff import list_audit


def export_audit_log() -> list[dict]:
    return list_audit(limit=10000)


ADMIN_TOOLS = {"export_audit_log": export_audit_log}

