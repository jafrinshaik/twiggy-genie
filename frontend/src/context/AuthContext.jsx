import { createContext, useContext, useMemo, useState } from "react";
import { api } from "../services/api";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [token, setToken] = useState(() => localStorage.getItem("twiggy_token"));
  const [user, setUser] = useState(() => {
    try { return JSON.parse(localStorage.getItem("twiggy_user") || "null"); }
    catch { return null; }
  });

  const login = async (email, password) => {
    const data = await api.login(email, password);
    const nextToken = data.access_token || data.token;
    if (!nextToken) throw new Error("Login response did not include an access token. Check the login response schema.");
    const nextUser = data.user || { email };
    localStorage.setItem("twiggy_token", nextToken);
    localStorage.setItem("twiggy_user", JSON.stringify(nextUser));
    setToken(nextToken);
    setUser(nextUser);
    return data;
  };

  const signup = async (payload) => api.signup(payload);
  const logout = () => {
    localStorage.removeItem("twiggy_token");
    localStorage.removeItem("twiggy_user");
    setToken(null);
    setUser(null);
  };

  const value = useMemo(() => ({ token, user, login, signup, logout }), [token, user]);
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export const useAuth = () => useContext(AuthContext);
