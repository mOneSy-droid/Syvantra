/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */

import React, { useState } from 'react';
import { useQueue } from '../context/QueueContext';
import { useToast } from '../context/ToastContext';
import { useLanguage } from '../context/LanguageContext';
import { Flame, Clock, Radio, Shield, Globe, Users, Play, Square, Settings, Wifi } from 'lucide-react';

export const QueuePage: React.FC = () => {
  const { queue, startQueue, stopQueue, matchFound } = useQueue();
  const { isOnline } = useToast();
  const { t } = useLanguage();

  const [selectedMode, setSelectedMode] = useState<string>('5v5 Competitive');

  const gameModes = [
    { id: '5v5 Competitive', title: t('queue.mode5v5Title'), desc: t('queue.mode5v5Desc'), icon: Shield, minElo: 1000 },
    { id: '1v1 Arena', title: t('queue.mode1v1Title'), desc: t('queue.mode1v1Desc'), icon: Flame, minElo: 0 },
    { id: '2v2 Wingman', title: t('queue.mode2v2Title'), desc: t('queue.mode2v2Desc'), icon: Users, minElo: 800 },
  ];

  const handleStartQueue = () => {
    if (!isOnline) {
      return;
    }
    startQueue(selectedMode);
  };

  const formatTime = (secs: number) => {
    const mins = Math.floor(secs / 60);
    const remaining = secs % 60;
    return `${mins.toString().padStart(2, '0')}:${remaining.toString().padStart(2, '0')}`;
  };

  return (
    <div className="space-y-6">

      {/* Page Title */}
      <div className="border-b border-border-custom pb-4">
        <h1 className="text-2xl md:text-3xl font-display font-black uppercase tracking-wider text-txt-main">
          {t('queue.hubTitle')}
        </h1>
        <p className="text-xs font-mono text-txt-muted uppercase tracking-widest">
          {t('queue.hubSubtitle')}
        </p>
      </div>

      {/* Main Grid: Select Mode & Active queue radar */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">

        {/* Left column: Select Game Mode (takes 2 cols) */}
        <div className="lg:col-span-2 space-y-4">
          <h2 className="text-sm font-mono text-txt-muted uppercase tracking-wider">{t('queue.selectMode')}</h2>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {gameModes.map((mode) => {
              const Icon = mode.icon;
              const isSelected = selectedMode === mode.id;
              return (
                <div
                  key={mode.id}
                  onClick={() => !queue.isActive && setSelectedMode(mode.id)}
                  className={`p-5 bg-bg-card border cursor-pointer transition-all flex flex-col justify-between h-48 angled-top-right ${
                    isSelected
                      ? 'border-neon-accent bg-neon-accent/5 shadow-[0_0_15px_rgba(255,106,26,0.1)]'
                      : 'border-border-custom hover:border-txt-muted/30'
                  } ${queue.isActive ? 'opacity-50 cursor-not-allowed' : ''}`}
                >
                  <div className="space-y-2">
                    <div className="flex items-center justify-between">
                      <Icon className={`h-6 w-6 ${isSelected ? 'text-neon-accent' : 'text-txt-muted'}`} />
                      {isSelected && (
                        <span className="h-2 w-2 rounded-full bg-neon-accent animate-ping"></span>
                      )}
                    </div>
                    <h3 className="text-sm font-display font-black uppercase tracking-wider text-txt-main">
                      {mode.title}
                    </h3>
                    <p className="text-[11px] text-txt-muted leading-relaxed font-sans">
                      {mode.desc}
                    </p>
                  </div>

                  <div className="flex justify-between items-center text-[9px] font-mono text-txt-muted border-t border-border-custom pt-2 mt-2">
                    <span>{t('queue.minElo')} {mode.minElo}</span>
                    <span className="text-neon-accent font-bold">{t('queue.readyToLaunch')}</span>
                  </div>
                </div>
              );
            })}
          </div>

          {/* Radar & High-tech specifications details */}
          <div className="bg-bg-card border border-border-custom p-5 angled-top-right space-y-4">
            <h3 className="text-xs font-mono text-txt-muted uppercase tracking-widest">{t('queue.techParams')}</h3>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 text-center font-mono">
              <div className="bg-bg-main/50 p-3 border border-border-custom rounded-sm">
                <div className="text-[9px] text-txt-muted uppercase">{t('queue.pingLabel')}</div>
                <div className="text-sm font-bold text-ok mt-1">12 ms</div>
              </div>
              <div className="bg-bg-main/50 p-3 border border-border-custom rounded-sm">
                <div className="text-[9px] text-txt-muted uppercase">{t('queue.serverStatus')}</div>
                <div className="text-sm font-bold text-ok mt-1">{t('queue.allOnline')}</div>
              </div>
              <div className="bg-bg-main/50 p-3 border border-border-custom rounded-sm">
                <div className="text-[9px] text-txt-muted uppercase">{t('queue.tickrate')}</div>
                <div className="text-sm font-bold text-neon-accent mt-1">128 Hz</div>
              </div>
              <div className="bg-bg-main/50 p-3 border border-border-custom rounded-sm">
                <div className="text-[9px] text-txt-muted uppercase">{t('queue.anticheat')}</div>
                <div className="text-sm font-bold text-neon-accent mt-1">{t('queue.active')}</div>
              </div>
            </div>
          </div>
        </div>

        {/* Right column: HUD control terminal (takes 1 col) */}
        <div className="bg-bg-card border border-border-custom p-5 angled-top-right flex flex-col justify-between min-h-[380px] relative overflow-hidden">

          {/* Scanning line for high-tech aesthetic */}
          {queue.isActive && (
            <div className="absolute inset-x-0 h-0.5 bg-neon-accent/30 opacity-40 top-0 animate-pulse pointer-events-none" style={{
              animation: 'spin 4s linear infinite',
              boxShadow: '0 0 10px var(--color-accent)'
            }}></div>
          )}

          <div className="space-y-6">
            <div className="flex items-center justify-between border-b border-border-custom pb-3">
              <div className="flex items-center gap-1.5">
                <Radio className={`h-4.5 w-4.5 ${queue.isActive ? 'text-error animate-pulse' : 'text-neon-accent'}`} />
                <h2 className="text-sm font-display font-black uppercase tracking-wider text-txt-main">
                  {t('queue.radarTerminal')}
                </h2>
              </div>
              <span className="flex items-center gap-1 text-[9px] font-mono text-txt-muted uppercase">
                <Wifi className="h-3 w-3 text-ok" /> {t('queue.online')}
              </span>
            </div>

            {queue.isActive ? (
              <div className="text-center py-6 space-y-4 font-mono">
                {/* Searching radar animation */}
                <div className="relative h-28 w-28 mx-auto flex items-center justify-center border-2 border-dashed border-error/30 rounded-full animate-spin">
                  <div className="h-20 w-20 border-2 border-dotted border-error/50 rounded-full animate-ping"></div>
                  <div className="absolute h-3 w-3 bg-error rounded-full top-2 left-6"></div>
                </div>

                <div className="space-y-1">
                  <div className="text-[10px] text-error uppercase font-bold tracking-widest animate-pulse">
                    {t('queue.searching')}
                  </div>
                  <div className="text-2xl font-black text-txt-main">
                    {formatTime(queue.timeElapsed)}
                  </div>
                  <div className="text-[9px] text-txt-muted uppercase">
                    {t('queue.estimatedWait')} {formatTime(queue.estimatedTime)}
                  </div>
                </div>

                <div className="p-3 bg-bg-main/50 border border-border-custom rounded-sm text-left text-[11px] space-y-1.5 text-txt-muted">
                  <div className="flex justify-between">
                    <span>{t('queue.mode')}</span>
                    <span className="text-txt-main font-bold">{queue.selectedGameMode}</span>
                  </div>
                  <div className="flex justify-between">
                    <span>{t('queue.region')}</span>
                    <span className="text-txt-main">{queue.region}</span>
                  </div>
                  <div className="flex justify-between">
                    <span>{t('queue.activePlayers')}</span>
                    <span className="text-neon-accent">{queue.playersInQueue}</span>
                  </div>
                </div>
              </div>
            ) : (
              <div className="text-center py-10 space-y-3 font-mono text-txt-muted">
                <div className="h-20 w-20 mx-auto border border-border-custom rounded-full flex items-center justify-center bg-bg-main/50">
                  <Play className="h-8 w-8 text-txt-muted" />
                </div>
                <div className="text-xs uppercase">
                  {t('queue.inactive')}
                </div>
                <p className="text-[10px] text-txt-muted/70 leading-relaxed max-w-[220px] mx-auto uppercase">
                  {t('queue.eloHint')}
                </p>
              </div>
            )}
          </div>

          <div className="pt-4 border-t border-border-custom">
            {!isOnline ? (
              <button
                disabled
                className="w-full py-3 bg-txt-muted/10 border border-border-custom text-txt-muted font-display font-black uppercase tracking-wider text-center rounded-sm cursor-not-allowed"
              >
                {t('queue.noInternet')}
              </button>
            ) : queue.isActive ? (
              <button
                onClick={stopQueue}
                className="w-full py-3 bg-transparent border border-error hover:bg-error/10 text-error font-display font-black uppercase tracking-wider text-center rounded-sm transition-all flex items-center justify-center gap-1.5 cursor-pointer shadow-[0_0_12px_rgba(255,59,78,0.1)] active:scale-[0.98]"
              >
                <Square className="h-4 w-4" /> {t('queue.cancelQueue')}
              </button>
            ) : (
              <button
                onClick={handleStartQueue}
                style={{ background: 'var(--gradient-accent)' }}
                className="w-full py-3 text-black font-display font-black uppercase tracking-wider text-center angled-top-right transition-all flex items-center justify-center gap-1.5 cursor-pointer shadow-[0_0_20px_rgba(255,106,26,0.3)] hover:scale-[1.01] active:scale-[0.99]"
              >
                <Play className="h-4 w-4" /> {t('queue.joinQueue')}
              </button>
            )}
          </div>

        </div>

      </div>

    </div>
  );
};
export default QueuePage;
