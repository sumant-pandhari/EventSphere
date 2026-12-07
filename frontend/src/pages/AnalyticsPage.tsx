import React, { useEffect, useState } from "react";
import { AlertTriangle, BarChart3, Cpu, TrendingUp } from "lucide-react";
import {
  Area,
  AreaChart,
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
import { StatusBadge } from "../components/StatusBadge";

const COLORS = ["#4f46e5", "#2563eb", "#059669", "#d97706", "#dc2626", "#7c3aed"];
const CATEGORIES = [
  "",
  "Conference",
  "Seminar",
  "Workshop",
  "College Event",
  "Corporate Event",
  "Exhibition",
  "Sports Event",
  "Other",
];

export const AnalyticsPage: React.FC = () => {
  const [tab, setTab] = useState<"overview" | "optimization" | "forecasting">("overview");
  const [analytics, setAnalytics] = useState<any>(null);
  const [optimization, setOptimization] = useState<any>(null);
  const [forecasting, setForecasting] = useState<any>(null);
  const [forecastCategory, setForecastCategory] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadAll = async () => {
    setLoading(true);
    try {
      const [anRes, optRes, fcRes] = await Promise.all([
        api.get("/analytics/overview"),
        api.get("/analytics/resource-optimization"),
        api.get("/analytics/forecasting", {
          params: { category: forecastCategory || undefined },
        }),
      ]);
      setAnalytics(anRes.data);
      setOptimization(optRes.data);
      setForecasting(fcRes.data);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAll();
  }, [forecastCategory]);

  if (loading) return <div className="card card-body">Loading analytics &amp; forecasting...</div>;
  if (error) return <div className="alert alert-error">{error}</div>;

  const s = analytics?.summary;

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Analytics &amp; Optimization</h1>
          <p className="page-subtitle">
            Advanced event performance, rule-based resource optimization, and statistical operational forecasting.
          </p>
        </div>
      </div>

      <div className="tabs">
        <button
          type="button"
          className={`tab-btn ${tab === "overview" ? "active" : ""}`}
          onClick={() => setTab("overview")}
        >
          <BarChart3 size={14} style={{ marginRight: 6 }} />
          Advanced Analytics
        </button>
        <button
          type="button"
          className={`tab-btn ${tab === "optimization" ? "active" : ""}`}
          onClick={() => setTab("optimization")}
        >
          <Cpu size={14} style={{ marginRight: 6 }} />
          Resource Optimization
        </button>
        <button
          type="button"
          className={`tab-btn ${tab === "forecasting" ? "active" : ""}`}
          onClick={() => setTab("forecasting")}
        >
          <TrendingUp size={14} style={{ marginRight: 6 }} />
          Operational Forecasting
        </button>
      </div>

      {tab === "overview" && analytics && (
        <>
          <div className="kpi-grid">
            <div className="kpi-card">
              <div className="kpi-label">Total Events Created</div>
              <div className="kpi-value">{s.total_events}</div>
            </div>
            <div className="kpi-card">
              <div className="kpi-label">Total Registered Attendees</div>
              <div className="kpi-value">{s.total_registered_attendees}</div>
            </div>
            <div className="kpi-card">
              <div className="kpi-label">Completed Events</div>
              <div className="kpi-value">{s.completed_events}</div>
            </div>
            <div className="kpi-card">
              <div className="kpi-label">Upcoming Events</div>
              <div className="kpi-value">{s.upcoming_events}</div>
            </div>
            <div className="kpi-card">
              <div className="kpi-label">Total Budget</div>
              <div className="kpi-value">₹{s.total_budget.toLocaleString()}</div>
            </div>
            <div className="kpi-card">
              <div className="kpi-label">Total Expenses</div>
              <div className="kpi-value">₹{s.total_expenses.toLocaleString()}</div>
            </div>
          </div>

          <div className="grid-2" style={{ marginBottom: 20 }}>
            <div className="card">
              <div className="card-header">
                <h3 className="card-title">Attendee Registration Trends</h3>
              </div>
              <div className="card-body" style={{ height: 280 }}>
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={analytics.charts.registration_trends}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="event_name" tick={{ fontSize: 11 }} />
                    <YAxis tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Legend />
                    <Area
                      type="monotone"
                      dataKey="expected"
                      name="Expected"
                      stroke="#94a3b8"
                      fill="#e2e8f0"
                    />
                    <Area
                      type="monotone"
                      dataKey="registered"
                      name="Actual Registered"
                      stroke="#4f46e5"
                      fill="#c7d2fe"
                    />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="card">
              <div className="card-header">
                <h3 className="card-title">Event Category Distribution</h3>
              </div>
              <div className="card-body" style={{ height: 280 }}>
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie
                      data={analytics.charts.category_distribution}
                      dataKey="count"
                      nameKey="category"
                      cx="50%"
                      cy="50%"
                      outerRadius={88}
                      label
                    >
                      {analytics.charts.category_distribution.map((_: any, idx: number) => (
                        <Cell key={idx} fill={COLORS[idx % COLORS.length]} />
                      ))}
                    </Pie>
                    <Tooltip />
                    <Legend />
                  </PieChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          <div className="grid-2">
            <div className="card">
              <div className="card-header">
                <h3 className="card-title">Budget Utilization (%)</h3>
              </div>
              <div className="card-body" style={{ height: 270 }}>
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={analytics.charts.budget_utilization}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="event_name" tick={{ fontSize: 11 }} />
                    <YAxis tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Bar dataKey="utilization_pct" name="Utilization %" fill="#4f46e5" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="card">
              <div className="card-header">
                <h3 className="card-title">Event Statistics by Status</h3>
              </div>
              <div className="card-body" style={{ height: 270 }}>
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={analytics.charts.event_statistics}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="status" tick={{ fontSize: 11 }} />
                    <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Bar dataKey="count" name="Events" fill="#2563eb" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>
        </>
      )}

      {tab === "optimization" && optimization && (
        <>
          <div className="kpi-grid">
            <div className="kpi-card">
              <div className="kpi-label">Resources Analyzed</div>
              <div className="kpi-value">{optimization.resource_analysis.length}</div>
            </div>
            <div className="kpi-card">
              <div className="kpi-label">Unused Resources</div>
              <div className="kpi-value" style={{ color: "var(--warning)" }}>
                {optimization.unused_resources.length}
              </div>
            </div>
            <div className="kpi-card">
              <div className="kpi-label">High Load / Overbooked</div>
              <div className="kpi-value" style={{ color: "var(--danger)" }}>
                {optimization.overbooked_resources.length}
              </div>
            </div>
            <div className="kpi-card">
              <div className="kpi-label">Rule Recommendations</div>
              <div className="kpi-value" style={{ color: "var(--accent)" }}>
                {optimization.recommendations.length}
              </div>
            </div>
          </div>

          <div className="grid-2" style={{ marginBottom: 20 }}>
            <div className="card">
              <div className="card-header">
                <h3 className="card-title">Resource Utilization (%)</h3>
              </div>
              <div className="card-body" style={{ height: 280 }}>
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={optimization.resource_analysis}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                    <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Bar
                      dataKey="utilization_percentage"
                      name="Peak Utilization %"
                      fill="#4f46e5"
                      radius={[4, 4, 0, 0]}
                    />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="card">
              <div className="card-header">
                <h3 className="card-title">Rule-Based Allocation Recommendations</h3>
              </div>
              <div className="card-body" style={{ display: "grid", gap: 10 }}>
                {optimization.recommendations.length === 0 ? (
                  <div className="alert alert-success">
                    All upcoming events meet optimal resource &amp; venue capacity guidelines.
                  </div>
                ) : (
                  optimization.recommendations.map((rec: any, idx: number) => (
                    <div key={idx} className="alert alert-warning" style={{ marginBottom: 0 }}>
                      <AlertTriangle size={16} style={{ flexShrink: 0, marginTop: 2 }} />
                      <div>
                        <div style={{ fontWeight: 600 }}>
                          {rec.event_name} • {rec.rule} ({rec.priority})
                        </div>
                        <div style={{ fontSize: 12.5 }}>{rec.recommendation}</div>
                      </div>
                    </div>
                  ))
                )}
              </div>
            </div>
          </div>

          <div className="card" style={{ marginBottom: 20 }}>
            <div className="card-header">
              <h3 className="card-title">Equipment &amp; Resource Availability Analysis</h3>
            </div>
            <div className="table-wrap">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Resource</th>
                    <th>Category</th>
                    <th>Peak / Total</th>
                    <th>Utilization</th>
                    <th>Recommendation</th>
                  </tr>
                </thead>
                <tbody>
                  {optimization.resource_analysis.map((r: any) => (
                    <tr key={r.id}>
                      <td>
                        <strong>{r.resource_code}</strong> — {r.name}
                      </td>
                      <td>{r.resource_type}</td>
                      <td>
                        {r.peak_allocated} / {r.total_quantity}
                      </td>
                      <td>{r.utilization_percentage}%</td>
                      <td style={{ fontSize: 12.5 }}>{r.recommendation}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          <div className="card">
            <div className="card-header">
              <h3 className="card-title">Venue Availability &amp; Capacity Analysis</h3>
            </div>
            <div className="table-wrap">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Venue</th>
                    <th>Type</th>
                    <th>Capacity</th>
                    <th>Booked Events</th>
                    <th>Avg Fill Rate</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {optimization.venue_analysis.map((v: any) => (
                    <tr key={v.id}>
                      <td style={{ fontWeight: 600 }}>{v.name}</td>
                      <td>{v.venue_type}</td>
                      <td>{v.capacity}</td>
                      <td>{v.booked_events_count}</td>
                      <td>{v.average_capacity_utilization}%</td>
                      <td>
                        <StatusBadge status={v.availability_status} />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}

      {tab === "forecasting" && forecasting && (
        <div>
          <div className="toolbar" style={{ marginBottom: 16 }}>
            <select
              className="form-control"
              style={{ width: 240 }}
              value={forecastCategory}
              onChange={(e) => setForecastCategory(e.target.value)}
            >
              <option value="">All Event Categories</option>
              {CATEGORIES.filter(Boolean).map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
            </select>
            <span style={{ fontSize: 12.5, color: "var(--text-muted)" }}>
              Scope: {forecasting.scope}
            </span>
          </div>

          {!forecasting.sufficient_history ? (
            <div className="alert alert-warning">
              <AlertTriangle size={18} />
              <div>
                <strong>Insufficient Historical Data:</strong> {forecasting.message} (Found{" "}
                {forecasting.historical_count} historical event(s); minimum{" "}
                {forecasting.minimum_required} required.)
              </div>
            </div>
          ) : (
            <>
              <div className="alert alert-info">
                Methodology: <strong>{forecasting.methodology}</strong> across{" "}
                {forecasting.historical_count} actual database events. Predicted values are clearly
                labeled separately from actual historical records.
              </div>

              <div className="kpi-grid">
                <div className="kpi-card" style={{ borderColor: "var(--accent-border)" }}>
                  <div className="kpi-label">Predicted Next Event Attendees (Moving Avg)</div>
                  <div className="kpi-value" style={{ color: "var(--accent)" }}>
                    {forecasting.forecast.predicted_attendees_moving_avg}
                  </div>
                  <div className="kpi-sub">Tag: Predicted</div>
                </div>
                <div className="kpi-card">
                  <div className="kpi-label">Historical Average Attendees</div>
                  <div className="kpi-value">
                    {forecasting.forecast.historical_average_attendees}
                  </div>
                  <div className="kpi-sub">Tag: Actual Historical Mean</div>
                </div>
                <div className="kpi-card" style={{ borderColor: "var(--accent-border)" }}>
                  <div className="kpi-label">Recommended Venue Capacity (+15% Buffer)</div>
                  <div className="kpi-value" style={{ color: "var(--accent)" }}>
                    {forecasting.forecast.recommended_venue_capacity}
                  </div>
                  <div className="kpi-sub">Tag: Predicted Requirement</div>
                </div>
              </div>

              <div className="grid-2">
                <div className="card">
                  <div className="card-header">
                    <h3 className="card-title">Actual Historical Demand Series</h3>
                  </div>
                  <div className="table-wrap">
                    <table className="data-table">
                      <thead>
                        <tr>
                          <th>Event (Actual)</th>
                          <th>Date</th>
                          <th>Registered</th>
                          <th>Expected</th>
                          <th>Type</th>
                        </tr>
                      </thead>
                      <tbody>
                        {forecasting.actual_series.map((row: any) => (
                          <tr key={row.event_id}>
                            <td style={{ fontWeight: 600 }}>{row.event_name}</td>
                            <td>{row.event_date}</td>
                            <td>{row.actual_registrations}</td>
                            <td>{row.expected_attendees}</td>
                            <td>
                              <span className="badge badge-green">Actual</span>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>

                <div className="card">
                  <div className="card-header">
                    <h3 className="card-title">Predicted Equipment &amp; Resource Demand</h3>
                  </div>
                  <div className="table-wrap">
                    <table className="data-table">
                      <thead>
                        <tr>
                          <th>Resource</th>
                          <th>Historical Total Used</th>
                          <th>Predicted Units Needed</th>
                          <th>Type</th>
                        </tr>
                      </thead>
                      <tbody>
                        {forecasting.forecast.equipment_requirements.length === 0 ? (
                          <tr>
                            <td colSpan={4} className="empty-state">
                              No historical resource allocations recorded yet.
                            </td>
                          </tr>
                        ) : (
                          forecasting.forecast.equipment_requirements.map((eq: any) => (
                            <tr key={eq.resource_name}>
                              <td style={{ fontWeight: 600 }}>{eq.resource_name}</td>
                              <td>{eq.historical_total_used}</td>
                              <td style={{ fontWeight: 700, color: "var(--accent)" }}>
                                {eq.estimated_units_needed}
                              </td>
                              <td>
                                <span className="badge badge-indigo">Predicted</span>
                              </td>
                            </tr>
                          ))
                        )}
                      </tbody>
                    </table>
                  </div>
                </div>
              </div>
            </>
          )}
        </div>
      )}
    </div>
  );
};

