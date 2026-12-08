# Deliverable 1 – UX Research Analysis & Information Architecture

**Project:** HR Connect – An Integrated Human Resource Management System  
**Tagline:** *"People. Processes. Performance. Connected."*  
**Research Basis:** HRMM504 CA-1 Research Report  

---

## 1. Identified Core Problem

> **"Disjointed HR Processes, Poor Reporting and Slow Task Handling."**

Modern organisations often rely on fragmented spreadsheets, disconnected email threads, and legacy portals for core HR operations. This fragmentation causes administrative bottlenecks, inconsistent employee records, delayed approvals, and poor visibility across HR, recruiters, line managers, and staff.

### Ten Identified UX & Operational Gaps

1. **Difficulty navigating HR applications** – Deep menus, inconsistent terminology, and unclear paths to frequent tasks.
2. **Excessive manual data entry and repetitive information updates** – Re-entering employee or candidate details across modules (e.g., recruitment to onboarding).
3. **Difficulty generating reports** – Static exports or slow manual aggregation across attendance, leave, headcount, and recruitment.
4. **Limited availability of real-time employee information** – Lack of live status indicators (present, on leave, late, active cycle progress).
5. **Delays in notifications and important updates** – Missed leave approvals, interview schedules, and appraisal deadlines buried in email.
6. **Challenges in recruitment and employee onboarding** – Disconnected applicant tracking and manual onboarding checklists.
7. **Difficulty tracking employee performance** – Opaque review cycles, missing contextual feedback, and unclear goal completion status.
8. **Need for accessible employee information** – Employees struggling to view their own records, leave balances, policies, and payslip/document files.
9. **Need for secure, role-specific access** – Risk of exposing confidential salary, candidate, or medical/HR documents to unauthorised roles.
10. **Need for a responsive mobile experience** – Desktop-only HR portals that fail staff checking in or requesting leave on mobile devices.

---

## 2. UX Gap-to-Solution Mapping

| # | Identified Gap | Proposed UX Solution in HR Connect | Implemented Module / Feature |
|---|---|---|---|
| 1 | Complicated navigation | Simple persistent sidebar with role-tailored navigation & global search | Collapsible Sidebar, Topbar Search (`/`), Breadcrumbs |
| 2 | Repetitive data entry | Centralised employee database, integrated forms, & one-click hire-to-onboarding handover | Central Employee Directory, Candidate-to-Employee Handover |
| 3 | Poor reporting | Interactive analytics dashboard with live filters and one-click exports | Reports & Analytics (Chart.js + CSV & Print/PDF export) |
| 4 | Delayed information | Live status indicators, attendance clock state, and relative/exact timestamps | Dashboard Status Pills, Live Check-in/Check-out Widget, Audit Timestamps |
| 5 | Slow notifications | Action-oriented notification centre specifying event, action, owner, and deadline | Notification Centre + Topbar Unread Badge & Dropdown |
| 6 | Difficult recruitment tracking | Visual Kanban recruitment pipeline with stage-to-stage progression | Recruitment Kanban Board (`Applied → Screening → Shortlisted → Interview → Assessment → Offer → Hired/Rejected`) |
| 7 | Performance tracking difficulties | Structured performance review workflow centering human assessment & feedback | Performance Management (Objectives, KPIs, Self-Assessment, Manager Feedback, Dev Plans) |
| 8 | Limited employee accessibility | Self-service employee portal for profile updates, attendance, leave, & benefits | Employee Self-Service Dashboard, Profile Tabs, Benefits & Policy Hub |
| 9 | Confidential information concerns | Strict server-side & UI Role-Based Access Control (RBAC) | Backend `@roles_required` decorators & field-level visibility rules |
| 10 | Mobile usability requirements | Responsive mobile-first layouts reorganised for touch interactions | Bootstrap 5 Grid, Slide-out Drawer Nav, Stacked Mobile Cards & Touch Buttons |

---

## 3. User Personas & Role-Specific UX Architecture

HR Connect serves **four distinct personas**, each receiving a custom dashboard, tailored sidebar navigation, and strict backend permission boundaries.

### Persona 1: HR Manager (`hr_manager`)
- **Representative Demo User:** Elena Rostova (`hr.manager@hrconnect.demo`)
- **Primary Goals:** Manage employee records, monitor recruitment & onboarding, track performance cycle completion, generate workforce reports, manage HR communications, and handle pending operational approvals.
- **Key UX Requirements:** Comprehensive executive dashboard, advanced directory search/filters, full CRUD employee management, department/designation controls, analytics & CSV/PDF reporting, announcement publishing, audit visibility.
- **Permitted Modules:** HR Dashboard, Employees (Full CRUD + Confidential Fields), Recruitment & Onboarding Oversight, Attendance & Leave Oversight, Performance Cycles, Communication & Benefits Admin, Reports & Analytics, Notifications, Settings & Audit Log.

