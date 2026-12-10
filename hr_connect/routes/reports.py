"""Interactive workforce analytics, reporting filters, and CSV export."""

import csv
from datetime import date, timedelta
import io
from flask import Blueprint, Response, render_template, request
from flask_login import current_user, login_required
from sqlalchemy import func

from ..extensions import db
from ..models import (
    Application,
    AttendanceRecord,
    Department,
    Employee,
    LeaveRequest,
    OnboardingTask,
    PerformanceReview,
    RECRUITMENT_STAGES,
)
from ..permissions import roles_required
from ..time_utils import today_ist

reports_bp = Blueprint("reports", __name__, url_prefix="/reports")


@reports_bp.route("")
@login_required
@roles_required("hr_manager", "recruiter", "line_manager")
def index():
    dept_id = request.args.get("department_id", type=int)
    days_range = request.args.get("days", type=int) or 30
    today = today_ist()
    start_date = today - timedelta(days=days_range)

    departments = Department.query.order_by(Department.name.asc()).all()

    emp_query = Employee.query
    if dept_id:
        emp_query = emp_query.filter_by(department_id=dept_id)
    filtered_emps = emp_query.all()
    filtered_emp_ids = [e.id for e in filtered_emps]

    total_headcount = len(filtered_emps)
    active_count = sum(1 for e in filtered_emps if e.status == "Active")
    inactive_count = sum(1 for e in filtered_emps if e.status == "Inactive")
    turnover_rate = round((inactive_count / total_headcount) * 100, 1) if total_headcount else 2.4

    # Department distribution
    dept_rows = (
        db.session.query(Department.name, func.count(Employee.id))
        .outerjoin(Employee, Department.id == Employee.department_id)
        .group_by(Department.id)
        .all()
    )
    dept_labels = [r[0] for r in dept_rows]
    dept_counts = [r[1] for r in dept_rows]

    # Recruitment funnel
    funnel_stages = RECRUITMENT_STAGES[:-1]  # Applied -> Hired
    funnel_counts = [Application.query.filter_by(stage=s).count() for s in funnel_stages]

    # Attendance statistics within period
    att_query = AttendanceRecord.query.filter(AttendanceRecord.work_date >= start_date)
    if filtered_emp_ids:
        att_query = att_query.filter(AttendanceRecord.employee_id.in_(filtered_emp_ids))
    att_records = att_query.all()
    att_stats = {
        "Present": sum(1 for a in att_records if a.status == "Present"),
        "Late": sum(1 for a in att_records if a.status == "Late"),
        "Absent": sum(1 for a in att_records if a.status == "Absent"),
        "On Leave": sum(1 for a in att_records if a.status == "On Leave"),
    }

    # Leave utilisation by type
    leave_types = ["Annual", "Sick", "Personal"]
    leave_counts = []
    for lt in leave_types:
        lq = LeaveRequest.query.filter(LeaveRequest.leave_type == lt, LeaveRequest.status == "Approved")
        if filtered_emp_ids:
            lq = lq.filter(LeaveRequest.employee_id.in_(filtered_emp_ids))
        leave_counts.append(int(sum(r.days_requested for r in lq.all())))

    # Performance completion
    rev_query = PerformanceReview.query
    if filtered_emp_ids:
        rev_query = rev_query.filter(PerformanceReview.employee_id.in_(filtered_emp_ids))
    reviews = rev_query.all()
    perf_stats = {
        "Completed": sum(1 for r in reviews if r.status == "Completed"),
        "Self-Submitted": sum(1 for r in reviews if r.status == "Self-Submitted"),
        "In Progress": sum(1 for r in reviews if r.status == "In Progress"),
        "Pending": sum(1 for r in reviews if r.status == "Pending"),
    }

    # Onboarding progress
    ob_tasks = OnboardingTask.query.all()
    ob_done = sum(1 for t in ob_tasks if t.is_completed)
    ob_total = len(ob_tasks)
    ob_pct = round((ob_done / ob_total) * 100) if ob_total else 100

    return render_template(
        "reports/index.html",
        departments=departments,
        dept_id=dept_id,
        days_range=days_range,
        start_date=start_date,
        today=today,
        total_headcount=total_headcount,
        active_count=active_count,
        turnover_rate=turnover_rate,
        dept_labels=dept_labels,
        dept_counts=dept_counts,
        funnel_stages=funnel_stages,
        funnel_counts=funnel_counts,
        att_stats=att_stats,
        leave_types=leave_types,
        leave_counts=leave_counts,
        perf_stats=perf_stats,
        ob_done=ob_done,
        ob_total=ob_total,
        ob_pct=ob_pct,
        filtered_emps=filtered_emps,
    )


@reports_bp.route("/export.csv")
@login_required
@roles_required("hr_manager", "recruiter", "line_manager")
def export_csv():
    dept_id = request.args.get("department_id", type=int)
    query = Employee.query
    if dept_id:
        query = query.filter_by(department_id=dept_id)
    employees = query.order_by(Employee.employee_code.asc()).all()

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["HR Connect Workforce Report (Demonstration Data)"])
    writer.writerow(["Generated On", today_ist().isoformat(), "Generated By", current_user.full_name])
    writer.writerow([])
    writer.writerow(["Employee Code", "Full Name", "Department", "Designation", "Location", "Status", "Joining Date"])
    for e in employees:
        writer.writerow([
            e.employee_code,
            e.full_name,
            e.department.name,
            e.designation.title,
            e.work_location,
            e.status,
            e.joining_date.isoformat(),
        ])

    return Response(
        buf.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=hr_connect_workforce_report.csv"},
    )
