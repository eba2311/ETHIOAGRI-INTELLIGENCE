import React, { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import AsyncStorage from '@react-native-async-storage/async-storage';

import { authApi, REFRESH_TOKEN_KEY, TOKEN_KEY, USER_KEY } from '../api/client';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [token, setToken] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    let mounted = true;
    (async () => {
      try {
        const storedToken = await AsyncStorage.getItem(TOKEN_KEY);
        if (storedToken) {
          try {
            const { data } = await authApi.me();
            if (mounted) {
              setUser(data);
              setToken(storedToken);
              await AsyncStorage.setItem(USER_KEY, JSON.stringify(data));
            }
          } catch {
            await AsyncStorage.multiRemove([TOKEN_KEY, REFRESH_TOKEN_KEY, USER_KEY]);
          }
        }
      } finally {
        if (mounted) setLoading(false);
      }
    })();
    return () => {
      mounted = false;
    };
  }, []);

  const login = useCallback(async (email, password) => {
    setError(null);
    const { data } = await authApi.login(email.trim().toLowerCase(), password);
    const accessToken = data?.tokens?.access_token;
    const refreshToken = data?.tokens?.refresh_token;
    if (!accessToken) {
      throw new Error('Login response did not include an access token');
    }
    await AsyncStorage.setItem(TOKEN_KEY, accessToken);
    if (refreshToken) await AsyncStorage.setItem(REFRESH_TOKEN_KEY, refreshToken);
    const profile = data.user || null;
    if (profile) await AsyncStorage.setItem(USER_KEY, JSON.stringify(profile));
    setToken(accessToken);
    setUser(profile);
    return profile;
  }, []);

  const logout = useCallback(async () => {
    await AsyncStorage.multiRemove([TOKEN_KEY, REFRESH_TOKEN_KEY, USER_KEY]);
    setUser(null);
    setToken(null);
  }, []);

  const value = useMemo(
    () => ({ user, token, loading, error, setError, login, logout, isAuthenticated: Boolean(user) }),
    [user, token, loading, error, login, logout]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return ctx;
}

export default AuthContext;
