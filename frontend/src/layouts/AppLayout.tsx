import React, { useEffect, useState } from "react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import {
  Award,
  BarChart3,
  Bell,
  Briefcase,
  CalendarDays,
  CheckSquare,
  ChevronLeft,
  ChevronRight,
  FileBarChart2,
  LayoutDashboard,
  LogOut,
  MapPin,
  Menu,
  Package,
  QrCode,
  Settings,
  Sparkles,
  Users,
  Wallet,
} from "lucide-react";
import api from "../services/api";
import { useAuth } from "../hooks/useAuth";

interface NavItem {
  label: string;
  to: string;
  icon: React.ReactNode;
  section: string;
  badge?: number;
  roles?: string[];
}

export const AppLayout: React.FC = () => {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [unreadCount, setUnreadCount] = useState(0);

  useEffect(() => {
    const loadNotifs = async () => {
      try {
        const res = await api.get("/notifications", { params: { unread_only: true, limit: 1 } });
        setUnreadCount(res.data.unread_count || 0);
      } catch {
        // ignore
      }
    };
    loadNotifs();
  }, []);

  const navItems: NavItem[] = [
    { label: "Overview", to: "/overview", icon: <LayoutDashboard size={18} />, section: "Core" },
    { label: "Events", to: "/events", icon: <CalendarDays size={18} />, section: "Planning" },
    { label: "Venues", to: "/venues", icon: <MapPin size={18} />, section: "Planning" },
    { label: "Resources", to: "/resources", icon: <Package size={18} />, section: "Planning" },
    { label: "Attendees", to: "/attendees", icon: <Users size={18} />, section: "Operations" },
    {
      label: "Tickets & Attendance",
      to: "/tickets-attendance",
      icon: <QrCode size={18} />,
      section: "Operations",
    },
    { label: "Vendors", to: "/vendors", icon: <Briefcase size={18} />, section: "Operations" },
    {
      label: "Budgets & Expenses",
      to: "/budgets",
      icon: <Wallet size={18} />,
      section: "Finance",
    },
    { label: "Sponsors", to: "/sponsors", icon: <Award size={18} />, section: "Finance" },
    {
      label: "Approvals",
      to: "/approvals",
      icon: <CheckSquare size={18} />,
      section: "Finance",
      roles: ["organizer", "admin"],
    },
    {
      label: "Notifications",
      to: "/notifications",
      icon: <Bell size={18} />,
      section: "Insights",
      badge: unreadCount > 0 ? unreadCount : undefined,
    },
    { label: "Analytics", to: "/analytics", icon: <BarChart3 size={18} />, section: "Insights" },
    { label: "Reports", to: "/reports", icon: <FileBarChart2 size={18} />, section: "Insights" },
    { label: "Settings", to: "/settings", icon: <Settings size={18} />, section: "System" },
  ];

  const visibleItems = navItems.filter(
    (item) => !item.roles || (user && item.roles.includes(user.role))
  );

  const sections = Array.from(new Set(visibleItems.map((i) => i.section)));

  const handleLogout = async () => {
    await logout();
    navigate("/login");
  };

  return (
    <div className="app-shell">
      <aside
        className={`sidebar ${collapsed ? "collapsed" : ""} ${
          mobileOpen ? "mobile-open" : ""
        }`}
      >
        <div className="sidebar-brand">
          <div className="brand-logo">
            <span className="brand-mark">
              <Sparkles size={17} />
            </span>
            <span className="brand-text">EventSphere</span>
          </div>
          <button
            type="button"
            className="icon-btn desktop-only"
            onClick={() => setCollapsed((c) => !c)}
            title={collapsed ? "Expand sidebar" : "Collapse sidebar"}
          >
            {collapsed ? <ChevronRight size={16} /> : <ChevronLeft size={16} />}
          </button>
        </div>

        <nav className="sidebar-nav">
          {sections.map((section) => (
            <React.Fragment key={section}>
              <div className="nav-section-label">{section}</div>
              {visibleItems
                .filter((i) => i.section === section)
                .map((item) => (
                  <NavLink
                    key={item.to}
                    to={item.to}
                    onClick={() => setMobileOpen(false)}
                    className={({ isActive }) => `nav-item ${isActive ? "active" : ""}`}
                    title={item.label}
                  >
                    {item.icon}
                    <span className="nav-label">{item.label}</span>
                    {item.badge !== undefined && <span className="nav-badge">{item.badge}</span>}
                  </NavLink>
                ))}
            </React.Fragment>
          ))}
        </nav>

        <div className="sidebar-footer">
          <button
            type="button"
            className="nav-item"
            style={{ width: "100%", border: "none", background: "transparent" }}
            onClick={handleLogout}
          >
            <LogOut size={18} />
            <span className="nav-label">Sign out</span>
          </button>
        </div>
      </aside>

      {mobileOpen && (
        <div
          style={{
            position: "fixed",
            inset: 0,
            background: "rgba(15, 23, 42, 0.4)",
            zIndex: 35,
          }}
          onClick={() => setMobileOpen(false)}
        />
      )}

      <div className={`main-area ${collapsed ? "collapsed" : ""}`}>
        <header className="topbar">
          <div className="topbar-left">
            <button
              type="button"
              className="icon-btn mobile-only"
              onClick={() => setMobileOpen((o) => !o)}
              aria-label="Toggle menu"
            >
              <Menu size={18} />
            </button>
            <span style={{ fontSize: 13, color: "var(--text-muted)", fontWeight: 500 }}>
              Infosys Springboard 7.0 • Event Planning & Resource Management
            </span>
          </div>

          <div className="topbar-right">
            <div style={{ textAlign: "right", lineHeight: 1.25 }}>
              <div style={{ fontWeight: 600, fontSize: 13.5 }}>{user?.full_name}</div>
              <div style={{ fontSize: 11.5, color: "var(--text-muted)", textTransform: "capitalize" }}>
                {user?.role} {user?.organization ? `• ${user.organization}` : ""}
              </div>
            </div>
          </div>
        </header>

        <main className="page-content">
          <Outlet />
        </main>
      </div>
    </div>
  );
};
