"""Realistic fictional demonstration data seeder for HR Connect."""

from datetime import date, datetime, time, timedelta
import random

from .extensions import db
from .models import (
    Announcement,
    AnnouncementRead,
    Application,
    AttendanceRecord,
    AuditLog,
    Benefit,
    Candidate,
    Department,
    Designation,
    Document,
    Employee,
    Interview,
    InvitationCode,
    JobVacancy,
    LeaveBalance,
    LeaveRequest,
    Notification,
    Offer,
    OnboardingTask,
    PerformanceCycle,
    PerformanceGoal,
    PerformanceReview,
    Permission,
    Role,
    User,
)
from .time_utils import now_ist, today_ist


def _seed_roles_depts_desigs():
    """Create the 4 core RBAC roles, permissions, base departments, and designations."""
    perm_specs = [
        ("dashboard.hr", "Access HR Manager executive dashboard"),
        ("dashboard.employee", "Access Employee self-service dashboard"),
        ("dashboard.recruiter", "Access Recruiter pipeline dashboard"),
        ("dashboard.manager", "Access Line Manager team dashboard"),
        ("employees.manage", "Create and edit all employee records"),
        ("employees.directory", "View employee directory"),
        ("employees.confidential", "View confidential salary and ID fields"),
        ("recruitment.manage", "Manage vacancies, candidates, interviews, offers"),
        ("onboarding.manage", "Manage employee onboarding checklists"),
        ("leave.approve", "Approve or reject leave requests"),
        ("performance.manage_cycles", "Initiate and monitor performance cycles"),
        ("performance.evaluate", "Evaluate direct reports"),
        ("communication.admin", "Create, edit, publish, and archive announcements"),
        ("reports.view", "View analytics and export HR reports"),
        ("audit.view", "View system audit logs"),
    ]
    perms = {}
    for code, desc in perm_specs:
        p = Permission(code=code, description=desc)
        db.session.add(p)
        perms[code] = p

    roles_data = [
        (
            "hr_manager",
            "HR Manager",
            "Full HR operations, employee lifecycle, user provisioning, analytics, and policy administration.",
            [
                "dashboard.hr",
                "employees.manage",
                "employees.directory",
                "employees.confidential",
                "recruitment.manage",
                "onboarding.manage",
                "leave.approve",
                "performance.manage_cycles",
                "performance.evaluate",
                "communication.admin",
                "reports.view",
                "audit.view",
            ],
        ),
        (
            "employee",
            "Employee / Staff",
            "Self-service profile, attendance clock-in, leave requests, performance, and notices.",
            ["dashboard.employee", "employees.directory"],
        ),
        (
            "recruiter",
            "Recruiter",
            "Vacancy management, Kanban recruitment pipeline, interviews, offers, and onboarding handover.",
            [
                "dashboard.recruiter",
                "employees.directory",
                "recruitment.manage",
                "onboarding.manage",
                "reports.view",
            ],
        ),
        (
            "line_manager",
            "Line Manager",
            "Team attendance oversight, leave approvals, and performance evaluations.",
            [
                "dashboard.manager",
                "employees.directory",
                "leave.approve",
                "performance.evaluate",
                "reports.view",
            ],
        ),
    ]
    roles = {}
    for slug, name, desc, perm_codes in roles_data:
        r = Role(slug=slug, name=name, description=desc)
        r.permissions = [perms[c] for c in perm_codes]
        db.session.add(r)
        roles[slug] = r
    db.session.flush()

    dept_specs = [
        ("Engineering", "ENG", "Platform architecture, web systems, and QA automation.", "David Okafor"),
        ("Product & Design", "PRD", "UX research, product strategy, and visual design.", "Sophia Chen"),
        ("People & HR", "HR", "Talent operations, employee relations, and people analytics.", "Elena Rostova"),
        ("Finance & Operations", "FIN", "Payroll compliance, budgeting, and workplace operations.", "Arthur Pendelton"),
        ("Customer Success", "CS", "Client onboarding, enterprise support, and renewals.", "Nadia Al-Mansoor"),
    ]
    depts = {}
    for name, code, desc, head in dept_specs:
        d = Department(name=name, code=code, description=desc, head_name=head)
        db.session.add(d)
        depts[code] = d
    db.session.flush()

    desig_specs = [
        ("HR Operations Director", "Director"),
        ("Engineering Manager", "Manager"),
        ("Product Design Lead", "Manager"),
        ("Talent Acquisition Specialist", "Senior"),
        ("Senior UX Engineer", "Senior"),
        ("Full-Stack Developer", "Mid"),
        ("Frontend Developer", "Mid"),
        ("QA Automation Engineer", "Mid"),
        ("Product Designer", "Mid"),
        ("UX Researcher", "Mid"),
        ("People Operations Coordinator", "Junior"),
        ("Financial Analyst", "Mid"),
        ("Operations Specialist", "Mid"),
        ("Customer Success Lead", "Senior"),
        ("Client Support Specialist", "Junior"),
        ("Junior Data Analyst", "Junior"),
    ]
    desigs = {}
    for title, level in desig_specs:
        dg = Designation(title=title, level=level)
        db.session.add(dg)
        desigs[title] = dg
    db.session.flush()
    return roles, depts, desigs


