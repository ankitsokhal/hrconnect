"""Employee directory, 8-tab profile, HR credential provisioning, departments, and documents."""

from datetime import date
import os
import secrets
import string
from flask import (
    Blueprint,
    Response,
    abort,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    send_from_directory,
    session,
    url_for,
)
from flask_login import current_user, login_required
from werkzeug.utils import secure_filename

from ..extensions import db
from ..models import (
    AttendanceRecord,
    AuditLog,
    Department,
    Designation,
    Document,
    Employee,
    LeaveBalance,
    LeaveRequest,
    Notification,
    OnboardingTask,
    PerformanceReview,
    Role,
    User,
)
from ..permissions import (
    can_edit_employee_record,
    can_view_confidential_fields,
    can_view_employee_profile,
    record_audit,
    roles_required,
)

employees_bp = Blueprint("employees", __name__, url_prefix="/employees")


def _generate_temp_password(length: int = 12) -> str:
    alphabet = string.ascii_letters + string.digits + "!@#$"
    return "".join(secrets.choice(alphabet) for _ in range(length))


@employees_bp.route("")
@login_required
def directory():
    q = (request.args.get("q") or "").strip()
    dept_id = request.args.get("department_id", type=int)
    status = (request.args.get("status") or "").strip()

    query = Employee.query
    if q:
        like_q = f"%{q}%"
        query = query.filter(
            (Employee.first_name.ilike(like_q))
            | (Employee.last_name.ilike(like_q))
            | (Employee.employee_code.ilike(like_q))
            | (Employee.work_email.ilike(like_q))
        )
    if dept_id:
        query = query.filter_by(department_id=dept_id)
    if status:
        query = query.filter_by(status=status)

    employees = query.order_by(Employee.employee_code.asc()).all()
    departments = Department.query.order_by(Department.name.asc()).all()
    designations = Designation.query.order_by(Designation.title.asc()).all()

    return render_template(
        "employees/directory.html",
        employees=employees,
        departments=departments,
        designations=designations,
        q=q,
        dept_id=dept_id,
        status=status,
    )


@employees_bp.route("/departments", methods=["POST"])
@login_required
@roles_required("hr_manager")
def create_department():
    name = (request.form.get("name") or "").strip()
    code = (request.form.get("code") or "").strip().upper()
    head_name = (request.form.get("head_name") or "").strip()
    description = (request.form.get("description") or "").strip()
    if not name or not code:
        flash("Department name and code are required.", "danger")
        return redirect(url_for("employees.directory"))
    if Department.query.filter((Department.name == name) | (Department.code == code)).first():
        flash("A department with that name or code already exists.", "warning")
        return redirect(url_for("employees.directory"))

    dept = Department(name=name, code=code, head_name=head_name, description=description)
    db.session.add(dept)
    record_audit(current_user, "Created Department", f"Department:{code}", name)
    db.session.commit()
    flash(f"Department '{name}' added.", "success")
    return redirect(url_for("employees.directory"))


@employees_bp.route("/designations", methods=["POST"])
@login_required
@roles_required("hr_manager")
def create_designation():
    title = (request.form.get("title") or "").strip()
    level = (request.form.get("level") or "Mid").strip()
    if not title:
        flash("Designation title is required.", "danger")
        return redirect(url_for("employees.directory"))
    if Designation.query.filter_by(title=title).first():
        flash("That designation already exists.", "warning")
        return redirect(url_for("employees.directory"))
    db.session.add(Designation(title=title, level=level))
    record_audit(current_user, "Created Designation", f"Designation:{title}", f"Level: {level}")
    db.session.commit()
    flash(f"Designation '{title}' added.", "success")
    return redirect(url_for("employees.directory"))


