# Deliverable 2 – Low-Fidelity Wireframes

These low-fidelity structural wireframes define the layout, hierarchy, navigation, and functional regions of **HR Connect** without relying on decorative styling. Each wireframe covers desktop and mobile reorganisation patterns.

---

## Screen 1A – Login (Desktop & Mobile)

```text
+------------------------------------------------------------------------------+
|  DESKTOP SPLIT LAYOUT (12-COL)                                               |
|  +----------------------------------+  +----------------------------------+  |
|  | [Brand Panel]                    |  | [Sign In Card]                   |  |
|  |  [HR] HR Connect Logo            |  |  Welcome back                    |  |
|  |  "People. Processes.             |  |  Sign in to your HR Connect acct |  |
|  |   Performance. Connected."       |  |                                  |  |
|  |                                  |  |  Company Email                   |  |
|  |  * Centralised Employee Records  |  |  [ name@company.com            ] |  |
|  |  * Visual Recruitment Pipeline   |  |                                  |  |
|  |  * Transparent Performance Cycles|  |  Password                        |  |
|  |                                  |  |  [ ***************** ] [EyeBtn]  |  |
|  |  [Theme Toggle: Sun / Moon]      |  |                                  |  |
|  |                                  |  |  [x] Remember me   Forgot pass?  |  |
|  |                                  |  |  [       Sign In Button        ] |  |
|  |                                  |  |                                  |  |
|  |                                  |  |  Have an invitation code?        |  |
|  |                                  |  |  -> Activate Invited Account     |  |
|  |                                  |  |  ------------------------------- |  |
|  |                                  |  |  DEMO ACCOUNTS (1-Click Fill/Go) |  |
|  |                                  |  |  [HR Manager] [Employee]         |  |
|  |                                  |  |  [Recruiter]  [Line Manager]     |  |
|  +----------------------------------+  +----------------------------------+  |
+------------------------------------------------------------------------------+

MOBILE (<768px): Brand compact header stacked above Sign-In card; 2x2 Demo Buttons.
```

---

## Screen 1B – Organisation-Controlled Invitation Registration

```text
+------------------------------------------------------------------------------+
|  [HR] HR Connect                                     [Back to Sign In]       |
|  Activate Your Invited Account                                               |
|  (Notice: Registration requires an HR-issued Employee ID / Invitation Code)  |
|                                                                              |
|  Full Name                          Work Email                               |
|  [ Jordan Patel                 ]   [ jordan.patel@hrconnect.demo        ]   |
|                                                                              |
|  Employee ID or Invitation Code                                              |
|  [ INV-2026-041                                                          ]   |
|                                                                              |
|  Password                           Confirm Password                         |
|  [ ************ ] [Eye]             [ ************ ] [Eye]                   |
|                                                                              |
|  [x] I agree to the HR Connect Terms of Use and Employee Data Privacy Policy |
|  [                     Create Account Button                             ]   |
+------------------------------------------------------------------------------+
```

---

## Screen 2 – Role-Specific Dashboards

### Common Shell Architecture
```text
+------------------+-----------------------------------------------------------+
| SIDEBAR (250px)  | TOPBAR: [Menu] [Search Employees, Jobs, Notices...]       |
| [HR Connect]     |         [Clock Status] [Theme] [Bell (3)] [User Menu v]   |
+------------------+-----------------------------------------------------------+
| > Dashboard      |  MAIN WORKSPACE (Responsive 12-Col Grid)                  |
| > Employees      |  Welcome Header + Timestamp + Role Quick Actions          |
| > [Role Modules] |  [KPI 1] [KPI 2] [KPI 3] [KPI 4]                          |
| > Attendance     |  [Chart 1 (7-col)]          [Chart/List 2 (5-col)]        |
| > Leave          |  [Pending Tasks / Approvals] [Recent Activity / Notices]  |
| > Performance    |                                                           |
| > Communication  |                                                           |
| > Reports        |                                                           |
| > Settings       |                                                           |
+------------------+-----------------------------------------------------------+
```