def ensure_production_baseline(admin_email: str, admin_password: str, admin_name: str = "HR Administrator") -> bool:
    """Initialize minimal production roles, departments, and initial HR Admin account."""
    if Role.query.first() is not None:
        return False

    roles, depts, desigs = _seed_roles_depts_desigs()
    parts = admin_name.strip().split(" ", 1)
    fn = parts[0]
    ln = parts[1] if len(parts) > 1 else "Admin"

    admin_user = User(
        email=admin_email.strip().lower(),
        full_name=admin_name.strip(),
        role_id=roles["hr_manager"].id,
        is_active_account=True,
        must_change_password=False,
        provisioned_by="System Bootstrap",
        theme_preference="light",
    )
    admin_user.set_password(admin_password)
    db.session.add(admin_user)
    db.session.flush()

    admin_emp = Employee(
        employee_code="EMP-1001",
        user_id=admin_user.id,
        first_name=fn,
        last_name=ln,
        work_email=admin_user.email,
        work_location="Headquarters",
        employment_type="Full-Time",
        status="Active",
        joining_date=today_ist(),
        department_id=depts["HR"].id,
        designation_id=desigs["HR Operations Director"].id,
    )
    db.session.add(admin_emp)
    db.session.flush()
    for ltype, days in [("Annual", 25.0), ("Sick", 10.0), ("Personal", 5.0)]:
        db.session.add(LeaveBalance(employee_id=admin_emp.id, leave_type=ltype, total_days=days, used_days=0.0))

    db.session.add(
        AuditLog(
            actor_name="System",
            actor_role="system",
            action="Initialized Production Baseline",
            target_entity=f"User:{admin_user.email}",
            details="Created RBAC roles, departments, designations, and initial HR Manager account.",
        )
    )
    db.session.commit()
    return True


