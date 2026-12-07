# EventSphere REST API Documentation

Base URL: `/api`  
Authentication: `Authorization: Bearer <access_token>` (JWT)

---

## 1. Authentication (`/api/auth`)
- `POST /api/auth/register` — Register user (`full_name`, `email`, `password`, optional `role`, `organization`, `phone`). Returns `{ user, access_token }`.
- `POST /api/auth/login` — Authenticate with `email` & `password`. Returns `{ user, access_token }`.
- `POST /api/auth/logout` — Protected sign-out endpoint.
- `GET /api/auth/me` — Fetch authenticated user profile.
- `PUT /api/auth/me` — Update profile details or password.

## 2. Venues (`/api/venues`)
- `GET /api/venues` — Paginated list with `search`, `venue_type`, `availability_status`, `min_capacity`.
- `POST /api/venues` — Create venue (`name`, `venue_type`, `address`, `capacity`, `availability_status`, `facilities`).
- `GET /api/venues/<id>` — Venue details.
- `PUT /api/venues/<id>` — Update venue (validates active event capacity constraints).
- `DELETE /api/venues/<id>` — Delete venue (blocked if linked to non-cancelled events).
- `POST /api/venues/<id>/check-availability` — Check capacity and overlapping schedule conflicts for `{ event_date, start_time, end_time, expected_attendees }`.

## 3. Resources (`/api/resources`)
- `GET /api/resources` — Paginated list with `search`, `resource_type`, `status`.
- `POST /api/resources` — Create resource (`name`, `resource_type`, `total_quantity`, `status`).
- `PUT /api/resources/<id>` — Update resource inventory.
- `DELETE /api/resources/<id>` — Delete resource (blocked if active allocations exist).
- `GET /api/resources/allocations` — List allocations (`event_id`, `resource_id`, `status`).
- `POST /api/resources/allocate` — Atomically allocate `{ event_id, resource_id, quantity }` after slot-overlap availability validation.
- `POST /api/resources/allocations/<id>/release` — Release allocated units back to inventory.

## 4. Events (`/api/events`)
- `GET /api/events` — Paginated list with `search`, `category`, `status`, `venue_id`, `date_from`, `date_to`.
- `POST /api/events` — Create event (validates venue capacity & schedule conflicts if confirmed).
- `GET /api/events/<id>` — Event details with venue and resource allocations.
- `PUT /api/events/<id>` — Update event and revalidate schedules/resources.
- `POST /api/events/<id>/confirm` — Transactional confirmation workflow (details, venue status, capacity, schedule, venue conflicts, resource availability).
- `DELETE /api/events/<id>` — Delete event and release allocated resources.

## 5. Attendees, Digital Tickets & Attendance (`/api/attendees`, `/api/tickets`, `/api/attendance`)
- `GET /api/attendees` — Paginated registrations (`search`, `event_id`, `category`, `status`).
- `POST /api/attendees` — Register attendee (validates email, phone, duplicates, capacity) and generate unique QR ticket.
- `GET /api/attendees/<id>` — Registration details.
- `PUT /api/attendees/<id>` — Update attendee details.
- `POST /api/attendees/<id>/cancel` | `DELETE /api/attendees/<id>` — Cancel registration and invalidate ticket.
- `GET /api/tickets/<ticket_code>` — Ticket metadata + base64 QR data URI.
- `GET /api/tickets/<ticket_code>/qr` — PNG QR code image.
- `POST /api/tickets/verify` — Verify ticket validity (`ticket_code` or `qr_payload`), rejecting invalid or cancelled tickets.
- `POST /api/attendance/check-in` — Record check-in timestamp and prevent duplicate check-ins.
- `GET /api/attendance/summary` — Per-event or global attendance metrics (`total_registered`, `total_present`, `total_absent`, `total_cancelled`, `attendance_percentage`).

## 6. Vendors (`/api/vendors`)
- `GET /api/vendors` — Paginated vendors (`search`, `service_category`, `approval_status`).
- `POST /api/vendors` — Onboard vendor with contract details.
- `PUT /api/vendors/<id>` — Update vendor and contract terms.
- `POST /api/vendors/<id>/approve` — Approve or reject vendor (`{ status: "Approved" | "Rejected" }`).
- `DELETE /api/vendors/<id>` — Remove vendor.
- `GET /api/vendors/assignments` — List event-wise vendor assignments.
- `POST /api/vendors/assignments` — Assign vendor to event.
- `PUT /api/vendors/assignments/<id>` — Update assignment status and append communication notes.

## 7. Budgets, Expenses, Approvals & Sponsors (`/api`)
- `GET /api/budgets` — Event-wise budget summary (`Remaining = Budget - Approved Expenses`, `Utilization %`).
- `PUT /api/budgets/<event_id>` — Update allocated event budget.
- `GET /api/expenses` / `POST /api/expenses` / `PUT /api/expenses/<id>` / `DELETE /api/expenses/<id>` — Expense CRUD.
- `GET /api/approvals` — Pending expense requests & decision history.
- `POST /api/expenses/<id>/approve` | `POST /api/expenses/<id>/reject` — Process decision, update budget atomically, and dispatch notification.
- `GET /api/sponsors` / `POST /api/sponsors` / `PUT /api/sponsors/<id>` / `DELETE /api/sponsors/<id>` — Sponsorship CRUD & Confirmed revenue totals.
- `GET /api/dashboard/organizer` — Real-time KPIs and Recharts datasets.

## 8. Notifications (`/api/notifications`)
- `GET /api/notifications` — List notifications & unread count.
- `POST /api/notifications/<id>/read` / `POST /api/notifications/read-all` — Mark read.
- `POST /api/notifications/run-reminders` — Generate upcoming event reminders.

## 9. Analytics & Reports (`/api/analytics`, `/api/reports`)
- `GET /api/analytics/overview` — Advanced KPIs & multi-series chart datasets.
- `GET /api/analytics/resource-optimization` — Utilization %, unused & overbooked detection, rule-based recommendations.
- `GET /api/analytics/forecasting` — Moving-average & historical-average operational forecasts (explicitly guarded against insufficient history).
- `GET /api/reports/foundation` — Milestone 1 register views.
- `GET /api/reports/performance` — Filtered reports (`attendees`, `budgets`, `vendors`, `attendance`, `resources`).
- `GET /api/reports/export` — Downloadable `csv` (Pandas) or `pdf` (ReportLab) reports.

