/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */

import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { useTheme } from '../context/ThemeContext';
import { Logo } from '../components/Logo';
import {
  Lock,
  Mail,
  ShieldAlert,
  ArrowRight,
  Eye,
  EyeOff,
  UserRound,
} from 'lucide-react';

const styleOverride = `
  @keyframes float-slow-minimal {
    0% { transform: translate(0px, 0px) scale(1); }
    50% { transform: translate(12px, -8px) scale(1.02); }
    100% { transform: translate(0px, 0px) scale(1); }
  }
`;

export const AuthPage: React.FC = () => {
  const { login, register, isAuthenticated } = useAuth();
  const { addToast } = useToast();
  const { theme } = useTheme();
  const navigate = useNavigate();

  const [isLogin, setIsLogin] = useState<boolean>(true);
  const [loading, setLoading] = useState<boolean>(false);
  const [showPassword, setShowPassword] = useState<boolean>(false);

  // Login form fields
  const [loginNickname, setLoginNickname] = useState<string>('');
  const [password, setPassword] = useState<string>('');

  // Register form fields
  const [regNickname, setRegNickname] = useState<string>('');
  const [regEmail, setRegEmail] = useState<string>('');
  const [regPassword, setRegPassword] = useState<string>('');
  const [regPasswordConfirm, setRegPasswordConfirm] = useState<string>('');

  const isDark = theme === 'dark';

  // If already authenticated, redirect immediately
  useEffect(() => {
    if (isAuthenticated) {
      navigate('/');
    }
  }, [isAuthenticated, navigate]);

  // 1. Submit nickname/password login form
  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!loginNickname || !password) {
      addToast('Iltimos barcha maydonlarni to\'ldiring!', 'error');
      return;
    }

    setLoading(true);
    try {
      await login(loginNickname, password);
      addToast('Xush kelibsiz! Tizimga muvaffaqiyatli kirdingiz.', 'success');
      navigate('/');
    } catch (err: any) {
      addToast(err.message || 'Xatolik yuz berdi. Qayta urinib ko\'ring.', 'error');
    } finally {
      setLoading(false);
    }
  };

  // 2. Submit nickname/email/password registration form
  const handleRegisterSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!regNickname || !regEmail || !regPassword) {
      addToast("Iltimos barcha maydonlarni to'ldiring!", 'error');
      return;
    }
    if (regPassword !== regPasswordConfirm) {
      addToast('Parollar mos kelmadi!', 'error');
      return;
    }
    if (!/^[A-Za-z0-9_]{3,20}$/.test(regNickname)) {
      addToast(
        "Nickname 3-20 belgidan iborat bo'lishi va faqat lotin harflari, raqam va pastki chiziqdan tashkil topishi kerak.",
        'error'
      );
      return;
    }

    setLoading(true);
    try {
      await register(regEmail, regPassword, regNickname);
      addToast("Ro'yxatdan muvaffaqiyatli o'tdingiz! Xush kelibsiz, Syvantra.", 'success');
      navigate('/');
    } catch (err: any) {
      addToast(err.message || "Ro'yxatdan o'tishda xatolik yuz berdi.", 'error');
    } finally {
      setLoading(false);
    }
  };



  return (
    <div className="min-h-screen bg-bg-main flex items-center justify-center p-4 relative overflow-hidden transition-colors duration-200">
      <style>{styleOverride}</style>
      
      {/* 1.A) Single Minimalist Background Blur Glowing Cyan/Tiffany Orb */}
      <div 
        className="absolute top-[-10%] right-[-10%] w-[650px] h-[650px] bg-neon-accent rounded-full blur-[150px] pointer-events-none transition-opacity duration-500"
        style={{
          opacity: isDark ? 0.09 : 0.045,
          animation: 'float-slow-minimal 35s ease-in-out infinite'
        }}
      ></div>
      
      {/* Outer framing container */}
      <div className="max-w-md w-full relative z-10">
        {/* Core container card */}
        <div className="bg-bg-card/90 border border-border-custom p-8 shadow-[0_0_30px_rgba(0,255,252,0.04)] backdrop-blur-md angled-both">
          
          {/* Brand header */}
          <div className="flex flex-col items-center mb-8">
            <Logo size={56} showText={true} />
            <p className="text-xs font-mono uppercase text-txt-muted mt-2 tracking-widest text-center">
              PRO ESPORTS MATCHMAKING PLATFORM
            </p>
          </div>

          {/* Toggle Tab header: Login vs Register with Telegram */}
          <div className="grid grid-cols-2 gap-2 p-1 bg-bg-main border border-border-custom mb-6 rounded-sm">
            <button
              onClick={() => {
                setIsLogin(true);
              }}
              className={`py-2 text-xs font-display font-semibold uppercase tracking-wider transition-all rounded-sm cursor-pointer ${
                isLogin
                  ? 'bg-neon-accent text-bg-main font-black'
                  : 'text-txt-muted hover:text-txt-main'
              }`}
            >
              KIRISH (LOGIN)
            </button>
            <button
              onClick={() => {
                setIsLogin(false);
              }}
              className={`py-2 text-xs font-display font-semibold uppercase tracking-wider transition-all rounded-sm cursor-pointer ${
                !isLogin
                  ? 'bg-neon-accent text-bg-main font-black'
                  : 'text-txt-muted hover:text-txt-main'
              }`}
            >
              RO'YXATDAN O'TISH
            </button>
          </div>

          {/* LOGIN FORM */}
          {isLogin ? (
            <form onSubmit={handleSubmit} className="space-y-4 font-sans">
              
              {/* Nickname field */}
              <div className="space-y-1">
                <label className="block text-[10px] font-mono text-txt-muted uppercase tracking-wider">
                  NICKNAME
                </label>
                <div className="relative">
                  <span className="absolute inset-y-0 left-0 flex items-center pl-3 text-txt-muted">
                    <UserRound className="h-4 w-4" />
                  </span>
                  <input
                    type="text"
                    required
                    placeholder="StormRanger"
                    value={loginNickname}
                    onChange={(e) => setLoginNickname(e.target.value)}
                    className="w-full bg-bg-main border border-border-custom focus:border-neon-accent focus:ring-1 focus:ring-neon-accent/30 py-2.5 pl-10 pr-4 text-sm text-txt-main placeholder-txt-muted/50 focus:outline-none transition-colors rounded-sm font-mono"
                  />
                </div>
              </div>

              {/* Password field */}
              <div className="space-y-1">
                <div className="flex justify-between items-center">
                  <label className="block text-[10px] font-mono text-txt-muted uppercase tracking-wider">
                    PAROL / MAXFIY KALIT
                  </label>
                  <span 
                    onClick={() => addToast('Siz soxta rejimdasiz! Har qanday parol bilan kirishingiz mumkin.', 'info')} 
                    className="text-[10px] font-mono text-neon-accent hover:underline cursor-pointer"
                  >
                    Parolni unutdingizmi?
                  </span>
                </div>
                <div className="relative">
                  <span className="absolute inset-y-0 left-0 flex items-center pl-3 text-txt-muted">
                    <Lock className="h-4 w-4" />
                  </span>
                  <input
                    type={showPassword ? 'text' : 'password'}
                    required
                    placeholder="••••••••"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    className="w-full bg-bg-main border border-border-custom focus:border-neon-accent focus:ring-1 focus:ring-neon-accent/30 py-2.5 pl-10 pr-10 text-sm text-txt-main placeholder-txt-muted/50 focus:outline-none transition-colors rounded-sm font-mono"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword(!showPassword)}
                    className="absolute inset-y-0 right-0 flex items-center pr-3 text-txt-muted hover:text-txt-main focus:outline-none"
                  >
                    {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                  </button>
                </div>
              </div>

              {/* Submit CTA */}
              <button
                type="submit"
                disabled={loading}
                className="w-full mt-6 py-3 px-4 bg-neon-accent hover:bg-neon-accent/90 disabled:bg-neon-dim disabled:opacity-50 text-bg-main font-display font-black uppercase tracking-wider transition-all flex items-center justify-center gap-2 cursor-pointer shadow-[0_0_15px_rgba(0,255,252,0.2)] hover:scale-[1.01] active:scale-[0.99]"
              >
                {loading ? (
                  <span>Yuklanmoqda...</span>
                ) : (
                  <>
                    <span>PLATFORMAGA KIRISH</span>
                    <ArrowRight className="h-4 w-4" />
                  </>
                )}
              </button>
            </form>
          ) : (
            /* REGISTRATION FORM */
            <form onSubmit={handleRegisterSubmit} className="space-y-4 font-sans">

              {/* Nickname field */}
              <div className="space-y-1">
                <label className="block text-[10px] font-mono text-txt-muted uppercase tracking-wider">
                  NICKNAME
                </label>
                <div className="relative">
                  <span className="absolute inset-y-0 left-0 flex items-center pl-3 text-txt-muted">
                    <UserRound className="h-4 w-4" />
                  </span>
                  <input
                    type="text"
                    required
                    minLength={3}
                    maxLength={20}
                    placeholder="StormRanger"
                    value={regNickname}
                    onChange={(e) => setRegNickname(e.target.value)}
                    className="w-full bg-bg-main border border-border-custom focus:border-neon-accent focus:ring-1 focus:ring-neon-accent/30 py-2.5 pl-10 pr-4 text-sm text-txt-main placeholder-txt-muted/50 focus:outline-none transition-colors rounded-sm font-mono"
                  />
                </div>
                <p className="text-[9px] font-mono text-txt-muted/70 uppercase pl-1">
                  3-20 belgi, faqat lotin harflari/raqam/pastki chiziq
                </p>
              </div>

              {/* Email field */}
              <div className="space-y-1">
                <label className="block text-[10px] font-mono text-txt-muted uppercase tracking-wider">
                  EMAIL MANZILI
                </label>
                <div className="relative">
                  <span className="absolute inset-y-0 left-0 flex items-center pl-3 text-txt-muted">
                    <Mail className="h-4 w-4" />
                  </span>
                  <input
                    type="email"
                    required
                    placeholder="name@domain.com"
                    value={regEmail}
                    onChange={(e) => setRegEmail(e.target.value)}
                    className="w-full bg-bg-main border border-border-custom focus:border-neon-accent focus:ring-1 focus:ring-neon-accent/30 py-2.5 pl-10 pr-4 text-sm text-txt-main placeholder-txt-muted/50 focus:outline-none transition-colors rounded-sm font-mono"
                  />
                </div>
              </div>

              {/* Password field */}
              <div className="space-y-1">
                <label className="block text-[10px] font-mono text-txt-muted uppercase tracking-wider">
                  PAROL
                </label>
                <div className="relative">
                  <span className="absolute inset-y-0 left-0 flex items-center pl-3 text-txt-muted">
                    <Lock className="h-4 w-4" />
                  </span>
                  <input
                    type={showPassword ? 'text' : 'password'}
                    required
                    minLength={8}
                    placeholder="••••••••"
                    value={regPassword}
                    onChange={(e) => setRegPassword(e.target.value)}
                    className="w-full bg-bg-main border border-border-custom focus:border-neon-accent focus:ring-1 focus:ring-neon-accent/30 py-2.5 pl-10 pr-10 text-sm text-txt-main placeholder-txt-muted/50 focus:outline-none transition-colors rounded-sm font-mono"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword(!showPassword)}
                    className="absolute inset-y-0 right-0 flex items-center pr-3 text-txt-muted hover:text-txt-main focus:outline-none"
                  >
                    {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                  </button>
                </div>
              </div>

              {/* Confirm Password field */}
              <div className="space-y-1">
                <label className="block text-[10px] font-mono text-txt-muted uppercase tracking-wider">
                  PAROLNI TASDIQLANG
                </label>
                <div className="relative">
                  <span className="absolute inset-y-0 left-0 flex items-center pl-3 text-txt-muted">
                    <Lock className="h-4 w-4" />
                  </span>
                  <input
                    type={showPassword ? 'text' : 'password'}
                    required
                    placeholder="••••••••"
                    value={regPasswordConfirm}
                    onChange={(e) => setRegPasswordConfirm(e.target.value)}
                    className="w-full bg-bg-main border border-border-custom focus:border-neon-accent focus:ring-1 focus:ring-neon-accent/30 py-2.5 pl-10 pr-4 text-sm text-txt-main placeholder-txt-muted/50 focus:outline-none transition-colors rounded-sm font-mono"
                  />
                </div>
              </div>

              {/* Submit CTA */}
              <button
                type="submit"
                disabled={loading}
                className="w-full mt-6 py-3 px-4 bg-neon-accent hover:bg-neon-accent/90 disabled:bg-neon-dim disabled:opacity-50 text-bg-main font-display font-black uppercase tracking-wider transition-all flex items-center justify-center gap-2 cursor-pointer shadow-[0_0_15px_rgba(0,255,252,0.2)] hover:scale-[1.01] active:scale-[0.99]"
              >
                {loading ? (
                  <span>Yuklanmoqda...</span>
                ) : (
                  <>
                    <span>RO'YXATDAN O'TISH</span>
                    <ArrowRight className="h-4 w-4" />
                  </>
                )}
              </button>
            </form>
          )}

          {/* High tech security footprint */}
          <div className="mt-8 pt-6 border-t border-border-custom text-center">
            <div className="flex items-center justify-center gap-1.5 text-[9px] font-mono text-txt-muted uppercase tracking-widest">
              <ShieldAlert className="h-3.5 w-3.5 text-neon-accent" />
              <span>SYVANTRA SECURE GUARD FAOL • AES-256 SAKLANMOQDA</span>
            </div>
          </div>

        </div>
      </div>
    </div>
  );
};
export default AuthPage;
