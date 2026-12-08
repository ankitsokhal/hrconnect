"""Role-based access control (RBAC) helpers and route decorators."""

from functools import wraps
from flask import abort, flash, redirect, url_for
from flask_login import current_user

from .extensions import db
from .models import AuditLog


def roles_required(*allowed_roles):
    """Ensure the authenticated user holds one of the allowed role slugs."""

    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            if not current_user.is_authenticated:
                return redirect(url_for("auth.login"))
            if current_user.role_slug not in allowed_roles:
                abort(403)
            return func(*args, **kwargs)

        return wrapper

    return decorator


def can_view_employee_profile(user, employee) -> bool:
    """Determine if `user` can view the core profile of `employee`."""
    if not user or not user.is_authenticated:
        return False
    if user.role_slug == "hr_manager":
        return True
    if user.employee and user.employee.id == employee.id:
        return True
    if user.role_slug == "line_manager" and user.employee:
        if employee.manager_id == user.employee.id:
            return True
    # Directory summary is visible to authenticated users, but full profile tabs are restricted
    return False


def can_view_confidential_fields(user, employee) -> bool:
    """Confidential HR fields (compensation band, national ID, confidential docs)."""
    if not user or not user.is_authenticated:
        return False
    if user.role_slug == "hr_manager":
        return True
    if user.employee and user.employee.id == employee.id:
        return True
    return False


def can_edit_employee_record(user, employee) -> bool:
    """HR Managers can edit full records; employees can edit limited personal contact fields."""
    if not user or not user.is_authenticated:
        return False
    if user.role_slug == "hr_manager":
        return True
    if user.employee and user.employee.id == employee.id:
        return True
    return False


def announcement_visible_to_user(announcement, user) -> bool:
    """Filter announcements by target audience permissions."""
    audience = (announcement.target_audience or "All Staff").strip()
    role = user.role_slug
    if role == "hr_manager":
        return True
    if audience == "All Staff":
        return True
    if audience == "Managers" and role == "line_manager":
        return True
    if audience == "HR & Recruiters" and role in ("hr_manager", "recruiter"):
        return True
    if user.employee and user.employee.department:
        if audience.lower() == user.employee.department.name.lower():
            return True
    return False


def record_audit(user, action: str, target_entity: str, details: str = "") -> None:
    """Write an audit trail record for traceability."""
    actor_name = user.full_name if user and user.is_authenticated else "System"
    actor_role = user.role_slug if user and user.is_authenticated else "system"
    log = AuditLog(
        actor_name=actor_name,
        actor_role=actor_role,
        action=action,
        target_entity=target_entity,
        details=details[:250],
    )
    db.session.add(log)
