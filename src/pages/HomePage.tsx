/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */

import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion } from 'motion/react';
import { useAuth } from '../context/AuthContext';
import { useQueue } from '../context/QueueContext';
import { useParty } from '../context/PartyContext';
import { useLanguage } from '../context/LanguageContext';
import { getMatchHistory, getActiveBanners } from '../api/client';
import { MatchHistoryItem, SiteBanner } from '../types';
import { HeroCarousel } from '../components/HeroCarousel';
import { LevelBadge } from '../components/LevelBadge';
import { CountUp } from '../components/CountUp';
import { Play, Radio, TrendingUp, Users, ChevronRight, Trophy } from 'lucide-react';

const statCard = {
  hidden: { opacity: 0, y: 12 },
  show: { opacity: 1, y: 0 },
};

export const HomePage: React.FC = () => {
  const { user } = useAuth();
  const { queue } = useQueue();
  const { friends } = useParty();
  const { t } = useLanguage();
  const navigate = useNavigate();

  const [banners, setBanners] = useState<SiteBanner[]>([]);
  const [recentMatch, setRecentMatch] = useState<MatchHistoryItem | null>(null);

  useEffect(() => {
    getActiveBanners().then(setBanners).catch(() => {});
    getMatchHistory(1)
      .then((data) => setRecentMatch(data.items[0] || null))
      .catch(() => {});
  }, []);

  if (!user) return null;

  const { stats } = user;

  return (
    <div className="space-y-6">
      <HeroCarousel banners={banners} />

      <div>
        <h1 className="text-2xl md:text-3xl font-display font-black uppercase tracking-wider text-txt-main">
          {t('home.welcomeBack')} {user.nickname}
        </h1>
        <p className="text-xs font-mono text-txt-muted uppercase tracking-widest mt-1">{t('home.subtitle')}</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        {/* Quick play CTA */}
        <motion.div
          initial={{ opacity: 0, scale: 0.97 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ duration: 0.4 }}
          className="lg:col-span-2 relative overflow-hidden rounded-2xl border border-border-custom p-6 md:p-8 flex flex-col justify-between min-h-[200px]"
          style={{ background: 'linear-gradient(135deg, rgba(124,92,255,0.12), rgba(34,211,238,0.08))' }}
        >
          <div className="absolute -right-10 -top-10 h-40 w-40 rounded-full opacity-20 blur-3xl" style={{ background: 'var(--gradient-accent)' }} />
          <div className="relative space-y-1">
            <span className="text-[10px] font-mono text-neon-accent uppercase tracking-widest flex items-center gap-1.5">
              <Radio className="h-3 w-3" /> {t('home.quickPlayTitle')}
            </span>
            <h2 className="text-xl md:text-2xl font-display font-black uppercase tracking-wider text-txt-main">
              {t('home.quickPlayDesc')}
            </h2>
          </div>
          <button
            onClick={() => navigate('/queue')}
            style={{ background: queue.isActive ? undefined : 'var(--gradient-accent)' }}
            className={`relative mt-6 w-full sm:w-auto self-start px-8 py-3.5 rounded-2xl font-display font-black uppercase tracking-wider text-sm flex items-center justify-center gap-2 transition-all hover:scale-[1.02] active:scale-[0.98] cursor-pointer ${
              queue.isActive ? 'bg-bg-main border border-neon-accent text-neon-accent animate-pulse' : 'text-white shadow-[0_0_25px_rgba(139,92,246,0.35)]'
            }`}
          >
            <Play className="h-4 w-4" />
            {queue.isActive ? t('home.inQueueNow') : t('home.playNow')}
          </button>
        </motion.div>

        {/* Friends mini panel */}
        <motion.div
          initial={{ opacity: 0, scale: 0.97 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ duration: 0.4, delay: 0.05 }}
          onClick={() => navigate('/friends')}
          className="rounded-2xl border border-border-custom bg-bg-card p-6 flex flex-col justify-between cursor-pointer hover:border-neon-accent/40 transition-colors"
        >
          <div className="flex items-center justify-between">
            <span className="text-[10px] font-mono text-txt-muted uppercase tracking-widest flex items-center gap-1.5">
              <Users className="h-3.5 w-3.5 text-neon-accent" /> {t('home.friendsTitle')}
            </span>
            <ChevronRight className="h-4 w-4 text-txt-muted" />
          </div>
          <div className="mt-3">
            {friends.length > 0 ? (
              <>
                <div className="text-3xl font-display font-black text-txt-main"><CountUp value={friends.length} /></div>
                <div className="text-[10px] font-mono text-txt-muted uppercase mt-1">{t('home.friendsCount')}</div>
              </>
            ) : (
              <div className="text-xs font-mono text-txt-muted uppercase">{t('home.friendsNone')}</div>
            )}
          </div>
        </motion.div>
      </div>

      {/* Stats strip */}
      <motion.div
        initial="hidden"
        animate="show"
        transition={{ staggerChildren: 0.06 }}
        className="grid grid-cols-2 md:grid-cols-4 gap-4"
      >
        {[
          { label: t('home.statElo'), value: <CountUp value={stats.elo} />, icon: TrendingUp },
          { label: t('home.statLevel'), value: <LevelBadge level={stats.level} size="md" />, icon: null },
          { label: t('home.statWinrate'), value: <CountUp value={stats.winRate} decimals={1} suffix="%" />, icon: Trophy },
          { label: t('home.statKd'), value: <CountUp value={stats.kdRatio} decimals={2} />, icon: Trophy },
        ].map((item, idx) => (
          <motion.div
            key={idx}
            variants={statCard}
            whileHover={{ y: -3 }}
            className="rounded-2xl border border-border-custom bg-bg-card p-4 flex flex-col items-center justify-center gap-2 text-center"
          >
            <div className="text-lg font-display font-black text-txt-main flex items-center justify-center">{item.value}</div>
            <span className="text-[9px] font-mono text-txt-muted uppercase tracking-widest">{item.label}</span>
          </motion.div>
        ))}
      </motion.div>

      {/* Recent match preview */}
      <div className="rounded-2xl border border-border-custom bg-bg-card p-5">
        <div className="flex items-center justify-between mb-3">
          <h3 className="text-xs font-mono text-txt-muted uppercase tracking-widest">{t('home.recentMatchTitle')}</h3>
          <button
            onClick={() => navigate('/matches')}
            className="text-[10px] font-mono font-bold text-neon-accent uppercase tracking-wider flex items-center gap-1 cursor-pointer"
          >
            {t('home.viewAll')} <ChevronRight className="h-3 w-3" />
          </button>
        </div>
        {recentMatch ? (
          <div
            onClick={() => navigate('/matches')}
            className="flex items-center justify-between gap-4 p-3 rounded-xl bg-bg-main/50 border border-border-custom cursor-pointer hover:border-neon-accent/30 transition-colors"
          >
            <div className="flex items-center gap-3 min-w-0">
              <span className={`h-2.5 w-2.5 rounded-full flex-shrink-0 ${recentMatch.result === 'win' ? 'bg-ok' : 'bg-error'}`} />
              <div className="min-w-0">
                <div className="text-sm font-bold text-txt-main truncate">{recentMatch.mapName} • {recentMatch.gameMode}</div>
                <div className="text-[10px] font-mono text-txt-muted uppercase">{recentMatch.score} • {recentMatch.date}</div>
              </div>
            </div>
            <span className={`text-xs font-mono font-bold flex-shrink-0 ${recentMatch.eloDiff >= 0 ? 'text-ok' : 'text-error'}`}>
              {recentMatch.eloDiff >= 0 ? '+' : ''}{recentMatch.eloDiff} ELO
            </span>
          </div>
        ) : (
          <p className="text-xs font-mono text-txt-muted uppercase text-center py-6">{t('home.noRecentMatch')}</p>
        )}
      </div>
    </div>
  );
};
export default HomePage;
