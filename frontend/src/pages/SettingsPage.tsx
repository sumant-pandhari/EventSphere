import React, { useState } from "react";
import api, { getErrorMessage } from "../services/api";
import { useAuth } from "../hooks/useAuth";

export const SettingsPage: React.FC = () => {
  const { user, refreshUser } = useAuth();
  const [fullName, setFullName] = useState(user?.full_name || "");
  const [organization, setOrganization] = useState(user?.organization || "");
  const [phone, setPhone] = useState(user?.phone || "");
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setSuccess("");
    try {
      await api.put("/auth/me", {
        full_name: fullName,
        organization,
        phone,
        ...(newPassword ? { current_password: currentPassword, new_password: newPassword } : {}),
      });
      await refreshUser();
      setCurrentPassword("");
      setNewPassword("");
      setSuccess("Account settings saved.");
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Settings</h1>
          <p className="page-subtitle">Manage your organizer profile, password, and preferences.</p>
        </div>
      </div>

      <div className="card" style={{ maxWidth: 640 }}>
        <div className="card-header">
          <h3 className="card-title">Profile &amp; Security</h3>
        </div>
        <div className="card-body">
          {error && <div className="alert alert-error">{error}</div>}
          {success && <div className="alert alert-success">{success}</div>}

          <form onSubmit={handleSave} className="form-grid">
            <div className="form-group">
              <label className="form-label">Full Name</label>
              <input
                className="form-control"
                required
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
              />
            </div>

            <div className="form-group">
              <label className="form-label">Email (Read-only)</label>
              <input className="form-control" disabled value={user?.email || ""} />
            </div>

            <div className="form-group">
              <label className="form-label">Organization</label>
              <input
                className="form-control"
                value={organization}
                onChange={(e) => setOrganization(e.target.value)}
              />
            </div>

            <div className="form-group">
              <label className="form-label">Phone</label>
              <input
                className="form-control"
                value={phone}
                onChange={(e) => setPhone(e.target.value)}
              />
            </div>

            <div className="form-group">
              <label className="form-label">Current Password (to change password)</label>
              <input
                type="password"
                className="form-control"
                value={currentPassword}
                onChange={(e) => setCurrentPassword(e.target.value)}
              />
            </div>

            <div className="form-group">
              <label className="form-label">New Password</label>
              <input
                type="password"
                className="form-control"
                minLength={6}
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
              />
            </div>

            <div className="form-group full" style={{ marginTop: 6 }}>
              <button type="submit" className="btn btn-primary" style={{ width: "fit-content" }}>
                Save Settings
              </button>
            </div>
          </form>
        </div>
      </div>
    </div>
  );
};

