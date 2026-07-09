/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */

import React, { useState } from 'react';
import { NavLink, useNavigate } from 'react-router-dom';
import { useTheme } from '../context/ThemeContext';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { useQueue } from '../context/QueueContext';
import { Logo } from './Logo';
import { Sun, Moon, LogOut, Menu, X, WifiOff, Shield, Trophy, Activity, Users, Flame, Palette } from 'lucide-react';

export const Navbar: React.FC = () => {
  const { theme, toggleTheme } = useTheme();
  const { user, logout } = useAuth();
  const { isOnline } = useToast();
  const { queue } = useQueue();
  const navigate = useNavigate();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const [isMobile, setIsMobile] = useState(false);

  React.useEffect(() => {
    const checkMobile = () => {
      setIsMobile(window.innerWidth < 1024);
    };
    checkMobile();
    window.addEventListener('resize', checkMobile);
    return () => window.removeEventListener('resize', checkMobile);
  }, []);

  const handleLogout = () => {
    logout();
    navigate('/auth');
  };

  const navItems = [
    { to: '/', label: 'Profil', icon: Shield },
    { to: '/matches', label: 'Matchlar', icon: Activity },
    { to: '/leaderboard', label: 'Leaderboard', icon: Trophy },
    ...(!isMobile ? [
      { to: '/queue', label: 'Matchmaking', icon: Flame, badge: queue.isActive ? 'LIVE' : null },
      { to: '/clans', label: 'Klanlar', icon: Users },
      { to: '/tournaments', label: 'Turnirlar', icon: Trophy },
      { to: '/skins', label: 'Skinchanger', icon: Palette, badge: user?.isPremium ? null : 'PREMIUM' },
    ] : [])
  ];

  return (
    <nav className="bg-bg-card border-b border-border-custom sticky top-0 z-40">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between h-20 gap-6">

          {/* Logo */}
          <div className="flex-shrink-0 cursor-pointer" onClick={() => navigate('/')}>
            <Logo size={38} />
          </div>

          {/* Desktop Navigation */}
          <div className="hidden lg:flex items-center gap-1.5 flex-1">
            {navItems.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                className={({ isActive }) =>
                  `relative px-3.5 py-2.5 text-xs font-mono font-bold uppercase tracking-wider flex items-center gap-2 transition-all rounded-sm ${
                    isActive
                      ? 'text-neon-accent bg-neon-accent/10 shadow-[inset_0_0_0_1px_rgba(0,255,252,0.2)]'
                      : 'text-txt-muted hover:text-txt-main hover:bg-txt-muted/5'
                  }`
                }
              >
                <item.icon className="h-4 w-4" />
                <span>{item.label}</span>
                {item.badge && (
                  <span className="px-1.5 py-0.5 text-[9px] font-bold bg-error text-txt-main rounded-sm animate-pulse">
                    {item.badge}
                  </span>
                )}
              </NavLink>
            ))}
          </div>

          {/* User Widget, Theme toggle, Offline warning */}
          <div className="hidden md:flex items-center gap-3 flex-shrink-0">

            {/* Offline indicator */}
            {!isOnline && (
              <div className="flex items-center gap-1.5 px-3 py-1.5 text-xs font-mono uppercase bg-error/15 text-error border border-error/30 rounded-sm">
                <WifiOff className="h-3.5 w-3.5 animate-bounce" />
                <span>Offline</span>
              </div>
            )}

            {/* Systems status — quiet dot, detail on hover */}
            <div
              className="h-2 w-2 rounded-full bg-ok shadow-[0_0_6px_var(--color-success)] animate-pulse"
              title="Systems nominal"
            />

            {/* Immersive User Widget */}
            {user && (
              <div
                className="flex items-center gap-2.5 bg-bg-main/60 border border-border-custom hover:border-neon-accent/30 pl-3 pr-1.5 py-1.5 rounded-sm font-mono cursor-pointer transition-colors"
                onClick={() => navigate('/')}
              >
                <div className="text-right leading-tight">
                  <div className="text-xs font-bold text-txt-main">{user.nickname}</div>
                  <div className="text-[10px] text-txt-muted flex items-center gap-1 justify-end uppercase tracking-wide">
                    <span>Lvl {user.stats.level}</span>
                    <span className="text-border-custom">/</span>
                    <span className="text-neon-accent font-bold">{user.stats.elo} ELO</span>
                  </div>
                </div>
                <div className="h-9 w-9 rounded-full bg-gradient-to-br from-neon-accent to-neon-dim p-[1.5px] flex-shrink-0">
                  <div className="h-full w-full rounded-full bg-bg-main overflow-hidden flex items-center justify-center">
                    {user.avatarUrl ? (
                      <img src={user.avatarUrl} alt={user.nickname} className="h-full w-full object-cover" />
                    ) : (
                      <span className="text-xs font-black text-txt-main">{user.nickname.charAt(0).toUpperCase()}</span>
                    )}
                  </div>
                </div>
              </div>
            )}

            {/* Theme Toggle */}
            <button
              onClick={toggleTheme}
              className="p-2.5 text-txt-muted hover:text-neon-accent border border-transparent hover:border-border-custom focus:outline-none rounded-sm transition-colors"
              title={theme === 'dark' ? 'Yorug\' rejim' : 'Qorong\'i rejim'}
            >
              {theme === 'dark' ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>

            {/* Logout */}
            <button
              onClick={handleLogout}
              className="p-2.5 text-txt-muted hover:text-error border border-transparent hover:border-error/30 focus:outline-none rounded-sm transition-colors"
              title="Chiqish"
            >
              <LogOut className="h-4 w-4" />
            </button>
          </div>

          {/* Mobile menu button */}
          <div className="flex items-center lg:hidden gap-3">
            {!isOnline && <WifiOff className="h-4 w-4 text-error animate-bounce" />}

            <button
              onClick={toggleTheme}
              className="p-2 text-txt-muted hover:text-txt-main focus:outline-none rounded-sm"
            >
              {theme === 'dark' ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>

            <button
              onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
              className="p-2 text-txt-muted hover:text-txt-main focus:outline-none rounded-sm hover:bg-txt-muted/5"
            >
              {mobileMenuOpen ? <X className="h-6 w-6" /> : <Menu className="h-6 w-6" />}
            </button>
          </div>

        </div>
      </div>

      {/* Mobile Menu */}
      {mobileMenuOpen && (
        <div className="lg:hidden bg-bg-surface border-t border-border-custom px-3 pt-3 pb-5 space-y-1.5">
          {navItems.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              onClick={() => setMobileMenuOpen(false)}
              className={({ isActive }) =>
                `px-4 py-3 text-sm font-display font-semibold uppercase tracking-wider flex items-center gap-3 transition-colors rounded-sm ${
                  isActive
                    ? 'bg-neon-accent/10 text-neon-accent'
                    : 'text-txt-muted hover:bg-txt-muted/5'
                }`
              }
            >
              <item.icon className="h-4 w-4" />
              <span>{item.label}</span>
              {item.badge && (
                <span className="ml-auto px-1.5 py-0.5 text-[9px] font-bold bg-error text-txt-main rounded-sm animate-pulse">
                  {item.badge}
                </span>
              )}
            </NavLink>
          ))}

          <div className="border-t border-border-custom my-3 pt-3 px-4">
            {user && (
              <div className="flex items-center gap-3 mb-4">
                {user.avatarUrl ? (
                  <img
                    src={user.avatarUrl}
                    alt={user.nickname}
                    className="h-10 w-10 rounded-full border border-border-custom object-cover bg-bg-main"
                  />
                ) : (
                  <div className="h-10 w-10 rounded-full border border-border-custom bg-bg-main flex items-center justify-center">
                    <span className="text-sm font-black text-txt-main">{user.nickname.charAt(0).toUpperCase()}</span>
                  </div>
                )}
                <div>
                  <div className="text-sm font-bold text-txt-main font-sans">{user.nickname}</div>
                  <div className="text-xs text-neon-accent font-mono">{user.stats.elo} ELO • {user.stats.rankName}</div>
                </div>
              </div>
            )}

            <button
              onClick={() => {
                setMobileMenuOpen(false);
                handleLogout();
              }}
              className="w-full px-4 py-3 text-sm font-display font-semibold uppercase tracking-wider text-error hover:bg-error/5 flex items-center gap-3 rounded-sm"
            >
              <LogOut className="h-4 w-4" />
              <span>Chiqish</span>
            </button>
          </div>
        </div>
      )}
    </nav>
  );
};
export default Navbar;
