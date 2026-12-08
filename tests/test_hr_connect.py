"""End-to-end automated test suite for HR Connect workflows and RBAC."""

from datetime import date, timedelta
import pytest

from config import TestConfig
from hr_connect import create_app
from hr_connect.extensions import db
from hr_connect.models import (
    Announcement,
    Application,
    AttendanceRecord,
    Employee,
    LeaveBalance,
    LeaveRequest,
    Notification,
    OnboardingTask,
    PerformanceReview,
    User,
)
from hr_connect.seed import seed_database


@pytest.fixture()
def app():
    app = create_app(TestConfig)
    with app.app_context():
        seed_database(force=True)
        yield app
        db.session.remove()


@pytest.fixture()
def client(app):
    return app.test_client()


def login_as(client, email, password="DemoPass123!"):
    return client.post(
        "/login",
        data={"email": email, "password": password, "remember": "on"},
        follow_redirects=True,
    )


def test_1_role_login_and_dashboards(client):
    # Frontpage /login must not expose demo buttons or DemoPass123!
    login_page = client.get("/login")
    assert login_page.status_code == 200
    assert b"Demo Persona Access" not in login_page.data
    assert b"DemoPass123!" not in login_page.data

    # Invalid login blocked
    res = client.post("/login", data={"email": "hr.manager@hrconnect.demo", "password": "wrong"}, follow_redirects=True)
    assert b"Invalid email or password" in res.data

    # All 4 personas route to distinct dashboards
    personas = [
        ("hr.manager@hrconnect.demo", b"HR Operations Command Centre"),
        ("employee@hrconnect.demo", b"My Profile Snapshot"),
        ("recruiter@hrconnect.demo", b"Talent Acquisition Hub"),
        ("manager@hrconnect.demo", b"Team Leadership Hub"),
    ]
    for email, expected_marker in personas:
        r = login_as(client, email)
        assert r.status_code == 200
        assert expected_marker in r.data
        client.get("/logout", follow_redirects=True)


def test_hr_provisioned_only_login_and_access_control(client, app):
    from config import normalize_database_url
    from hr_connect.models import Department, Designation

    # Verify Supabase Postgres URL normalization
    assert normalize_database_url("postgres://user:pass@db.abc.supabase.co:5432/postgres") == (
        "postgresql+psycopg://user:pass@db.abc.supabase.co:5432/postgres?sslmode=require"
    )

    # Public self-registration is strictly disabled
    r_reg_get = client.get("/register")
    assert r_reg_get.status_code == 200
    assert b"HR-Provisioned Access Only" in r_reg_get.data
    assert client.post("/register", data={"email": "hacker@test.com"}).status_code == 403

    # HR Manager provisions a new staff member with email, role, and password
    login_as(client, "hr.manager@hrconnect.demo")
    with app.app_context():
        dept_id = Department.query.first().id
        desig_id = Designation.query.first().id

    r_create = client.post(
        "/employees/new",
        data={
            "first_name": "Jordan",
            "last_name": "Patel",
            "work_email": "jordan.patel@hrconnect.company",
            "joining_date": date.today().isoformat(),
            "department_id": dept_id,
            "designation_id": desig_id,
            "status": "Active",
            "role_slug": "employee",
            "initial_password": "StaffTemp!2026",
            "must_change_password": "on",
        },
        follow_redirects=True,
    )
    assert r_create.status_code == 200
    assert b"Issued Employee Login Credentials" in r_create.data
    assert b"StaffTemp!2026" in r_create.data

    with app.app_context():
        jordan_emp = Employee.query.filter_by(work_email="jordan.patel@hrconnect.company").first()
        jordan_emp_id = jordan_emp.id
    client.get("/logout")

    # Employee signs in with HR-issued credentials -> prompted to update temporary password
    r_emp_login = login_as(client, "jordan.patel@hrconnect.company", "StaffTemp!2026")
    assert r_emp_login.status_code == 200
    assert b"First Sign-In Security Notice" in r_emp_login.data

    # Employee updates password -> must_change_password cleared
    r_pw = client.post(
        "/settings/password",
        data={
            "current_password": "StaffTemp!2026",
            "new_password": "MyPrivatePass!2026",
            "confirm_password": "MyPrivatePass!2026",
        },
        follow_redirects=True,
    )
    assert r_pw.status_code == 200
    assert b"Password updated successfully" in r_pw.data

    # Employee cannot access HR credential management endpoint (403)
    assert client.post(f"/employees/{jordan_emp_id}/access", data={"action": "toggle_active"}).status_code == 403
    client.get("/logout")

    # HR Manager deactivates employee login -> subsequent login blocked
    login_as(client, "hr.manager@hrconnect.demo")
    r_deact = client.post(
        f"/employees/{jordan_emp_id}/access",
        data={"action": "toggle_active"},
        follow_redirects=True,
    )
    assert r_deact.status_code == 200
    assert b"deactivated" in r_deact.data
    client.get("/logout")

    r_blocked = login_as(client, "jordan.patel@hrconnect.company", "MyPrivatePass!2026")
    assert b"deactivated by HR" in r_blocked.data


