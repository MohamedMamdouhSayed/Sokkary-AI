import { Outlet } from "react-router-dom";
import AppShell from "./AppShell";
import ProtectedRoute from "./ProtectedRoute";

export default function AuthenticatedLayout({ allowedRoles }) {
  return (
    <ProtectedRoute allowedRoles={allowedRoles}>
      <AppShell>
        <Outlet />
      </AppShell>
    </ProtectedRoute>
  );
}
