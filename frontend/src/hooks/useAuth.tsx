import React, { createContext, useContext, useEffect, useState } from "react";
import api from "../services/api";
import { User } from "../types";

interface AuthContextValue {
  user: User | null;
  token: string | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (payload: {
    full_name: string;
    email: string;
    password: string;
    organization?: string;
    phone?: string;
    role?: string;
  }) => Promise<void>;
  logout: () => Promise<void>;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [token, setToken] = useState<string | null>(() =>
    localStorage.getItem("eventsphere_token")
  );
  const [user, setUser] = useState<User | null>(() => {
    const raw = localStorage.getItem("eventsphere_user");
    if (!raw) return null;
    try {
      return JSON.parse(raw);
    } catch {
      return null;
    }
  });
  const [loading, setLoading] = useState<boolean>(!!token);

  const refreshUser = async () => {
    if (!localStorage.getItem("eventsphere_token")) {
      setLoading(false);
      return;
    }
    try {
      const res = await api.get("/auth/me");
      setUser(res.data.user);
      localStorage.setItem("eventsphere_user", JSON.stringify(res.data.user));
    } catch {
      localStorage.removeItem("eventsphere_token");
      localStorage.removeItem("eventsphere_user");
      setToken(null);
      setUser(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    refreshUser();
  }, []);

  const login = async (email: string, password: string) => {
    const res = await api.post("/auth/login", { email, password });
    const { access_token, user: userData } = res.data;
    localStorage.setItem("eventsphere_token", access_token);
    localStorage.setItem("eventsphere_user", JSON.stringify(userData));
    setToken(access_token);
    setUser(userData);
  };

  const register = async (payload: {
    full_name: string;
    email: string;
    password: string;
    organization?: string;
    phone?: string;
    role?: string;
  }) => {
    const res = await api.post("/auth/register", payload);
    const { access_token, user: userData } = res.data;
    localStorage.setItem("eventsphere_token", access_token);
    localStorage.setItem("eventsphere_user", JSON.stringify(userData));
    setToken(access_token);
    setUser(userData);
  };

  const logout = async () => {
    try {
      await api.post("/auth/logout");
    } catch {
      // Ignore network errors during logout
    } finally {
      localStorage.removeItem("eventsphere_token");
      localStorage.removeItem("eventsphere_user");
      setToken(null);
      setUser(null);
    }
  };

  return (
    <AuthContext.Provider value={{ user, token, loading, login, register, logout, refreshUser }}>
      {children}
    </AuthContext.Provider>
  );
};

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}

