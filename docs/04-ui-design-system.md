# Deliverable 3 – High-Fidelity UI Design System

**HR Connect** adopts a clean, commercial enterprise SaaS aesthetic designed for visual clarity, high legibility, and full Day/Night theme parity.

---

## 1. Colour Palette Tokens

| Token Name | Hex Value | Usage |
|---|---|---|
| `--hc-primary` | `#4F46E5` | Primary buttons, active nav links, focus rings, key chart series |
| `--hc-primary-hover` | `#4338CA` | Hover/active state for primary actions |
| `--hc-secondary-navy` | `#111827` | High-contrast headings (light mode), dark surfaces |
| `--hc-accent-teal` | `#0D9488` | Secondary metrics, positive workflow badges, recruitment highlights |
| `--hc-success` | `#16A34A` | Approved leaves, present attendance, hired status |
| `--hc-warning` | `#F59E0B` | Pending approvals, late arrivals, upcoming deadlines |
| `--hc-danger` | `#DC2626` | Rejected requests, absences, high-priority alerts, destructive actions |
| `--hc-bg-light` | `#F8FAFC` | Light theme page canvas (`--hc-surface-light: #FFFFFF`) |
| `--hc-bg-dark` | `#0B1120` | Dark theme deep navy page canvas (`--hc-surface-dark: #111827`) |

---

## 2. Typography Hierarchy

- **Primary Font Stack:** `'Inter', 'Manrope', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif`
- **Scale:**
  - Page Heading (`h1` / `.hc-page-title`): `1.5rem` (24px), weight `700`, tight tracking `-0.02em`
  - Section Heading (`h2` / `.hc-section-title`): `1.125rem` (18px), weight `600`
  - Card Title: `0.95rem` (15.2px), weight `600`
  - Body Text: `0.875rem`–`0.9375rem` (14px–15px), weight `400`
  - Labels & Table Headers: `0.75rem` (12px), weight `600`, uppercase tracking `0.04em`
  - Supporting / Timestamps: `0.75rem` (12px), muted foreground

---

## 3. Iconography (Lucide Icons)

Consistent 1.75px stroke-width Lucide icons across all modules:
- Dashboard: `layout-dashboard`
- Employees: `users`
- Recruitment: `briefcase` / `kanban`
- Interviews: `calendar-clock`
- Onboarding: `clipboard-check`
- Attendance: `clock`
- Leave: `calendar-off`
- Performance: `target` / `award`
- Communication: `megaphone`
- Benefits & Policies: `heart-handshake`
- Reports: `bar-chart-3`
- Notifications: `bell`
- Settings: `settings`
- Theme Switcher: `sun`, `moon`, `monitor`

---

## 4. Day & Night Theme Architecture

- Controlled via `data-theme="light"` or `data-theme="dark"` on `<html>` alongside Bootstrap 5.3 `data-bs-theme`.
- Supports **Light Mode**, **Dark Mode**, and **System Preference** (`prefers-color-scheme`).
- Persisted across sessions via:
  1. `localStorage.getItem('hrconnect-theme')` for instant zero-flash rendering on page load.
  2. `POST /settings/theme` persisting `User.theme_preference` in SQLite for cross-device consistency.
- Chart.js instances dynamically read CSS custom properties so gridlines, labels, and tooltips adapt seamlessly on theme change.

---

## 5. Responsive Breakpoints & Accessibility

- **Desktop (`>= 992px`):** Persistent collapsible 256px sidebar, multi-column KPI grids, full data tables.
- **Tablet (`768px–991px`):** Off-canvas drawer sidebar, 2-column KPI grids, horizontal-scroll safe tables.
- **Mobile (`< 768px`):** Compact sticky header, touch-optimised Check-In/Leave buttons, stacked cards, responsive modals.
- **Accessibility:** WCAG AA contrast ratios, `:focus-visible` indigo outlines, `aria-label` on icon-only controls, explicit `<label for=...>` associations, descriptive empty states, and confirmation banners.
