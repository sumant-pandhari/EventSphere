# EventSphere — Event Planning and Resource Management System

**Infosys Springboard Virtual Internship 7.0 (2026) — Python Tech Stack Major Project**

EventSphere is a unified full-stack web application built with **React + TypeScript + Vite** and **Python Flask + SQLAlchemy + SQLite** across four chronological internship milestones:

1. **Milestone 1 (Foundation):** Authentication, Event Management, Venue Management, Resource Management, Schedule & Double-Booking Conflict Detection, Atomic Event Confirmation, and Foundation Reports.
2. **Milestone 2 (Registration & Vendors):** Attendee Registration with duplicate & capacity validation, Digital Tickets & QR Code generation, Camera/Manual QR Attendance Check-in, and Vendor Onboarding, Contracts & Event Assignments.
3. **Milestone 3 (Budgets, APIs & Automation):** Event-wise Budget Tracking, Expense Management, Expense Approval Workflow & History, Sponsorship Management, In-App Notification Centre with APScheduler Upcoming Event Reminders & SMTP fallback, and Real-Time Organizer Dashboard.
4. **Milestone 4 (Analytics, Optimization & Finalization):** Advanced Analytics Dashboard, PDF & CSV Report Exports (ReportLab & Pandas), Rule-Based Resource Optimization Engine, Statistical Operational Forecasting, 10,000+ Record Performance Validation, Docker & CI/CD.

---

## Application Architecture

```mermaid
flowchart LR
    U["Organizer / Admin Browser"] --> FE["React + TypeScript + Vite SPA"]
    FE -->|"/api/* (JWT Bearer + Axios)"| API["Flask REST API Layer (Blueprints)"]
    API --> SVC["Domain Services Layer"]
    SVC -->|"Auth, Venues, Resources, Events"| M1["Core Planning & Conflict Engine"]
    SVC -->|"Attendees, QR Tickets, Vendors"| M2["Registration & Vendor Engine"]
    SVC -->|"Budgets, Expenses, Sponsors"| M3["Finance & Approval Transactions"]
    SVC -->|"APScheduler + SMTP Fallback"| NOTIF["Notification & Reminder Engine"]
    SVC -->|"Pandas, ReportLab, Moving Avg"| M4["Analytics, Reports & Forecasting"]
    M1 & M2 & M3 & NOTIF & M4 --> DB[("SQLite + SQLAlchemy ORM (18 Tables)")]
```

---

## Database Entity-Relationship Diagram

```mermaid
erDiagram
    USERS ||--o{ EVENTS : creates
    VENUES ||--o{ EVENTS : hosts
    EVENTS ||--o{ RESOURCE_ALLOCATIONS : reserves
    RESOURCES ||--o{ RESOURCE_ALLOCATIONS : allocated_in
    RESOURCES ||--o{ RESOURCE_UTILIZATION : tracked_in
    EVENTS ||--o{ REGISTRATIONS : accepts
    ATTENDEES ||--o{ REGISTRATIONS : submits
    REGISTRATIONS ||--|| TICKETS : issues
    REGISTRATIONS ||--o| ATTENDANCE : records
    VENDORS ||--o{ CONTRACTS : signs
    VENDORS ||--o{ VENDOR_ASSIGNMENTS : assigned_to
    EVENTS ||--o{ VENDOR_ASSIGNMENTS : uses
    EVENTS ||--|| BUDGETS : tracks
    EVENTS ||--o{ EXPENSES : incurs
    EXPENSES ||--o{ APPROVAL_HISTORY : audited_by
    EVENTS ||--o{ SPONSORS : funded_by
    EVENTS ||--o{ NOTIFICATIONS : triggers
```

---

## Installation Guide (Local Development)

### Prerequisites
- Python 3.9+
- Node.js 18+ and npm

### 1. Backend Setup
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python run.py
```
The Flask API starts on `http://127.0.0.1:5001` and initializes `backend/instance/eventsphere.db` with starter seed data.

### 2. Frontend Setup
```bash
cd frontend
npm install
npm run dev
```
The Vite development server starts on `http://localhost:5173` and proxies `/api/*` requests to `http://127.0.0.1:5001`.

### 3. Docker Production Deployment
```bash
cp .env.example .env
docker compose up --build -d
```
- Frontend (Nginx): `http://localhost:8080`
- Backend (Gunicorn): `http://localhost:5001`

---

## Project Demonstration Instructions

1. Open `http://localhost:5173` and click **Fill** on the Demo Organizer banner (`organizer@eventsphere.io` / `Organizer@123`) or register a new organizer account.
2. Navigate through the complete workflow:
   - **Events & Venues:** Create a Draft event, test **Check Venue & Conflicts**, attempt a double-booking to verify `409 Conflict` protection, allocate resources on the Event Detail page, and **Confirm Event**.
   - **Attendees & Tickets:** Register an attendee on **Attendees**, click the generated **Ticket ID** to view/print/download the QR pass, and check the attendee in via **Tickets & Attendance** (camera or manual Ticket ID).
   - **Vendors:** Onboard or approve a vendor and assign them to the event.
   - **Budgets, Approvals & Sponsors:** Record an expense, approve/reject it in **Approvals**, verify automatic budget recalculation and **Notifications**, and register a Confirmed sponsor in **Sponsors**.
   - **Analytics & Reports:** Review **Analytics & Optimization** (advanced charts, rule-based recommendations, operational forecasting) and download **PDF** and **CSV** reports from **Reports**.

---

## Additional Documentation
- [API Documentation](docs/API_DOCUMENTATION.md)
- [Organizer User Guide](docs/ORGANIZER_USER_GUIDE.md)
- [Final Testing & Benchmark Report](docs/FINAL_TESTING_REPORT.md)