def test_2_employee_profile_rbac_and_editing(client, app):
    with app.app_context():
        marcus = Employee.query.filter_by(work_email="employee@hrconnect.demo").first()
        oliver = Employee.query.filter_by(work_email="oliver.b@hrconnect.demo").first()
        marcus_id = marcus.id
        oliver_id = oliver.id

    login_as(client, "employee@hrconnect.demo")
    # Self profile accessible + confidential tab personal
    r_self = client.get(f"/employees/{marcus_id}?tab=personal")
    assert r_self.status_code == 200
    assert b"Band L4" in client.get(f"/employees/{marcus_id}?tab=employment").data

    # Self can update permitted contact info
    r_edit = client.post(
        f"/employees/{marcus_id}/edit",
        data={"phone": "+44 7700 999888", "personal_email": "marcus.personal@example.com", "address": "10 Baker St", "emergency_contact": "Sam Vance"},
        follow_redirects=True,
    )
    assert r_edit.status_code == 200
    assert b"+44 7700 999888" in client.get(f"/employees/{marcus_id}?tab=personal").data

    # Colleague's private tabs and edit routes return 403
    assert client.get(f"/employees/{oliver_id}?tab=personal").status_code == 403
    assert client.get(f"/employees/{oliver_id}/edit").status_code == 403
    assert client.get("/employees/new").status_code == 403


def test_3_leave_application_and_manager_approval(client, app):
    with app.app_context():
        marcus = Employee.query.filter_by(work_email="employee@hrconnect.demo").first()
        bal_before = LeaveBalance.query.filter_by(employee_id=marcus.id, leave_type="Annual").first().remaining_days

    login_as(client, "employee@hrconnect.demo")
    start_d = (date.today() + timedelta(days=20)).isoformat()
    end_d = (date.today() + timedelta(days=21)).isoformat()
    r_apply = client.post(
        "/leave/apply",
        data={"leave_type": "Annual", "start_date": start_d, "end_date": end_d, "reason": "Autumn city break"},
        follow_redirects=True,
    )
    assert r_apply.status_code == 200
    assert b"submitted for approval" in r_apply.data

    # Employee cannot approve own request (403)
    with app.app_context():
        new_req = LeaveRequest.query.filter_by(reason="Autumn city break").first()
        req_id = new_req.id
    assert client.post(f"/leave/{req_id}/decision", data={"decision": "approve"}).status_code == 403
    client.get("/logout")

    # Line Manager approves Marcus's leave -> balance decreases by 2
    login_as(client, "manager@hrconnect.demo")
    r_approve = client.post(
        f"/leave/{req_id}/decision",
        data={"decision": "approve", "reviewer_comment": "Coverage confirmed"},
        follow_redirects=True,
    )
    assert r_approve.status_code == 200
    assert b"approved" in r_approve.data.lower()

    with app.app_context():
        bal_after = LeaveBalance.query.filter_by(employee_id=marcus.id, leave_type="Annual").first().remaining_days
        assert bal_after == bal_before - 2.0