@employees_bp.route("/new", methods=["GET", "POST"])
@login_required
@roles_required("hr_manager")
def create_employee():
    departments = Department.query.order_by(Department.name.asc()).all()
    designations = Designation.query.order_by(Designation.title.asc()).all()
    managers = Employee.query.order_by(Employee.first_name.asc()).all()
    roles = Role.query.order_by(Role.id.asc()).all()

    if request.method == "POST":
        first_name = (request.form.get("first_name") or "").strip()
        last_name = (request.form.get("last_name") or "").strip()
        work_email = (request.form.get("work_email") or "").strip().lower()
        department_id = request.form.get("department_id", type=int)
        designation_id = request.form.get("designation_id", type=int)
        manager_id = request.form.get("manager_id", type=int) or None
        role_slug = (request.form.get("role_slug") or "employee").strip()
        initial_password = (request.form.get("initial_password") or "").strip()
        must_change_password = bool(request.form.get("must_change_password"))
        status = request.form.get("status") or "Active"
        work_location = (request.form.get("work_location") or "London Hybrid").strip()
        employment_type = (request.form.get("employment_type") or "Full-Time").strip()
        compensation_band = (request.form.get("compensation_band") or "Band L3 (£50,000)").strip()
        phone = (request.form.get("phone") or "").strip()
        joining_str = request.form.get("joining_date") or date.today().isoformat()

        if not all([first_name, last_name, work_email, department_id, designation_id]):
            flash("First name, last name, work email, department, and designation are required.", "danger")
            return render_template(
                "employees/form.html",
                employee=None,
                departments=departments,
                designations=designations,
                managers=managers,
                roles=roles,
            )

        if Employee.query.filter_by(work_email=work_email).first() or User.query.filter_by(email=work_email).first():
            flash("An employee or user account with that work email already exists.", "danger")
            return render_template(
                "employees/form.html",
                employee=None,
                departments=departments,
                designations=designations,
                managers=managers,
                roles=roles,
            )

        if initial_password and len(initial_password) < 8:
            flash("Initial password must be at least 8 characters (or leave blank to auto-generate).", "danger")
            return render_template(
                "employees/form.html",
                employee=None,
                departments=departments,
                designations=designations,
                managers=managers,
                roles=roles,
            )

        raw_password = initial_password or _generate_temp_password()
        assigned_role = Role.query.filter_by(slug=role_slug).first() or Role.query.filter_by(slug="employee").first()

        joining_date = date.fromisoformat(joining_str)
        next_code = f"EMP-{1001 + Employee.query.count()}"
        while Employee.query.filter_by(employee_code=next_code).first():
            next_code = f"EMP-{int(next_code.split('-')[1]) + 1}"

        # HR provisions the user account with explicit role + password
        user = User(
            email=work_email,
            full_name=f"{first_name} {last_name}",
            role_id=assigned_role.id,
            is_active_account=True,
            must_change_password=must_change_password,
            provisioned_by=current_user.full_name,
            theme_preference="light",
        )
        user.set_password(raw_password)
        db.session.add(user)
        db.session.flush()

        emp = Employee(
            employee_code=next_code,
            user_id=user.id,
            first_name=first_name,
            last_name=last_name,
            work_email=work_email,
            phone=phone,
            work_location=work_location,
            employment_type=employment_type,
            compensation_band=compensation_band,
            status=status,
            joining_date=joining_date,
            department_id=department_id,
            designation_id=designation_id,
            manager_id=manager_id,
        )
        db.session.add(emp)
        db.session.flush()

        for ltype, days in [("Annual", 25.0), ("Sick", 10.0), ("Personal", 5.0)]:
            db.session.add(LeaveBalance(employee_id=emp.id, leave_type=ltype, total_days=days, used_days=0.0))

        if status == "Onboarding":
            for title, cat, owner in [
                ("Verify signed employment agreement", "HR Compliance", current_user.full_name),
                ("Provision laptop and workspace SSO", "IT Setup", "IT Operations"),
                ("Complete induction and GDPR training", "Induction", "People Operations"),
            ]:
                db.session.add(
                    OnboardingTask(
                        employee_id=emp.id,
                        title=title,
                        category=cat,
                        assigned_owner=owner,
                        due_date=joining_date,
                    )
                )

        db.session.add(
            Notification(
                user_id=user.id,
                category="Onboarding",
                title="Welcome to HR Connect",
                event_description=f"Your {assigned_role.name} account was provisioned by {current_user.full_name}.",
                required_action="Review your profile and update your personal password in Settings",
                responsible_user=emp.full_name,
                deadline_label="First Sign-In",
                action_url="/settings",
            )
        )

        record_audit(
            current_user,
            "Provisioned Employee & Credentials",
            f"Employee:{emp.employee_code}",
            f"{emp.full_name} ({assigned_role.slug})",
        )
        db.session.commit()

        session["issued_credentials"] = {
            "full_name": emp.full_name,
            "email": work_email,
            "password": raw_password,
            "role_name": assigned_role.name,
        }
        flash(f"Employee {emp.full_name} ({emp.employee_code}) created and login credentials issued.", "success")
        return redirect(url_for("employees.profile", emp_id=emp.id))

    return render_template(
        "employees/form.html",
        employee=None,
        departments=departments,
        designations=designations,
        managers=managers,
        roles=roles,
    )


