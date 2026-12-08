# Deliverable 6 – Final Quality Assurance & Verification Report

**Application:** HR Connect – Integrated Human Resource Management System  
**Test Environment:** Python 3.15.2 · Flask 3.1.3 · SQLAlchemy · SQLite (`TestConfig` in-memory + live `instance/hr_connect.db`)  
**Automated Test Suite:** `tests/test_hr_connect.py` (`10 passed, 0 failed` via `.venv/bin/python -m pytest -v`)

---

## 1. Automated Functional & RBAC Test Matrix

| # | Test Case (`tests/test_hr_connect.py`) | Scope Verified | Result |
|---|---|---|---|
| 1 | `test_1_role_login_and_dashboards` | Invalid credentials rejected; all 4 demo accounts (`hr.manager`, `employee`, `recruiter`, `manager`) authenticate and render role-specific dashboards | **PASS** |
| 2 | `test_invitation_registration_flow` | Invalid invitation code blocked; valid HR-issued code (`INV-2026-041`) creates `User` + `Employee` + leave balances | **PASS** |
| 3 | `test_2_employee_profile_rbac_and_editing` | Self-service profile & contact update works; colleague private tabs, edit route, and `/employees/new` return `403 Forbidden` for non-HR staff | **PASS** |
| 4 | `test_3_leave_application_and_manager_approval` | Employee leave submission, self-approval blocked (`403`), Line Manager approval, and `LeaveBalance.remaining_days` deduction | **PASS** |
| 5 | `test_4_attendance_checkin_and_checkout` | Check-in timestamp, check-out timestamp, and automatic `hours_worked` calculation stored in `AttendanceRecord` | **PASS** |
| 6 | `test_5_and_6_recruitment_stage_and_onboarding_handover` | Employee blocked from `/recruitment` (`403`); Recruiter moves candidate stage (`Offer -> Hired`) via JSON API and executes onboarding handover creating `Employee` + 4 `OnboardingTask` items | **PASS** |
| 7 | `test_7_performance_review_workflow` | Employee submits self-assessment; Line Manager submits qualitative evaluation and marks review `Completed` | **PASS** |
| 8 | `test_8_hr_announcement_publishing_and_audience_filter` | HR Manager publishes `Managers`-only notice; hidden from `employee` role, visible to `line_manager` role | **PASS** |
| 9 | `test_9_10_11_reports_notifications_and_theme_persistence` | `/reports` analytics render, `/reports/export.csv` CSV download, `POST /settings/theme` DB persistence (`dark`), `/notifications/read-all`, and `/search` JSON results | **PASS** |
| 10 | `test_12_all_pages_render_cleanly_for_permitted_roles` | Verified `200 OK` HTTP rendering across `/login`, `/register`, `/forgot-password`, all 8 Employee Profile tabs, Recruitment, Interviews, Onboarding, Attendance, Leave, Performance, Communication, Benefits, Reports, Notifications, and Settings | **PASS** |

---

## 2. Live Server & Asset Verification

- Executed `.venv/bin/python init_db.py` to initialize and seed `instance/hr_connect.db` with 26 fictional employees, 5 departments, 5 vacancies, 12 candidates, interviews, offers, onboarding tasks, attendance logs, leave requests, performance reviews, announcements, benefits, notifications, and audit logs.
- Fixed a seed-time `ValueError` in `hr_connect/seed.py` where `time(8, 52 + (idx % 10))` exceeded minute `59`; updated to `time(8, 45 + (idx % 14))` and verified clean execution.
- Verified live Flask server (`flask --app app run --port 5055 --no-reload`) serving `200 OK` on `/login`, authenticated `/reports`, and bundled static assets (`/static/css/hr-connect.css`, `/static/vendor/bootstrap.min.css`, `/static/vendor/chart.umd.min.js`, `/static/vendor/lucide.min.js`).

---

## 3. Usability, Theme & Responsive Design Checklist

- **Day & Night Themes:** `[data-theme="light"]` (`#F8FAFC`) and `[data-theme="dark"]` (`#0B1120`) applied consistently via CSS custom properties, Bootstrap `data-bs-theme`, `localStorage`, and `User.theme_preference`, plus dynamic Chart.js palette reading.
- **Responsive Breakpoints:** Desktop collapsible sidebar (`>= 992px`), tablet/mobile slide-out drawer with backdrop (`< 992px`), horizontal-scrollable Kanban board and data tables, and stacked KPI cards.
- **Accessibility:** Explicit form labels, `:focus-visible` outlines, `aria-label` on icon controls, descriptive empty states, and confirmation banners.