def test_4_attendance_checkin_and_checkout(client, app):
    login_as(client, "employee@hrconnect.demo")
    r_in = client.post("/attendance/check-in", follow_redirects=True)
    assert r_in.status_code == 200
    assert b"Checked in at" in r_in.data

    r_out = client.post("/attendance/check-out", follow_redirects=True)
    assert r_out.status_code == 200
    assert b"Checked out at" in r_out.data

    with app.app_context():
        marcus = Employee.query.filter_by(work_email="employee@hrconnect.demo").first()
        rec = AttendanceRecord.query.filter_by(employee_id=marcus.id, work_date=date.today()).first()
        assert rec is not None
        assert rec.check_in_time is not None
        assert rec.check_out_time is not None
        assert rec.hours_worked >= 0.1


def test_5_and_6_recruitment_stage_and_onboarding_handover(client, app):
    # Employee blocked from recruitment
    login_as(client, "employee@hrconnect.demo")
    assert client.get("/recruitment").status_code == 403
    client.get("/logout")

    # Recruiter moves Callum Reid from Offer -> Hired, then hands over to Onboarding
    login_as(client, "recruiter@hrconnect.demo")
    with app.app_context():
        callum_app = Application.query.filter_by(stage="Offer").first()
        app_id = callum_app.id
        hired_app = Application.query.filter_by(stage="Hired", handed_over_to_onboarding=False).first()
        hired_id = hired_app.id

    r_stage = client.post(
        f"/recruitment/applications/{app_id}/stage",
        json={"stage": "Hired"},
    )
    assert r_stage.status_code == 200
    assert r_stage.get_json()["stage"] == "Hired"

    # Handover Daniel Cho (seeded Hired candidate) to Onboarding
    r_handover = client.post(f"/recruitment/applications/{hired_id}/handover", follow_redirects=True)
    assert r_handover.status_code == 200
    assert b"handed over to Onboarding" in r_handover.data

    with app.app_context():
        updated_app = Application.query.get(hired_id)
        assert updated_app.handed_over_to_onboarding is True
        emp = Employee.query.get(updated_app.onboarded_employee_id)
        assert emp is not None
        assert emp.status == "Onboarding"
        assert OnboardingTask.query.filter_by(employee_id=emp.id).count() == 4


def test_7_performance_review_workflow(client, app):
    with app.app_context():
        marcus = Employee.query.filter_by(work_email="employee@hrconnect.demo").first()
        rev = PerformanceReview.query.filter_by(employee_id=marcus.id).first()
        rev_id = rev.id

    login_as(client, "employee@hrconnect.demo")
    r_self = client.post(
        f"/performance/reviews/{rev_id}/self-assess",
        data={"self_assessment": "Delivered redesigned leave UX and accessibility fixes.", "submit_mode": "submit"},
        follow_redirects=True,
    )
    assert r_self.status_code == 200
    assert b"Self-assessment submitted" in r_self.data
    client.get("/logout")

    login_as(client, "manager@hrconnect.demo")
    r_mgr = client.post(
        f"/performance/reviews/{rev_id}/manager-evaluate",
        data={
            "overall_summary": "Exceeding Expectations",
            "manager_feedback": "Strong ownership across design engineering.",
            "development_areas": "Present UX metrics at Q1 Engineering All-Hands.",
        },
        follow_redirects=True,
    )
    assert r_mgr.status_code == 200
    assert b"marked Completed" in r_mgr.data

    with app.app_context():
        updated = PerformanceReview.query.get(rev_id)
        assert updated.status == "Completed"


