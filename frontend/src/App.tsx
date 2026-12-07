import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider, useAuth } from "./hooks/useAuth";
import { AppLayout } from "./layouts/AppLayout";
import { LoginPage } from "./pages/LoginPage";
import { OverviewPage } from "./pages/OverviewPage";
import { EventsPage } from "./pages/EventsPage";
import { EventDetailPage } from "./pages/EventDetailPage";
import { VenuesPage } from "./pages/VenuesPage";
import { ResourcesPage } from "./pages/ResourcesPage";
import { ReportsPage } from "./pages/ReportsPage";
import { SettingsPage } from "./pages/SettingsPage";
import { AttendeesPage } from "./pages/AttendeesPage";
import { TicketPage } from "./pages/TicketPage";
import { TicketsAttendancePage } from "./pages/TicketsAttendancePage";
import { VerifyTicketPage } from "./pages/VerifyTicketPage";
import { VendorsPage } from "./pages/VendorsPage";
import { BudgetsExpensesPage } from "./pages/BudgetsExpensesPage";
import { SponsorsPage } from "./pages/SponsorsPage";
import { ApprovalsPage } from "./pages/ApprovalsPage";
import { NotificationsPage } from "./pages/NotificationsPage";
import { AnalyticsPage } from "./pages/AnalyticsPage";

const ProtectedRoute: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { token, loading } = useAuth();
  if (loading) {
    return (
      <div style={{ minHeight: "100vh", display: "grid", placeItems: "center" }}>
        Loading EventSphere...
      </div>
    );
  }
  if (!token) return <Navigate to="/login" replace />;
  return <>{children}</>;
};

export const App: React.FC = () => {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/verify-ticket" element={<VerifyTicketPage />} />
          <Route
            path="/"
            element={
              <ProtectedRoute>
                <AppLayout />
              </ProtectedRoute>
            }
          >
            <Route index element={<Navigate to="/overview" replace />} />
            <Route path="overview" element={<OverviewPage />} />
            <Route path="events" element={<EventsPage />} />
            <Route path="events/:id" element={<EventDetailPage />} />
            <Route path="venues" element={<VenuesPage />} />
            <Route path="resources" element={<ResourcesPage />} />
            <Route path="attendees" element={<AttendeesPage />} />
            <Route path="tickets/:ticketCode" element={<TicketPage />} />
            <Route path="tickets-attendance" element={<TicketsAttendancePage />} />
            <Route path="vendors" element={<VendorsPage />} />
            <Route path="budgets" element={<BudgetsExpensesPage />} />
            <Route path="sponsors" element={<SponsorsPage />} />
            <Route path="approvals" element={<ApprovalsPage />} />
            <Route path="notifications" element={<NotificationsPage />} />
            <Route path="analytics" element={<AnalyticsPage />} />
            <Route path="reports" element={<ReportsPage />} />
            <Route path="settings" element={<SettingsPage />} />
          </Route>
          <Route path="*" element={<Navigate to="/overview" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
};

export default App;
