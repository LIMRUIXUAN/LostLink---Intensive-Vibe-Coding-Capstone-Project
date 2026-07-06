from ..services.admin import (
    configure_retention_policy,
    delete_record_where_permitted,
    export_audit_log,
    manage_security_desks,
    manage_staff_users,
    view_system_risk_flags,
)


ADMIN_TOOLS = {
    "manage_staff_users": manage_staff_users,
    "manage_security_desks": manage_security_desks,
    "configure_retention_policy": configure_retention_policy,
    "export_audit_log": export_audit_log,
    "delete_record_where_permitted": delete_record_where_permitted,
    "view_system_risk_flags": view_system_risk_flags,
}
