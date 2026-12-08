"""Leave application, balances, manager/HR approvals, and history."""

from datetime import date, datetime, timezone
from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from ..extensions import db
from ..models import Employee, LeaveBalance, LeaveRequest, Notification, Role
from ..permissions import record_audit, roles_required

leave_bp = Blueprint("leave", __name__, url_prefix="/leave")


@leave_bp.route("")
@login_required
def index():
    emp = current_user.employee
    balances = LeaveBalance.query.filter_by(employee_id=emp.id).all() if emp else []
    my_requests = (
        LeaveRequest.query.filter_by(employee_id=emp.id)
        .order_by(LeaveRequest.created_at.desc())
        .all()
        if emp
        else []
    )

    pending_approvals = []
    all_history = []
    if current_user.role_slug == "hr_manager":
        pending_approvals = (
            LeaveRequest.query.filter_by(status="Pending")
            .order_by(LeaveRequest.created_at.asc())
            .all()
        )
        all_history = (
            LeaveRequest.query.filter(LeaveRequest.status != "Pending")
            .order_by(LeaveRequest.reviewed_at.desc())
            .limit(15)
            .all()
        )
    elif current_user.role_slug == "line_manager" and emp:
        team_ids = [m.id for m in emp.direct_reports]
        if team_ids:
            pending_approvals = (
                LeaveRequest.query.filter(
                    LeaveRequest.employee_id.in_(team_ids),
                    LeaveRequest.status == "Pending",
                )
                .order_by(LeaveRequest.created_at.asc())
                .all()
            )
            all_history = (
                LeaveRequest.query.filter(
                    LeaveRequest.employee_id.in_(team_ids),
                    LeaveRequest.status != "Pending",
                )
                .order_by(LeaveRequest.reviewed_at.desc())
                .limit(15)
                .all()
            )

    return render_template(
        "leave/index.html",
        balances=balances,
        my_requests=my_requests,
        pending_approvals=pending_approvals,
        all_history=all_history,
        today=date.today(),
    )


@leave_bp.route("/apply", methods=["POST"])
@login_required
def apply():
    emp = current_user.employee
    if not emp:
        flash("No linked employee profile found.", "danger")
        return redirect(url_for("leave.index"))

    leave_type = (request.form.get("leave_type") or "Annual").strip()
    start_str = request.form.get("start_date") or ""
    end_str = request.form.get("end_date") or ""
    reason = (request.form.get("reason") or "").strip()

    if not start_str or not end_str or not reason:
        flash("Leave type, start date, end date, and reason are required.", "danger")
        return redirect(url_for("leave.index"))

    try:
        start_date = date.fromisoformat(start_str)
        end_date = date.fromisoformat(end_str)
    except ValueError:
        flash("Invalid date format provided.", "danger")
        return redirect(url_for("leave.index"))

    if end_date < start_date:
        flash("End date cannot be earlier than start date.", "danger")
        return redirect(url_for("leave.index"))

    days_requested = float((end_date - start_date).days + 1)
    balance = LeaveBalance.query.filter_by(employee_id=emp.id, leave_type=leave_type).first()
    if balance and days_requested > balance.remaining_days:
        flash(
            f"Insufficient {leave_type} leave balance ({balance.remaining_days} days remaining, "
            f"requested {days_requested} days).",
            "danger",
        )
        return redirect(url_for("leave.index"))

    req = LeaveRequest(
        employee_id=emp.id,
        leave_type=leave_type,
        start_date=start_date,
        end_date=end_date,
        days_requested=days_requested,
        reason=reason,
        status="Pending",
    )
    db.session.add(req)

    # Notify Line Manager and HR Manager
    recipients = []
    if emp.manager and emp.manager.user:
        recipients.append(emp.manager.user)
    hr_role = Role.query.filter_by(slug="hr_manager").first()
    if hr_role:
        for u in hr_role.users:
            if u not in recipients and u.id != current_user.id:
                recipients.append(u)

    for rec_user in recipients:
        db.session.add(
            Notification(
                user_id=rec_user.id,
                category="Leave",
                title=f"Leave Request: {emp.full_name} ({days_requested:.0f}d)",
                event_description=f"{emp.full_name} requested {leave_type} leave ({start_date} to {end_date}).",
                required_action="Review team coverage and approve or reject request",
                responsible_user=rec_user.full_name,
                deadline_label=f"Starts {start_date.strftime('%d %b %Y')}",
                action_url="/leave",
            )
        )

    record_audit(
        current_user,
        "Submitted Leave Request",
        f"Employee:{emp.employee_code}",
        f"{leave_type}: {days_requested:.0f} days ({start_date} to {end_date})",
    )
    db.session.commit()
    flash(f"Leave request for {days_requested:.0f} day(s) submitted for approval.", "success")
    return redirect(url_for("leave.index"))


@leave_bp.route("/<int:req_id>/decision", methods=["POST"])
@login_required
@roles_required("hr_manager", "line_manager")
def decision(req_id: int):
    leave_req = LeaveRequest.query.get_or_404(req_id)

    # Line Managers can only approve/reject direct reports
    if current_user.role_slug == "line_manager":
        if not current_user.employee or leave_req.employee.manager_id != current_user.employee.id:
            abort(403)

    if leave_req.status != "Pending":
        flash("This leave request has already been processed.", "info")
        return redirect(request.form.get("next") or url_for("leave.index"))

    action = (request.form.get("decision") or "").strip().lower()
    comment = (request.form.get("reviewer_comment") or "").strip()

    if action not in ("approve", "reject"):
        flash("Invalid decision action.", "danger")
        return redirect(url_for("leave.index"))

    if action == "approve":
        leave_req.status = "Approved"
        balance = LeaveBalance.query.filter_by(
            employee_id=leave_req.employee_id,
            leave_type=leave_req.leave_type,
        ).first()
        if balance:
            balance.used_days = round(balance.used_days + leave_req.days_requested, 1)
    else:
        leave_req.status = "Rejected"

    leave_req.reviewer_name = current_user.full_name
    leave_req.reviewer_comment = comment or f"{leave_req.status} by {current_user.full_name}"
    leave_req.reviewed_at = datetime.now(timezone.utc).replace(tzinfo=None)

    # Notify requesting employee
    if leave_req.employee.user:
        db.session.add(
            Notification(
                user_id=leave_req.employee.user.id,
                category="Leave",
                title=f"Leave Request {leave_req.status}",
                event_description=(
                    f"Your {leave_req.leave_type} leave ({leave_req.start_date} to {leave_req.end_date}) "
                    f"was {leave_req.status.lower()} by {current_user.full_name}."
                ),
                required_action="View updated leave balance and schedule",
                responsible_user=leave_req.employee.full_name,
                deadline_label="Completed",
                action_url="/leave",
            )
        )

    record_audit(
        current_user,
        f"Leave Request {leave_req.status}",
        f"Employee:{leave_req.employee.employee_code}",
        f"{leave_req.leave_type} ({leave_req.days_requested:.0f}d) - {leave_req.reviewer_comment}",
    )
    db.session.commit()
    flash(f"Leave request for {leave_req.employee.full_name} {leave_req.status.lower()}.", "success")
    return redirect(request.form.get("next") or url_for("leave.index"))
