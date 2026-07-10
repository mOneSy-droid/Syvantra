/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */

import React, { useEffect, useState } from 'react';
import { useToast } from '../context/ToastContext';
import { useLanguage } from '../context/LanguageContext';
import { getActiveSeason, getMySeasonProgress, createInvoice } from '../api/client';
import { Season, UserSeasonProgress } from '../types';
import { Skeleton } from '../components/Skeleton';
import { Trophy, Lock, Check, Star, Gift, CreditCard } from 'lucide-react';

export const SeasonPassPage: React.FC = () => {
  const { addToast } = useToast();
  const { t } = useLanguage();

  const [season, setSeason] = useState<Season | null>(null);
  const [progress, setProgress] = useState<UserSeasonProgress | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [buying, setBuying] = useState<boolean>(false);

  useEffect(() => {
    Promise.all([getActiveSeason(), getMySeasonProgress()])
      .then(([s, p]) => {
        setSeason(s);
        setProgress(p);
      })
      .finally(() => setLoading(false));
  }, []);

  const handleBuyPass = async () => {
    setBuying(true);
    try {
      await createInvoice('payme', '49000.00', 'battle_pass');
    } catch (err: any) {
      addToast(err.message || t('payments.notConfiguredNotice'), 'info', 6000);
    } finally {
      setBuying(false);
    }
  };

  if (loading) {
    return (
      <div className="space-y-6">
        <Skeleton type="profile" />
      </div>
    );
  }

  if (!season) {
    return (
      <div className="space-y-6">
        <div className="border-b border-border-custom pb-4">
          <h1 className="text-2xl md:text-3xl font-display font-black uppercase tracking-wider text-txt-main flex items-center gap-3">
            <Trophy className="h-7 w-7 text-neon-accent" /> {t('season.title')}
          </h1>
        </div>
        <div className="bg-bg-card border border-border-custom p-12 text-center angled-both max-w-md mx-auto space-y-3">
          <div className="w-16 h-16 bg-neon-accent/5 border border-neon-accent/20 rounded-full flex items-center justify-center mx-auto text-neon-accent">
            <Trophy className="h-8 w-8" />
          </div>
          <h3 className="text-base font-display font-black uppercase tracking-wider text-txt-main">{t('season.noActiveSeason')}</h3>
          <p className="text-xs text-txt-muted font-sans">{t('season.noActiveSeasonHint')}</p>
        </div>
      </div>
    );
  }

  const currentTier = progress?.currentTier ?? 0;
  const hasPremiumPass = progress?.hasPremiumPass ?? false;
  const tiers = season.tiers;
  const nextTier = tiers.find((tr) => tr.tierNumber === currentTier + 1);
  const xp = progress?.xp ?? 0;
  const prevTierXp = tiers.find((tr) => tr.tierNumber === currentTier)?.xpRequired ?? 0;
  const progressPct = nextTier
    ? Math.min(100, ((xp - prevTierXp) / Math.max(nextTier.xpRequired - prevTierXp, 1)) * 100)
    : 100;

  return (
    <div className="space-y-6">
      <div className="border-b border-border-custom pb-4">
        <h1 className="text-2xl md:text-3xl font-display font-black uppercase tracking-wider text-txt-main flex items-center gap-3">
          <Trophy className="h-7 w-7 text-neon-accent" /> {season.name}
        </h1>
        <p className="text-xs font-mono text-txt-muted uppercase tracking-widest">
          {t('season.subtitle')}
        </p>
      </div>

      {/* Progress hero card */}
      <div className="bg-bg-card border border-border-custom p-6 md:p-8 angled-both relative overflow-hidden">
        <div className="absolute top-0 left-0 right-0 h-1" style={{ background: 'var(--gradient-accent)' }}></div>
        <div className="flex flex-col md:flex-row items-center justify-between gap-6">
          <div className="flex items-center gap-4">
            <div className="h-16 w-16 angled-both flex items-center justify-center text-2xl font-display font-black text-black" style={{ background: 'var(--gradient-accent)' }}>
              {currentTier}
            </div>
            <div>
              <div className="text-[10px] font-mono text-txt-muted uppercase tracking-wider">{t('season.currentTier')}</div>
              <div className="text-xl font-display font-black text-txt-main uppercase tracking-wider">{t('season.tier')} {currentTier}</div>
            </div>
          </div>

          <div className="flex-1 max-w-md w-full">
            {nextTier ? (
              <>
                <div className="flex justify-between text-[10px] font-mono text-txt-muted uppercase tracking-wider mb-1">
                  <span>{t('season.xpToNextTier')}</span>
                  <span>{xp - prevTierXp} / {nextTier.xpRequired - prevTierXp} XP</span>
                </div>
                <div className="h-2 w-full bg-bg-main border border-border-custom rounded-sm overflow-hidden">
                  <div className="h-full transition-all duration-500" style={{ width: `${progressPct}%`, background: 'var(--gradient-accent)' }}></div>
                </div>
              </>
            ) : (
              <div className="text-center text-xs font-mono uppercase text-neon-accent font-bold">{t('season.maxTierReached')}</div>
            )}
          </div>

          {!hasPremiumPass ? (
            <button
              onClick={handleBuyPass}
              disabled={buying}
              style={{ background: buying ? undefined : 'var(--gradient-accent)' }}
              className="px-5 py-3 disabled:bg-neon-dim disabled:opacity-50 text-black font-display font-black uppercase tracking-wider text-xs angled-top-right hover:scale-[1.02] transition-all flex items-center gap-2 cursor-pointer whitespace-nowrap"
            >
              <CreditCard className="h-4 w-4" /> {buying ? t('payments.processing') : t('season.buyPass')}
            </button>
          ) : (
            <span className="px-4 py-2 bg-ok/10 border border-ok/30 text-ok text-xs font-mono font-bold uppercase rounded-sm flex items-center gap-2 whitespace-nowrap">
              <Check className="h-4 w-4" /> {t('season.passOwned')}
            </span>
          )}
        </div>
        <div className="text-[10px] font-mono text-txt-muted uppercase mt-4 pt-4 border-t border-border-custom">
          {t('season.seasonEnds')} {season.endDate}
        </div>
      </div>

      {/* Tier ladder */}
      <div className="bg-bg-card border border-border-custom p-5 angled-top-right overflow-x-auto">
        <div className="min-w-[640px] space-y-2">
          <div className="grid grid-cols-[80px_1fr_1fr] gap-4 text-[10px] font-mono text-txt-muted uppercase tracking-wider pb-2 border-b border-border-custom">
            <span>{t('season.tier')}</span>
            <span className="flex items-center gap-1.5"><Gift className="h-3.5 w-3.5" /> {t('season.freeTrack')}</span>
            <span className="flex items-center gap-1.5 text-neon-accent"><Star className="h-3.5 w-3.5" /> {t('season.premiumTrack')}</span>
          </div>
          {tiers.map((tr) => {
            const isUnlocked = currentTier >= tr.tierNumber;
            const isPremiumUnlocked = isUnlocked && hasPremiumPass;
            return (
              <div
                key={tr.tierNumber}
                className={`grid grid-cols-[80px_1fr_1fr] gap-4 items-center p-3 rounded-sm text-xs font-mono ${
                  isUnlocked ? 'bg-neon-accent/5' : 'bg-bg-main/30'
                }`}
              >
                <span className={`font-display font-black text-sm ${isUnlocked ? 'text-neon-accent' : 'text-txt-muted'}`}>
                  {tr.tierNumber}
                </span>
                <span className={`flex items-center gap-1.5 ${isUnlocked ? 'text-txt-main' : 'text-txt-muted'}`}>
                  {isUnlocked ? <Check className="h-3.5 w-3.5 text-ok flex-shrink-0" /> : <Lock className="h-3.5 w-3.5 flex-shrink-0" />}
                  {tr.freeRewardDescription || '—'}
                </span>
                <span className={`flex items-center gap-1.5 ${isPremiumUnlocked ? 'text-txt-main' : 'text-txt-muted'}`}>
                  {isPremiumUnlocked ? <Check className="h-3.5 w-3.5 text-ok flex-shrink-0" /> : <Lock className="h-3.5 w-3.5 flex-shrink-0" />}
                  {tr.premiumRewardDescription || '—'}
                </span>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
};
export default SeasonPassPage;
