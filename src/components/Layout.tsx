/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */

import React, { useState, useEffect } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { motion } from 'motion/react';
import { useAuth } from '../context/AuthContext';
import { useLanguage } from '../context/LanguageContext';
import { useQueue } from '../context/QueueContext';
import { getActiveSponsors } from '../api/client';
import { Sponsor } from '../types';
import { Navbar } from './Navbar';
import { Clock, ShieldAlert, Check, X, Flame, Smartphone } from 'lucide-react';

// Presentation-only beat shown right after a match is found, before the
// Accept/Decline panel — the real anti-cheat gate already ran server-side
// (apps.matchmaking.services.run_anticheat_gate) before match.found was
// ever sent, so this isn't a second check, just surfacing that one visibly
// instead of jumping straight to "ready" (FACEIT does the same).
const ANTICHEAT_STEP_MS = 550;

interface LayoutProps {
  children: React.ReactNode;
}

export const Layout: React.FC<LayoutProps> = ({ children }) => {
  const { user } = useAuth();
  const { t } = useLanguage();
  const {
    queue, 
    stopQueue, 
    matchFound, 
    matchAccepted, 
    matchAcceptedCount,
    acceptMatch,
    declineMatch,
    serverAddress,
  } = useQueue();

  const location = useLocation();
  const navigate = useNavigate();
  const [isMobile, setIsMobile] = useState(false);
  const [sponsors, setSponsors] = useState<Sponsor[]>([]);
  const [checkedSteps, setCheckedSteps] = useState(0);
  const [antiCheatDone, setAntiCheatDone] = useState(false);

  const anticheatSteps = [
    t('layout.anticheatStep1'),
    t('layout.anticheatStep2'),
    t('layout.anticheatStep3'),
  ];

  useEffect(() => {
    if (!matchFound) {
      setCheckedSteps(0);
      setAntiCheatDone(false);
      return;
    }
    const timers = anticheatSteps.map((_, idx) =>
      setTimeout(() => setCheckedSteps((c) => Math.max(c, idx + 1)), (idx + 1) * ANTICHEAT_STEP_MS)
    );
    const doneTimer = setTimeout(
      () => setAntiCheatDone(true),
      (anticheatSteps.length + 1) * ANTICHEAT_STEP_MS
    );
    return () => {
      timers.forEach(clearTimeout);
      clearTimeout(doneTimer);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [matchFound]);

  useEffect(() => {
    const checkMobile = () => {
      setIsMobile(window.innerWidth < 1024);
    };
    checkMobile();
    window.addEventListener('resize', checkMobile);
    return () => window.removeEventListener('resize', checkMobile);
  }, []);

  useEffect(() => {
    getActiveSponsors().then(setSponsors).catch(() => {});
  }, []);

  const restrictedOnMobile = ['/queue', '/clans', '/tournaments'].includes(location.pathname);

  const formatTime = (secs: number) => {
    const mins = Math.floor(secs / 60);
    const remaining = secs % 60;
    return `${mins.toString().padStart(2, '0')}:${remaining.toString().padStart(2, '0')}`;
  };

  return (
    <div className="min-h-screen bg-bg-main text-txt-main flex flex-col lg:flex-row relative transition-colors duration-200 lg:p-4 lg:gap-0">

      {/* Left sidebar (desktop) / top strip + bottom tab bar (mobile) */}
      <Navbar />

      {/* Content column: main content area + footer, sitting beside the sidebar on desktop */}
      <div className="flex-1 min-w-0 flex flex-col">

      {/* Main Content Area */}
      <main className="flex-1 min-w-0 w-full max-w-5xl mx-auto px-4 sm:px-6 py-2 lg:py-0 pb-24 lg:pb-6">
        {isMobile && restrictedOnMobile ? (
          <div className="max-w-md mx-auto my-12 bg-bg-card border border-border-custom p-8 text-center rounded-2xl space-y-6 shadow-[0_0_30px_rgba(139,92,246,0.03)]">
            <div className="w-20 h-20 bg-neon-accent/5 border border-neon-accent/20 rounded-full flex items-center justify-center mx-auto text-neon-accent relative">
              <Smartphone className="h-10 w-10 text-neon-accent/60" />
              <div className="absolute top-1 right-1 w-6 h-6 bg-error border border-bg-main rounded-full flex items-center justify-center text-txt-main">
                <X className="h-3.5 w-3.5 font-bold" />
              </div>
            </div>
            
            <div className="space-y-2">
              <h2 className="text-sm font-display font-black uppercase tracking-wider text-txt-main">
                {t('layout.desktopOnlyTitle')}
              </h2>
              <p className="text-xs text-txt-muted font-sans leading-relaxed">
                {t('layout.desktopOnlyBody')}
              </p>
            </div>

            <div className="pt-2">
              <button
                onClick={() => navigate('/')}
                className="w-full py-2.5 bg-neon-accent hover:bg-neon-accent/90 text-bg-main font-display font-black uppercase tracking-wider text-xs transition-all hover:scale-[1.01] active:scale-[0.99] cursor-pointer"
              >
                {t('layout.backToProfile')}
              </button>
            </div>
          </div>
        ) : (
          children
        )}
      </main>

      {/* Global Bottom HUD: Active Matchmaking Queue Tracker */}
      {queue.isActive && !matchFound && (
        <div className="fixed bottom-4 left-4 right-4 md:left-auto md:right-4 md:w-80 z-40 bg-bg-surface border border-neon-accent/30 p-3 shadow-[0_0_15px_rgba(139,92,246,0.15)] rounded-2xl animate-bounce">
          <div className="flex items-center justify-between gap-3">
            <div className="flex items-center gap-2">
              <span className="relative flex h-2 w-2">
                <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-error opacity-75"></span>
                <span className="relative inline-flex rounded-full h-2 w-2 bg-error"></span>
              </span>
              <div>
                <div className="text-[10px] font-mono text-txt-muted uppercase tracking-wider">{t('layout.queueSearching')}</div>
                <div className="text-xs font-display font-bold uppercase text-txt-main truncate max-w-[140px]">
                  {queue.selectedGameMode}
                </div>
              </div>
            </div>

            <div className="flex items-center gap-3">
              <div className="text-right">
                <div className="text-[10px] font-mono text-txt-muted uppercase tracking-wider">{t('layout.time')}</div>
                <div className="text-sm font-mono font-bold text-neon-accent flex items-center gap-1">
                  <Clock className="h-3 w-3 inline" />
                  <span>{formatTime(queue.timeElapsed)}</span>
                </div>
              </div>

              <button
                onClick={stopQueue}
                className="px-2.5 py-1 text-[10px] font-display uppercase tracking-widest font-black text-error hover:bg-error/10 border border-error/30 transition-colors rounded-sm"
              >
                {t('layout.cancel')}
              </button>
            </div>
          </div>
          {/* Subtle moving scanline in matchmaking state */}
          <div className="w-full bg-txt-muted/10 h-0.5 mt-2 rounded-full overflow-hidden">
            <div 
              className="bg-neon-accent h-full animate-pulse" 
              style={{ width: `${Math.min(100, (queue.timeElapsed / queue.estimatedTime) * 100)}%` }}
            ></div>
          </div>
        </div>
      )}

      {/* Global Interactive Modal: Match Found Overlay! (FACEIT/ESL STYLE) */}
      {matchFound && !antiCheatDone && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-bg-main/90 backdrop-blur-md p-4">
          <div className="bg-bg-card border-2 border-neon-accent p-6 md:p-8 max-w-md w-full shadow-[0_0_40px_rgba(139,92,246,0.4)] rounded-2xl text-center relative overflow-hidden">
            <div className="absolute top-0 left-0 right-0 h-1 bg-gradient-to-r from-neon-dim via-neon-accent to-neon-dim"></div>

            <div className="flex justify-center mb-4">
              <div className="p-3 bg-neon-accent/10 border border-neon-accent rounded-full">
                <ShieldAlert className="h-10 w-10 text-neon-accent animate-pulse" />
              </div>
            </div>
            <h2 className="text-xl md:text-2xl font-display font-black uppercase tracking-wider mb-6 text-txt-main">
              {t('layout.anticheatTitle')}
            </h2>

            <div className="space-y-3 text-left max-w-xs mx-auto">
              {anticheatSteps.map((step, idx) => {
                const done = checkedSteps > idx;
                return (
                  <motion.div
                    key={step}
                    initial={{ opacity: 0, x: -8 }}
                    animate={{ opacity: 1, x: 0 }}
                    transition={{ delay: idx * 0.1 }}
                    className="flex items-center gap-3"
                  >
                    <span
                      className={`flex-shrink-0 h-6 w-6 rounded-full flex items-center justify-center border transition-colors ${
                        done ? 'bg-ok/15 border-ok text-ok' : 'border-border-custom text-txt-muted'
                      }`}
                    >
                      {done ? (
                        <Check className="h-3.5 w-3.5" />
                      ) : (
                        <span className="h-2 w-2 rounded-full bg-neon-accent animate-pulse" />
                      )}
                    </span>
                    <span className={`text-xs font-mono uppercase tracking-wider ${done ? 'text-txt-main' : 'text-txt-muted'}`}>
                      {step}
                    </span>
                  </motion.div>
                );
              })}
            </div>
          </div>
        </div>
      )}

      {matchFound && antiCheatDone && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-bg-main/90 backdrop-blur-md p-4">
          <div className="bg-bg-card border-2 border-neon-accent p-6 md:p-8 max-w-md w-full shadow-[0_0_40px_rgba(139,92,246,0.4)] rounded-2xl text-center relative overflow-hidden">

            {/* Glowing accent border line */}
            <div className="absolute top-0 left-0 right-0 h-1 bg-gradient-to-r from-neon-dim via-neon-accent to-neon-dim"></div>

            {/* Holographic icon */}
            <div className="flex justify-center mb-4">
              <div className="p-3 bg-neon-accent/10 border border-neon-accent rounded-full animate-pulse">
                <Flame className="h-10 w-10 text-neon-accent" />
              </div>
            </div>

            <h2 className="text-2xl md:text-3xl font-display font-black uppercase tracking-wider mb-1 text-txt-main">
              {t('layout.matchReady')}
            </h2>
            <p className="text-xs font-mono text-neon-accent mb-6 uppercase tracking-widest">
              {queue.selectedGameMode} • {queue.region}
            </p>

            {/* Players accepted status bar (e.g. 7 / 10 accepted) */}
            <div className="bg-bg-main border border-border-custom p-4 mb-6">
              <div className="flex justify-between items-center text-xs font-mono text-txt-muted uppercase tracking-wider mb-2">
                <span>{t('layout.playersReady')}</span>
                <span className="font-bold text-txt-main">{matchAcceptedCount} / 10</span>
              </div>
              
              {/* Dot indicators */}
              <div className="grid grid-cols-10 gap-1.5">
                {Array.from({ length: 10 }).map((_, idx) => {
                  const isAccepted = idx < matchAcceptedCount;
                  return (
                    <div
                      key={idx}
                      className={`h-2.5 border transition-all duration-300 ${
                        isAccepted 
                          ? 'bg-ok border-ok shadow-[0_0_6px_rgba(59,255,160,0.4)]' 
                          : 'bg-bg-card border-border-custom'
                      }`}
                    ></div>
                  );
                })}
              </div>
            </div>

            {/* Accept or Decline buttons */}
            {!matchAccepted ? (
              <div className="flex flex-col sm:flex-row gap-3">
                <button
                  onClick={acceptMatch}
                  className="flex-1 py-3 px-6 bg-ok text-bg-main font-display font-black uppercase tracking-wider hover:bg-ok/90 transition-all shadow-[0_0_15px_rgba(59,255,160,0.3)] hover:scale-[1.02] active:scale-[0.98] cursor-pointer"
                >
                  {t('layout.accept')}
                </button>
                <button
                  onClick={declineMatch}
                  className="py-3 px-6 bg-transparent border border-error/50 text-error font-display font-bold uppercase tracking-wider hover:bg-error/10 transition-all rounded-sm cursor-pointer"
                >
                  {t('layout.decline')}
                </button>
              </div>
            ) : (
              <div className="py-4 border border-ok/30 bg-ok/5 text-ok font-display font-bold uppercase tracking-widest animate-pulse flex flex-col items-center justify-center gap-2">
                <div className="flex items-center gap-2">
                  <Check className="h-5 w-5 animate-bounce" />
                  <span>{t('layout.waitingForOthers')} ({matchAcceptedCount}/10)...</span>
                </div>
                {serverAddress && (
                  <span className="text-[10px] font-mono normal-case tracking-normal text-txt-muted">
                    steam://run/730//+connect {serverAddress}
                  </span>
                )}
              </div>
            )}

            {/* High-tech warning text */}
            <p className="text-[10px] font-mono text-txt-muted mt-5 uppercase">
              {t('layout.acceptWarning')}
            </p>
          </div>
        </div>
      )}

      {/* Global subtle decorative footer */}
      <footer className="border-t border-border-custom bg-bg-card/30 py-4 mt-auto">
        {sponsors.length > 0 && (
          <div className="max-w-7xl mx-auto px-4 pb-4 mb-4 border-b border-border-custom flex flex-wrap items-center justify-center gap-x-8 gap-y-3">
            {sponsors.map((sponsor) => (
              <a
                key={sponsor.id}
                href={sponsor.websiteUrl || undefined}
                target="_blank"
                rel="noopener noreferrer"
                className="flex items-center gap-2 opacity-70 hover:opacity-100 transition-opacity"
                title={sponsor.name}
              >
                <img src={sponsor.logo} alt={sponsor.name} className="h-6 object-contain" />
              </a>
            ))}
          </div>
        )}
        <div className="max-w-7xl mx-auto px-4 text-center font-mono text-[10px] text-txt-muted uppercase tracking-wider flex flex-col md:flex-row justify-center md:justify-end items-center gap-2">
          <span className="flex items-center gap-2">
            <span>{t('layout.status')} <span className="text-ok font-bold">{t('common.online')}</span></span>
            <span>•</span>
            <span>{t('layout.ping')} <span className="text-neon-accent font-bold">12 MS</span></span>
          </span>
        </div>
      </footer>
      </div>
    </div>
  );
};
export default Layout;
