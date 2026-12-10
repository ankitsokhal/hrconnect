"""Role-specific dashboards and global search."""

from datetime import date, timedelta
from flask import Blueprint, jsonify, render_template, request
from flask_login import current_user, login_required
from sqlalchemy import func

from ..extensions import db
from ..models import (
    Announcement,
    AnnouncementRead,
    Application,
    AttendanceRecord,
    Department,
    Employee,
    Interview,
    JobVacancy,
    LeaveBalance,
    LeaveRequest,
    OnboardingTask,
    PerformanceReview,
)
from ..permissions import announcement_visible_to_user
from ..time_utils import today_ist

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/")
@dashboard_bp.route("/dashboard")
@login_required
def index():
    """Dispatch each persona to its purpose-built dashboard."""
    role = current_user.role_slug
    today = today_ist()

    if role == "hr_manager":
        return _hr_manager_dashboard(today)
    if role == "recruiter":
        return _recruiter_dashboard(today)
    if role == "line_manager":
        return _line_manager_dashboard(today)
    return _employee_dashboard(today)


def _hr_manager_dashboard(today: date):
    total_employees = Employee.query.count()
    active_employees = Employee.query.filter_by(status="Active").count()
    new_joiners = Employee.query.filter(Employee.joining_date >= today - timedelta(days=30)).count()
    pending_leave = LeaveRequest.query.filter_by(status="Pending").count()
    open_vacancies = JobVacancy.query.filter_by(status="Open").count()
    pending_onboarding = OnboardingTask.query.filter_by(is_completed=False).count()

    # Department headcount chart
    dept_rows = (
        db.session.query(Department.name, func.count(Employee.id))
        .outerjoin(Employee, Department.id == Employee.department_id)
        .group_by(Department.id)
        .all()
    )
    dept_labels = [r[0] for r in dept_rows]
    dept_counts = [r[1] for r in dept_rows]

    # Attendance statistics today
    present_today = AttendanceRecord.query.filter(
        AttendanceRecord.work_date == today,
        AttendanceRecord.status.in_(["Present", "Late"]),
    ).count()
    late_today = AttendanceRecord.query.filter_by(work_date=today, status="Late").count()
    on_leave_today = AttendanceRecord.query.filter_by(work_date=today, status="On Leave").count()

    # Recruitment stage counts
    stages = ["Applied", "Screening", "Shortlisted", "Interview", "Assessment", "Offer", "Hired"]
    stage_counts = [Application.query.filter_by(stage=s).count() for s in stages]

    # Performance review progress
    total_reviews = PerformanceReview.query.count()
    completed_reviews = PerformanceReview.query.filter_by(status="Completed").count()
    self_submitted_reviews = PerformanceReview.query.filter_by(status="Self-Submitted").count()
    review_pct = round((completed_reviews / total_reviews) * 100) if total_reviews else 0

    pending_requests = (
        LeaveRequest.query.filter_by(status="Pending")
        .order_by(LeaveRequest.created_at.desc())
        .limit(5)
        .all()
    )
    onboarding_queue = (
        Employee.query.filter_by(status="Onboarding")
        .order_by(Employee.joining_date.desc())
        .all()
    )

    return render_template(
        "dashboards/hr_manager.html",
        today=today,
        total_employees=total_employees,
        active_employees=active_employees,
        new_joiners=new_joiners,
        pending_leave=pending_leave,
        open_vacancies=open_vacancies,
        pending_onboarding=pending_onboarding,
        present_today=present_today,
        late_today=late_today,
        on_leave_today=on_leave_today,
        dept_labels=dept_labels,
        dept_counts=dept_counts,
        stages=stages,
        stage_counts=stage_counts,
        total_reviews=total_reviews,
        completed_reviews=completed_reviews,
        self_submitted_reviews=self_submitted_reviews,
        review_pct=review_pct,
        pending_requests=pending_requests,
        onboarding_queue=onboarding_queue,
    )


def _employee_dashboard(today: date):
    emp = current_user.employee
    today_att = None
    week_hours = 0.0
    annual_balance = None
    leave_balances = []
    my_review = None
    my_leaves = []

    if emp:
        today_att = AttendanceRecord.query.filter_by(employee_id=emp.id, work_date=today).first()
        week_start = today - timedelta(days=today.weekday())
        week_records = AttendanceRecord.query.filter(
            AttendanceRecord.employee_id == emp.id,
            AttendanceRecord.work_date >= week_start,
        ).all()
        week_hours = round(sum(r.hours_worked for r in week_records), 1)
        leave_balances = LeaveBalance.query.filter_by(employee_id=emp.id).all()
        annual_balance = next((b for b in leave_balances if b.leave_type == "Annual"), None)
        my_review = (
            PerformanceReview.query.filter_by(employee_id=emp.id)
            .order_by(PerformanceReview.id.desc())
            .first()
        )
        my_leaves = (
            LeaveRequest.query.filter_by(employee_id=emp.id)
            .order_by(LeaveRequest.created_at.desc())
            .limit(4)
            .all()
        )

    # Audience-filtered active announcements
    raw_announcements = (
        Announcement.query.filter_by(is_archived=False)
        .order_by(Announcement.published_at.desc())
        .all()
    )
    visible_announcements = [a for a in raw_announcements if announcement_visible_to_user(a, current_user)][:4]
    read_ids = {
        r.announcement_id
        for r in AnnouncementRead.query.filter_by(user_id=current_user.id).all()
    }

    pending_tasks = []
    if not today_att or not today_att.check_in_time:
        pending_tasks.append({"title": "Record today's attendance check-in", "url": "/attendance", "badge": "Today"})
    if my_review and my_review.status in ("Pending", "In Progress"):
        pending_tasks.append({"title": f"Submit self-assessment ({my_review.cycle.name})", "url": f"/performance/reviews/{my_review.id}", "badge": "Appraisal"})
    unread_count = sum(1 for a in visible_announcements if a.id not in read_ids)
    if unread_count:
        pending_tasks.append({"title": f"Read {unread_count} unread HR notice(s)", "url": "/communication", "badge": "Notice"})

    return render_template(
        "dashboards/employee.html",
        today=today,
        emp=emp,
        today_att=today_att,
        week_hours=week_hours,
        annual_balance=annual_balance,
        leave_balances=leave_balances,
        my_review=my_review,
        my_leaves=my_leaves,
        announcements=visible_announcements,
        read_ids=read_ids,
        pending_tasks=pending_tasks,
    )