@employees_bp.route("/<int:emp_id>")
@login_required
def profile(emp_id: int):
    employee = Employee.query.get_or_404(emp_id)
    active_tab = request.args.get("tab", "overview")
    full_access = can_view_employee_profile(current_user, employee)
    confidential_access = can_view_confidential_fields(current_user, employee)
    editable = can_edit_employee_record(current_user, employee)

    # Restrict private tabs for unrelated colleagues/recruiters
    restricted_tabs = {"personal", "documents", "attendance", "leave", "performance", "activity"}
    if not full_access and active_tab in restricted_tabs:
        abort(403)

    attendance_records = (
        AttendanceRecord.query.filter_by(employee_id=employee.id)
        .order_by(AttendanceRecord.work_date.desc())
        .limit(15)
        .all()
        if full_access
        else []
    )
    leave_requests = (
        LeaveRequest.query.filter_by(employee_id=employee.id)
        .order_by(LeaveRequest.created_at.desc())
        .all()
        if full_access
        else []
    )
    leave_balances = LeaveBalance.query.filter_by(employee_id=employee.id).all() if full_access else []
    reviews = PerformanceReview.query.filter_by(employee_id=employee.id).all() if full_access else []

    if confidential_access:
        documents = Document.query.filter_by(employee_id=employee.id).order_by(Document.uploaded_at.desc()).all()
    elif full_access:
        documents = Document.query.filter_by(employee_id=employee.id, is_confidential=False).all()
    else:
        documents = []

    activity_logs = (
        AuditLog.query.filter(
            (AuditLog.target_entity.ilike(f"%{employee.employee_code}%"))
            | (AuditLog.details.ilike(f"%{employee.full_name}%"))
            | (AuditLog.actor_name == employee.full_name)
        )
        .order_by(AuditLog.created_at.desc())
        .limit(12)
        .all()
        if full_access
        else []
    )

    # Monthly attendance summary metrics
    month_present = sum(1 for a in attendance_records if a.status == "Present")
    month_late = sum(1 for a in attendance_records if a.status == "Late")
    month_hours = round(sum(a.hours_worked for a in attendance_records), 1)

    issued_credentials = session.pop("issued_credentials", None) if current_user.role_slug == "hr_manager" else None
    all_roles = Role.query.order_by(Role.id.asc()).all() if current_user.role_slug == "hr_manager" else []

    return render_template(
        "employees/profile.html",
        employee=employee,
        active_tab=active_tab,
        full_access=full_access,
        confidential_access=confidential_access,
        editable=editable,
        attendance_records=attendance_records,
        leave_requests=leave_requests,
        leave_balances=leave_balances,
        reviews=reviews,
        documents=documents,
        activity_logs=activity_logs,
        month_present=month_present,
        month_late=month_late,
        month_hours=month_hours,
        issued_credentials=issued_credentials,
        all_roles=all_roles,
    )


