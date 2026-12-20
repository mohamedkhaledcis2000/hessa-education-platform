"use client";

import { createContext, useContext, useEffect, useState } from "react";
import { api } from "./api";

const AuthContext = createContext({ user: null, loading: true });

export function AuthProvider({ children }) {
  const [state, setState] = useState({ user: null, loading: true });
  useEffect(() => {
    api("auth/me")
      .then((user) => setState({ user, loading: false }))
      .catch(() => setState({ user: null, loading: false }));
  }, []);
  return <AuthContext.Provider value={state}>{children}</AuthContext.Provider>;
}

export const useAuth = () => useContext(AuthContext);

export const isStaff = (u) => u && (u.role === "owner" || u.role === "admin");

export async function logout() {
  await fetch("/api/auth/logout", { method: "POST" }).catch(() => {});
  // Full page load on purpose: drops all in-memory state of the old session.
  // eslint-disable-next-line @next/next/no-location-assign-relative-destination
  window.location.href = "/login";
}
