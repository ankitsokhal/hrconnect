"""SQLAlchemy database models for HR Connect."""

from datetime import datetime, timezone
from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from .extensions import db
from .time_utils import to_ist_naive


class ISTDateTime(db.TypeDecorator):
    """Normalize DateTime/Time values from the DB to naive IST datetimes on read."""

    impl = db.DateTime
    cache_ok = True

    def process_result_value(self, value, dialect):
        return to_ist_naive(value)


def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


role_permissions = db.Table(
    "role_permissions",
    db.Column("role_id", db.Integer, db.ForeignKey("roles.id"), primary_key=True),
    db.Column("permission_id", db.Integer, db.ForeignKey("permissions.id"), primary_key=True),
)


class Role(db.Model):
    __tablename__ = "roles"

    id = db.Column(db.Integer, primary_key=True)
    slug = db.Column(db.String(40), unique=True, nullable=False)  # hr_manager, employee, recruiter, line_manager
    name = db.Column(db.String(80), nullable=False)
    description = db.Column(db.String(255), nullable=False, default="")

    permissions = db.relationship("Permission", secondary=role_permissions, lazy="subquery")
    users = db.relationship("User", back_populates="role")

    def has_permission(self, code: str) -> bool:
        return any(p.code == code for p in self.permissions)


class Permission(db.Model):
    __tablename__ = "permissions"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(80), unique=True, nullable=False)
    description = db.Column(db.String(255), nullable=False, default="")


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    full_name = db.Column(db.String(120), nullable=False)
    role_id = db.Column(db.Integer, db.ForeignKey("roles.id"), nullable=False)
    is_active_account = db.Column(db.Boolean, default=True, nullable=False)
    must_change_password = db.Column(db.Boolean, default=False, nullable=False)
    provisioned_by = db.Column(db.String(120), default="", nullable=False)
    theme_preference = db.Column(db.String(20), default="system", nullable=False)  # light | dark | system
    last_login_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    role = db.relationship("Role", back_populates="users")
    employee = db.relationship("Employee", back_populates="user", uselist=False)
    notifications = db.relationship("Notification", back_populates="user", cascade="all, delete-orphan")

    def set_password(self, password: str) -> None:
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    @property
    def role_slug(self) -> str:
        return self.role.slug if self.role else "employee"

    @property
    def is_active(self) -> bool:
        return self.is_active_account

    def has_permission(self, code: str) -> bool:
        return self.role.has_permission(code) if self.role else False


class Department(db.Model):
    __tablename__ = "departments"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    code = db.Column(db.String(20), unique=True, nullable=False)
    description = db.Column(db.String(255), default="")
    head_name = db.Column(db.String(120), default="")

    employees = db.relationship("Employee", back_populates="department")
    vacancies = db.relationship("JobVacancy", back_populates="department")


class Designation(db.Model):
    __tablename__ = "designations"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(120), unique=True, nullable=False)
    level = db.Column(db.String(40), default="Mid")

    employees = db.relationship("Employee", back_populates="designation")


class Employee(db.Model):
    __tablename__ = "employees"

    id = db.Column(db.Integer, primary_key=True)
    employee_code = db.Column(db.String(30), unique=True, nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), unique=True, nullable=True)
    first_name = db.Column(db.String(80), nullable=False)
    last_name = db.Column(db.String(80), nullable=False)
    work_email = db.Column(db.String(120), unique=True, nullable=False)
    personal_email = db.Column(db.String(120), default="")
    phone = db.Column(db.String(40), default="")
    address = db.Column(db.String(255), default="")
    emergency_contact = db.Column(db.String(150), default="")
    date_of_birth = db.Column(db.Date, nullable=True)
    national_id_masked = db.Column(db.String(40), default="***-**-4812")
    compensation_band = db.Column(db.String(60), default="Band L3 (£52,000)")
    employment_type = db.Column(db.String(40), default="Full-Time")
    work_location = db.Column(db.String(100), default="London Hybrid")
    status = db.Column(db.String(30), default="Active", nullable=False)  # Active, Onboarding, On Leave, Inactive
    joining_date = db.Column(db.Date, nullable=False)
    avatar_color = db.Column(db.String(20), default="#4F46E5")

    department_id = db.Column(db.Integer, db.ForeignKey("departments.id"), nullable=False)
    designation_id = db.Column(db.Integer, db.ForeignKey("designations.id"), nullable=False)
    manager_id = db.Column(db.Integer, db.ForeignKey("employees.id"), nullable=True)

    user = db.relationship("User", back_populates="employee")
    department = db.relationship("Department", back_populates="employees")
    designation = db.relationship("Designation", back_populates="employees")
    manager = db.relationship("Employee", remote_side=[id], backref="direct_reports")

    documents = db.relationship("Document", back_populates="employee", cascade="all, delete-orphan")
    attendance_records = db.relationship("AttendanceRecord", back_populates="employee", cascade="all, delete-orphan")
    leave_requests = db.relationship("LeaveRequest", back_populates="employee", cascade="all, delete-orphan")
    leave_balances = db.relationship("LeaveBalance", back_populates="employee", cascade="all, delete-orphan")
    performance_reviews = db.relationship("PerformanceReview", back_populates="employee", cascade="all, delete-orphan")
    onboarding_tasks = db.relationship("OnboardingTask", back_populates="employee", cascade="all, delete-orphan")

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}"

    @property
    def initials(self) -> str:
        return f"{self.first_name[:1]}{self.last_name[:1]}".upper()


