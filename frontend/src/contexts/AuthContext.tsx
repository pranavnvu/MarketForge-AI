import { createContext, useContext, useEffect, useRef, useState, type ReactNode } from "react";
import { authApi, TOKEN_KEY } from "../lib/api";
import type { User } from "../types";

interface AuthContextValue {
  user: User | null;
  token: string | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (name: string, email: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [token, setToken] = useState<string | null>(() => localStorage.getItem(TOKEN_KEY));
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const skipNextFetchRef = useRef(false);

  const clearAuth = () => {
    localStorage.removeItem(TOKEN_KEY);
    skipNextFetchRef.current = false;
    setToken(null);
    setUser(null);
  };

  useEffect(() => {
    const onUnauthorized = () => clearAuth();
    window.addEventListener("marketforge:unauthorized", onUnauthorized);
    return () => window.removeEventListener("marketforge:unauthorized", onUnauthorized);
  }, []);

  useEffect(() => {
    let active = true;
    if (!token) {
      setUser(null);
      setLoading(false);
      return;
    }
    if (skipNextFetchRef.current) {
      skipNextFetchRef.current = false;
      setLoading(false);
      return;
    }
    setLoading(true);
    authApi
      .me()
      .then((profile) => {
        if (active) setUser(profile);
      })
      .catch(() => {
        if (active) clearAuth();
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [token]);

  const login = async (email: string, password: string) => {
    const data = await authApi.login({ email: email.trim(), password });
    localStorage.setItem(TOKEN_KEY, data.access_token);
    skipNextFetchRef.current = true;
    setToken(data.access_token);
    setUser(data.user);
    setLoading(false);
  };

  const register = async (name: string, email: string, password: string) => {
    const data = await authApi.register({ name: name.trim(), email: email.trim(), password });
    localStorage.setItem(TOKEN_KEY, data.access_token);
    skipNextFetchRef.current = true;
    setToken(data.access_token);
    setUser(data.user);
    setLoading(false);
  };

  const logout = async () => {
    try {
      await authApi.logout();
    } catch {
      // Ignore network errors when clearing client session
    } finally {
      clearAuth();
    }
  };

  const refreshUser = async () => {
    const profile = await authApi.me();
    setUser(profile);
  };

  return (
    <AuthContext.Provider value={{ user, token, loading, login, register, logout, refreshUser }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
