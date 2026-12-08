# HR Connect – Integrated Human Resource Management System

> **"People. Processes. Performance. Connected."**

**HR Connect** is a full-stack, multi-role Human Resource Management System (HRMS) designed and built to resolve the core UX and operational gaps identified in the **HRMM504 CA-1 Research Report** (*"Disjointed HR Processes, Poor Reporting and Slow Task Handling"*).

---

## Key Features & UX Solutions

- **Four Purpose-Built Role Dashboards & Backend RBAC:**
  - **HR Manager (`hr_manager`)**: Workforce analytics, full employee CRUD, department/designation management, cycle administration, reporting, communications, and audit log.
  - **Employee / Staff (`employee`)**: Self-service check-in/check-out, working hours, leave applications & balances, profile contact updates, performance objectives & self-assessment, HR notices, and benefits.
  - **Recruiter (`recruiter`)**: Job vacancy management, visual drag-and-drop Kanban pipeline (`Applied → Screening → Shortlisted → Interview → Assessment → Offer → Hired / Rejected`), interview scheduling & feedback, offers, and one-click **Handover to Onboarding**.
  - **Line Manager (`line_manager`)**: Direct team attendance overview, Leave Approval Centre, performance review evaluations with contextual qualitative feedback, and team analytics.
- **Organisation-Controlled Registration:** Invitation-only account activation using HR-issued invitation codes (`INV-2026-041`).
- **Day & Night Theme System:** Complete Light (`#F8FAFC`), Dark (`#0B1120`), and System themes persisted in both `localStorage` and SQLite user preferences.
- **Responsive Mobile-First Architecture:** Persistent collapsible desktop sidebar, slide-out mobile drawer, responsive tables, and touch-friendly forms built with Bootstrap 5.
- **Interactive Analytics & Exports:** Chart.js dashboards with Department & Date filters, CSV export (`/reports/export.csv`), and print-to-PDF support.

---

## Tech Stack

- **Backend:** Python, Flask, Flask-SQLAlchemy, Flask-Login, Gunicorn (`gthread`), Werkzeug password hashing
- **Database:** Supabase PostgreSQL (production) / SQLite (local fallback)
- **Real-Time Sync:** Server-Sent Events (`/api/live/stream`) + Live DB Pulse (`/api/live/pulse`) + optional Supabase Realtime SQL publication
- **Frontend:** HTML5, CSS3 (custom Day/Night token system), JavaScript, Bootstrap 5, Chart.js, Lucide Icons

---

## Deploying Real-Time Production on Supabase + Render

### 1. Set Up Supabase (Real-Time PostgreSQL)
1. Create a project at [supabase.com](https://supabase.com).
2. Open **Project Settings → Database → Connection String** and copy the **Session Pooler URI** (recommended for Render IPv4):
   `postgresql://postgres.<ref>:<password>@aws-0-<region>.pooler.supabase.com:5432/postgres?sslmode=require`
3. *(Optional)* In Supabase **SQL Editor**, after the first app boot creates tables, run `supabase/enable_realtime.sql` to enable Supabase Realtime replication on core tables.

### 2. Deploy Backend on Render
1. Push this repository to GitHub (`.gitignore` already excludes `.venv/`, `.env`, and local `instance/`).
2. In **Render Dashboard → New → Blueprint** (uses `render.yaml`) or **New Web Service**:
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `gunicorn --worker-class gthread --workers 2 --threads 4 --timeout 120 --bind 0.0.0.0:$PORT app:app`
   - **Health Check Path:** `/healthz`
3. Add Environment Variables on Render:
   - `APP_ENV=production`
   - `DEMO_MODE=false` (hides 1-click demo login buttons)
   - `SEED_DEMO_DATA=false` (creates only RBAC roles, departments, and your HR Admin account)
   - `DATABASE_URL=<your Supabase Session Pooler URI>`
   - `HRCONNECT_SECRET_KEY=<random-64-char-secret>`
   - `ADMIN_BOOTSTRAP_EMAIL=hr.admin@yourcompany.com`
   - `ADMIN_BOOTSTRAP_PASSWORD=<strong-hr-admin-password>`
   - `ADMIN_BOOTSTRAP_NAME=HR Administrator`

### 3. HR-Provisioned Employee Login Workflow
- Public self-registration (`/register`) is disabled.
- Sign in as the **HR Manager** (`ADMIN_BOOTSTRAP_EMAIL`), navigate to **Employee Directory → Add Employee** (`/employees/new`), fill in the staff member's details, choose their **Role** (`Employee / Staff`, `Line Manager`, `Recruiter`, or `HR Manager`), and set or auto-generate an **Initial Password**.
- Share the issued email and temporary password with the employee. When they sign in, they are prompted to set their private password, and live updates (leave approvals, notifications, attendance, announcements) sync in real time via Supabase PostgreSQL + SSE.

---

## Project Structure

```text
HR Connect/
├── app.py                     # Flask application entry point
├── config.py                  # Configuration (Dev & TestConfig)
├── init_db.py                 # Database initialization & realistic demo seeding
├── requirements.txt           # Python dependencies
├── docs/                      # Research, Wireframes, User Flows, Design System, QA Report
├── hr_connect/
│   ├── __init__.py            # Application factory
│   ├── extensions.py          # SQLAlchemy & LoginManager instances
│   ├── models.py              # 23 normalized SQLAlchemy models
│   ├── permissions.py         # Server-side RBAC decorators & audit helpers
│   ├── seed.py                # 26 fictional employees, 5 departments, full workflows
│   └── routes/                # Modular blueprints (auth, dashboard, employees, recruitment, etc.)
├── static/
│   ├── css/hr-connect.css     # Complete Light/Dark design tokens & responsive styles
│   ├── js/hr-connect.js       # Theme switcher, global search, drawer nav
│   └── vendor/                # Bundled Bootstrap 5, Chart.js, Lucide Icons
├── templates/                 # Jinja2 templates across all modules & 4 dashboards
└── tests/
    └── test_hr_connect.py     # Automated pytest suite covering workflows & RBAC
```

---

## Setup & Local Execution

1. **Create and activate a virtual environment:**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Initialize and seed the SQLite database:**
   ```bash
   python init_db.py
   ```

4. **Run the application:**
   ```bash
   python app.py
   ```
   Open `http://127.0.0.1:5000` in your browser.

5. **Run automated tests:**
   ```bash
   python -m pytest -v
   ```

---

## Demo Accounts (Password: `DemoPass123!`)

| Role | Name | Email |
|---|---|---|
| **HR Manager** | Elena Rostova | `hr.manager@hrconnect.demo` |
| **Employee / Staff** | Marcus Vance | `employee@hrconnect.demo` |
| **Recruiter** | Priya Nair | `recruiter@hrconnect.demo` |
| **Line Manager** | David Okafor | `manager@hrconnect.demo` |

You can also use the **1-click Demo Persona buttons** on the `/login` screen, or test invitation activation on `/register` using code `INV-2026-041` with `jordan.patel@hrconnect.demo`.

---

## Simulated vs Real Functionality Note

- **Real / Functional:** SQLite persistence, Werkzeug password hashing, Flask-Login session auth, server-side RBAC (`403` enforcement), employee CRUD & document uploads, Kanban stage updates, onboarding handover, attendance check-in/out & hour calculation, leave balance deduction & approvals, performance cycle workflows, audience-filtered announcements, CSV exports, theme persistence, and audit logging.
- **Simulated for Demonstration:** Pre-populated historical attendance logs, payroll/compensation band labels, password recovery email dispatch, and demonstration analytics disclaimers.
