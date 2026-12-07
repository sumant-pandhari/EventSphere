import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Award,
  CalendarDays,
  CheckCircle2,
  Clock,
  IndianRupee,
  Plus,
  Users,
  Wallet,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import api, { getErrorMessage } from "../services/api";
import { EventItem } from "../types";
import { StatusBadge } from "../components/StatusBadge";

const CHART_COLORS = ["#4f46e5", "#2563eb", "#059669", "#d97706", "#dc2626"];

export const OverviewPage: React.FC = () => {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    const load = async () => {
      try {
        const res = await api.get("/dashboard/organizer");
        setData(res.data);
      } catch (err) {
        setError(getErrorMessage(err));
      } finally {
        setLoading(false);
      }
    };
    load();
  }, []);

  if (loading) return <div className="card card-body">Loading organizer dashboard...</div>;
  if (error) return <div className="alert alert-error">{error}</div>;
  if (!data) return null;

  const { kpis, charts, upcoming_list } = data;

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Organizer Dashboard</h1>
          <p className="page-subtitle">
            Live operational metrics across events, attendees, budgets, sponsorships, and approvals.
          </p>
        </div>
        <div style={{ display: "flex", gap: 10 }}>
          <Link to="/events" className="btn btn-primary">
            <Plus size={16} /> Create Event
          </Link>
        </div>
      </div>

      <div className="kpi-grid">
        <div className="kpi-card">
          <div className="kpi-top">
            <span className="kpi-label">Total Events</span>
            <span className="kpi-icon">
              <CalendarDays size={17} />
            </span>
          </div>
          <div className="kpi-value">{kpis.total_events}</div>
          <div className="kpi-sub">
            {kpis.upcoming_events} upcoming • {kpis.completed_events} completed
          </div>
        </div>

        <div className="kpi-card">
          <div className="kpi-top">
            <span className="kpi-label">Registered Attendees</span>
            <span className="kpi-icon">
              <Users size={17} />
            </span>
          </div>
          <div className="kpi-value">{kpis.registered_attendees.toLocaleString()}</div>
          <div className="kpi-sub">Confirmed active passes</div>
        </div>

        <div className="kpi-card">
          <div className="kpi-top">
            <span className="kpi-label">Total Budget</span>
            <span className="kpi-icon">
              <Wallet size={17} />
            </span>
          </div>
          <div className="kpi-value">₹{kpis.total_budget.toLocaleString()}</div>
          <div className="kpi-sub">
            Remaining: ₹{kpis.remaining_balance.toLocaleString()}
          </div>
        </div>

        <div className="kpi-card">
          <div className="kpi-top">
            <span className="kpi-label">Approved Expenses</span>
            <span className="kpi-icon">
              <IndianRupee size={17} />
            </span>
          </div>
          <div className="kpi-value">₹{kpis.total_expenses.toLocaleString()}</div>
          <div className="kpi-sub">
            {kpis.approved_expenses} approved • {kpis.pending_expenses} pending
          </div>
        </div>

        <div className="kpi-card">
          <div className="kpi-top">
            <span className="kpi-label">Sponsorship Revenue</span>
            <span className="kpi-icon">
              <Award size={17} />
            </span>
          </div>
          <div className="kpi-value">₹{kpis.sponsorship_revenue.toLocaleString()}</div>
          <div className="kpi-sub">Confirmed payments received</div>
        </div>
      </div>

      <div className="grid-2" style={{ marginBottom: 20 }}>
        <div className="card">
          <div className="card-header">
            <h3 className="card-title">Budget vs Approved Expenses</h3>
          </div>
          <div className="card-body" style={{ height: 280 }}>
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={charts.budget_utilization}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="event" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Legend />
                <Bar dataKey="budget" name="Budget (₹)" fill="#4f46e5" radius={[4, 4, 0, 0]} />
                <Bar dataKey="expenses" name="Expenses (₹)" fill="#059669" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card">
          <div className="card-header">
            <h3 className="card-title">Attendee Registrations per Event</h3>
          </div>
          <div className="card-body" style={{ height: 280 }}>
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={charts.attendee_registrations}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="event" tick={{ fontSize: 11 }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="attendees" name="Confirmed Attendees" fill="#2563eb" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <div className="grid-2" style={{ marginBottom: 20 }}>
        <div className="card">
          <div className="card-header">
            <h3 className="card-title">Event Status Breakdown</h3>
          </div>
          <div className="card-body" style={{ height: 250 }}>
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={charts.event_statistics}
                  dataKey="count"
                  nameKey="status"
                  cx="50%"
                  cy="50%"
                  outerRadius={82}
                  label
                >
                  {charts.event_statistics.map((_: any, idx: number) => (
                    <Cell key={idx} fill={CHART_COLORS[idx % CHART_COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip />
                <Legend />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card">
          <div className="card-header">
            <h3 className="card-title">Confirmed Sponsorship Revenue</h3>
          </div>
          <div className="card-body" style={{ height: 250 }}>
            {charts.sponsorship_revenue.length === 0 ? (
              <div className="empty-state">No confirmed sponsorship revenue yet.</div>
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={charts.sponsorship_revenue}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="event" tick={{ fontSize: 11 }} />
                  <YAxis tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Bar dataKey="revenue" name="Revenue (₹)" fill="#d97706" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            )}
          </div>
        </div>
      </div>

      <div className="card">
        <div className="card-header">
          <h3 className="card-title">Upcoming Schedule &amp; Action Items</h3>
          <div style={{ display: "flex", gap: 8 }}>
            <Link to="/approvals" className="btn btn-secondary btn-sm">
              <Clock size={14} /> {kpis.pending_expenses} Pending Approvals
            </Link>
            <Link to="/events" className="btn btn-ghost btn-sm">
              <CheckCircle2 size={14} /> Manage Events
            </Link>
          </div>
        </div>
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Event</th>
                <th>Schedule</th>
                <th>Venue</th>
                <th>Budget</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {(upcoming_list as EventItem[]).map((ev) => (
                <tr key={ev.id}>
                  <td>
                    <Link
                      to={`/events/${ev.id}`}
                      style={{ fontWeight: 600, color: "var(--accent)" }}
                    >
                      {ev.name}
                    </Link>
                    <div style={{ fontSize: 12, color: "var(--text-muted)" }}>
                      {ev.event_code} • {ev.category}
                    </div>
                  </td>
                  <td>
                    {ev.event_date} ({ev.start_time} – {ev.end_time})
                  </td>
                  <td>{ev.venue_name}</td>
                  <td>₹{ev.budget.toLocaleString()}</td>
                  <td>
                    <StatusBadge status={ev.status} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