def seed_database(force: bool = False) -> bool:
    """Populate the database with realistic fictional HR Connect data.

    Returns True if seeding was executed, False if data already existed.
    """
    if not force and Role.query.first() is not None:
        return False

    if force:
        db.drop_all()
        db.create_all()

    today = today_ist()
    now = now_ist()

    roles, depts, desigs = _seed_roles_depts_desigs()

    # 4. Users & 26 Realistic Fictional Employees
    def create_account(email, full_name, role_slug, theme="light", password="DemoPass123!"):
        u = User(
            email=email,
            full_name=full_name,
            role_id=roles[role_slug].id,
            theme_preference=theme,
            last_login_at=now - timedelta(hours=random.randint(1, 36)),
        )
        u.set_password(password)
        db.session.add(u)
        db.session.flush()
        return u

    # Primary Demo Users + 2nd Line Manager
    u_hr = create_account("hr.manager@hrconnect.demo", "Elena Rostova", "hr_manager")
    u_mgr1 = create_account("manager@hrconnect.demo", "David Okafor", "line_manager")
    u_mgr2 = create_account("sophia.chen@hrconnect.demo", "Sophia Chen", "line_manager")
    u_rec = create_account("recruiter@hrconnect.demo", "Priya Nair", "recruiter")
    u_emp = create_account("employee@hrconnect.demo", "Marcus Vance", "employee")

    # Helper to add employee
    colors = ["#4F46E5", "#0D9488", "#0284C7", "#7C3AED", "#D97706", "#059669"]
    emp_rows = [
        # (code, user, first, last, email, dept, desig, manager_key, status, join_days_ago, band, loc)
        ("EMP-1001", u_hr, "Elena", "Rostova", "hr.manager@hrconnect.demo", "HR", "HR Operations Director", None, "Active", 1120, "Band L6 (£84,000)", "London HQ"),
        ("EMP-1002", u_mgr1, "David", "Okafor", "manager@hrconnect.demo", "ENG", "Engineering Manager", "EMP-1001", "Active", 940, "Band L5 (£76,000)", "London Hybrid"),
        ("EMP-1003", u_mgr2, "Sophia", "Chen", "sophia.chen@hrconnect.demo", "PRD", "Product Design Lead", "EMP-1001", "Active", 880, "Band L5 (£74,000)", "London Hybrid"),
        ("EMP-1004", u_rec, "Priya", "Nair", "recruiter@hrconnect.demo", "HR", "Talent Acquisition Specialist", "EMP-1001", "Active", 610, "Band L4 (£54,000)", "Manchester Hybrid"),
        ("EMP-1005", u_emp, "Marcus", "Vance", "employee@hrconnect.demo", "ENG", "Senior UX Engineer", "EMP-1002", "Active", 520, "Band L4 (£62,000)", "London Hybrid"),
        ("EMP-1006", None, "Liam", "Gallagher", "liam.g@hrconnect.demo", "ENG", "Full-Stack Developer", "EMP-1002", "Active", 490, "Band L3 (£53,000)", "London Hybrid"),
        ("EMP-1007", None, "Amina", "Kone", "amina.kone@hrconnect.demo", "ENG", "QA Automation Engineer", "EMP-1002", "Active", 440, "Band L3 (£49,000)", "Remote UK"),
        ("EMP-1008", None, "Noah", "Lindqvist", "noah.l@hrconnect.demo", "ENG", "Frontend Developer", "EMP-1002", "Active", 390, "Band L3 (£50,000)", "London Hybrid"),
        ("EMP-1009", None, "Chloe", "Mercier", "chloe.m@hrconnect.demo", "ENG", "Full-Stack Developer", "EMP-1002", "On Leave", 365, "Band L3 (£54,000)", "Manchester Hybrid"),
        ("EMP-1010", None, "Tariq", "Hassan", "tariq.h@hrconnect.demo", "ENG", "QA Automation Engineer", "EMP-1002", "Active", 280, "Band L3 (£48,500)", "London Hybrid"),
        ("EMP-1011", None, "Mei", "Tanaka", "mei.tanaka@hrconnect.demo", "ENG", "Frontend Developer", "EMP-1002", "Onboarding", 14, "Band L3 (£51,000)", "London Hybrid"),
        ("EMP-1012", None, "Oliver", "Bennett", "oliver.b@hrconnect.demo", "PRD", "Product Designer", "EMP-1003", "Active", 620, "Band L3 (£52,000)", "London Hybrid"),
        ("EMP-1013", None, "Zara", "Kowalski", "zara.k@hrconnect.demo", "PRD", "UX Researcher", "EMP-1003", "Active", 470, "Band L3 (£50,000)", "Remote UK"),
        ("EMP-1014", None, "Ethan", "Brooks", "ethan.b@hrconnect.demo", "PRD", "Product Designer", "EMP-1003", "Active", 310, "Band L3 (£49,000)", "London Hybrid"),
        ("EMP-1015", None, "Sana", "Qureshi", "sana.q@hrconnect.demo", "PRD", "UX Researcher", "EMP-1003", "Onboarding", 18, "Band L2 (£44,000)", "Manchester Hybrid"),
        ("EMP-1016", None, "Hannah", "Alvarez", "hannah.a@hrconnect.demo", "HR", "People Operations Coordinator", "EMP-1001", "Active", 400, "Band L2 (£40,000)", "London HQ"),
        ("EMP-1017", None, "Arthur", "Pendelton", "arthur.p@hrconnect.demo", "FIN", "Financial Analyst", "EMP-1001", "Active", 840, "Band L4 (£58,000)", "London HQ"),
        ("EMP-1018", None, "Freya", "Nystrom", "freya.n@hrconnect.demo", "FIN", "Operations Specialist", "EMP-1001", "Active", 530, "Band L3 (£46,000)", "London HQ"),
        ("EMP-1019", None, "Kieran", "O'Connor", "kieran.o@hrconnect.demo", "FIN", "Junior Data Analyst", "EMP-1001", "Active", 210, "Band L2 (£39,000)", "Dublin Remote"),
        ("EMP-1020", None, "Nadia", "Al-Mansoor", "nadia.m@hrconnect.demo", "CS", "Customer Success Lead", "EMP-1003", "Active", 760, "Band L4 (£57,000)", "London Hybrid"),
        ("EMP-1021", None, "Lucas", "Ferreira", "lucas.f@hrconnect.demo", "CS", "Client Support Specialist", "EMP-1003", "Active", 340, "Band L2 (£37,500)", "Remote UK"),
        ("EMP-1022", None, "Isla", "MacLeod", "isla.m@hrconnect.demo", "CS", "Client Support Specialist", "EMP-1003", "Active", 260, "Band L2 (£38,000)", "Edinburgh Remote"),
        ("EMP-1023", None, "Samuel", "Adeyemi", "samuel.a@hrconnect.demo", "CS", "Client Support Specialist", "EMP-1003", "Onboarding", 9, "Band L2 (£37,000)", "London Hybrid"),
        ("EMP-1024", None, "Clara", "Vogel", "clara.v@hrconnect.demo", "FIN", "Financial Analyst", "EMP-1001", "Active", 415, "Band L3 (£51,000)", "London HQ"),
        ("EMP-1025", None, "Rohan", "Mehta", "rohan.m@hrconnect.demo", "ENG", "Full-Stack Developer", "EMP-1002", "Active", 195, "Band L3 (£53,500)", "London Hybrid"),
        ("EMP-1026", None, "Beatrice", "Laurent", "beatrice.l@hrconnect.demo", "PRD", "Product Designer", "EMP-1003", "Active", 150, "Band L3 (£50,500)", "Remote UK"),
    ]

    emp_map = {}
    for idx, row in enumerate(emp_rows):
        code, usr, fn, ln, email, dept_code, desig_title, mgr_code, status, join_days, band, loc = row
        # Ensure non-demo employees also get user accounts if helpful, or leave user_id nullable
        if usr is None:
            usr = create_account(email, f"{fn} {ln}", "employee")
        e = Employee(
            employee_code=code,
            user_id=usr.id,
            first_name=fn,
            last_name=ln,
            work_email=email,
            personal_email=f"{fn.lower()}.{ln.lower().replace("'", '')}@mail.example",
            phone=f"+44 7700 900{110 + idx:03d}",
            address=f"{14 + idx} Clerkenwell Green, London EC1R",
            emergency_contact=f"Alex {ln} (+44 7700 901{200 + idx:03d})",
            date_of_birth=date(1990 + (idx % 9), (idx % 12) + 1, (idx % 24) + 1),
            national_id_masked=f"***-**-{4800 + idx}",
            compensation_band=band,
            employment_type="Full-Time",
            work_location=loc,
            status=status,
            joining_date=today - timedelta(days=join_days),
            avatar_color=colors[idx % len(colors)],
            department_id=depts[dept_code].id,
            designation_id=desigs[desig_title].id,
        )
        db.session.add(e)
        emp_map[code] = (e, mgr_code)
    db.session.flush()

    for code, (emp_obj, mgr_code) in emp_map.items():
        if mgr_code and mgr_code in emp_map:
            emp_obj.manager_id = emp_map[mgr_code][0].id
    db.session.flush()

    # Invitation codes for testing registration flow
    db.session.add(
        InvitationCode(
            code="INV-2026-041",
            work_email="jordan.patel@hrconnect.demo",
            full_name="Jordan Patel",
            role_slug="employee",
            department_id=depts["ENG"].id,
            designation_id=desigs["Full-Stack Developer"].id,
            is_used=False,
        )
    )
    db.session.add(
        InvitationCode(
            code="INV-2026-042",
            work_email="maya.ross@hrconnect.demo",
            full_name="Maya Ross",
            role_slug="employee",
            department_id=depts["PRD"].id,
            designation_id=desigs["Product Designer"].id,
            is_used=False,
        )
    )

    # 5. Documents for employees
    for code, (emp_obj, _) in emp_map.items():
        db.session.add(
            Document(
                employee_id=emp_obj.id,
                title="Signed Employment Agreement",
                category="Employment Contract",
                filename=f"{code.lower()}_contract_2026.pdf",
                is_confidential=True,
                uploaded_by="Elena Rostova",
            )
        )
        db.session.add(
            Document(
                employee_id=emp_obj.id,
                title="Code of Conduct & Hybrid Policy Ack",
                category="Policy Acknowledgement",
                filename=f"{code.lower()}_policy_ack.pdf",
                is_confidential=False,
                uploaded_by="Elena Rostova",
            )
        )

    # 6. Leave Balances & Sample Leave Requests
    all_emps = [v[0] for v in emp_map.values()]
    for idx, emp_obj in enumerate(all_emps):
        db.session.add(LeaveBalance(employee_id=emp_obj.id, leave_type="Annual", total_days=25.0, used_days=float((idx % 7) + 4)))
        db.session.add(LeaveBalance(employee_id=emp_obj.id, leave_type="Sick", total_days=10.0, used_days=float(idx % 3)))
        db.session.add(LeaveBalance(employee_id=emp_obj.id, leave_type="Personal", total_days=5.0, used_days=float(idx % 2)))

    emp_marcus = emp_map["EMP-1005"][0]
    emp_liam = emp_map["EMP-1006"][0]
    emp_amina = emp_map["EMP-1007"][0]
    emp_chloe = emp_map["EMP-1009"][0]
    emp_oliver = emp_map["EMP-1012"][0]
    emp_zara = emp_map["EMP-1013"][0]

    leave_samples = [
        (emp_marcus, "Annual", today + timedelta(days=10), today + timedelta(days=12), 3.0, "Family autumn break in Cornwall.", "Pending", "", ""),
        (emp_marcus, "Annual", today - timedelta(days=45), today - timedelta(days=42), 4.0, "Annual holiday travel.", "Approved", "David Okafor", "Approved — enjoy your time off!"),
        (emp_liam, "Annual", today + timedelta(days=6), today + timedelta(days=8), 3.0, "Attending brother's wedding in Manchester.", "Pending", "", ""),
        (emp_amina, "Personal", today + timedelta(days=4), today + timedelta(days=4), 1.0, "Home broadband installation appointment.", "Pending", "", ""),
        (emp_chloe, "Annual", today - timedelta(days=1), today + timedelta(days=3), 5.0, "Scheduled winter break.", "Approved", "David Okafor", "Handover notes confirmed."),
        (emp_oliver, "Sick", today - timedelta(days=14), today - timedelta(days=13), 2.0, "Seasonal flu recovery.", "Approved", "Sophia Chen", "Get well soon."),
        (emp_zara, "Annual", today + timedelta(days=15), today + timedelta(days=19), 5.0, "Winter ski trip.", "Pending", "", ""),
        (emp_liam, "Personal", today - timedelta(days=25), today - timedelta(days=25), 1.0, "Dental procedure.", "Rejected", "David Okafor", "Peak sprint release day — please reschedule if possible."),
    ]
    for emp_obj, ltype, sdate, edate, days_req, reason, status, rev, comment in leave_samples:
        db.session.add(
            LeaveRequest(
                employee_id=emp_obj.id,
                leave_type=ltype,
                start_date=sdate,
                end_date=edate,
                days_requested=days_req,
                reason=reason,
                status=status,
                reviewer_name=rev,
                reviewer_comment=comment,
                reviewed_at=now - timedelta(days=2) if status != "Pending" else None,
            )
        )

    # 7. Attendance Records (past 14 weekdays + today for charts and calendars)
    for day_offset in range(16, -1, -1):
        d = today - timedelta(days=day_offset)
        if d.weekday() >= 5:
            continue
        for idx, emp_obj in enumerate(all_emps):
            if emp_obj.status == "Onboarding" and day_offset > 5:
                continue
            # Leave Marcus un-checked-in today so the user can test Check-In live!
            if day_offset == 0 and emp_obj.id == emp_marcus.id:
                continue
            if emp_obj.id == emp_chloe.id and day_offset <= 1:
                db.session.add(
                    AttendanceRecord(
                        employee_id=emp_obj.id,
                        work_date=d,
                        hours_worked=0.0,
                        status="On Leave",
                        notes="Approved Annual Leave",
                    )
                )
                continue
            # Deterministic varied realistic attendance
            selector = (idx + day_offset) % 15
            if selector == 0:
                status = "Late"
                ci = datetime.combine(d, time(9, 28 + (idx % 15)))
                co = datetime.combine(d, time(17, 45))
                hrs = round((co - ci).total_seconds() / 3600.0, 2)
            elif selector == 14 and day_offset > 0:
                status = "Absent"
                ci = None
                co = None
                hrs = 0.0
            else:
                status = "Present"
                ci = datetime.combine(d, time(8, 45 + (idx % 14)))
                co = None if day_offset == 0 else datetime.combine(d, time(17, 25 + (idx % 20)))
                hrs = 0.0 if co is None else round((co - ci).total_seconds() / 3600.0, 2)

            db.session.add(
                AttendanceRecord(
                    employee_id=emp_obj.id,
                    work_date=d,
                    check_in_time=ci,
                    check_out_time=co,
                    hours_worked=hrs,
                    status=status,
                )
            )

    # 8. Recruitment: 5 Vacancies, 12 Candidates, Applications across Kanban stages, Interviews, Offers
    vac_specs = [
        ("VAC-2026-01", "Senior Backend Engineer (Python)", "ENG", "London Hybrid", "£68,000 - £80,000", 2, "Open", "David Okafor", "Lead API design, SQLAlchemy data pipelines, and platform observability."),
        ("VAC-2026-02", "Staff Product Designer", "PRD", "London Hybrid", "£65,000 - £76,000", 1, "Open", "Sophia Chen", "Own enterprise design systems, accessibility audits, and UX research synthesis."),
        ("VAC-2026-03", "People Analytics Partner", "HR", "Manchester Hybrid", "£48,000 - £58,000", 1, "Open", "Elena Rostova", "Build workforce reporting, retention forecasting, and compensation benchmarks."),
        ("VAC-2026-04", "Enterprise Customer Success Manager", "CS", "Remote UK", "£50,000 - £60,000", 1, "Open", "Nadia Al-Mansoor", "Guide strategic client rollouts and quarterly executive business reviews."),
        ("VAC-2026-05", "Payroll & Compliance Lead", "FIN", "London HQ", "£54,000 - £64,000", 1, "Open", "Arthur Pendelton", "Oversee UK statutory reporting, pension administration, and monthly payroll runs."),
    ]
    vacancies = []
    for code, title, dcode, loc, sal, openings, status, hm, desc in vac_specs:
        v = JobVacancy(
            code=code,
            title=title,
            department_id=depts[dcode].id,
            location=loc,
            salary_range=sal,
            openings=openings,
            status=status,
            hiring_manager=hm,
            description=desc,
        )
        db.session.add(v)
        vacancies.append(v)
    db.session.flush()

    cand_specs = [
        ("Amara Nwosu", "amara.nwosu@candidate.test", "+44 7700 810001", "London, UK", 7, "Senior Python Developer", "LinkedIn", "Python, Flask, PostgreSQL, Docker, AWS", vacancies[0], "Interview"),
        ("Callum Reid", "callum.reid@candidate.test", "+44 7700 810002", "Edinburgh, UK", 5, "Software Engineer", "Referral", "Python, FastAPI, SQL, Redis, Pytest", vacancies[0], "Offer"),
        ("Elena Dimitrova", "elena.d@candidate.test", "+44 7700 810003", "London, UK", 6, "Lead UI/UX Designer", "Portfolio", "Figma, Design Systems, WCAG, User Research", vacancies[1], "Shortlisted"),
        ("Mateo Silva", "mateo.silva@candidate.test", "+44 7700 810004", "Bristol, UK", 4, "Product Designer", "Direct", "Figma, Prototyping, Usability Testing", vacancies[1], "Assessment"),
        ("Yasmin Farooq", "yasmin.f@candidate.test", "+44 7700 810005", "Manchester, UK", 5, "HR Data Specialist", "LinkedIn", "People Analytics, SQL, PowerBI, HRIS", vacancies[2], "Screening"),
        ("Daniel Cho", "daniel.cho@candidate.test", "+44 7700 810006", "London, UK", 6, "Senior CS Manager", "Headhunted", "SaaS Onboarding, QBRs, Renewals, CRM", vacancies[3], "Hired"),
        ("Sophie Gallagher", "sophie.g@candidate.test", "+44 7700 810007", "Leeds, UK", 3, "Backend Engineer", "Careers Site", "Python, Django, REST APIs, Git", vacancies[0], "Applied"),
        ("Victor Mensah", "victor.m@candidate.test", "+44 7700 810008", "London, UK", 8, "Payroll Supervisor", "Indeed", "UK Payroll, HMRC RTI, Pensions, Excel", vacancies[4], "Interview"),
        ("Niamh Doyle", "niamh.d@candidate.test", "+44 7700 810009", "Dublin, IE", 4, "Customer Success Lead", "LinkedIn", "B2B Support, Account Growth, Training", vacancies[3], "Shortlisted"),
        ("Tomasz Nowak", "tomasz.n@candidate.test", "+44 7700 810010", "London, UK", 2, "Junior UX Designer", "Careers Site", "Wireframing, Figma, HTML/CSS", vacancies[1], "Rejected"),
        ("Grace Hopper-Wu", "grace.wu@candidate.test", "+44 7700 810011", "Cambridge, UK", 5, "HR Reporting Analyst", "Referral", "Workforce Planning, Tableau, Python", vacancies[2], "Applied"),
        ("Julian Mercer", "julian.m@candidate.test", "+44 7700 810012", "Birmingham, UK", 6, "Finance Operations Lead", "LinkedIn", "Compliance, Auditing, ERP Systems", vacancies[4], "Screening"),
    ]
    apps = []
    for idx, (name, email, phone, loc, exp, title, src, skills, vac, stage) in enumerate(cand_specs):
        c = Candidate(
            full_name=name,
            email=email,
            phone=phone,
            location=loc,
            experience_years=exp,
            current_title=title,
            source=src,
            resume_filename=f"{name.lower().replace(' ', '_')}_cv.pdf",
            resume_summary=f"{exp} years of experience as {title}. Proven track record in {skills}.",
            skills=skills,
        )
        db.session.add(c)
        db.session.flush()
        a = Application(
            candidate_id=c.id,
            vacancy_id=vac.id,
            stage=stage,
            recruiter_notes=f"Initial screening completed by Priya Nair. Strong alignment with {vac.title}.",
            applied_at=now - timedelta(days=18 - idx),
        )
        db.session.add(a)
        apps.append(a)
    db.session.flush()

    # Interviews
    interview_data = [
        (apps[0], "Technical Architecture Round", now + timedelta(days=1, hours=3), "David Okafor", "Video Call", "Scheduled", "", "Pending"),
        (apps[7], "Payroll Compliance Panel", now + timedelta(days=2, hours=2), "Arthur Pendelton", "Onsite", "Scheduled", "", "Pending"),
        (apps[3], "Portfolio Critique", now + timedelta(days=3, hours=1), "Sophia Chen", "Video Call", "Scheduled", "", "Pending"),
        (apps[1], "Final Culture & Leadership Fit", now - timedelta(days=3), "David Okafor", "Video Call", "Completed", "Clear architecture thinking and strong mentoring instincts.", "Strong Yes"),
        (apps[5], "Executive Stakeholder Round", now - timedelta(days=6), "Nadia Al-Mansoor", "Onsite", "Completed", "Excellent enterprise rollout methodology.", "Strong Yes"),
    ]
    for app_obj, rname, sched, intr, mode, status, fb, rec in interview_data:
        db.session.add(
            Interview(
                application_id=app_obj.id,
                round_name=rname,
                scheduled_for=sched,
                interviewer_name=intr,
                mode=mode,
                status=status,
                feedback=fb,
                recommendation=rec,
            )
        )

    # Offers
    db.session.add(
        Offer(
            application_id=apps[1].id,
            offered_salary="£74,000 per annum",
            proposed_start_date=today + timedelta(days=21),
            status="Sent",
            notes="Includes £2,000 learning stipend and London hybrid schedule.",
        )
    )
    db.session.add(
        Offer(
            application_id=apps[5].id,
            offered_salary="£58,000 per annum",
            proposed_start_date=today + timedelta(days=14),
            status="Accepted",
            notes="Signed offer letter returned; ready for onboarding handover.",
        )
    )

    # 9. Onboarding Tasks for Onboarding employees
    onboarding_emps = [emp_map["EMP-1011"][0], emp_map["EMP-1015"][0], emp_map["EMP-1023"][0]]
    template_tasks = [
        ("Verify right-to-work & signed contract", "HR Compliance", "Elena Rostova", True),
        ("Provision laptop, SSO & GitHub access", "IT Setup", "David Okafor", True),
        ("Complete Health, Safety & GDPR module", "Induction", "Hannah Alvarez", False),
        ("Schedule 30-day manager check-in", "Induction", "Line Manager", False),
    ]
    for e_obj in onboarding_emps:
        for t_idx, (title, cat, owner, done) in enumerate(template_tasks):
            db.session.add(
                OnboardingTask(
                    employee_id=e_obj.id,
                    title=title,
                    category=cat,
                    assigned_owner=owner,
                    due_date=today + timedelta(days=5 + t_idx * 3),
                    is_completed=done if t_idx < 2 else False,
                    completed_at=now - timedelta(days=2) if (done and t_idx < 2) else None,
                )
            )

    # 10. Performance Management Cycle, Reviews & Goals
    cycle = PerformanceCycle(
        name="Q4 2026 Annual Appraisal Cycle",
        period_label="Oct 2026 – Dec 2026",
        start_date=today - timedelta(days=30),
        deadline_date=today + timedelta(days=14),
        status="Active",
    )
    db.session.add(cycle)
    db.session.flush()

    review_configs = [
        (emp_marcus, "David Okafor", "In Progress", "Completed redesign of the self-service leave widget and reduced form abandonment by 32%.", "", "", "Exceeding Expectations", [
            ("Redesign Employee Self-Service Leave Flow", "Reduce leave submission time to < 45 seconds", 85, "In Progress"),
            ("WCAG AA Accessibility Audit Across Core Views", "100% pass rate across desktop & mobile forms", 70, "In Progress"),
            ("Mentor Two Mid-Level Engineers on UI Patterns", "Run bi-weekly architecture & CSS token clinics", 90, "In Progress"),
        ]),
        (emp_liam, "David Okafor", "Self-Submitted", "Delivered API caching layer and eliminated duplicate SQL queries on employee directory.", "", "", "Exceeding Expectations", [
            ("Optimise Directory Search Query Latency", "Keep P95 API response under 120ms", 100, "Completed"),
            ("Expand Automated Pytest Coverage", "Achieve >= 85% coverage on leave & attendance routes", 88, "In Progress"),
        ]),
        (emp_amina, "David Okafor", "Completed", "Built end-to-end regression test suite for role-based permissions.", "Amina consistently raised quality standards across sprint releases and proactively caught two RBAC edge cases before production.", "Explore performance load testing with Locust in Q1 2027.", "Role Model", [
            ("Automate RBAC Regression Matrix", "Cover all 4 personas across 12 workflows", 100, "Completed"),
            ("Reduce Flaky CI Test Rate", "Maintain < 1% test flakiness over 60 days", 95, "Completed"),
        ]),
        (emp_oliver, "Sophia Chen", "Completed", "Finalised HR Connect design token library for Light and Dark themes.", "Oliver delivered cohesive, accessible component specs on schedule and collaborated closely with engineering.", "Lead cross-squad discovery workshops next quarter.", "Exceeding Expectations", [
            ("Ship Unified Day/Night Design Tokens", "Zero contrast failures in WCAG checks", 100, "Completed"),
            ("Conduct 8 User Usability Sessions", "Synthesise findings into actionable backlog items", 100, "Completed"),
        ]),
        (emp_zara, "Sophia Chen", "Pending", "", "", "", "Developing", [
            ("Deliver Q4 Employee Onboarding Friction Report", "Interview 6 recent joiners within 30 days", 45, "In Progress"),
            ("Standardise Survey Instrument Templates", "Publish reusable UX research playbook", 30, "In Progress"),
        ]),
    ]

    for emp_obj, rev_name, status, self_txt, mgr_txt, dev_txt, summary, goals in review_configs:
        pr = PerformanceReview(
            cycle_id=cycle.id,
            employee_id=emp_obj.id,
            reviewer_name=rev_name,
            status=status,
            self_assessment=self_txt,
            manager_feedback=mgr_txt,
            development_areas=dev_txt,
            overall_summary=summary,
            self_submitted_at=now - timedelta(days=4) if status in ("Self-Submitted", "Completed") else None,
            completed_at=now - timedelta(days=1) if status == "Completed" else None,
        )
        db.session.add(pr)
        db.session.flush()
        for g_title, g_kpi, g_prog, g_stat in goals:
            db.session.add(
                PerformanceGoal(
                    review_id=pr.id,
                    title=g_title,
                    kpi_metric=g_kpi,
                    progress_percent=g_prog,
                    status=g_stat,
                )
            )

    # 11. Announcements (with category, target audience, priority, expiry, read tracking)
    ann_specs = [
        (
            "Hybrid Work & Core Collaboration Hours Policy Update",
            "Policy Update",
            "Effective 1 January 2027, core collaboration hours across all teams are 10:00–15:30 local time. Hybrid staff attend office hubs Tuesday and Wednesday; full flexibility remains for remote contracts.",
            "Elena Rostova",
            "All Staff",
            "Important",
            now - timedelta(days=1),
            today + timedelta(days=30),
            False,
        ),
        (
            "Q4 2026 Performance Review Submission Reminder",
            "Reminder",
            "All employees must complete self-assessments by 18 December, followed by manager contextual feedback by 22 December. Reach out to your line manager or People Operations with any questions.",
            "Elena Rostova",
            "All Staff",
            "Urgent",
            now - timedelta(days=2),
            today + timedelta(days=14),
            False,
        ),
        (
            "Winter Holiday Shutdown & Public Holiday Schedule",
            "Holiday",
            "HR Connect offices will observe the winter closure from 25 December through 1 January. Essential on-call rota allowances are coordinated by Engineering and Customer Success leads.",
            "Elena Rostova",
            "All Staff",
            "Normal",
            now - timedelta(days=4),
            today + timedelta(days=25),
            False,
        ),
        (
            "Manager Calibration Workshop: Feedback Without Bias",
            "Training",
            "Mandatory 60-minute interactive session for all line managers covering qualitative appraisal feedback, development planning, and fair calibration.",
            "Elena Rostova",
            "Managers",
            "Important",
            now - timedelta(days=3),
            today + timedelta(days=12),
            False,
        ),
        (
            "Updated Structured Interview Scorecard Guidelines",
            "HR Notice",
            "Recruiters and hiring panels should attach structured interview notes within 24 hours of every technical or culture round to prevent candidate pipeline delays.",
            "Priya Nair",
            "HR & Recruiters",
            "Normal",
            now - timedelta(days=5),
            today + timedelta(days=45),
            False,
        ),
        (
            "Q3 Town Hall Recording & People Survey Highlights",
            "Company",
            "Thank you to everyone who joined the Q3 Town Hall. Key engagement highlights and Q4 product roadmap slides are archived for reference.",
            "Elena Rostova",
            "All Staff",
            "Normal",
            now - timedelta(days=45),
            today - timedelta(days=5),
            True,
        ),
    ]
    announcements = []
    for title, cat, desc, author, aud, prio, pub, exp, arch in ann_specs:
        a = Announcement(
            title=title,
            category=cat,
            description=desc,
            author_name=author,
            target_audience=aud,
            priority=prio,
            published_at=pub,
            expiry_date=exp,
            is_archived=arch,
        )
        db.session.add(a)
        announcements.append(a)
    db.session.flush()

    # Mark one announcement read for Marcus so unread indicators show nicely
    db.session.add(AnnouncementRead(announcement_id=announcements[2].id, user_id=u_emp.id))

    # 12. Benefits & Policies
    benefits_data = [
        ("Comprehensive Private Healthcare & Dental", "Health & Wellbeing", "Full medical, optical, and dental coverage from day one, with optional partner and family add-on tiers.", "All Permanent Staff", "BEN-HLTH-2026", "benefits@hrconnect.demo"),
        ("Employer-Matched Workplace Pension (Up to 6%)", "Financial", "HR Connect matches employee pension contributions pound-for-pound up to 6% of base salary via salary sacrifice.", "All UK Staff (Auto-enrolled)", "BEN-PENS-2026", "payroll@hrconnect.demo"),
        ("Annual Learning & Development Stipend (£1,500)", "Learning", "Dedicated yearly budget for certifications, conferences, courses, and technical books approved by your line manager.", "Employees past 3-month probation", "POL-LND-2026", "people.ops@hrconnect.demo"),
        ("Enhanced Family & Parental Leave Policy", "Policy", "26 weeks full-pay primary caregiver leave and 6 weeks full-pay secondary caregiver leave, plus phased return-to-work support.", "All Staff (26+ weeks service)", "POL-FAM-2026", "hr.policy@hrconnect.demo"),
        ("25 Days Annual Leave + Public Holidays + Wellbeing Days", "Health & Wellbeing", "25 days paid annual holiday plus 2 extra company-wide mental wellbeing days each year.", "All Staff (pro-rata for part-time)", "POL-LVE-2026", "people.ops@hrconnect.demo"),
    ]
    for title, cat, summary, elig, ref, email in benefits_data:
        db.session.add(
            Benefit(
                title=title,
                category=cat,
                summary=summary,
                eligibility=elig,
                policy_reference=ref,
                contact_email=email,
            )
        )

    # 13. Action-Oriented Notifications for all 4 Demo Personas
    notif_specs = [
        # HR Manager
        (u_hr.id, "Onboarding", "New Joiner Induction Tasks Pending", "Samuel Adeyemi has 2 remaining onboarding compliance tasks.", "Review onboarding checklist and verify GDPR completion", "Elena Rostova", "Due in 3 days", "/onboarding"),
        (u_hr.id, "Performance", "Q4 Appraisal Cycle Deadline Approaching", "2 of 5 active reviews await final completion.", "Monitor cycle progress and nudge pending managers", "Elena Rostova", "Due 18 Dec 2026", "/performance"),
        (u_hr.id, "Leave", "4 Pending Leave Requests Across Departments", "Engineering and Product & Design have open leave requests.", "Ensure manager coverage before sprint freeze", "Elena Rostova", "Action by Friday", "/leave"),
        # Employee (Marcus)
        (u_emp.id, "Performance", "Complete Q4 Self-Assessment", "Your Q4 2026 self-assessment is saved as draft and not yet submitted.", "Review goal progress and submit self-assessment", "Marcus Vance", "Due in 14 days", "/performance"),
        (u_emp.id, "Attendance", "Daily Check-In Reminder", "You have not checked in for today's shift yet.", "Record your check-in timestamp from Dashboard or Attendance", "Marcus Vance", "Today 09:30", "/attendance"),
        (u_emp.id, "Announcement", "Urgent: Q4 Review Deadline & Policy Refresh", "New HR policy update published by Elena Rostova.", "Read and acknowledge the hybrid policy notice", "Marcus Vance", "This week", "/communication"),
        # Recruiter (Priya)
        (u_rec.id, "Interview", "Upcoming Interview: Amara Nwosu", "Technical Architecture Round for Senior Backend Engineer.", "Confirm video link and notify interviewer David Okafor", "Priya Nair", "Tomorrow", "/recruitment/interviews"),
        (u_rec.id, "Onboarding", "Hired Candidate Ready for Handover", "Daniel Cho accepted the Customer Success Manager offer.", "Click 'Handover to Onboarding' in candidate profile", "Priya Nair", "Due in 2 days", "/recruitment"),
        # Line Manager (David Okafor)
        (u_mgr1.id, "Leave", "3 Team Leave Requests Awaiting Approval", "Marcus Vance, Liam Gallagher, and Amina Kone requested leave.", "Approve or reject requests in the Leave Approval Centre", "David Okafor", "Due within 48h", "/leave"),
        (u_mgr1.id, "Performance", "Evaluate Liam Gallagher's Self-Assessment", "Liam submitted his Q4 self-assessment for review.", "Provide contextual manager feedback and development areas", "David Okafor", "Due in 10 days", "/performance"),
    ]
    for uid, cat, title, desc, req_act, owner, dl, url in notif_specs:
        db.session.add(
            Notification(
                user_id=uid,
                category=cat,
                title=title,
                event_description=desc,
                required_action=req_act,
                responsible_user=owner,
                deadline_label=dl,
                action_url=url,
            )
        )

    # 14. Initial Audit Logs
    audit_entries = [
        ("Elena Rostova", "hr_manager", "Initiated Performance Cycle", "Q4 2026 Annual Appraisal Cycle", "Cycle opened for all active staff."),
        ("Priya Nair", "recruiter", "Extended Employment Offer", "Daniel Cho (VAC-2026-04)", "Offer accepted at £58,000 per annum."),
        ("David Okafor", "line_manager", "Approved Leave Request", "Chloe Mercier (EMP-1009)", "Approved 5.0 days Annual Leave."),
        ("Elena Rostova", "hr_manager", "Published Announcement", "Hybrid Work & Core Hours Policy", "Targeted All Staff with Important priority."),
    ]
    for actor, role, act, tgt, det in audit_entries:
        db.session.add(AuditLog(actor_name=actor, actor_role=role, action=act, target_entity=tgt, details=det))

    db.session.commit()
    return True