class InvitationCode(db.Model):
    __tablename__ = "invitation_codes"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(40), unique=True, nullable=False)
    work_email = db.Column(db.String(120), nullable=False)
    full_name = db.Column(db.String(120), nullable=False)
    role_slug = db.Column(db.String(40), default="employee", nullable=False)
    department_id = db.Column(db.Integer, db.ForeignKey("departments.id"), nullable=True)
    designation_id = db.Column(db.Integer, db.ForeignKey("designations.id"), nullable=True)
    is_used = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)


class Document(db.Model):
    __tablename__ = "documents"

    id = db.Column(db.Integer, primary_key=True)
    employee_id = db.Column(db.Integer, db.ForeignKey("employees.id"), nullable=False)
    title = db.Column(db.String(150), nullable=False)
    category = db.Column(db.String(60), default="Employment Contract")  # Contract, ID Proof, Policy Ack, Appraisal
    filename = db.Column(db.String(200), default="document.pdf")
    is_confidential = db.Column(db.Boolean, default=False, nullable=False)
    uploaded_by = db.Column(db.String(120), default="HR Administration")
    uploaded_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    employee = db.relationship("Employee", back_populates="documents")


class JobVacancy(db.Model):
    __tablename__ = "job_vacancies"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(30), unique=True, nullable=False)
    title = db.Column(db.String(140), nullable=False)
    department_id = db.Column(db.Integer, db.ForeignKey("departments.id"), nullable=False)
    location = db.Column(db.String(100), default="London Hybrid")
    employment_type = db.Column(db.String(40), default="Full-Time")
    salary_range = db.Column(db.String(80), default="£50,000 - £65,000")
    openings = db.Column(db.Integer, default=1, nullable=False)
    status = db.Column(db.String(30), default="Open", nullable=False)  # Open, On Hold, Closed
    description = db.Column(db.Text, default="")
    hiring_manager = db.Column(db.String(120), default="")
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    department = db.relationship("Department", back_populates="vacancies")
    applications = db.relationship("Application", back_populates="vacancy", cascade="all, delete-orphan")


class Candidate(db.Model):
    __tablename__ = "candidates"

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    phone = db.Column(db.String(40), default="")
    location = db.Column(db.String(100), default="London, UK")
    experience_years = db.Column(db.Integer, default=3)
    current_title = db.Column(db.String(120), default="")
    source = db.Column(db.String(60), default="LinkedIn")
    resume_filename = db.Column(db.String(200), default="candidate_cv.pdf")
    resume_summary = db.Column(db.Text, default="")
    skills = db.Column(db.String(255), default="")
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    applications = db.relationship("Application", back_populates="candidate", cascade="all, delete-orphan")


RECRUITMENT_STAGES = [
    "Applied",
    "Screening",
    "Shortlisted",
    "Interview",
    "Assessment",
    "Offer",
    "Hired",
    "Rejected",
]


