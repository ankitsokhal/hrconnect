"""Recruitment management: vacancies, Kanban pipeline, candidates, interviews, offers, and onboarding handover."""

from datetime import date, datetime
from flask import Blueprint, flash, jsonify, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from ..extensions import db
from ..models import (
    Application,
    Candidate,
    Department,
    Designation,
    Employee,
    Interview,
    JobVacancy,
    LeaveBalance,
    Notification,
    Offer,
    OnboardingTask,
    RECRUITMENT_STAGES,
    Role,
    User,
)
from ..permissions import record_audit, roles_required

recruitment_bp = Blueprint("recruitment", __name__, url_prefix="/recruitment")


@recruitment_bp.route("")
@login_required
@roles_required("hr_manager", "recruiter")
def index():
    vacancy_id = request.args.get("vacancy_id", type=int)
    q = (request.args.get("q") or "").strip()

    vacancies = JobVacancy.query.order_by(JobVacancy.created_at.desc()).all()
    departments = Department.query.order_by(Department.name.asc()).all()

    app_query = Application.query.join(Candidate).join(JobVacancy)
    if vacancy_id:
        app_query = app_query.filter(Application.vacancy_id == vacancy_id)
    if q:
        like_q = f"%{q}%"
        app_query = app_query.filter(
            (Candidate.full_name.ilike(like_q))
            | (Candidate.skills.ilike(like_q))
            | (JobVacancy.title.ilike(like_q))
        )

    applications = app_query.order_by(Application.updated_at.desc()).all()
    kanban = {stage: [] for stage in RECRUITMENT_STAGES}
    for app_obj in applications:
        kanban.setdefault(app_obj.stage, []).append(app_obj)

    return render_template(
        "recruitment/index.html",
        vacancies=vacancies,
        departments=departments,
        applications=applications,
        kanban=kanban,
        stages=RECRUITMENT_STAGES,
        vacancy_id=vacancy_id,
        q=q,
    )


@recruitment_bp.route("/vacancies", methods=["POST"])
@login_required
@roles_required("hr_manager", "recruiter")
def create_vacancy():
    title = (request.form.get("title") or "").strip()
    department_id = request.form.get("department_id", type=int)
    location = (request.form.get("location") or "London Hybrid").strip()
    salary_range = (request.form.get("salary_range") or "£50,000 - £65,000").strip()
    openings = request.form.get("openings", type=int) or 1
    hiring_manager = (request.form.get("hiring_manager") or "David Okafor").strip()
    description = (request.form.get("description") or "").strip()

    if not title or not department_id:
        flash("Vacancy title and department are required.", "danger")
        return redirect(url_for("recruitment.index"))

    code = f"VAC-2026-{JobVacancy.query.count() + 1:02d}"
    vac = JobVacancy(
        code=code,
        title=title,
        department_id=department_id,
        location=location,
        salary_range=salary_range,
        openings=openings,
        hiring_manager=hiring_manager,
        description=description,
    )
    db.session.add(vac)
    record_audit(current_user, "Created Job Vacancy", f"Vacancy:{code}", title)
    db.session.commit()
    flash(f"Job vacancy '{title}' ({code}) opened.", "success")
    return redirect(url_for("recruitment.index"))


@recruitment_bp.route("/vacancies/<int:vac_id>/status", methods=["POST"])
@login_required
@roles_required("hr_manager", "recruiter")
def update_vacancy_status(vac_id: int):
    vac = JobVacancy.query.get_or_404(vac_id)
    new_status = request.form.get("status")
    if new_status in ("Open", "On Hold", "Closed"):
        vac.status = new_status
        record_audit(current_user, "Updated Vacancy Status", f"Vacancy:{vac.code}", new_status)
        db.session.commit()
        flash(f"Vacancy {vac.code} set to {new_status}.", "success")
    return redirect(url_for("recruitment.index"))


