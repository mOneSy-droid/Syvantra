/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */

import React, { useEffect, useState } from 'react';
import { useToast } from '../context/ToastContext';
import { useLanguage } from '../context/LanguageContext';
import { getTournaments, registerForTournament } from '../api/client';
import { Tournament } from '../types';
import { Skeleton } from '../components/Skeleton';
import { Trophy, Calendar, Users, Award, ShieldAlert, CheckCircle2 } from 'lucide-react';

export const TournamentsPage: React.FC = () => {
  const { addToast } = useToast();
  const { t } = useLanguage();
  const [tournaments, setTournaments] = useState<Tournament[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [registeringId, setRegisteringId] = useState<string | null>(null);

  useEffect(() => {
    const fetchTournaments = async () => {
      try {
        const data = await getTournaments();
        setTournaments(data);
      } catch (err: any) {
        addToast(err.message || t('tournaments.loadError'), 'error');
      } finally {
        setLoading(false);
      }
    };
    fetchTournaments();
  }, [addToast]);

  const handleRegister = async (tournament: Tournament) => {
    setRegisteringId(tournament.id);
    try {
      await registerForTournament(tournament.id);
      addToast(`"${tournament.title}" ${t('tournaments.registerSuccess')}`, 'success');
      setTournaments((prev) =>
        prev.map((item) => (item.id === tournament.id ? { ...item, teamsCount: item.teamsCount + 1 } : item))
      );
    } catch (err: any) {
      addToast(err.message || t('tournaments.registerError'), 'error');
    } finally {
      setRegisteringId(null);
    }
  };

  return (
    <div className="space-y-6">
      
      {/* Title */}
      <div className="border-b border-border-custom pb-4">
        <h1 className="text-2xl md:text-3xl font-display font-black uppercase tracking-wider text-txt-main">
          {t('tournaments.title')}
        </h1>
        <p className="text-xs font-mono text-txt-muted uppercase tracking-widest">
          {t('tournaments.subtitle')}
        </p>
      </div>

      {/* Grid */}
      {loading ? (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <Skeleton type="card" count={4} />
        </div>
      ) : tournaments.length === 0 ? (
        <div className="bg-bg-card border border-border-custom p-12 text-center angled-both max-w-md mx-auto space-y-4">
          <div className="w-16 h-16 bg-neon-accent/5 border border-neon-accent/20 rounded-full flex items-center justify-center mx-auto text-neon-accent animate-pulse">
            <Trophy className="h-8 w-8" />
          </div>
          <div className="space-y-1">
            <h3 className="text-base font-display font-black uppercase tracking-wider text-txt-main">{t('tournaments.noneYet')}</h3>
            <p className="text-xs text-txt-muted font-sans leading-relaxed">
              {t('tournaments.noneYetHint')}
            </p>
          </div>
        </div>
      ) : (
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {tournaments.map((tour) => {
          const progress = (tour.teamsCount / tour.maxTeams) * 100;
          return (
            <div
              key={tour.id}
              className="relative bg-bg-card border border-border-custom p-6 pt-7 angled-top-right flex flex-col justify-between neon-glow hover:border-neon-accent/40 hover:scale-[1.015] hover:shadow-[0_0_15px_rgba(255,106,26,0.08)] transition-all duration-200 overflow-hidden"
            >
              {/* Top gradient accent bar */}
              <div className="absolute top-0 left-0 right-0 h-1" style={{ background: 'var(--gradient-accent)' }}></div>

              <div className="space-y-4">
                {/* Status Indicator */}
                <div className="flex justify-between items-center">
                  <span className="text-[10px] font-mono text-txt-muted uppercase tracking-widest">{tour.game}</span>
                  <span className={`px-2 py-0.5 text-[9px] font-mono uppercase font-black tracking-widest rounded-sm ${
                    tour.status === 'Open'
                      ? 'bg-ok/10 text-ok border border-ok/20'
                      : tour.status === 'Live'
                      ? 'bg-error/15 text-error border border-error/20 animate-pulse'
                      : 'bg-txt-muted/10 text-txt-muted border border-border-custom'
                  }`}>
                    {tour.status === 'Open' ? t('tournaments.statusOpen') : tour.status === 'Live' ? t('tournaments.statusLive') : t('tournaments.statusFinished')}
                  </span>
                </div>

                {/* Title */}
                <h3 className="text-lg font-display font-black uppercase tracking-wider text-txt-main leading-snug">
                  {tour.title}
                </h3>

                {/* Info blocks */}
                <div className="grid grid-cols-2 gap-3 text-xs font-mono">
                  <div className="bg-bg-main p-3 border border-neon-accent/20 rounded-sm angled-top-right">
                    <span className="text-[9px] text-txt-muted uppercase">{t('tournaments.prizePool')}</span>
                    <div className="text-base font-display font-black text-neon-accent mt-0.5">{tour.prizePool}</div>
                  </div>
                  <div className="bg-bg-main p-3 border border-border-custom rounded-sm">
                    <span className="text-[9px] text-txt-muted uppercase">{t('tournaments.startDate')}</span>
                    <div className="text-sm font-bold text-txt-main mt-0.5">{tour.startDate}</div>
                  </div>
                </div>

                {/* Teams filled progress bar */}
                <div className="space-y-1.5">
                  <div className="flex justify-between text-[10px] font-mono text-txt-muted uppercase">
                    <span>{t('tournaments.teamsJoined')}</span>
                    <span>{tour.teamsCount} / {tour.maxTeams} {t('tournaments.teamsCount')}</span>
                  </div>
                  <div className="h-1.5 bg-bg-main border border-border-custom rounded-sm overflow-hidden">
                    <div className="bg-neon-accent h-full transition-all duration-300" style={{ width: `${progress}%` }}></div>
                  </div>
                </div>
              </div>

              {/* Action */}
              <div className="mt-6 pt-4 border-t border-border-custom">
                {tour.status === 'Open' ? (
                  <button
                    onClick={() => handleRegister(tour)}
                    disabled={registeringId === tour.id}
                    style={{ background: registeringId === tour.id ? undefined : 'var(--gradient-accent)' }}
                    className="w-full py-2.5 disabled:bg-neon-dim text-black font-display font-black uppercase tracking-wider angled-top-right hover:scale-[1.01] disabled:opacity-50 disabled:cursor-wait transition-all text-center cursor-pointer shadow-[0_0_14px_rgba(255,106,26,0.25)] flex items-center justify-center gap-1.5"
                  >
                    <Trophy className="h-4 w-4" /> {registeringId === tour.id ? t('tournaments.submitting') : t('tournaments.registerCta')}
                  </button>
                ) : tour.status === 'Live' ? (
                  <button
                    disabled
                    className="w-full py-2.5 bg-error/10 border border-error/30 text-error font-display font-black uppercase tracking-wider rounded-sm text-center cursor-not-allowed flex items-center justify-center gap-1.5 animate-pulse"
                  >
                    <ShieldAlert className="h-4 w-4" /> {t('tournaments.liveNow')}
                  </button>
                ) : (
                  <div className="py-2.5 bg-bg-main/30 border border-border-custom text-txt-muted font-display font-black uppercase tracking-wider rounded-sm text-center text-xs flex items-center justify-center gap-1.5">
                    <CheckCircle2 className="h-4 w-4 text-txt-muted" /> {t('tournaments.finished')}
                  </div>
                )}
              </div>
            </div>
          );
        })}
      </div>
      )}

    </div>
  );
};
export default TournamentsPage;