### Persona 2: Employee / Staff Member (`employee`)
- **Representative Demo User:** Marcus Vance (`employee@hrconnect.demo`)
- **Primary Goals:** View/update personal contact details, check in/out and monitor working hours, apply for leave and track balances, update performance objectives & self-assessments, read HR notices & benefits.
- **Key UX Requirements:** Clean self-service dashboard, quick clock-in/out card, intuitive leave request modal/form, accessible 8-tab personal profile, objective progress sliders, notification centre, mobile-friendly design.
- **Permitted Modules:** Employee Dashboard, My Profile (self-editable contact/emergency fields only), My Attendance, My Leave, My Performance Reviews, Communication & Benefits (audience-filtered), Notifications, Settings (Theme & Password).

### Persona 3: Recruiter (`recruiter`)
- **Representative Demo User:** Priya Nair (`recruiter@hrconnect.demo`)
- **Primary Goals:** Manage open job vacancies, maintain candidate database, move applicants through pipeline stages, schedule interviews, capture interview feedback, extend offers, and hand over hired candidates to onboarding.
- **Key UX Requirements:** Recruitment-focused dashboard, interactive Kanban pipeline, rich candidate profile with resume & interview log, interview calendar view, one-click onboarding handover, recruitment funnel analytics.
- **Permitted Modules:** Recruiter Dashboard, Job Vacancies, Recruitment Kanban & Candidates, Interview Schedule, Onboarding Handover, Employee Directory (basic public directory view only), My Attendance/Leave/Performance, Communication, Notifications, Settings.

### Persona 4: Line Manager (`line_manager`)
- **Representative Demo User:** David Okafor (`manager@hrconnect.demo`)
- **Primary Goals:** Monitor direct team attendance and leave coverage, approve or reject team leave requests, evaluate team performance reviews with contextual feedback, and monitor appraisal deadlines.
- **Key UX Requirements:** Team health dashboard, focused Approval Centre, team attendance & leave calendar overview, structured performance evaluation panel, team analytics.
- **Permitted Modules:** Manager Dashboard, My Team Directory & Profiles (direct reports), Team Attendance, Leave Approval Centre (+ own leave), Team Performance Reviews, Communication, Team Reports, Notifications, Settings.

---

## 4. Information Architecture & Navigation Hierarchy

```
HR Connect App Shell
├── Top Navigation Bar
│   ├── Mobile Drawer Toggle
│   ├── Global Search (Ctrl/Cmd + K) — Employees, Vacancies, Announcements
│   ├── Quick Attendance Status Pill
│   ├── Theme Switcher (Light / Dark / System)
│   ├── Notification Bell (Unread count + Action-oriented dropdown)
│   └── User Profile Menu (Role badge, My Profile, Settings, Sign Out)
└── Role-Adaptive Sidebar Navigation
    ├── Core
    │   └── Dashboard (Role-specific landing view)
    ├── People & Talent
    │   ├── Employees (HR: Full CRUD | Manager: Team + Directory | Employee/Recruiter: Directory/Profile)
    │   ├── Recruitment (Recruiter & HR Manager)
    │   ├── Interview Schedule (Recruiter & HR Manager)
    │   └── Onboarding (HR Manager & Recruiter)
    ├── Time & Growth
    │   ├── Attendance (Self Check-in/Out + HR/Manager Team View)
    │   ├── Leave Management (Apply + Balance + Manager/HR Approvals)
    │   └── Performance Reviews (Cycles, Objectives, Self & Manager Reviews)
    ├── Workplace
    │   ├── Communication & Notices (Announcements + Archive + Admin CRUD)
    │   └── Benefits & Policies (Eligibility + Policy Docs + HR Contacts)
    └── Insights & System
        ├── Reports & Analytics (HR Manager, Recruiter, Line Manager)
        ├── Notifications (All Roles)
        └── Settings & Audit (All Roles for Theme/Security; HR Manager for Audit/RBAC)
```

---

## 5. Design Objectives

1. **Clarity over Clutter:** Every dashboard displays 4–6 actionable KPI cards, max 2 primary charts, and clear next actions.
2. **Human-Centred Decisions:** Recruitment hiring and performance appraisals deliberately prevent automated black-box scoring; human notes, contextual feedback, and explicit approvals remain central.
3. **Zero-Friction Workflows:** Leave requests auto-calculate days and check balances; hiring a candidate transfers their details directly into onboarding and employee creation without re-typing.
4. **Enterprise Consistency:** Unified Bootstrap 5 + custom token design system (`#4F46E5` Primary Indigo, `#0D9488` Accent Teal, `#111827` Secondary Navy) across both Day and Night themes.