@recruitment_bp.route("/candidates", methods=["POST"])
@login_required
@roles_required("hr_manager", "recruiter")
def add_candidate():
    full_name = (request.form.get("full_name") or "").strip()
    email = (request.form.get("email") or "").strip().lower()
    phone = (request.form.get("phone") or "").strip()
    location = (request.form.get("location") or "London, UK").strip()
    experience_years = request.form.get("experience_years", type=int) or 2
    current_title = (request.form.get("current_title") or "Specialist").strip()
    source = (request.form.get("source") or "LinkedIn").strip()
    skills = (request.form.get("skills") or "").strip()
    vacancy_id = request.form.get("vacancy_id", type=int)
    resume_summary = (request.form.get("resume_summary") or "").strip()

    if not all([full_name, email, vacancy_id]):
        flash("Candidate name, email, and target vacancy are required.", "danger")
        return redirect(url_for("recruitment.index"))

    cand = Candidate.query.filter_by(email=email).first()
    if not cand:
        cand = Candidate(
            full_name=full_name,
            email=email,
            phone=phone,
            location=location,
            experience_years=experience_years,
            current_title=current_title,
            source=source,
            skills=skills,
            resume_filename=f"{full_name.lower().replace(' ', '_')}_cv.pdf",
            resume_summary=resume_summary or f"{experience_years} years experience in {skills}.",
        )
        db.session.add(cand)
        db.session.flush()

    application = Application(
        candidate_id=cand.id,
        vacancy_id=vacancy_id,
        stage="Applied",
        recruiter_notes=f"Added by {current_user.full_name}.",
    )
    db.session.add(application)
    record_audit(current_user, "Added Candidate Application", f"Candidate:{cand.full_name}", f"Vacancy #{vacancy_id}")
    db.session.commit()
    flash(f"Candidate '{cand.full_name}' added to pipeline.", "success")
    return redirect(url_for("recruitment.index"))


@recruitment_bp.route("/candidates/<int:app_id>")
@login_required
@roles_required("hr_manager", "recruiter")
def candidate_detail(app_id: int):
    application = Application.query.get_or_404(app_id)
    return render_template(
        "recruitment/candidate.html",
        application=application,
        stages=RECRUITMENT_STAGES,
    )


@recruitment_bp.route("/applications/<int:app_id>/stage", methods=["POST"])
@login_required
@roles_required("hr_manager", "recruiter")
def update_stage(app_id: int):
    application = Application.query.get_or_404(app_id)
    data = request.get_json(silent=True) or {}
    new_stage = data.get("stage") or request.form.get("stage")
    notes = request.form.get("recruiter_notes")

    if new_stage not in RECRUITMENT_STAGES:
        if request.is_json:
            return jsonify({"error": "Invalid stage"}), 400
        flash("Invalid recruitment stage selected.", "danger")
        return redirect(url_for("recruitment.candidate_detail", app_id=app_id))

    old_stage = application.stage
    application.stage = new_stage
    if notes is not None:
        application.recruiter_notes = notes.strip()

    record_audit(
        current_user,
        "Updated Candidate Stage",
        f"Candidate:{application.candidate.full_name}",
        f"{old_stage} -> {new_stage}",
    )
    db.session.commit()

    if request.is_json:
        return jsonify({"ok": True, "stage": new_stage})

    flash(f"Moved {application.candidate.full_name} from {old_stage} to {new_stage}.", "success")
    next_url = request.form.get("next") or url_for("recruitment.candidate_detail", app_id=app_id)
    return redirect(next_url)


@recruitment_bp.route("/interviews")
@login_required
@roles_required("hr_manager", "recruiter", "line_manager")
def interviews():
    upcoming = Interview.query.order_by(Interview.scheduled_for.asc()).all()
    applications = Application.query.filter(Application.stage.notin_(["Hired", "Rejected"])).all()
    return render_template(
        "recruitment/interviews.html",
        interviews=upcoming,
        applications=applications,
    )