def test_8_hr_announcement_publishing_and_audience_filter(client, app):
    login_as(client, "hr.manager@hrconnect.demo")
    r_pub = client.post(
        "/communication/create",
        data={
            "title": "Managers Calibration Briefing",
            "category": "Training",
            "target_audience": "Managers",
            "priority": "Important",
            "description": "Managers-only session next Wednesday.",
        },
        follow_redirects=True,
    )
    assert r_pub.status_code == 200
    assert b"Managers Calibration Briefing" in r_pub.data
    client.get("/logout")

    # Employee should NOT see Managers-only announcement
    login_as(client, "employee@hrconnect.demo")
    r_emp_comm = client.get("/communication")
    assert b"Managers Calibration Briefing" not in r_emp_comm.data
    client.get("/logout")

    # Line Manager SHOULD see it
    login_as(client, "manager@hrconnect.demo")
    r_mgr_comm = client.get("/communication")
    assert b"Managers Calibration Briefing" in r_mgr_comm.data


def test_9_10_11_reports_notifications_and_theme_persistence(client, app):
    login_as(client, "hr.manager@hrconnect.demo")
    r_rep = client.get("/reports?days=30")
    assert r_rep.status_code == 200
    assert b"Workforce Analytics" in r_rep.data

    r_csv = client.get("/reports/export.csv")
    assert r_csv.status_code == 200
    assert "text/csv" in r_csv.content_type
    assert b"HR Connect Workforce Report" in r_csv.data

    # Theme persistence
    r_theme = client.post("/settings/theme", json={"theme": "dark"})
    assert r_theme.status_code == 200
    assert r_theme.get_json()["theme"] == "dark"
    with app.app_context():
        hr_user = User.query.filter_by(email="hr.manager@hrconnect.demo").first()
        assert hr_user.theme_preference == "dark"

    # Notifications mark all read
    r_notif = client.post("/notifications/read-all", follow_redirects=True)
    assert r_notif.status_code == 200
    assert b"All notifications marked as read" in r_notif.data

    # Global search
    r_search = client.get("/search?q=Marcus")
    assert r_search.status_code == 200
    assert len(r_search.get_json()["results"]) >= 1


def test_12_all_pages_render_cleanly_for_permitted_roles(client, app):
    with app.app_context():
        marcus = Employee.query.filter_by(work_email="employee@hrconnect.demo").first()
        marcus_id = marcus.id
        app_id = Application.query.first().id
        rev_id = PerformanceReview.query.first().id
        ann_id = Announcement.query.first().id

    # Public auth pages
    for path in ["/login", "/register", "/forgot-password"]:
        assert client.get(path).status_code == 200

    # HR Manager full sweep across all tabs and modules
    login_as(client, "hr.manager@hrconnect.demo")
    hr_routes = [
        "/dashboard",
        "/employees",
        "/employees/new",
        f"/employees/{marcus_id}?tab=overview",
        f"/employees/{marcus_id}?tab=personal",
        f"/employees/{marcus_id}?tab=employment",
        f"/employees/{marcus_id}?tab=documents",
        f"/employees/{marcus_id}?tab=attendance",
        f"/employees/{marcus_id}?tab=leave",
        f"/employees/{marcus_id}?tab=performance",
        f"/employees/{marcus_id}?tab=activity",
        f"/employees/{marcus_id}/edit",
        "/recruitment",
        f"/recruitment/candidates/{app_id}",
        "/recruitment/interviews",
        "/onboarding",
        "/attendance",
        "/leave",
        "/performance",
        f"/performance/reviews/{rev_id}",
        "/communication",
        f"/communication/{ann_id}",
        "/benefits",
        "/reports",
        "/notifications",
        "/settings",
    ]
    for route in hr_routes:
        resp = client.get(route)
        assert resp.status_code == 200, f"Expected 200 for {route}, got {resp.status_code}"

    # Render healthcheck & real-time pulse API
    r_health = client.get("/healthz")
    assert r_health.status_code == 200
    assert r_health.get_json()["status"] == "ok"

    r_pulse = client.get("/api/live/pulse")
    assert r_pulse.status_code == 200
    assert "unread_notifications" in r_pulse.get_json()