### 2A. HR Manager Dashboard
```text
[Welcome, Elena Rostova (HR Manager)]     [+ Add Employee] [Publish Notice]
+---------------+ +---------------+ +---------------+ +---------------+ +---------------+
| Total Staff   | | Active Today  | | New Joiners   | | Pending Appr. | | Open Roles    |
| 26            | | 21 / 26       | | 3 (30d)       | | 5 Requests    | | 5 Vacancies   |
+---------------+ +---------------+ +---------------+ +---------------+ +---------------+
+---------------------------------------+ +---------------------------------------+
| Workforce & Attendance Trend (Bar)    | | Recruitment & Onboarding Funnel       |
+---------------------------------------+ +---------------------------------------+
+---------------------------------------+ +---------------------------------------+
| Pending Approvals & Onboarding Tasks  | | Performance Review Cycle Progress     |
+---------------------------------------+ +---------------------------------------+
```

### 2B. Employee Dashboard
```text
[Welcome, Marcus Vance (Product Designer)]   [Check In / Check Out] [Apply Leave]
+------------------+ +------------------+ +------------------+ +------------------+
| Attendance Today | | Hours This Week  | | Leave Balance    | | Active Goals     |
| Checked In 09:02 | | 34.5h / 40h      | | 14 Annual Days   | | 3 Objectives     |
+------------------+ +------------------+ +------------------+ +------------------+
+---------------------------------------+ +---------------------------------------+
| My Profile Summary & Quick Edit Link  | | Performance Objectives Progress       |
+---------------------------------------+ +---------------------------------------+
+---------------------------------------+ +---------------------------------------+
| My Pending Tasks (Self-Review, etc.)  | | Latest HR Announcements (Unread Tag)  |
+---------------------------------------+ +---------------------------------------+
```

### 2C. Recruiter Dashboard
```text
[Welcome, Priya Nair (Talent Acquisition)]     [+ Post Vacancy] [Open Kanban]
+------------------+ +------------------+ +------------------+ +------------------+
| Open Vacancies   | | Total Applicants | | Shortlisted      | | Interviews Sched |
| 5 Active         | | 18 Candidates    | | 5 Candidates     | | 4 Upcoming       |
+------------------+ +------------------+ +------------------+ +------------------+
+---------------------------------------+ +---------------------------------------+
| Pipeline Stage Breakdown (Bar Chart)  | | Upcoming Interviews Calendar List     |
+---------------------------------------+ +---------------------------------------+
+---------------------------------------------------------------------------------+
| Recent Candidate Activity & Hired -> Onboarding Handover Queue                  |
+---------------------------------------------------------------------------------+
```

### 2D. Line Manager Dashboard
```text
[Welcome, David Okafor (Engineering Manager)]  [Approval Centre] [Team Reviews]
+------------------+ +------------------+ +------------------+ +------------------+
| Team Members     | | Present Today    | | On Leave Today   | | Pending Approvals|
| 7 Direct Reports | | 6 Present        | | 1 Approved Leave | | 3 Leave Requests |
+------------------+ +------------------+ +------------------+ +------------------+
+---------------------------------------+ +---------------------------------------+
| Team Attendance & Utilisation Chart   | | Pending Leave Approvals (Approve/Rej) |
+---------------------------------------+ +---------------------------------------+
+---------------------------------------------------------------------------------+
| Team Performance Review Deadlines & Status Tracker                              |
+---------------------------------------------------------------------------------+
```

---

## Screen 3 – Employee Profile (8-Tab Architecture)

```text
+------------------------------------------------------------------------------+
| PROFILE HEADER                                                               |
| [Avatar]  Marcus Vance                       [Status: Active] [Edit Profile] |
|           EMP-1008 | Senior Product Designer | Product & Design              |
|           Reporting Manager: Sophia Chen                                     |
+------------------------------------------------------------------------------+
| TABS: [Overview] [Personal Info] [Employment] [Documents] [Attendance]       |
|       [Leave History] [Performance] [Activity History]                       |
+------------------------------------------------------------------------------+
| OVERVIEW TAB CONTENT                                                         |
| +------------------------------------+ +-----------------------------------+ |
| | Core Information                   | | Attendance Summary (This Month)   | |
| | Joining Date: 15 Mar 2024          | | Present: 16 | Late: 1 | Hrs: 132h | |
| | Work Email: employee@hrconnect...  | +-----------------------------------+ |
| | Phone: +44 7700 900142             | | Recent Activities (Audit Trail)   | |
| | Department: Product & Design       | | - Submitted Q4 self-assessment    | |
| | Location: London Hybrid            | | - Checked in at 09:02             | |
| +------------------------------------+ +-----------------------------------+ |
| (Confidential fields like Base Salary / National ID masked unless HR/Self)   |
+------------------------------------------------------------------------------+
```

---

## Screen 4 – Performance Review Interface

