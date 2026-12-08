"""Onboarding checklist tracking routes."""

from datetime import date, datetime, timezone
from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from ..extensions import db
from ..models import Employee, OnboardingTask
from ..permissions import record_audit, roles_required

onboarding_bp = Blueprint("onboarding", __name__, url_prefix="/onboarding")


@onboarding_bp.route("")
@login_required
@roles_required("hr_manager", "recruiter")
def index():
    onboarding_employees = (
        Employee.query.filter_by(status="Onboarding")
        .order_by(Employee.joining_date.desc())
        .all()
    )
    # Also include employees who still have onboarding tasks
    task_emp_ids = {t.employee_id for t in OnboardingTask.query.all()}
    extra_emps = (
        Employee.query.filter(Employee.id.in_(task_emp_ids), Employee.status != "Onboarding").all()
        if task_emp_ids
        else []
    )
    all_tracked = onboarding_employees + extra_emps
    return render_template("recruitment/onboarding.html", tracked_employees=all_tracked)


@onboarding_bp.route("/tasks/<int:task_id>/toggle", methods=["POST"])
@login_required
@roles_required("hr_manager", "recruiter")
def toggle_task(task_id: int):
    task = OnboardingTask.query.get_or_404(task_id)
    task.is_completed = not task.is_completed
    task.completed_at = datetime.now(timezone.utc).replace(tzinfo=None) if task.is_completed else None

    # If all tasks complete for an Onboarding employee, offer automatic status readiness note
    emp = task.employee
    if emp.onboarding_tasks and all(t.is_completed for t in emp.onboarding_tasks) and emp.status == "Onboarding":
        emp.status = "Active"
        flash(f"All onboarding tasks completed — {emp.full_name} is now Active!", "success")
    else:
        flash(f"Task '{task.title}' marked {'completed' if task.is_completed else 'pending'}.", "info")

    record_audit(
        current_user,
        "Updated Onboarding Task",
        f"Employee:{emp.employee_code}",
        f"{task.title} -> {'Done' if task.is_completed else 'Pending'}",
    )
    db.session.commit()
    return redirect(url_for("onboarding.index"))


@onboarding_bp.route("/tasks", methods=["POST"])
@login_required
@roles_required("hr_manager", "recruiter")
def add_task():
    employee_id = request.form.get("employee_id", type=int)
    title = (request.form.get("title") or "").strip()
    category = (request.form.get("category") or "HR Compliance").strip()
    assigned_owner = (request.form.get("assigned_owner") or current_user.full_name).strip()
    due_str = request.form.get("due_date") or date.today().isoformat()

    if not employee_id or not title:
        flash("Employee and task title are required.", "danger")
        return redirect(url_for("onboarding.index"))

    task = OnboardingTask(
        employee_id=employee_id,
        title=title,
        category=category,
        assigned_owner=assigned_owner,
        due_date=date.fromisoformat(due_str),
    )
    db.session.add(task)
    record_audit(current_user, "Added Onboarding Task", f"EmployeeID:{employee_id}", title)
    db.session.commit()
    flash("Onboarding task added.", "success")
    return redirect(url_for("onboarding.index"))