class Application(db.Model):
    __tablename__ = "applications"

    id = db.Column(db.Integer, primary_key=True)
    candidate_id = db.Column(db.Integer, db.ForeignKey("candidates.id"), nullable=False)
    vacancy_id = db.Column(db.Integer, db.ForeignKey("job_vacancies.id"), nullable=False)
    stage = db.Column(db.String(30), default="Applied", nullable=False)
    recruiter_notes = db.Column(db.Text, default="")
    handed_over_to_onboarding = db.Column(db.Boolean, default=False, nullable=False)
    onboarded_employee_id = db.Column(db.Integer, db.ForeignKey("employees.id"), nullable=True)
    applied_at = db.Column(db.DateTime, default=utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    candidate = db.relationship("Candidate", back_populates="applications")
    vacancy = db.relationship("JobVacancy", back_populates="applications")
    interviews = db.relationship("Interview", back_populates="application", cascade="all, delete-orphan")
    offer = db.relationship("Offer", back_populates="application", uselist=False, cascade="all, delete-orphan")


class Interview(db.Model):
    __tablename__ = "interviews"

    id = db.Column(db.Integer, primary_key=True)
    application_id = db.Column(db.Integer, db.ForeignKey("applications.id"), nullable=False)
    round_name = db.Column(db.String(80), default="Technical & Culture Interview")
    scheduled_for = db.Column(db.DateTime, nullable=False)
    interviewer_name = db.Column(db.String(120), nullable=False)
    mode = db.Column(db.String(40), default="Video Call")  # Video Call, Onsite, Phone
    status = db.Column(db.String(30), default="Scheduled")  # Scheduled, Completed, Cancelled
    feedback = db.Column(db.Text, default="")
    recommendation = db.Column(db.String(40), default="Pending")  # Pending, Strong Yes, Yes, Hold, No

    application = db.relationship("Application", back_populates="interviews")


class Offer(db.Model):
    __tablename__ = "offers"

    id = db.Column(db.Integer, primary_key=True)
    application_id = db.Column(db.Integer, db.ForeignKey("applications.id"), unique=True, nullable=False)
    offered_salary = db.Column(db.String(60), nullable=False)
    proposed_start_date = db.Column(db.Date, nullable=False)
    status = db.Column(db.String(30), default="Draft")  # Draft, Sent, Accepted, Declined
    notes = db.Column(db.Text, default="")
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    application = db.relationship("Application", back_populates="offer")


class OnboardingTask(db.Model):
    __tablename__ = "onboarding_tasks"

    id = db.Column(db.Integer, primary_key=True)
    employee_id = db.Column(db.Integer, db.ForeignKey("employees.id"), nullable=False)
    title = db.Column(db.String(160), nullable=False)
    category = db.Column(db.String(60), default="HR Compliance")  # HR Compliance, IT Setup, Induction
    assigned_owner = db.Column(db.String(120), default="HR Operations")
    due_date = db.Column(db.Date, nullable=False)
    is_completed = db.Column(db.Boolean, default=False, nullable=False)
    completed_at = db.Column(db.DateTime, nullable=True)

    employee = db.relationship("Employee", back_populates="onboarding_tasks")


class AttendanceRecord(db.Model):
    __tablename__ = "attendance_records"

    id = db.Column(db.Integer, primary_key=True)
    employee_id = db.Column(db.Integer, db.ForeignKey("employees.id"), nullable=False)
    work_date = db.Column(db.Date, nullable=False, index=True)
    check_in_time = db.Column(ISTDateTime, nullable=True)
    check_out_time = db.Column(ISTDateTime, nullable=True)
    hours_worked = db.Column(db.Float, default=0.0, nullable=False)
    status = db.Column(db.String(30), default="Present", nullable=False)  # Present, Late, Absent, On Leave
    notes = db.Column(db.String(200), default="")

    employee = db.relationship("Employee", back_populates="attendance_records")

    __table_args__ = (
        db.UniqueConstraint("employee_id", "work_date", name="uq_employee_work_date"),
    )


class LeaveBalance(db.Model):
    __tablename__ = "leave_balances"

    id = db.Column(db.Integer, primary_key=True)
    employee_id = db.Column(db.Integer, db.ForeignKey("employees.id"), nullable=False)
    leave_type = db.Column(db.String(40), nullable=False)  # Annual, Sick, Personal
    total_days = db.Column(db.Float, default=20.0, nullable=False)
    used_days = db.Column(db.Float, default=0.0, nullable=False)

    employee = db.relationship("Employee", back_populates="leave_balances")

    @property
    def remaining_days(self) -> float:
        return round(max(0.0, self.total_days - self.used_days), 1)


class LeaveRequest(db.Model):
    __tablename__ = "leave_requests"

    id = db.Column(db.Integer, primary_key=True)
    employee_id = db.Column(db.Integer, db.ForeignKey("employees.id"), nullable=False)
    leave_type = db.Column(db.String(40), nullable=False)
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    days_requested = db.Column(db.Float, nullable=False)
    reason = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(30), default="Pending", nullable=False)  # Pending, Approved, Rejected
    reviewer_name = db.Column(db.String(120), default="")
    reviewer_comment = db.Column(db.Text, default="")
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)
    reviewed_at = db.Column(db.DateTime, nullable=True)

    employee = db.relationship("Employee", back_populates="leave_requests")


class PerformanceCycle(db.Model):
    __tablename__ = "performance_cycles"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    period_label = db.Column(db.String(80), nullable=False)
    start_date = db.Column(db.Date, nullable=False)
    deadline_date = db.Column(db.Date, nullable=False)
    status = db.Column(db.String(30), default="Active", nullable=False)  # Active, Completed

    reviews = db.relationship("PerformanceReview", back_populates="cycle", cascade="all, delete-orphan")