```text
+------------------------------------------------------------------------------+
| PERFORMANCE REVIEW: Q4 2026 Annual Appraisal | Status: [In Progress]         |
| Employee: Marcus Vance | Manager: Sophia Chen | Deadline: 20 Dec 2026        |
+------------------------------------------------------------------------------+
| 1. OBJECTIVES & KPIs                          [+ Update Progress]            |
| +--------------------------------------------------------------------------+ |
| | Goal: Redesign Self-Service Leave Flow | KPI: Task time < 45s | [85% ===]| |
| | Goal: WCAG AA Accessibility Audit      | KPI: 100% pass rate  | [70% == ]| |
| +--------------------------------------------------------------------------+ |
| 2. EMPLOYEE SELF-ASSESSMENT                  3. MANAGER CONTEXTUAL FEEDBACK |
| [Text area: Key achievements & blockers]      [Text area: Qualitative review]|
| [Submit Self-Assessment]                      [Development Areas & Next Plan]|
|                                               [Save Draft] [Complete Review] |
+------------------------------------------------------------------------------+
```

---

## Screen 5 – Internal Communication Centre

```text
+------------------------------------------------------------------------------+
| INTERNAL COMMUNICATION & NOTICES                     [+ New Announcement (HR)]|
| [Search notices...] [Category: All v] [Status: Active / Archived]            |
+------------------------------------------------------------------------------+
| [Unread Dot] [HIGH PRIORITY] [Policy Update]                                 |
| Hybrid Work & Core Hours Policy Refresh                                      |
| Audience: All Staff | Author: Elena Rostova | Published: 04 Dec | Exp: 31 Dec|
| Summary preview...                                      [Read Details ->]    |
+------------------------------------------------------------------------------+
| [Read]       [Normal]        [Holiday]                                       |
| Winter Shutdown & Public Holiday Calendar                                    |
| Audience: Engineering, Operations | Author: Elena Rostova | ...  [Read ->]   |
+------------------------------------------------------------------------------+
```

---

## Additional Module Wireframes

### A. Employee Directory
`Search bar + Dept filter + Status filter + View Toggle (Table / Cards) + [+ Add Employee (HR)]` -> Data table showing Employee ID, Name, Role, Department, Manager, Status badge, and `View Profile` button.

### B. Recruitment Kanban Pipeline & Candidate Profile
- **Kanban:** 7 horizontal scrollable columns (`Applied`, `Screening`, `Shortlisted`, `Interview`, `Assessment`, `Offer`, `Hired / Rejected`). Each card displays Candidate Name, Target Vacancy, Source, Applied Date, and a Stage Selector / Move button + `View Candidate`.
- **Candidate Profile:** Header with stage badge, Resume notes/attachment download link, Interview feedback log, Offer details form, and one-click **`Handover to Onboarding`** action when Hired.

### C. Interview Calendar & Onboarding Checklist
- **Interview Calendar:** Chronological schedule grouped by date with candidate, interviewer, mode (Video/Onsite), status, and feedback entry modal.
- **Onboarding Checklist:** Progress bar per new hire (`e.g. 4/6 tasks done`), categorised checklist items (IT Provisioning, Contract Signed, Policy Induction, Buddy Assigned) with toggle completion checkboxes.

### D. Attendance Management & Leave Application / Approval
- **Attendance:** Big touch-friendly `[Check In]` / `[Check Out]` banner, current working hours, monthly summary cards (Present, Late, Absent, Total Hours), interactive Monthly Calendar Grid, and Team Attendance table (for HR/Manager).
- **Leave:** Leave Balance cards (Annual, Sick, Personal), `Apply for Leave` form (Type, Start/End Date, Reason), Pending Approvals table with `[Approve]` / `[Reject]` + manager note, and full Leave History log.

### E. Reports & Analytics, Notifications, and Settings
- **Reports & Analytics:** Demo Data & Period disclaimer banner + Department/Date filters + 4 Chart.js panels (Headcount by Dept, Recruitment Funnel, Attendance Trend, Leave & Performance Completion) + `[Export CSV]` and `[Print / Save PDF]` buttons.
- **Notifications:** Filter tabs (`All`, `Unread`, `Action Required`), structured cards showing **Event**, **Required Action**, **Responsible User**, **Deadline**, and direct `Open Module ->` button.
- **Settings:** Theme Selector (`Light`, `Dark`, `System`), Password Update form, Role Permission Matrix summary, and Audit Log table (HR Manager).