@employees_bp.route("/<int:emp_id>/access", methods=["POST"])
@login_required
@roles_required("hr_manager")
def manage_access(emp_id: int):
    """HR-only endpoint to provision, reset password, assign role, or toggle login access."""
    employee = Employee.query.get_or_404(emp_id)
    action = (request.form.get("action") or "update_role").strip()
    role_slug = (request.form.get("role_slug") or "employee").strip()
    role_obj = Role.query.filter_by(slug=role_slug).first() or Role.query.filter_by(slug="employee").first()

    if not employee.user:
        raw_pw = (request.form.get("new_password") or "").strip() or _generate_temp_password()
        user = User(
            email=employee.work_email,
            full_name=employee.full_name,
            role_id=role_obj.id,
            is_active_account=True,
            must_change_password=True,
            provisioned_by=current_user.full_name,
        )
        user.set_password(raw_pw)
        db.session.add(user)
        db.session.flush()
        employee.user_id = user.id
        session["issued_credentials"] = {
            "full_name": employee.full_name,
            "email": user.email,
            "password": raw_pw,
            "role_name": role_obj.name,
        }
        record_audit(current_user, "Provisioned Login Access", f"Employee:{employee.employee_code}", role_obj.slug)
        db.session.commit()
        flash(f"Login account provisioned for {employee.full_name}.", "success")
        return redirect(url_for("employees.profile", emp_id=employee.id))

    user = employee.user
    if action == "toggle_active":
        # Prevent HR from accidentally locking themselves out
        if user.id == current_user.id:
            flash("You cannot deactivate your own active HR account.", "warning")
            return redirect(url_for("employees.profile", emp_id=employee.id))
        user.is_active_account = not user.is_active_account
        state = "activated" if user.is_active_account else "deactivated"
        record_audit(current_user, f"Account {state.title()}", f"User:{user.email}", employee.employee_code)
        db.session.commit()
        flash(f"Login access for {employee.full_name} has been {state}.", "info")
    elif action == "reset_password":
        new_pw = (request.form.get("new_password") or "").strip()
        if new_pw and len(new_pw) < 8:
            flash("Temporary password must be at least 8 characters (or leave blank to auto-generate).", "danger")
            return redirect(url_for("employees.profile", emp_id=employee.id))
        raw_pw = new_pw or _generate_temp_password()
        user.set_password(raw_pw)
        user.must_change_password = True
        user.provisioned_by = current_user.full_name
        session["issued_credentials"] = {
            "full_name": employee.full_name,
            "email": user.email,
            "password": raw_pw,
            "role_name": user.role.name,
        }
        record_audit(current_user, "Reset Employee Password", f"User:{user.email}", "Temporary password issued by HR")
        db.session.commit()
        flash(f"New temporary password issued for {employee.full_name}.", "success")
    else:
        user.role_id = role_obj.id
        record_audit(current_user, "Updated User Role", f"User:{user.email}", f"Role -> {role_obj.slug}")
        db.session.commit()
        flash(f"Role for {employee.full_name} updated to {role_obj.name}.", "success")

    return redirect(request.form.get("next") or url_for("employees.profile", emp_id=employee.id))


@employees_bp.route("/<int:emp_id>/edit", methods=["GET", "POST"])
@login_required
def edit_employee(emp_id: int):
    employee = Employee.query.get_or_404(emp_id)
    if not can_edit_employee_record(current_user, employee):
        abort(403)

    is_hr = current_user.role_slug == "hr_manager"
    departments = Department.query.order_by(Department.name.asc()).all()
    designations = Designation.query.order_by(Designation.title.asc()).all()
    managers = Employee.query.filter(Employee.id != employee.id).order_by(Employee.first_name.asc()).all()

    if request.method == "POST":
        # Permitted self-service fields
        employee.phone = (request.form.get("phone") or "").strip()
        employee.personal_email = (request.form.get("personal_email") or "").strip()
        employee.address = (request.form.get("address") or "").strip()
        employee.emergency_contact = (request.form.get("emergency_contact") or "").strip()

        # HR-only administrative fields
        if is_hr:
            employee.first_name = (request.form.get("first_name") or employee.first_name).strip()
            employee.last_name = (request.form.get("last_name") or employee.last_name).strip()
            employee.department_id = request.form.get("department_id", type=int) or employee.department_id
            employee.designation_id = request.form.get("designation_id", type=int) or employee.designation_id
            employee.manager_id = request.form.get("manager_id", type=int) or None
            employee.status = request.form.get("status") or employee.status
            employee.employment_type = request.form.get("employment_type") or employee.employment_type
            employee.work_location = (request.form.get("work_location") or employee.work_location).strip()
            employee.compensation_band = (request.form.get("compensation_band") or employee.compensation_band).strip()
            if employee.user:
                employee.user.full_name = employee.full_name

        record_audit(
            current_user,
            "Updated Employee Profile",
            f"Employee:{employee.employee_code}",
            f"Edited by {current_user.role_slug}",
        )
        db.session.commit()
        flash("Employee profile updated and recorded in the audit trail.", "success")
        return redirect(url_for("employees.profile", emp_id=employee.id))

    return render_template(
        "employees/form.html",
        employee=employee,
        is_hr=is_hr,
        departments=departments,
        designations=designations,
        managers=managers,
    )


