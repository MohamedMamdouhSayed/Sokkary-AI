import { createContext, useContext, useEffect, useState } from "react";
import * as apiClient from "../api/client";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const token = localStorage.getItem("sokkary_token");
    if (!token) {
      setLoading(false);
      return;
    }
    apiClient
      .me()
      .then((res) => setUser(res.data))
      .catch(() => localStorage.removeItem("sokkary_token"))
      .finally(() => setLoading(false));
  }, []);

  async function loginUser(email, password) {
    const res = await apiClient.login(email, password);
    localStorage.setItem("sokkary_token", res.data.access_token);
    const meRes = await apiClient.me();
    setUser(meRes.data);
    return meRes.data;
  }

  function logout() {
    localStorage.removeItem("sokkary_token");
    setUser(null);
  }

  return (
    <AuthContext.Provider value={{ user, setUser, loading, loginUser, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