@recruitment_bp.route("/applications/<int:app_id>/interviews", methods=["POST"])
@login_required
@roles_required("hr_manager", "recruiter")
def schedule_interview(app_id: int):
    application = Application.query.get_or_404(app_id)
    round_name = (request.form.get("round_name") or "Technical & Culture Round").strip()
    scheduled_str = request.form.get("scheduled_for") or ""
    interviewer_name = (request.form.get("interviewer_name") or "David Okafor").strip()
    mode = (request.form.get("mode") or "Video Call").strip()

    try:
        scheduled_for = datetime.fromisoformat(scheduled_str)
    except ValueError:
        flash("Please provide a valid interview date and time.", "danger")
        return redirect(url_for("recruitment.candidate_detail", app_id=app_id))

    interview = Interview(
        application_id=application.id,
        round_name=round_name,
        scheduled_for=scheduled_for,
        interviewer_name=interviewer_name,
        mode=mode,
        status="Scheduled",
    )
    db.session.add(interview)
    if application.stage in ("Applied", "Screening", "Shortlisted"):
        application.stage = "Interview"

    # Notify interviewer if they have a user account
    interviewer_user = User.query.filter_by(full_name=interviewer_name).first()
    if interviewer_user:
        db.session.add(
            Notification(
                user_id=interviewer_user.id,
                category="Interview",
                title=f"Interview Scheduled: {application.candidate.full_name}",
                event_description=f"{round_name} for {application.vacancy.title} ({mode}).",
                required_action="Review candidate CV and prepare interview questions",
                responsible_user=interviewer_name,
                deadline_label=scheduled_for.strftime("%d %b %Y %H:%M"),
                action_url="/recruitment/interviews",
            )
        )

    record_audit(
        current_user,
        "Scheduled Interview",
        f"Candidate:{application.candidate.full_name}",
        f"{round_name} with {interviewer_name}",
    )
    db.session.commit()
    flash("Interview scheduled and participant notified.", "success")
    return redirect(request.form.get("next") or url_for("recruitment.candidate_detail", app_id=app_id))


@recruitment_bp.route("/interviews/<int:interview_id>/feedback", methods=["POST"])
@login_required
@roles_required("hr_manager", "recruiter", "line_manager")
def submit_interview_feedback(interview_id: int):
    interview = Interview.query.get_or_404(interview_id)
    interview.feedback = (request.form.get("feedback") or "").strip()
    interview.recommendation = (request.form.get("recommendation") or "Yes").strip()
    interview.status = "Completed"

    record_audit(
        current_user,
        "Submitted Interview Feedback",
        f"Candidate:{interview.application.candidate.full_name}",
        f"Recommendation: {interview.recommendation}",
    )
    db.session.commit()
    flash("Interview feedback saved.", "success")
    return redirect(request.form.get("next") or url_for("recruitment.interviews"))


@recruitment_bp.route("/applications/<int:app_id>/offer", methods=["POST"])
@login_required
@roles_required("hr_manager", "recruiter")
def manage_offer(app_id: int):
    application = Application.query.get_or_404(app_id)
    salary = (request.form.get("offered_salary") or "").strip()
    start_str = request.form.get("proposed_start_date") or ""
    status = request.form.get("status") or "Sent"
    notes = (request.form.get("notes") or "").strip()

    if not salary or not start_str:
        flash("Offered salary and proposed start date are required.", "danger")
        return redirect(url_for("recruitment.candidate_detail", app_id=app_id))

    start_date = date.fromisoformat(start_str)
    offer = application.offer
    if offer:
        offer.offered_salary = salary
        offer.proposed_start_date = start_date
        offer.status = status
        offer.notes = notes
    else:
        offer = Offer(
            application_id=application.id,
            offered_salary=salary,
            proposed_start_date=start_date,
            status=status,
            notes=notes,
        )
        db.session.add(offer)

    if status == "Accepted":
        application.stage = "Hired"
    elif status in ("Draft", "Sent") and application.stage not in ("Hired", "Rejected"):
        application.stage = "Offer"

    record_audit(
        current_user,
        "Updated Offer",
        f"Candidate:{application.candidate.full_name}",
        f"Status: {status} ({salary})",
    )
    db.session.commit()
    flash(f"Offer ({status}) saved for {application.candidate.full_name}.", "success")
    return redirect(url_for("recruitment.candidate_detail", app_id=app_id))


