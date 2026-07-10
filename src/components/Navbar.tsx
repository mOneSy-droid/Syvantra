/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */

import React, { useState } from 'react';
import { NavLink, useNavigate } from 'react-router-dom';
import { useTheme } from '../context/ThemeContext';
import { useLanguage } from '../context/LanguageContext';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { useQueue } from '../context/QueueContext';
import { updateProfile } from '../api/client';
import { Logo } from './Logo';
import { LevelBadge } from './LevelBadge';
import {
  Sun, Moon, LogOut, X, WifiOff, Home, Shield, Trophy, Activity, Users, Flame,
  Palette, UserPlus, Star, MoreHorizontal,
} from 'lucide-react';

export const Navbar: React.FC = () => {
  const { theme, toggleTheme } = useTheme();
  const { lang, toggleLang, t } = useLanguage();
  const { user, logout } = useAuth();
  const { isOnline } = useToast();
  const { queue } = useQueue();
  const navigate = useNavigate();
  const [moreOpen, setMoreOpen] = useState(false);

  const handleLogout = () => {
    logout();
    navigate('/auth');
  };

  const handleToggleLang = () => {
    const next = lang === 'uz' ? 'ru' : 'uz';
    toggleLang();
    if (user) {
      updateProfile({ preferredLanguage: next }).catch(() => {
        // best-effort sync — the local UI language already switched via toggleLang()
      });
    }
  };

  // Full item list, shared by the desktop sidebar and the mobile "More"
  // sheet — never filtered by viewport here, only by which subset each
  // surface picks below.
  const navItems = [
    { to: '/', label: t('nav.home'), icon: Home },
    { to: '/profile', label: t('nav.profile'), icon: Shield },
    { to: '/matches', label: t('nav.matches'), icon: Activity },
    { to: '/leaderboard', label: t('nav.leaderboard'), icon: Trophy },
    { to: '/queue', label: t('nav.matchmaking'), icon: Flame, badge: queue.isActive ? t('nav.live') : null },
    { to: '/friends', label: t('nav.friends'), icon: UserPlus },
    { to: '/clans', label: t('nav.clans'), icon: Users },
    { to: '/tournaments', label: t('nav.tournaments'), icon: Trophy },
    { to: '/skins', label: t('nav.skinchanger'), icon: Palette, badge: user?.isPremium ? null : t('nav.premium') },
    { to: '/season-pass', label: t('nav.seasonPass'), icon: Star },
  ];

  // Mobile bottom tab bar keeps only the 4 most-used destinations visible
  // at all times; everything else lives behind "More".
  const primaryMobile = navItems.filter((i) => ['/', '/queue', '/matches', '/clans'].includes(i.to));
  const moreMobile = navItems.filter((i) => !['/', '/queue', '/matches', '/clans'].includes(i.to));

  return (
    <>
      {/* Desktop left sidebar */}
      <aside className="hidden lg:flex flex-col w-64 shrink-0 sticky top-4 self-start h-[calc(100vh-2rem)] bg-bg-card/70 backdrop-blur-md border border-border-custom rounded-2xl p-4 mr-6">
        <div className="cursor-pointer px-1" onClick={() => navigate('/')}>
          <Logo size={34} />
        </div>

        <div className="flex-1 flex flex-col gap-1 mt-8 overflow-y-auto">
          {navItems.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === '/'}
              className={({ isActive }) =>
                `relative px-3.5 py-2.5 text-xs font-mono font-bold uppercase tracking-wider flex items-center gap-2.5 transition-all rounded-xl ${
                  isActive
                    ? 'text-white shadow-[0_0_18px_rgba(139,92,246,0.25)]'
                    : 'text-txt-muted hover:text-txt-main hover:bg-txt-muted/5'
                }`
              }
              style={({ isActive }) => (isActive ? { background: 'var(--gradient-accent)' } : {})}
            >
              <item.icon className="h-4 w-4 flex-shrink-0" />
              <span className="truncate">{item.label}</span>
              {item.badge && (
                <span className="ml-auto px-1.5 py-0.5 text-[9px] font-bold bg-error text-white rounded-md animate-pulse">
                  {item.badge}
                </span>
              )}
            </NavLink>
          ))}
        </div>

        <div className="border-t border-border-custom pt-3 mt-3 space-y-3">
          {!isOnline && (
            <div className="flex items-center gap-1.5 px-2.5 py-1.5 text-[10px] font-mono uppercase bg-error/15 text-error border border-error/30 rounded-lg">
              <WifiOff className="h-3.5 w-3.5 animate-bounce" />
              <span>{t('nav.offline')}</span>
            </div>
          )}

          {user && (
            <div
              className="flex items-center gap-2.5 bg-bg-main/60 border border-border-custom hover:border-neon-accent/30 p-2 rounded-xl font-mono cursor-pointer transition-colors"
              onClick={() => navigate('/profile')}
            >
              <div className="h-9 w-9 rounded-full bg-gradient-to-br from-neon-accent to-neon-2 p-[1.5px] flex-shrink-0">
                <div className="h-full w-full rounded-full bg-bg-main overflow-hidden flex items-center justify-center">
                  {user.avatarUrl ? (
                    <img src={user.avatarUrl} alt={user.nickname} className="h-full w-full object-cover" />
                  ) : (
                    <span className="text-xs font-black text-txt-main">{user.nickname.charAt(0).toUpperCase()}</span>
                  )}
                </div>
              </div>
              <div className="min-w-0 leading-tight">
                <div className="text-xs font-bold text-txt-main truncate">{user.nickname}</div>
                <div className="text-[10px] text-txt-muted flex items-center gap-1.5 uppercase tracking-wide mt-0.5">
                  <LevelBadge level={user.stats.level} size="sm" />
                  <span className="text-neon-accent font-bold">{user.stats.elo} ELO</span>
                </div>
              </div>
            </div>
          )}

          <div className="flex items-center gap-1.5">
            <button
              onClick={handleToggleLang}
              className="flex-1 py-2 text-[10px] font-mono font-black text-txt-muted hover:text-neon-accent border border-border-custom rounded-lg transition-colors uppercase tracking-wider"
              title={lang === 'uz' ? "O'zbekcha" : 'Русский'}
            >
              {lang === 'uz' ? 'UZ' : 'RU'}
            </button>
            <button
              onClick={toggleTheme}
              className="p-2 text-txt-muted hover:text-neon-accent border border-border-custom rounded-lg transition-colors"
              title={theme === 'dark' ? t('nav.lightMode') : t('nav.darkMode')}
            >
              {theme === 'dark' ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>
            <button
              onClick={handleLogout}
              className="p-2 text-txt-muted hover:text-error border border-border-custom rounded-lg transition-colors"
              title={t('nav.logout')}
            >
              <LogOut className="h-4 w-4" />
            </button>
          </div>
        </div>
      </aside>

      {/* Mobile top strip: logo + utility controls (nav itself lives in the bottom tab bar) */}
      <div className="lg:hidden sticky top-0 z-40 flex items-center justify-between gap-3 px-4 py-3 mb-4 bg-bg-card/80 backdrop-blur-md border-b border-border-custom">
        <div className="cursor-pointer" onClick={() => navigate('/')}>
          <Logo size={30} />
        </div>
        <div className="flex items-center gap-2">
          {!isOnline && <WifiOff className="h-4 w-4 text-error animate-bounce" />}
          <button onClick={handleToggleLang} className="px-2 py-1 text-[10px] font-mono font-black text-txt-muted rounded-lg uppercase">
            {lang === 'uz' ? 'UZ' : 'RU'}
          </button>
          <button onClick={toggleTheme} className="p-2 text-txt-muted rounded-lg">
            {theme === 'dark' ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
          </button>
          {user && (
            <div
              className="h-8 w-8 rounded-full bg-gradient-to-br from-neon-accent to-neon-2 p-[1.5px] cursor-pointer"
              onClick={() => navigate('/profile')}
            >
              <div className="h-full w-full rounded-full bg-bg-main overflow-hidden flex items-center justify-center">
                {user.avatarUrl ? (
                  <img src={user.avatarUrl} alt={user.nickname} className="h-full w-full object-cover" />
                ) : (
                  <span className="text-[10px] font-black text-txt-main">{user.nickname.charAt(0).toUpperCase()}</span>
                )}
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Mobile bottom tab bar */}
      <nav className="lg:hidden fixed bottom-0 inset-x-0 z-40 bg-bg-card/90 backdrop-blur-md border-t border-border-custom px-2 py-2 flex items-center justify-around">
        {primaryMobile.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            end={item.to === '/'}
            className={({ isActive }) =>
              `relative flex flex-col items-center gap-0.5 px-3 py-1.5 rounded-xl text-[9px] font-mono font-bold uppercase transition-colors ${
                isActive ? 'text-neon-accent' : 'text-txt-muted'
              }`
            }
          >
            <item.icon className="h-5 w-5" />
            <span>{item.label}</span>
            {item.badge && <span className="absolute top-0 right-1 h-1.5 w-1.5 bg-error rounded-full animate-pulse" />}
          </NavLink>
        ))}
        <button
          onClick={() => setMoreOpen(true)}
          className="flex flex-col items-center gap-0.5 px-3 py-1.5 rounded-xl text-[9px] font-mono font-bold uppercase text-txt-muted"
        >
          <MoreHorizontal className="h-5 w-5" />
          <span>{t('nav.more')}</span>
        </button>
      </nav>

      {/* Mobile "More" sheet */}
      {moreOpen && (
        <div className="lg:hidden fixed inset-0 z-50 flex items-end" onClick={() => setMoreOpen(false)}>
          <div className="absolute inset-0 bg-bg-main/80 backdrop-blur-sm" />
          <div
            className="relative w-full bg-bg-surface border-t border-border-custom rounded-t-2xl p-4 pb-8 space-y-1.5"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between px-1 pb-2">
              <span className="text-xs font-mono font-bold uppercase tracking-wider text-txt-muted">{t('nav.more')}</span>
              <button onClick={() => setMoreOpen(false)} className="p-1.5 text-txt-muted hover:text-txt-main rounded-lg">
                <X className="h-4 w-4" />
              </button>
            </div>
            {moreMobile.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                onClick={() => setMoreOpen(false)}
                className={({ isActive }) =>
                  `px-4 py-3 text-sm font-display font-semibold uppercase tracking-wider flex items-center gap-3 transition-colors rounded-xl ${
                    isActive ? 'text-white' : 'text-txt-muted hover:bg-txt-muted/5'
                  }`
                }
                style={({ isActive }) => (isActive ? { background: 'var(--gradient-accent)' } : {})}
              >
                <item.icon className="h-4 w-4" />
                <span>{item.label}</span>
                {item.badge && (
                  <span className="ml-auto px-1.5 py-0.5 text-[9px] font-bold bg-error text-white rounded-md animate-pulse">
                    {item.badge}
                  </span>
                )}
              </NavLink>
            ))}
            <button
              onClick={() => {
                setMoreOpen(false);
                handleLogout();
              }}
              className="w-full px-4 py-3 text-sm font-display font-semibold uppercase tracking-wider text-error hover:bg-error/5 flex items-center gap-3 rounded-xl"
            >
              <LogOut className="h-4 w-4" />
              <span>{t('nav.logout')}</span>
            </button>
          </div>
        </div>
      )}
    </>
  );
};
export default Navbar;
