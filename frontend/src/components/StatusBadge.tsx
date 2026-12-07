import React from "react";

const STATUS_CLASS_MAP: Record<string, string> = {
  Upcoming: "badge-indigo",
  Ongoing: "badge-blue",
  Completed: "badge-green",
  Draft: "badge-slate",
  Cancelled: "badge-red",
  Available: "badge-green",
  "Low Stock": "badge-amber",
  Depleted: "badge-red",
  Maintenance: "badge-amber",
  Unavailable: "badge-red",
  Allocated: "badge-indigo",
  Released: "badge-green",
  Confirmed: "badge-green",
  Active: "badge-green",
  Approved: "badge-green",
  Pending: "badge-amber",
  Rejected: "badge-red",
  Present: "badge-green",
  Absent: "badge-slate",
  Paid: "badge-green",
  Received: "badge-green",
};

export const StatusBadge: React.FC<{ status: string }> = ({ status }) => {
  const cls = STATUS_CLASS_MAP[status] || "badge-slate";
  return <span className={`badge ${cls}`}>{status}</span>;
};

