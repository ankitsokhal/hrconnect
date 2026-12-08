# Deliverable 4 – Application-Wide User Flow Diagrams

This document illustrates how users authenticate, enter their persona-specific dashboards, and execute end-to-end operational workflows in **HR Connect**.

---

## 1. Master Application Navigation & Authentication Flow

```mermaid
flowchart TD
    A([User Visits HR Connect]) --> B{Authenticated Session?}
    B -- No --> C[/Login Screen/]
    C --> D{Auth Action}
    D -- Sign In --> E[Validate Email & Password Hash]
    D -- Invited User --> F[/Invitation Registration/]
    F --> G[Verify Org Employee ID / Invite Code]
    G -- Valid --> H[Create User & Hash Password]
    G -- Invalid --> F
    H --> E
    D -- Forgot Password --> I[/Password Recovery Notice/]
    E -- Invalid --> J[Show Validation Error] --> C
    E -- Valid --> K{Identify User Role}

    B -- Yes --> K

    K -- hr_manager --> D1[/HR Manager Dashboard/]
    K -- employee --> D2[/Employee Dashboard/]
    K -- recruiter --> D3[/Recruiter Dashboard/]
    K -- line_manager --> D4[/Line Manager Dashboard/]

    D1 --> M1[Employees CRUD / Recruitment / Performance / Reports / Comms / Settings]
    D2 --> M2[My Profile / Attendance / Leave / Performance / Comms / Benefits]
    D3 --> M3[Vacancies / Kanban Pipeline / Candidates / Interviews / Onboarding]
    D4 --> M4[My Team / Team Attendance / Leave Approvals / Team Reviews / Reports]

    M1 & M2 & M3 & M4 --> N[Notification Centre & Global Search]
    N --> O{Logout?}
    O -- Yes --> P[Destroy Session & Redirect to Login]
    P --> C
```

---

## 2. Employee Leave Application & Manager Approval Workflow

```mermaid
flowchart LR
    A([Employee Dashboard]) --> B[/Leave Management/]
    B --> C[Check Leave Balance]
    C --> D[Fill Leave Form: Type, Dates, Reason]
    D --> E{Balance & Dates Valid?}
    E -- No --> F[Inline Error Alert] --> D
    E -- Yes --> G[Submit Leave Request - Status: Pending]
    G --> H[Notify Line Manager & HR]
    H --> I[/Line Manager Approval Centre/]
    I --> J{Manager Decision}
    J -- Approve --> K[Deduct Leave Balance]
    K --> L[Status = Approved + Audit Log]
    J -- Reject --> M[Status = Rejected + Reason Note]
    L & M --> N[Send Notification to Employee]
    N --> O[Employee Leave History Updated]
```

---

## 3. HR Manager Employee Profile Update & Audit Workflow

```mermaid
flowchart LR
    A([HR Dashboard]) --> B[/Employee Directory/]
    B --> C[Search / Filter by Dept or Status]
    C --> D[Select Employee Record]
    D --> E[/Employee Profile - 8 Tabs/]
    E --> F[Edit Permitted Personal, Job, or Doc Fields]
    F --> G{Backend RBAC Check}
    G -- Authorised --> H[Save Changes to SQLite DB]
    H --> I[Write Entry to AuditLog Table]
    I --> J[Display Confirmation & Updated Timestamp]
    G -- Unauthorised --> K[403 Forbidden]
```

---

## 4. Recruiter End-to-End Hiring & Onboarding Handover Workflow

```mermaid
flowchart TD
    A([Recruiter Dashboard]) --> B[/Job Vacancies/]
    B --> C[Select Vacancy / Add Candidate]
    C --> D[/Kanban Pipeline/]
    D --> E[Applied -> Screening -> Shortlisted]
    E --> F[Schedule Interview & Notify Panel]
    F --> G[Record Human Interview Feedback]
    G --> H[Assessment Stage]
    H --> I{Recruiter Hiring Decision}
    I -- Reject --> J[Move to Rejected + Notify]
    I -- Offer --> K[Create Offer Record: Salary, Start Date]
    K --> L[Candidate Accepts -> Move to Hired]
    L --> M[Click: Handover to Onboarding]
    M --> N[Auto-Create Employee Draft + Onboarding Checklist]
    N --> O[Notify HR Manager & New Hire]
```

---

## 5. Line Manager & Performance Review Cycle Workflow

```mermaid
flowchart LR
    A[HR Initiates Review Cycle] --> B[Notify Employees & Line Managers]
    B --> C[/Employee Opens Performance Review/]
    C --> D[Update Goal KPIs & Progress %]
    D --> E[Write & Submit Self-Assessment]
    E --> F[Status = Self-Submitted -> Notify Manager]
    F --> G[/Manager Opens Team Review/]
    G --> H[Add Contextual Feedback & Dev Plan]
    H --> I[Submit Completed Evaluation]
    I --> J[Status = Completed + Notify Employee & HR]
    J --> K[HR Tracks 100% Cycle Completion in Reports]
```
