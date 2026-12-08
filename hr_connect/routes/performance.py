"""Performance management: cycles, objectives/KPIs, self-assessments, and manager evaluations."""

from datetime import date, datetime, timezone
from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from ..extensions import db
from ..models import (
    Employee,
    Notification,
    PerformanceCycle,
    PerformanceGoal,
    PerformanceReview,
)
from ..permissions import record_audit, roles_required

performance_bp = Blueprint("performance", __name__, url_prefix="/performance")


def _can_access_review(user, review: PerformanceReview) -> bool:
    if user.role_slug == "hr_manager":
        return True
    if user.employee and review.employee_id == user.employee.id:
        return True
    if user.role_slug == "line_manager" and user.employee:
        if review.employee.manager_id == user.employee.id:
            return True
    return False


@performance_bp.route("")
@login_required
def index():
    cycles = PerformanceCycle.query.order_by(PerformanceCycle.start_date.desc()).all()
    emp = current_user.employee
    my_reviews = PerformanceReview.query.filter_by(employee_id=emp.id).all() if emp else []

    team_reviews = []
    if current_user.role_slug == "hr_manager":
        team_reviews = PerformanceReview.query.order_by(PerformanceReview.id.desc()).all()
    elif current_user.role_slug == "line_manager" and emp:
        team_ids = [m.id for m in emp.direct_reports]
        if team_ids:
            team_reviews = PerformanceReview.query.filter(
                PerformanceReview.employee_id.in_(team_ids)
            ).all()

    return render_template(
        "performance/index.html",
        cycles=cycles,
        my_reviews=my_reviews,
        team_reviews=team_reviews,
        today=date.today(),
    )


@performance_bp.route("/cycles", methods=["POST"])
@login_required
@roles_required("hr_manager")
def create_cycle():
    name = (request.form.get("name") or "").strip()
    period_label = (request.form.get("period_label") or "").strip()
    deadline_str = request.form.get("deadline_date") or ""

    if not name or not period_label or not deadline_str:
        flash("Cycle name, period label, and deadline date are required.", "danger")
        return redirect(url_for("performance.index"))

    cycle = PerformanceCycle(
        name=name,
        period_label=period_label,
        start_date=date.today(),
        deadline_date=date.fromisoformat(deadline_str),
        status="Active",
    )
    db.session.add(cycle)
    db.session.flush()

    active_emps = Employee.query.filter(Employee.status.in_(["Active", "On Leave"])).all()
    for emp in active_emps:
        reviewer = emp.manager.full_name if emp.manager else "Elena Rostova"
        pr = PerformanceReview(
            cycle_id=cycle.id,
            employee_id=emp.id,
            reviewer_name=reviewer,
            status="Pending",
        )
        db.session.add(pr)
        db.session.flush()
        db.session.add(
            PerformanceGoal(
                review_id=pr.id,
                title=f"Core Role Delivery ({emp.designation.title})",
                kpi_metric="Meet quarterly sprint/operational milestones with peer review quality",
                progress_percent=0,
                status="In Progress",
            )
        )
        if emp.user:
            db.session.add(
                Notification(
                    user_id=emp.user.id,
                    category="Performance",
                    title=f"New Review Cycle: {name}",
                    event_description=f"HR initiated {name} ({period_label}).",
                    required_action="Review assigned objectives and prepare self-assessment",
                    responsible_user=emp.full_name,
                    deadline_label=f"Due {cycle.deadline_date.strftime('%d %b %Y')}",
                    action_url=f"/performance/reviews/{pr.id}",
                )
            )

    record_audit(current_user, "Initiated Performance Cycle", f"Cycle:{name}", f"{len(active_emps)} reviews opened")
    db.session.commit()
    flash(f"Performance cycle '{name}' initiated for {len(active_emps)} active employees.", "success")
    return redirect(url_for("performance.index"))


@performance_bp.route("/reviews/<int:review_id>")
@login_required
def review_detail(review_id: int):
    review = PerformanceReview.query.get_or_404(review_id)
    if not _can_access_review(current_user, review):
        abort(403)

    is_owner = bool(current_user.employee and current_user.employee.id == review.employee_id)
    is_reviewer = current_user.role_slug == "hr_manager" or (
        current_user.role_slug == "line_manager"
        and current_user.employee
        and review.employee.manager_id == current_user.employee.id
    )

    return render_template(
        "performance/review.html",
        review=review,
        is_owner=is_owner,
        is_reviewer=is_reviewer,
    )


