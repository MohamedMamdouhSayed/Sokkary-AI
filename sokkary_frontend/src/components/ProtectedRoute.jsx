import { Navigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { canAccessRoute, homeForRole } from "../utils/roles";

export default function ProtectedRoute({ children, allowedRoles }) {
  const { user, loading } = useAuth();

  if (loading) {
    return <div className="text-center py-20 font-body text-slate-500">جارِ التحميل...</div>;
  }
  if (!user) return <Navigate to="/login" replace />;
  if (allowedRoles && !canAccessRoute(user.role, allowedRoles)) {
    return <Navigate to={homeForRole(user.role)} replace state={{ unauthorized: true }} />;
  }
  return children;
}
