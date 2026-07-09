/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */

import React, { createContext, useContext, useEffect, useState } from 'react';
import { UserProfile } from '../types';
import * as api from '../api/client';

interface AuthContextType {
  user: UserProfile | null;
  loading: boolean;
  isAuthenticated: boolean;
  login: (nickname: string, password: string) => Promise<void>;
  register: (email: string, password: string, nickname: string) => Promise<void>;
  logout: () => void;
  updateLocalUserStats: (updatedStats: Partial<UserProfile['stats']>) => void;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<UserProfile | null>(null);
  const [loading, setLoading] = useState<boolean>(true);

  // Synchronize with api client's auto-logout triggers
  useEffect(() => {
    api.registerLogoutListener(() => {
      setUser(null);
    });

    const restoreSession = async () => {
      const token = api.getAuthToken();
      if (token) {
        try {
          const profile = await api.getMe();
          setUser(profile);
        } catch (error) {
          console.error('Session restoration failed:', error);
          api.removeAuthToken();
        }
      }
      setLoading(false);
    };

    restoreSession();
  }, []);

  const login = async (nickname: string, password: string) => {
    setLoading(true);
    try {
      const response = await api.login(nickname, password);
      setUser(response.user);
    } catch (error) {
      setLoading(false);
      throw error;
    } finally {
      setLoading(false);
    }
  };

  const register = async (email: string, password: string, nickname: string) => {
    setLoading(true);
    try {
      const response = await api.register(email, password, nickname);
      setUser(response.user);
    } catch (error) {
      setLoading(false);
      throw error;
    } finally {
      setLoading(false);
    }
  };

  const logout = () => {
    api.logout();
    setUser(null);
  };

  const refreshUser = async () => {
    const profile = await api.getMe();
    setUser(profile);
  };

  const updateLocalUserStats = (updatedStats: Partial<UserProfile['stats']>) => {
    if (user) {
      setUser({
        ...user,
        stats: {
          ...user.stats,
          ...updatedStats,
        },
      });
    }
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        loading,
        isAuthenticated: !!user,
        login,
        register,
        logout,
        updateLocalUserStats,
        refreshUser,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};