class PerformanceReview(db.Model):
    __tablename__ = "performance_reviews"

    id = db.Column(db.Integer, primary_key=True)
    cycle_id = db.Column(db.Integer, db.ForeignKey("performance_cycles.id"), nullable=False)
    employee_id = db.Column(db.Integer, db.ForeignKey("employees.id"), nullable=False)
    reviewer_name = db.Column(db.String(120), nullable=False)
    status = db.Column(db.String(30), default="Pending", nullable=False)  # Pending, In Progress, Self-Submitted, Completed
    self_assessment = db.Column(db.Text, default="")
    manager_feedback = db.Column(db.Text, default="")
    development_areas = db.Column(db.Text, default="")
    overall_summary = db.Column(db.String(80), default="Exceeding Expectations")
    self_submitted_at = db.Column(db.DateTime, nullable=True)
    completed_at = db.Column(db.DateTime, nullable=True)

    cycle = db.relationship("PerformanceCycle", back_populates="reviews")
    employee = db.relationship("Employee", back_populates="performance_reviews")
    goals = db.relationship("PerformanceGoal", back_populates="review", cascade="all, delete-orphan")

    @property
    def average_progress(self) -> int:
        if not self.goals:
            return 0
        return round(sum(g.progress_percent for g in self.goals) / len(self.goals))


class PerformanceGoal(db.Model):
    __tablename__ = "performance_goals"

    id = db.Column(db.Integer, primary_key=True)
    review_id = db.Column(db.Integer, db.ForeignKey("performance_reviews.id"), nullable=False)
    title = db.Column(db.String(160), nullable=False)
    kpi_metric = db.Column(db.String(180), nullable=False)
    progress_percent = db.Column(db.Integer, default=0, nullable=False)
    status = db.Column(db.String(30), default="In Progress", nullable=False)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    review = db.relationship("PerformanceReview", back_populates="goals")


class Notification(db.Model):
    __tablename__ = "notifications"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    category = db.Column(db.String(40), default="General")  # Leave, Interview, Onboarding, Performance, Announcement, Attendance
    title = db.Column(db.String(160), nullable=False)
    event_description = db.Column(db.String(255), nullable=False)
    required_action = db.Column(db.String(200), nullable=False)
    responsible_user = db.Column(db.String(120), nullable=False)
    deadline_label = db.Column(db.String(80), default="As soon as possible")
    action_url = db.Column(db.String(200), default="/")
    is_read = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    user = db.relationship("User", back_populates="notifications")


class Announcement(db.Model):
    __tablename__ = "announcements"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(180), nullable=False)
    category = db.Column(db.String(50), nullable=False)  # Company, HR Notice, Policy Update, Holiday, Event, Reminder, Training
    description = db.Column(db.Text, nullable=False)
    author_name = db.Column(db.String(120), nullable=False)
    target_audience = db.Column(db.String(100), default="All Staff", nullable=False)  # All Staff, Managers, HR & Recruiters, Engineering, etc.
    priority = db.Column(db.String(20), default="Normal", nullable=False)  # Normal, Important, Urgent
    published_at = db.Column(db.DateTime, default=utcnow, nullable=False)
    expiry_date = db.Column(db.Date, nullable=True)
    is_archived = db.Column(db.Boolean, default=False, nullable=False)

    reads = db.relationship("AnnouncementRead", back_populates="announcement", cascade="all, delete-orphan")


class AnnouncementRead(db.Model):
    __tablename__ = "announcement_reads"

    id = db.Column(db.Integer, primary_key=True)
    announcement_id = db.Column(db.Integer, db.ForeignKey("announcements.id"), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    read_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    announcement = db.relationship("Announcement", back_populates="reads")

    __table_args__ = (
        db.UniqueConstraint("announcement_id", "user_id", name="uq_announcement_user_read"),
    )


class Benefit(db.Model):
    __tablename__ = "benefits"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(140), nullable=False)
    category = db.Column(db.String(60), default="Health & Wellbeing")  # Health & Wellbeing, Financial, Learning, Policy
    summary = db.Column(db.Text, nullable=False)
    eligibility = db.Column(db.String(160), default="All Full-Time & Part-Time Staff")
    policy_reference = db.Column(db.String(120), default="POL-HR-2026")
    contact_email = db.Column(db.String(120), default="benefits@hrconnect.demo")


class AuditLog(db.Model):
    __tablename__ = "audit_logs"

    id = db.Column(db.Integer, primary_key=True)
    actor_name = db.Column(db.String(120), nullable=False)
    actor_role = db.Column(db.String(40), nullable=False)
    action = db.Column(db.String(140), nullable=False)
    target_entity = db.Column(db.String(120), nullable=False)
    details = db.Column(db.String(255), default="")
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)
