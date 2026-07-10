/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */

import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { ThemeProvider } from './context/ThemeContext';
import { LanguageProvider } from './context/LanguageContext';
import { AuthProvider, useAuth } from './context/AuthContext';
import { useLanguage } from './context/LanguageContext';
import { ToastProvider } from './context/ToastContext';
import { QueueProvider } from './context/QueueContext';
import { PartyProvider } from './context/PartyContext';
import { Layout } from './components/Layout';
import { SplashScreen } from './components/SplashScreen';

// Pages
import { AuthPage } from './pages/AuthPage';
import { HomePage } from './pages/HomePage';
import { ProfilePage } from './pages/ProfilePage';
import { MatchesPage } from './pages/MatchesPage';
import { LeaderboardPage } from './pages/LeaderboardPage';
import { QueuePage } from './pages/QueuePage';
import { FriendsPage } from './pages/FriendsPage';
import { SeasonPassPage } from './pages/SeasonPassPage';
import { ClansPage } from './pages/ClansPage';
import { TournamentsPage } from './pages/TournamentsPage';
import { SkinsPage } from './pages/SkinsPage';
import { NotFoundPage } from './pages/NotFoundPage';

// Protected Route Guard
const ProtectedRoute: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { isAuthenticated, loading } = useAuth();
  const { t } = useLanguage();

  if (loading) {
    return (
      <div className="min-h-screen bg-bg-main text-neon-accent flex flex-col items-center justify-center font-mono gap-3">
        <div className="h-10 w-10 border-4 border-t-transparent border-neon-accent rounded-full animate-spin"></div>
        <span className="uppercase tracking-widest text-xs font-bold animate-pulse">
          {t('common.systemLoading')}
        </span>
      </div>
    );
  }

  if (!isAuthenticated) {
    return <Navigate to="/auth" replace />;
  }

  return <Layout>{children}</Layout>;
};

export default function App() {
  return (
    <SplashScreen>
    <ThemeProvider>
      <LanguageProvider>
      <ToastProvider>
        <AuthProvider>
          <QueueProvider>
          <PartyProvider>
            <BrowserRouter>
              <Routes>
                
                {/* Public Authentication Path */}
                <Route path="/auth" element={<AuthPage />} />

                {/* Secure Esports Routing Pages */}
                <Route
                  path="/"
                  element={
                    <ProtectedRoute>
                      <HomePage />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="/profile"
                  element={
                    <ProtectedRoute>
                      <ProfilePage />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="/matches"
                  element={
                    <ProtectedRoute>
                      <MatchesPage />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="/leaderboard"
                  element={
                    <ProtectedRoute>
                      <LeaderboardPage />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="/queue"
                  element={
                    <ProtectedRoute>
                      <QueuePage />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="/friends"
                  element={
                    <ProtectedRoute>
                      <FriendsPage />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="/season-pass"
                  element={
                    <ProtectedRoute>
                      <SeasonPassPage />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="/clans"
                  element={
                    <ProtectedRoute>
                      <ClansPage />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="/tournaments"
                  element={
                    <ProtectedRoute>
                      <TournamentsPage />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="/skins"
                  element={
                    <ProtectedRoute>
                      <SkinsPage />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="/spectator"
                  element={<Navigate to="/" replace />}
                />

                {/* Custom 404 Route */}
                <Route path="*" element={<NotFoundPage />} />

              </Routes>
            </BrowserRouter>
          </PartyProvider>
          </QueueProvider>
        </AuthProvider>
      </ToastProvider>
      </LanguageProvider>
    </ThemeProvider>
    </SplashScreen>
  );
}
