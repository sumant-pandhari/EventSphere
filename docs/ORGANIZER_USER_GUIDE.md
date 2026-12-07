# EventSphere Organizer User Guide

## Getting Started
1. Sign in via `/login` using your organizer credentials (or click **Fill** for the seeded demo organizer `organizer@eventsphere.io` / `Organizer@123`).
2. You are redirected to the **Organizer Dashboard** (`/overview`), showing live event counts, attendee numbers, budgets, approved expenses, sponsorship revenue, and interactive charts.

## Core Workflows
- **Venues (`/venues`):** Add halls, auditoriums, or open grounds with capacities and facilities. Use **Check** on any venue row to test date/time slot availability before scheduling.
- **Resources (`/resources`):** Manage Projectors, Microphones, Security Staff, Transport Buses, and Tech inventory. View active allocations and release units once an event finishes.
- **Events (`/events`):** Create Draft or Upcoming events. The form validates venue capacity and time-slot overlaps (adjacent back-to-back events like 10:00–12:00 and 12:00–14:00 are permitted; overlapping slots are rejected). Open any event to allocate resources and click **Confirm Event**.
- **Attendees (`/attendees`):** Register VIPs, Speakers, Sponsors, Volunteers, or General guests. Duplicates and over-capacity registrations are automatically blocked. Click a Ticket ID to open, download PNG, or print the digital QR pass.
- **Tickets & Attendance (`/tickets-attendance`):** Use **Scan QR Camera** or manual Ticket ID entry to verify passes and mark attendance. Cancelled tickets and duplicate check-ins are rejected.
- **Vendors (`/vendors`):** Onboard service partners, approve contracts, assign vendors to events, and maintain coordination logs.
- **Budgets & Expenses (`/budgets`) & Approvals (`/approvals`):** Record event expenses, then approve or reject pending requests with comments. Budgets recalculate automatically and trigger notifications.
- **Sponsors (`/sponsors`):** Register sponsors and track pledges; only **Confirmed** payments are counted in received sponsorship revenue.
- **Notifications (`/notifications`):** View registration, vendor, approval, and scheduled event reminder alerts. Click **Run Event Reminders** to trigger immediate checks alongside the APScheduler background job.
- **Analytics (`/analytics`) & Reports (`/reports`):** Inspect utilization charts, rule-based optimization suggestions, historical vs. predicted forecasts, and download filtered **CSV** or **PDF** reports.

