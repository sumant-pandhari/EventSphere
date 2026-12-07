import React, { useEffect, useState } from "react";
import { BellRing, Check, CheckCheck } from "lucide-react";
import api, { getErrorMessage } from "../services/api";
import { NotificationItem } from "../types";

export const NotificationsPage: React.FC = () => {
  const [notifications, setNotifications] = useState<NotificationItem[]>([]);
  const [unreadCount, setUnreadCount] = useState(0);
  const [unreadOnly, setUnreadOnly] = useState(false);
  const [error, setError] = useState("");
  const [feedback, setFeedback] = useState("");

  const loadData = async () => {
    try {
      const res = await api.get("/notifications", {
        params: { unread_only: unreadOnly },
      });
      setNotifications(res.data.notifications || []);
      setUnreadCount(res.data.unread_count || 0);
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  useEffect(() => {
    loadData();
  }, [unreadOnly]);

  const markRead = async (id: number) => {
    try {
      await api.post(`/notifications/${id}/read`);
      await loadData();
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  const markAllRead = async () => {
    try {
      await api.post("/notifications/read-all");
      setFeedback("All notifications marked as read.");
      await loadData();
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  const runReminders = async () => {
    setError("");
    setFeedback("");
    try {
      const res = await api.post("/notifications/run-reminders", { days_ahead: 7 });
      setFeedback(res.data.message);
      await loadData();
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Notifications</h1>
          <p className="page-subtitle">
            In-app notification centre with automated upcoming event reminders and email fallback.
          </p>
        </div>

        <div style={{ display: "flex", gap: 10 }}>
          <button type="button" className="btn btn-secondary" onClick={runReminders}>
            <BellRing size={15} /> Run Event Reminders
          </button>
          <button type="button" className="btn btn-primary" onClick={markAllRead}>
            <CheckCheck size={15} /> Mark All Read ({unreadCount})
          </button>
        </div>
      </div>

      {error && <div className="alert alert-error">{error}</div>}
      {feedback && <div className="alert alert-success">{feedback}</div>}

      <div className="tabs">
        <button
          type="button"
          className={`tab-btn ${!unreadOnly ? "active" : ""}`}
          onClick={() => setUnreadOnly(false)}
        >
          All Notifications
        </button>
        <button
          type="button"
          className={`tab-btn ${unreadOnly ? "active" : ""}`}
          onClick={() => setUnreadOnly(true)}
        >
          Unread ({unreadCount})
        </button>
      </div>

      <div style={{ display: "grid", gap: 10 }}>
        {notifications.length === 0 ? (
          <div className="card card-body empty-state">No notifications to display.</div>
        ) : (
          notifications.map((n) => (
            <div
              key={n.id}
              className="card"
              style={{
                borderLeft: n.is_read ? "3px solid var(--border)" : "3px solid var(--accent)",
                background: n.is_read ? "var(--bg-surface)" : "#fafaff",
              }}
            >
              <div
                className="card-body"
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "flex-start",
                  gap: 16,
                }}
              >
                <div>
                  <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 4 }}>
                    <span className="badge badge-indigo">{n.notification_type}</span>
                    <span className="badge badge-slate">{n.delivery_status}</span>
                    <span style={{ fontSize: 12, color: "var(--text-muted)" }}>
                      {new Date(n.created_at).toLocaleString()}
                    </span>
                  </div>
                  <div style={{ fontWeight: 600, fontSize: 14.5 }}>{n.title}</div>
                  <div style={{ color: "var(--text-secondary)", marginTop: 3 }}>{n.message}</div>
                </div>
                {!n.is_read && (
                  <button
                    type="button"
                    className="btn btn-secondary btn-sm"
                    onClick={() => markRead(n.id)}
                  >
                    <Check size={14} /> Mark Read
                  </button>
                )}
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
};

