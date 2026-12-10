"""Attendance check-in/out, working-hour calculation, calendar, and team attendance views."""

import calendar
from datetime import date, datetime, time
from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy import inspect

from ..extensions import db
from ..models import AttendanceRecord, Employee
from ..permissions import record_audit
from ..time_utils import now_ist_aware, to_ist_naive, today_ist

attendance_bp = Blueprint("attendance", __name__, url_prefix="/attendance")


def _attendance_db_value(dt_aware: datetime, column_name: str):
    """Format an aware IST datetime to match the actual attendance column type in DB."""
    try:
        cols = {c["name"]: c["type"] for c in inspect(db.engine).get_columns("attendance_records")}
        col_type = cols.get(column_name)
    except Exception:
        col_type = None

    if col_type is not None:
        type_str = str(col_type).upper()
        is_tz = (
            bool(getattr(col_type, "timezone", False))
            or "WITH TIME ZONE" in type_str
            or "TIMESTAMPTZ" in type_str
            or "TIMETZ" in type_str
        )
        if "TIME" in type_str and "TIMESTAMP" not in type_str and "DATETIME" not in type_str:
            return dt_aware.timetz() if is_tz else dt_aware.time().replace(tzinfo=None)
        if is_tz:
            return dt_aware

    return dt_aware.replace(tzinfo=None)


@attendance_bp.route("")
@login_required
def index():
    today = today_ist()
    month = request.args.get("month", type=int) or today.month
    year = request.args.get("year", type=int) or today.year
    emp = current_user.employee

    today_record = None
    my_records = []
    calendar_days = []
    summary = {"present": 0, "late": 0, "absent": 0, "leave": 0, "total_hours": 0.0}

    first_day = date(year, month, 1)
    _, num_days = calendar.monthrange(year, month)
    last_day = date(year, month, num_days)

    if emp:
        today_record = AttendanceRecord.query.filter_by(employee_id=emp.id, work_date=today).first()
        my_records = (
            AttendanceRecord.query.filter(
                AttendanceRecord.employee_id == emp.id,
                AttendanceRecord.work_date >= first_day,
                AttendanceRecord.work_date <= last_day,
            )
            .order_by(AttendanceRecord.work_date.desc())
            .all()
        )
        rec_by_day = {r.work_date.day: r for r in my_records}
        for r in my_records:
            if r.status == "Present":
                summary["present"] += 1
            elif r.status == "Late":
                summary["late"] += 1
            elif r.status == "Absent":
                summary["absent"] += 1
            elif r.status == "On Leave":
                summary["leave"] += 1
            summary["total_hours"] += r.hours_worked
        summary["total_hours"] = round(summary["total_hours"], 1)

        # Build calendar grid aligned to Monday=0
        start_pad = first_day.weekday()
        for _ in range(start_pad):
            calendar_days.append(None)
        for day_num in range(1, num_days + 1):
            d = date(year, month, day_num)
            calendar_days.append({"day": day_num, "date": d, "record": rec_by_day.get(day_num), "is_today": d == today})

    # Team or organisation attendance view for Managers and HR
    team_records = []
    if current_user.role_slug == "hr_manager":
        team_records = (
            AttendanceRecord.query.filter_by(work_date=today)
            .join(Employee)
            .order_by(Employee.first_name.asc())
            .all()
        )
    elif current_user.role_slug == "line_manager" and emp:
        team_ids = [m.id for m in emp.direct_reports]
        if team_ids:
            team_records = (
                AttendanceRecord.query.filter(
                    AttendanceRecord.employee_id.in_(team_ids),
                    AttendanceRecord.work_date == today,
                )
                .join(Employee)
                .order_by(Employee.first_name.asc())
                .all()
            )

    month_name = calendar.month_name[month]
    return render_template(
        "attendance/index.html",
        today=today,
        month=month,
        year=year,
        month_name=month_name,
        today_record=today_record,
        my_records=my_records,
        calendar_days=calendar_days,
        summary=summary,
        team_records=team_records,
    )


@attendance_bp.route("/check-in", methods=["POST"])
@login_required
def check_in():
    emp = current_user.employee
    if not emp:
        flash("No linked employee profile found for attendance tracking.", "warning")
        return redirect(url_for("attendance.index"))

    now_aware = now_ist_aware()
    now_local = now_aware.replace(tzinfo=None)
    today = now_aware.date()
    db_check_in = _attendance_db_value(now_aware, "check_in_time")
    record = AttendanceRecord.query.filter_by(employee_id=emp.id, work_date=today).first()
    if record and record.check_in_time:
        flash("You have already checked in today.", "info")
        return redirect(request.form.get("next") or url_for("attendance.index"))

    status = "Late" if now_local.time() > time(9, 15) else "Present"
    if record:
        record.check_in_time = db_check_in
        record.status = status
    else:
        record = AttendanceRecord(
            employee_id=emp.id,
            work_date=today,
            check_in_time=db_check_in,
            status=status,
        )
        db.session.add(record)

    record_audit(
        current_user,
        "Attendance Check-In",
        f"Employee:{emp.employee_code}",
        f"Checked in at {now_local.strftime('%H:%M')} ({status})",
    )
    db.session.commit()
    flash(f"Checked in at {now_local.strftime('%H:%M')} — Status: {status}.", "success")
    return redirect(request.form.get("next") or url_for("attendance.index"))


@attendance_bp.route("/check-out", methods=["POST"])
@login_required
def check_out():
    emp = current_user.employee
    if not emp:
        flash("No linked employee profile found.", "warning")
        return redirect(url_for("attendance.index"))

    now_aware = now_ist_aware()
    now_local = now_aware.replace(tzinfo=None)
    today = now_aware.date()
    record = AttendanceRecord.query.filter_by(employee_id=emp.id, work_date=today).first()
    if not record or not record.check_in_time:
        flash("Please check in before checking out.", "warning")
        return redirect(request.form.get("next") or url_for("attendance.index"))

    if record.check_out_time:
        flash("You have already checked out today.", "info")
        return redirect(request.form.get("next") or url_for("attendance.index"))

    check_in_dt = to_ist_naive(record.check_in_time, fallback_date=record.work_date)
    record.check_out_time = _attendance_db_value(now_aware, "check_out_time")
    if check_in_dt is not None:
        diff_hours = max(0.1, round((now_local - check_in_dt).total_seconds() / 3600.0, 2))
    else:
        diff_hours = 0.1
    record.hours_worked = diff_hours

    record_audit(
        current_user,
        "Attendance Check-Out",
        f"Employee:{emp.employee_code}",
        f"Checked out at {now_local.strftime('%H:%M')} ({diff_hours}h)",
    )
    db.session.commit()
    flash(f"Checked out at {now_local.strftime('%H:%M')}. Total logged: {diff_hours} hrs.", "success")
    return redirect(request.form.get("next") or url_for("attendance.index"))
