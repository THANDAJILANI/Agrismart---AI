import React, { createContext, useContext, useEffect, useState } from 'react';
import { api } from '../services/api';
import type { AuthResponse, User } from '../types';

interface RegisterPayload {
  full_name: string;
  email: string;
  phone_number: string;
  password: string;
  state: string;
  district: string;
  village: string;
  farm_location: string;
}

interface AuthContextValue {
  user: User | null;
  token: string | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (payload: RegisterPayload) => Promise<void>;
  refreshUser: () => Promise<void>;
  updateUserLocal: (u: User) => void;
  logout: () => void;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [token, setToken] = useState<string | null>(() => localStorage.getItem('agrismart_token'));
  const [user, setUser] = useState<User | null>(() => {
    const raw = localStorage.getItem('agrismart_user');
    if (!raw) return null;
    try {
      return JSON.parse(raw) as User;
    } catch {
      return null;
    }
  });
  const [loading, setLoading] = useState<boolean>(!!localStorage.getItem('agrismart_token'));

  const refreshUser = async () => {
    const storedToken = localStorage.getItem('agrismart_token');
    if (!storedToken) {
      setLoading(false);
      return;
    }
    try {
      const { data } = await api.get<User>('/api/auth/me');
      setUser(data);
      localStorage.setItem('agrismart_user', JSON.stringify(data));
    } catch {
      localStorage.removeItem('agrismart_token');
      localStorage.removeItem('agrismart_user');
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
    const { data } = await api.post<AuthResponse>('/api/auth/login', { email, password });
    localStorage.setItem('agrismart_token', data.access_token);
    localStorage.setItem('agrismart_user', JSON.stringify(data.user));
    setToken(data.access_token);
    setUser(data.user);
  };

  const register = async (payload: RegisterPayload) => {
    const { data } = await api.post<AuthResponse>('/api/auth/register', payload);
    localStorage.setItem('agrismart_token', data.access_token);
    localStorage.setItem('agrismart_user', JSON.stringify(data.user));
    setToken(data.access_token);
    setUser(data.user);
  };

  const updateUserLocal = (u: User) => {
    setUser(u);
    localStorage.setItem('agrismart_user', JSON.stringify(u));
  };

  const logout = () => {
    localStorage.removeItem('agrismart_token');
    localStorage.removeItem('agrismart_user');
    setToken(null);
    setUser(null);
  };

  return (
    <AuthContext.Provider
      value={{ user, token, loading, login, register, refreshUser, updateUserLocal, logout }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider');
  return ctx;
}
