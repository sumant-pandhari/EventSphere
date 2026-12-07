import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { CalendarCheck2, ShieldCheck, Sparkles, Zap } from "lucide-react";
import { useAuth } from "../hooks/useAuth";
import { getErrorMessage } from "../services/api";

export const LoginPage: React.FC = () => {
  const { login, register } = useAuth();
  const navigate = useNavigate();

  const [mode, setMode] = useState<"login" | "register">("login");
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [organization, setOrganization] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      if (mode === "login") {
        await login(email, password);
      } else {
        await register({
          full_name: fullName,
          email,
          password,
          organization,
        });
      }
      navigate("/overview");
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  const fillDemoCredentials = () => {
    setMode("login");
    setEmail("organizer@eventsphere.io");
    setPassword("Organizer@123");
    setError("");
  };

  return (
    <div className="auth-page">
      <section className="auth-hero">
        <div>
          <div className="brand-logo" style={{ color: "#ffffff", marginBottom: 42 }}>
            <span className="brand-mark">
              <Sparkles size={18} />
            </span>
            <span style={{ fontSize: 20 }}>EventSphere</span>
          </div>

          <h1 style={{ fontSize: 36, lineHeight: 1.18, margin: "0 0 16px", letterSpacing: "-0.03em" }}>
            Centralized Event Planning &amp; Resource Management
          </h1>
          <p style={{ color: "#cbd5e1", fontSize: 15.5, maxWidth: 460, lineHeight: 1.6 }}>
            Plan events, eliminate venue double-bookings, track equipment &amp; staff
            allocations, manage attendees, vendors, budgets, and real-time analytics from
            one unified platform.
          </p>
        </div>

        <div style={{ display: "grid", gap: 14, maxWidth: 460 }}>
          <div style={{ display: "flex", gap: 12, alignItems: "flex-start" }}>
            <CalendarCheck2 size={20} color="#a5b4fc" style={{ marginTop: 2 }} />
            <div>
              <div style={{ fontWeight: 600 }}>Automated Conflict Detection</div>
              <div style={{ fontSize: 13, color: "#94a3b8" }}>
                Validates venue capacity, overlapping schedules, and resource availability atomically.
              </div>
            </div>
          </div>
          <div style={{ display: "flex", gap: 12, alignItems: "flex-start" }}>
            <ShieldCheck size={20} color="#a5b4fc" style={{ marginTop: 2 }} />
            <div>
              <div style={{ fontWeight: 600 }}>End-to-End Operations</div>
              <div style={{ fontSize: 13, color: "#94a3b8" }}>
                Built for Infosys Springboard Virtual Internship 7.0 (2026) — Python Tech Stack.
              </div>
            </div>
          </div>
        </div>
      </section>

      <section className="auth-form-pane">
        <div className="auth-card">
          <div style={{ marginBottom: 20 }}>
            <h2 style={{ margin: "0 0 6px", fontSize: 22, fontWeight: 700 }}>
              {mode === "login" ? "Organizer Sign In" : "Create Organizer Account"}
            </h2>
            <p style={{ margin: 0, color: "var(--text-muted)", fontSize: 13.5 }}>
              {mode === "login"
                ? "Sign in to access your EventSphere workspace."
                : "Register to start organizing events and managing resources."}
            </p>
          </div>

          <div className="tabs" style={{ marginBottom: 18 }}>
            <button
              type="button"
              className={`tab-btn ${mode === "login" ? "active" : ""}`}
              onClick={() => {
                setMode("login");
                setError("");
              }}
            >
              Sign In
            </button>
            <button
              type="button"
              className={`tab-btn ${mode === "register" ? "active" : ""}`}
              onClick={() => {
                setMode("register");
                setError("");
              }}
            >
              Register
            </button>
          </div>

          {error && <div className="alert alert-error">{error}</div>}

          <form onSubmit={handleSubmit} style={{ display: "grid", gap: 14 }}>
            {mode === "register" && (
              <>
                <div className="form-group">
                  <label className="form-label">Full Name</label>
                  <input
                    className="form-control"
                    required
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    placeholder="e.g. Aarav Sharma"
                  />
                </div>
                <div className="form-group">
                  <label className="form-label">Organization (Optional)</label>
                  <input
                    className="form-control"
                    value={organization}
                    onChange={(e) => setOrganization(e.target.value)}
                    placeholder="e.g. Infosys Springboard"
                  />
                </div>
              </>
            )}

            <div className="form-group">
              <label className="form-label">Email Address</label>
              <input
                type="email"
                className="form-control"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="organizer@eventsphere.io"
              />
            </div>

            <div className="form-group">
              <label className="form-label">Password</label>
              <input
                type="password"
                className="form-control"
                required
                minLength={6}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Minimum 6 characters"
              />
            </div>

            <button
              type="submit"
              className="btn btn-primary"
              disabled={submitting}
              style={{ width: "100%", padding: "10px 16px", marginTop: 4 }}
            >
              {submitting
                ? "Please wait..."
                : mode === "login"
                ? "Sign In to Dashboard"
                : "Create Account"}
            </button>
          </form>

          {mode === "login" && (
            <div
              style={{
                marginTop: 18,
                padding: 12,
                background: "var(--bg-page)",
                border: "1px solid var(--border)",
                borderRadius: 8,
                display: "flex",
                alignItems: "center",
                justifyContent: "space-between",
                gap: 10,
              }}
            >
              <div style={{ fontSize: 12, color: "var(--text-secondary)" }}>
                <strong>Demo Organizer:</strong> organizer@eventsphere.io
              </div>
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                onClick={fillDemoCredentials}
              >
                <Zap size={13} /> Fill
              </button>
            </div>
          )}
        </div>
      </section>
    </div>
  );
};

