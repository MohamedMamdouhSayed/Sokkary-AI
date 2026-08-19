export const ROLE_HOME = {
  patient: "/home",
  doctor: "/doctor",
  caregiver: "/caregiver",
  admin: "/admin",
  super_admin: "/admin",
};

export function homeForRole(role) {
  return ROLE_HOME[role] || "/";
}

export function isAdminRole(role) {
  return role === "admin" || role === "super_admin";
}

export function canAccessRoute(userRole, allowedRoles) {
  if (!allowedRoles || allowedRoles.length === 0) return true;
  if (allowedRoles.includes(userRole)) return true;
  if (isAdminRole(userRole) && allowedRoles.some((r) => ["admin", "super_admin"].includes(r))) return true;
  return false;
}