@employees_bp.route("/<int:emp_id>/documents", methods=["POST"])
@login_required
def upload_document(emp_id: int):
    employee = Employee.query.get_or_404(emp_id)
    if not can_edit_employee_record(current_user, employee):
        abort(403)

    title = (request.form.get("title") or "").strip()
    category = (request.form.get("category") or "Other").strip()
    is_confidential = bool(request.form.get("is_confidential")) and current_user.role_slug == "hr_manager"
    uploaded_file = request.files.get("file")

    if not title:
        flash("Document title is required.", "danger")
        return redirect(url_for("employees.profile", emp_id=employee.id, tab="documents"))

    filename = f"{employee.employee_code.lower()}_{secure_filename(title.lower().replace(' ', '_'))}.txt"
    if uploaded_file and uploaded_file.filename:
        os.makedirs(current_app.config["UPLOAD_FOLDER"], exist_ok=True)
        safe_name = f"{employee.employee_code}_{secure_filename(uploaded_file.filename)}"
        uploaded_file.save(os.path.join(current_app.config["UPLOAD_FOLDER"], safe_name))
        filename = safe_name

    doc = Document(
        employee_id=employee.id,
        title=title,
        category=category,
        filename=filename,
        is_confidential=is_confidential,
        uploaded_by=current_user.full_name,
    )
    db.session.add(doc)
    record_audit(current_user, "Added Employee Document", f"Employee:{employee.employee_code}", title)
    db.session.commit()
    flash(f"Document '{title}' attached to profile.", "success")
    return redirect(url_for("employees.profile", emp_id=employee.id, tab="documents"))


@employees_bp.route("/documents/<int:doc_id>/download")
@login_required
def download_document(doc_id: int):
    doc = Document.query.get_or_404(doc_id)
    if doc.is_confidential and not can_view_confidential_fields(current_user, doc.employee):
        abort(403)
    if not can_view_employee_profile(current_user, doc.employee):
        abort(403)

    upload_dir = current_app.config["UPLOAD_FOLDER"]
    filepath = os.path.join(upload_dir, doc.filename)
    if os.path.isfile(filepath):
        return send_from_directory(upload_dir, doc.filename, as_attachment=True)

    # Demonstration document download for seeded metadata entries
    content = (
        f"HR Connect Demonstration Document Record\n"
        f"========================================\n"
        f"Document Title: {doc.title}\n"
        f"Category: {doc.category}\n"
        f"Employee: {doc.employee.full_name} ({doc.employee.employee_code})\n"
        f"Uploaded By: {doc.uploaded_by}\n"
        f"Uploaded At: {doc.uploaded_at.strftime('%Y-%m-%d %H:%M UTC')}\n"
        f"Confidential: {'Yes' if doc.is_confidential else 'No'}\n\n"
        f"Note: This file is generated from simulated demonstration metadata.\n"
    )
    return Response(
        content,
        mimetype="text/plain",
        headers={"Content-Disposition": f"attachment; filename={doc.filename}.txt"},
    )