@recruitment_bp.route("/applications/<int:app_id>/handover", methods=["POST"])
@login_required
@roles_required("hr_manager", "recruiter")
def handover_to_onboarding(app_id: int):
    """Transfer a hired candidate directly into Employee & Onboarding without manual re-entry."""
    application = Application.query.get_or_404(app_id)
    if application.stage != "Hired":
        flash("Only candidates in the 'Hired' stage can be handed over to onboarding.", "warning")
        return redirect(url_for("recruitment.candidate_detail", app_id=app_id))

    if application.handed_over_to_onboarding:
        flash("This candidate has already been handed over to onboarding.", "info")
        return redirect(url_for("onboarding.index"))

    cand = application.candidate
    vac = application.vacancy
    parts = cand.full_name.split(" ", 1)
    fn = parts[0]
    ln = parts[1] if len(parts) > 1 else "Joiner"

    # Generate unique work email and employee code
    base_email = f"{fn.lower()}.{ln.lower().replace(' ', '')}@hrconnect.demo"
    work_email = base_email
    if Employee.query.filter_by(work_email=work_email).first():
        work_email = f"{fn.lower()}.{ln.lower().replace(' ', '')}.{cand.id}@hrconnect.demo"

    next_code = f"EMP-{1001 + Employee.query.count()}"
    while Employee.query.filter_by(employee_code=next_code).first():
        next_code = f"EMP-{int(next_code.split('-')[1]) + 1}"

    emp_role = Role.query.filter_by(slug="employee").first()
    user = User(email=work_email, full_name=cand.full_name, role_id=emp_role.id)
    user.set_password("DemoPass123!")
    db.session.add(user)
    db.session.flush()

    desig = Designation.query.filter(Designation.title.ilike(f"%{vac.title.split('(')[0].strip()}%")).first()
    if not desig:
        desig = Designation.query.first()

    mgr = Employee.query.filter(
        (Employee.first_name + " " + Employee.last_name) == vac.hiring_manager
    ).first()

    join_date = application.offer.proposed_start_date if application.offer else date.today()
    emp = Employee(
        employee_code=next_code,
        user_id=user.id,
        first_name=fn,
        last_name=ln,
        work_email=work_email,
        personal_email=cand.email,
        phone=cand.phone,
        work_location=vac.location,
        employment_type=vac.employment_type,
        compensation_band=application.offer.offered_salary if application.offer else vac.salary_range,
        status="Onboarding",
        joining_date=join_date,
        department_id=vac.department_id,
        designation_id=desig.id,
        manager_id=mgr.id if mgr else None,
    )
    db.session.add(emp)
    db.session.flush()

    for ltype, days in [("Annual", 25.0), ("Sick", 10.0), ("Personal", 5.0)]:
        db.session.add(LeaveBalance(employee_id=emp.id, leave_type=ltype, total_days=days, used_days=0.0))

    checklist_items = [
        ("Collect signed offer & right-to-work verification", "HR Compliance", "Elena Rostova"),
        ("Provision laptop, email & Slack/GitHub SSO", "IT Setup", "IT Operations"),
        ("Complete HR Connect induction & policy briefing", "Induction", "Hannah Alvarez"),
        ("Attend Day-1 welcome with hiring manager", "Induction", vac.hiring_manager or "Line Manager"),
    ]
    for title, cat, owner in checklist_items:
        db.session.add(
            OnboardingTask(
                employee_id=emp.id,
                title=title,
                category=cat,
                assigned_owner=owner,
                due_date=join_date,
            )
        )

    application.handed_over_to_onboarding = True
    application.onboarded_employee_id = emp.id

    # Notify HR Managers
    hr_role = Role.query.filter_by(slug="hr_manager").first()
    if hr_role:
        for hr_user in hr_role.users:
            db.session.add(
                Notification(
                    user_id=hr_user.id,
                    category="Onboarding",
                    title=f"Candidate Handed Over: {emp.full_name}",
                    event_description=f"{current_user.full_name} transferred {emp.full_name} ({vac.title}) into Onboarding.",
                    required_action="Verify compliance tasks and confirm equipment readiness",
                    responsible_user=hr_user.full_name,
                    deadline_label=f"Start: {join_date.strftime('%d %b %Y')}",
                    action_url="/onboarding",
                )
            )

    record_audit(
        current_user,
        "Onboarding Handover",
        f"Employee:{emp.employee_code}",
        f"Transferred hired candidate {cand.full_name} from {vac.code}",
    )
    db.session.commit()
    flash(f"{emp.full_name} ({emp.employee_code}) handed over to Onboarding with a 4-item checklist!", "success")
    return redirect(url_for("onboarding.index"))
