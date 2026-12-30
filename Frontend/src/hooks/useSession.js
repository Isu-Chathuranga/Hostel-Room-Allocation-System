import { useCallback, useEffect, useState } from "react";
import { request, resetSession } from "../api/client.js";

export function useSession() {
  const [account, setAccount] = useState(null);
  const [phase, setPhase] = useState("loading");

  const bootstrap = useCallback(async () => {
    setPhase("loading");
    try {
      const me = await request("/auth/me/");
      setAccount(me);
      setPhase("ready");
    } catch (error) {
      if (error?.status === 401) {
        resetSession();
        setAccount(null);
        setPhase("anonymous");
        return;
      }
      setAccount(null);
      setPhase("unavailable");
    }
  }, []);

  useEffect(() => {
    bootstrap();
  }, [bootstrap]);

  const login = useCallback(async (username, password) => {
    const me = await request("/auth/login/", {
      method: "POST",
      body: JSON.stringify({ username, password }),
    });
    setAccount(me);
    setPhase("ready");
    return me;
  }, []);

  const logout = useCallback(async () => {
    try {
      await request("/auth/logout/", { method: "POST", body: JSON.stringify({}) });
    } finally {
      resetSession();
      setAccount(null);
      setPhase("anonymous");
    }
  }, []);

  return { account, phase, login, logout, retry: bootstrap };
}
