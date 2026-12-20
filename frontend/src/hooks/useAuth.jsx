import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { api, setUnauthorizedHandler, tokenStore } from "../services/api";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(!!tokenStore.get());   // verifying a saved token

  const logout = useCallback(() => { tokenStore.clear(); setUser(null); }, []);

  useEffect(() => { setUnauthorizedHandler(logout); }, [logout]);
  useEffect(() => {
    if (!tokenStore.get()) return;
    api.me().then(setUser).catch(logout).finally(() => setLoading(false));
  }, [logout]);

  const authenticate = async (fn, body) => {
    const res = await fn(body);
    tokenStore.set(res.access_token);
    setUser(res.user);
  };
  const value = useMemo(() => ({
    user, loading, logout,
    login: (b) => authenticate(api.login, b),
    register: (b) => authenticate(api.register, b),
  }), [user, loading, logout]);   // eslint-disable-line react-hooks/exhaustive-deps

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export const useAuth = () => useContext(AuthContext);