@performance_bp.route("/reviews/<int:review_id>/goal", methods=["POST"])
@login_required
def manage_goal(review_id: int):
    review = PerformanceReview.query.get_or_404(review_id)
    if not _can_access_review(current_user, review):
        abort(403)

    goal_id = request.form.get("goal_id", type=int)
    if goal_id:
        goal = PerformanceGoal.query.filter_by(id=goal_id, review_id=review.id).first_or_404()
        prog = max(0, min(100, request.form.get("progress_percent", type=int) or 0))
        goal.progress_percent = prog
        goal.status = "Completed" if prog == 100 else "In Progress"
        if review.status == "Pending":
            review.status = "In Progress"
        flash(f"Updated progress for '{goal.title}' to {prog}%.", "success")
    else:
        title = (request.form.get("title") or "").strip()
        kpi_metric = (request.form.get("kpi_metric") or "").strip()
        if not title or not kpi_metric:
            flash("Objective title and KPI metric are required.", "danger")
            return redirect(url_for("performance.review_detail", review_id=review_id))
        goal = PerformanceGoal(
            review_id=review.id,
            title=title,
            kpi_metric=kpi_metric,
            progress_percent=0,
            status="In Progress",
        )
        db.session.add(goal)
        if review.status == "Pending":
            review.status = "In Progress"
        flash(f"Added objective '{title}'.", "success")

    record_audit(current_user, "Updated Performance Goal", f"Review:#{review.id}", review.employee.full_name)
    db.session.commit()
    return redirect(url_for("performance.review_detail", review_id=review_id))


@performance_bp.route("/reviews/<int:review_id>/self-assess", methods=["POST"])
@login_required
def submit_self_assessment(review_id: int):
    review = PerformanceReview.query.get_or_404(review_id)
    if not (current_user.employee and current_user.employee.id == review.employee_id) and current_user.role_slug != "hr_manager":
        abort(403)

    text = (request.form.get("self_assessment") or "").strip()
    submit_mode = request.form.get("submit_mode") or "submit"
    if not text:
        flash("Please provide your self-assessment reflection before saving.", "danger")
        return redirect(url_for("performance.review_detail", review_id=review_id))

    review.self_assessment = text
    if submit_mode == "submit":
        review.status = "Self-Submitted"
        review.self_submitted_at = datetime.now(timezone.utc).replace(tzinfo=None)
        if review.employee.manager and review.employee.manager.user:
            db.session.add(
                Notification(
                    user_id=review.employee.manager.user.id,
                    category="Performance",
                    title=f"Self-Assessment Submitted: {review.employee.full_name}",
                    event_description=f"{review.employee.full_name} submitted their {review.cycle.name} self-assessment.",
                    required_action="Provide contextual manager feedback and development plan",
                    responsible_user=review.employee.manager.full_name,
                    deadline_label=f"Due {review.cycle.deadline_date.strftime('%d %b %Y')}",
                    action_url=f"/performance/reviews/{review.id}",
                )
            )
        flash("Self-assessment submitted to your line manager!", "success")
    else:
        if review.status == "Pending":
            review.status = "In Progress"
        flash("Self-assessment draft saved.", "info")

    record_audit(current_user, "Updated Self-Assessment", f"Review:#{review.id}", f"Status: {review.status}")
    db.session.commit()
    return redirect(url_for("performance.review_detail", review_id=review_id))


@performance_bp.route("/reviews/<int:review_id>/manager-evaluate", methods=["POST"])
@login_required
@roles_required("hr_manager", "line_manager")
def manager_evaluate(review_id: int):
    review = PerformanceReview.query.get_or_404(review_id)
    if not _can_access_review(current_user, review):
        abort(403)

    feedback = (request.form.get("manager_feedback") or "").strip()
    dev_areas = (request.form.get("development_areas") or "").strip()
    summary = (request.form.get("overall_summary") or "Exceeding Expectations").strip()

    if not feedback:
        flash("Contextual manager feedback is required to complete the evaluation.", "danger")
        return redirect(url_for("performance.review_detail", review_id=review_id))

    review.manager_feedback = feedback
    review.development_areas = dev_areas
    review.overall_summary = summary
    review.status = "Completed"
    review.completed_at = datetime.now(timezone.utc).replace(tzinfo=None)

    if review.employee.user:
        db.session.add(
            Notification(
                user_id=review.employee.user.id,
                category="Performance",
                title=f"Performance Review Completed ({review.cycle.name})",
                event_description=f"{current_user.full_name} completed your performance evaluation.",
                required_action="Read your manager feedback and development plan",
                responsible_user=review.employee.full_name,
                deadline_label="Completed",
                action_url=f"/performance/reviews/{review.id}",
            )
        )

    record_audit(
        current_user,
        "Completed Performance Review",
        f"Employee:{review.employee.employee_code}",
        f"Summary: {summary}",
    )
    db.session.commit()
    flash(f"Performance review for {review.employee.full_name} marked Completed.", "success")
    return redirect(url_for("performance.review_detail", review_id=review_id))
