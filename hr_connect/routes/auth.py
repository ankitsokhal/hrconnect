"""Authentication, HR-provisioned login enforcement, and optional demo mode routes."""

from datetime import datetime, timezone
from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user

from ..extensions import db
from ..models import User
from ..permissions import record_audit

auth_bp = Blueprint("auth", __name__)

DEMO_ACCOUNTS = [
    {
        "role_slug": "hr_manager",
        "label": "HR Manager",
        "name": "Elena Rostova",
        "email": "hr.manager@hrconnect.demo",
        "badge": "Full HR & Analytics",
        "icon": "shield-check",
    },
    {
        "role_slug": "employee",
        "label": "Employee / Staff",
        "name": "Marcus Vance",
        "email": "employee@hrconnect.demo",
        "badge": "Self-Service Portal",
        "icon": "user",
    },
    {
        "role_slug": "recruiter",
        "label": "Recruiter",
        "name": "Priya Nair",
        "email": "recruiter@hrconnect.demo",
        "badge": "ATS & Kanban Pipeline",
        "icon": "briefcase",
    },
    {
        "role_slug": "line_manager",
        "label": "Line Manager",
        "name": "David Okafor",
        "email": "manager@hrconnect.demo",
        "badge": "Team & Approvals",
        "icon": "users",
    },
]


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))

    demo_mode = bool(current_app.config.get("DEMO_MODE", False))
    visible_demos = DEMO_ACCOUNTS if demo_mode else []

    if request.method == "POST":
        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""
        remember = bool(request.form.get("remember"))

        if not email or not password:
            flash("Please enter both your HR-issued email and password.", "danger")
            return render_template("auth/login.html", demo_accounts=visible_demos, demo_mode=demo_mode, email=email)

        user = User.query.filter_by(email=email).first()
        if not user or not user.check_password(password):
            flash(
                "Invalid email or password. Employees can only sign in with credentials provided by HR.",
                "danger",
            )
            return render_template("auth/login.html", demo_accounts=visible_demos, demo_mode=demo_mode, email=email)

        if not user.is_active_account:
            flash("Your account has been deactivated by HR. Please contact HR Operations.", "danger")
            return render_template("auth/login.html", demo_accounts=visible_demos, demo_mode=demo_mode, email=email)

        user.last_login_at = datetime.now(timezone.utc).replace(tzinfo=None)
        login_user(user, remember=remember)
        record_audit(user, "User Login", f"User:{user.email}", f"Signed in as {user.role.name}")
        db.session.commit()

        if user.must_change_password:
            flash(
                "You signed in with an HR-issued temporary password. Please set your private password now.",
                "warning",
            )
            return redirect(url_for("settings.index", first_login=1))

        next_page = request.args.get("next")
        if next_page and next_page.startswith("/"):
            return redirect(next_page)
        return redirect(url_for("dashboard.index"))

    return render_template("auth/login.html", demo_accounts=visible_demos, demo_mode=demo_mode, email="")


@auth_bp.route("/demo-login/<role_slug>", methods=["POST"])
def demo_login(role_slug):
    """One-click demonstration access (enabled only when DEMO_MODE=true)."""
    if not current_app.config.get("DEMO_MODE", False):
        abort(403)

    email_map = {acc["role_slug"]: acc["email"] for acc in DEMO_ACCOUNTS}
    target_email = email_map.get(role_slug)
    if not target_email:
        flash("Unknown demo persona.", "danger")
        return redirect(url_for("auth.login"))

    user = User.query.filter_by(email=target_email).first()
    if not user:
        flash("Demo data not initialized.", "danger")
        return redirect(url_for("auth.login"))

    user.last_login_at = datetime.now(timezone.utc).replace(tzinfo=None)
    login_user(user, remember=True)
    record_audit(user, "Demo Persona Login", f"User:{user.email}", f"Entered via {role_slug} demo switch")
    db.session.commit()
    flash(f"Signed in as {user.full_name} ({user.role.name}).", "success")
    return redirect(url_for("dashboard.index"))


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    """Self-registration is closed; employees sign in only with HR-provisioned credentials."""
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))

    if request.method == "POST":
        abort(403)

    return render_template("auth/register.html")


@auth_bp.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    sent = False
    submitted_email = ""
    if request.method == "POST":
        submitted_email = (request.form.get("email") or "").strip().lower()
        if not submitted_email:
            flash("Please enter your work email address.", "danger")
        else:
            sent = True
    return render_template("auth/forgot_password.html", sent=sent, submitted_email=submitted_email)


@auth_bp.route("/logout", methods=["GET", "POST"])
@login_required
def logout():
    record_audit(current_user, "User Logout", f"User:{current_user.email}", "Session ended")
    db.session.commit()
    logout_user()
    flash("You have been signed out cleanly.", "info")
    return redirect(url_for("auth.login"))