def _recruiter_dashboard(today: date):
    open_vacancies = JobVacancy.query.filter_by(status="Open").count()
    total_applicants = Application.query.count()
    shortlisted = Application.query.filter(Application.stage.in_(["Shortlisted", "Interview", "Assessment"])).count()
    scheduled_interviews = Interview.query.filter_by(status="Scheduled").count()

    stages = ["Applied", "Screening", "Shortlisted", "Interview", "Assessment", "Offer", "Hired", "Rejected"]
    stage_counts = [Application.query.filter_by(stage=s).count() for s in stages]

    upcoming_interviews = (
        Interview.query.filter_by(status="Scheduled")
        .order_by(Interview.scheduled_for.asc())
        .limit(5)
        .all()
    )
    recent_apps = (
        Application.query.order_by(Application.updated_at.desc())
        .limit(6)
        .all()
    )
    ready_handover = Application.query.filter_by(stage="Hired", handed_over_to_onboarding=False).all()

    return render_template(
        "dashboards/recruiter.html",
        today=today,
        open_vacancies=open_vacancies,
        total_applicants=total_applicants,
        shortlisted=shortlisted,
        scheduled_interviews=scheduled_interviews,
        stages=stages,
        stage_counts=stage_counts,
        upcoming_interviews=upcoming_interviews,
        recent_apps=recent_apps,
        ready_handover=ready_handover,
    )


def _line_manager_dashboard(today: date):
    emp = current_user.employee
    team_members = Employee.query.filter_by(manager_id=emp.id).all() if emp else []
    team_ids = [m.id for m in team_members]

    present_today = 0
    on_leave_today = 0
    team_attendance_today = {}
    if team_ids:
        today_records = AttendanceRecord.query.filter(
            AttendanceRecord.employee_id.in_(team_ids),
            AttendanceRecord.work_date == today,
        ).all()
        for r in today_records:
            team_attendance_today[r.employee_id] = r
            if r.status in ("Present", "Late"):
                present_today += 1
            elif r.status == "On Leave":
                on_leave_today += 1

    pending_approvals = (
        LeaveRequest.query.filter(
            LeaveRequest.employee_id.in_(team_ids),
            LeaveRequest.status == "Pending",
        ).order_by(LeaveRequest.created_at.desc()).all()
        if team_ids
        else []
    )
    team_reviews = (
        PerformanceReview.query.filter(PerformanceReview.employee_id.in_(team_ids)).all()
        if team_ids
        else []
    )

    # Team attendance last 5 weekdays chart
    chart_days = []
    chart_present = []
    for offset in range(6, -1, -1):
        d = today - timedelta(days=offset)
        if d.weekday() >= 5:
            continue
        chart_days.append(d.strftime("%a %d"))
        cnt = (
            AttendanceRecord.query.filter(
                AttendanceRecord.employee_id.in_(team_ids),
                AttendanceRecord.work_date == d,
                AttendanceRecord.status.in_(["Present", "Late"]),
            ).count()
            if team_ids
            else 0
        )
        chart_present.append(cnt)

    return render_template(
        "dashboards/line_manager.html",
        today=today,
        team_members=team_members,
        team_attendance_today=team_attendance_today,
        present_today=present_today,
        on_leave_today=on_leave_today,
        pending_approvals=pending_approvals,
        team_reviews=team_reviews,
        chart_days=chart_days,
        chart_present=chart_present,
    )


@dashboard_bp.route("/search")
@login_required
def global_search():
    """Global search endpoint across employees, announcements, and vacancies (if permitted)."""
    q = (request.args.get("q") or "").strip()
    results = []
    if len(q) >= 2:
        like_q = f"%{q}%"
        emps = (
            Employee.query.filter(
                (Employee.first_name.ilike(like_q))
                | (Employee.last_name.ilike(like_q))
                | (Employee.employee_code.ilike(like_q))
                | (Employee.work_email.ilike(like_q))
            )
            .limit(5)
            .all()
        )
        for e in emps:
            results.append(
                {
                    "type": "Employee",
                    "title": f"{e.full_name} ({e.employee_code})",
                    "subtitle": f"{e.designation.title} · {e.department.name}",
                    "url": f"/employees/{e.id}",
                }
            )

        if current_user.role_slug in ("hr_manager", "recruiter"):
            vacs = JobVacancy.query.filter(JobVacancy.title.ilike(like_q)).limit(4).all()
            for v in vacs:
                results.append(
                    {
                        "type": "Vacancy",
                        "title": f"{v.title} ({v.code})",
                        "subtitle": f"{v.department.name} · {v.status}",
                        "url": "/recruitment",
                    }
                )

        anns = Announcement.query.filter(Announcement.title.ilike(like_q)).limit(4).all()
        for a in anns:
            if announcement_visible_to_user(a, current_user):
                results.append(
                    {
                        "type": "Notice",
                        "title": a.title,
                        "subtitle": f"{a.category} · {a.priority}",
                        "url": f"/communication/{a.id}",
                    }
                )

    return jsonify({"query": q, "results": results})
