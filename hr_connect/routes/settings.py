"""Settings, theme persistence, security, HR user access overview, and audit log viewer."""

from flask import Blueprint, flash, jsonify, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from ..extensions import db
from ..models import AuditLog, Employee, Role
from ..permissions import record_audit

settings_bp = Blueprint("settings", __name__, url_prefix="/settings")


@settings_bp.route("")
@login_required
def index():
    roles = Role.query.all()
    first_login = request.args.get("first_login", type=int) == 1 or current_user.must_change_password
    audit_logs = (
        AuditLog.query.order_by(AuditLog.created_at.desc()).limit(25).all()
        if current_user.role_slug == "hr_manager"
        else []
    )
    managed_employees = (
        Employee.query.order_by(Employee.employee_code.asc()).all()
        if current_user.role_slug == "hr_manager"
        else []
    )
    return render_template(
        "settings/index.html",
        roles=roles,
        audit_logs=audit_logs,
        managed_employees=managed_employees,
        first_login=first_login,
    )


@settings_bp.route("/theme", methods=["POST"])
@login_required
def update_theme():
    data = request.get_json(silent=True) or {}
    theme = (data.get("theme") or request.form.get("theme") or "system").strip().lower()
    if theme not in ("light", "dark", "system"):
        if request.is_json:
            return jsonify({"error": "Invalid theme value"}), 400
        flash("Invalid theme choice.", "danger")
        return redirect(url_for("settings.index"))

    current_user.theme_preference = theme
    db.session.commit()
    if request.is_json:
        return jsonify({"ok": True, "theme": theme})

    flash(f"Theme preference updated to {theme.title()} mode.", "success")
    return redirect(request.form.get("next") or url_for("settings.index"))


@settings_bp.route("/password", methods=["POST"])
@login_required
def update_password():
    current_pw = request.form.get("current_password") or ""
    new_pw = request.form.get("new_password") or ""
    confirm_pw = request.form.get("confirm_password") or ""

    if not current_user.check_password(current_pw):
        flash("Current password is incorrect.", "danger")
        return redirect(url_for("settings.index"))
    if len(new_pw) < 8:
        flash("New password must be at least 8 characters.", "danger")
        return redirect(url_for("settings.index"))
    if new_pw != confirm_pw:
        flash("New passwords do not match.", "danger")
        return redirect(url_for("settings.index"))

    current_user.set_password(new_pw)
    current_user.must_change_password = False
    record_audit(current_user, "Updated Account Password", f"User:{current_user.email}", "Password changed")
    db.session.commit()
    flash("Password updated successfully.", "success")
    return redirect(url_for("settings.index"))
