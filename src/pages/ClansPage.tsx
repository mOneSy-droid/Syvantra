/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */

import React, { useEffect, useState } from 'react';
import { useToast } from '../context/ToastContext';
import { useLanguage } from '../context/LanguageContext';
import { getClans, joinClan } from '../api/client';
import { Clan } from '../types';
import { Skeleton } from '../components/Skeleton';
import { Users, Search, Award, Shield, UserPlus, Info } from 'lucide-react';

export const ClansPage: React.FC = () => {
  const { addToast } = useToast();
  const { t } = useLanguage();
  const [clans, setClans] = useState<Clan[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [joiningTag, setJoiningTag] = useState<string | null>(null);
  const [search, setSearch] = useState<string>('');

  useEffect(() => {
    const fetchClans = async () => {
      try {
        const data = await getClans();
        setClans(data);
      } catch (err: any) {
        addToast(err.message || t('clans.loadError'), 'error');
      } finally {
        setLoading(false);
      }
    };
    fetchClans();
  }, [addToast]);

  const handleJoinClan = async (clan: Clan) => {
    setJoiningTag(clan.tag);
    try {
      await joinClan(clan.id);
      addToast(`"${clan.tag}" ${t('clans.joinSuccess')}`, 'success');
    } catch (err: any) {
      addToast(err.message || t('clans.joinError'), 'error');
    } finally {
      setJoiningTag(null);
    }
  };

  const filteredClans = clans.filter(c =>
    c.name.toLowerCase().includes(search.toLowerCase()) ||
    c.tag.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div className="space-y-6">
      
      {/* Title */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-border-custom pb-4">
        <div>
          <h1 className="text-2xl md:text-3xl font-display font-black uppercase tracking-wider text-txt-main">
            {t('clans.title')}
          </h1>
          <p className="text-xs font-mono text-txt-muted uppercase tracking-widest">
            {t('clans.subtitle')}
          </p>
        </div>

        {/* Search */}
        <div className="relative max-w-xs w-full">
          <span className="absolute inset-y-0 left-0 flex items-center pl-3 text-txt-muted">
            <Search className="h-4 w-4" />
          </span>
          <input
            type="text"
            placeholder={t('clans.searchPlaceholder')}
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="w-full bg-bg-card border border-border-custom focus:border-neon-accent focus:ring-1 focus:ring-neon-accent/30 py-2 pl-10 pr-4 text-xs text-txt-main placeholder-txt-muted/50 focus:outline-none transition-colors rounded-sm font-mono"
          />
        </div>
      </div>

      {/* Grid List */}
      {loading ? (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <Skeleton type="card" count={4} />
        </div>
      ) : (
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {filteredClans.map((clan) => (
          <div
            key={clan.id}
            className="relative bg-bg-card border border-border-custom p-6 pt-7 angled-top-right flex flex-col justify-between neon-glow hover:border-neon-accent/40 hover:scale-[1.015] hover:shadow-[0_0_15px_rgba(255,106,26,0.08)] transition-all duration-200 overflow-hidden"
          >
            <div className="absolute top-0 left-0 right-0 h-1" style={{ background: 'var(--gradient-accent)' }}></div>
            <div className="space-y-4">
              {/* Header */}
              <div className="flex items-center gap-4">
                <div className={`h-12 w-12 angled-both bg-gradient-to-br ${clan.logoColor} flex items-center justify-center font-display font-black text-lg text-bg-main shadow-inner flex-shrink-0`}>
                  {clan.tag}
                </div>
                <div>
                  <h3 className="text-base font-display font-black uppercase tracking-wider text-txt-main">
                    {clan.name}
                  </h3>
                  <div className="flex items-center gap-3 text-[10px] font-mono text-txt-muted uppercase mt-0.5">
                    <span className="flex items-center gap-1"><Users className="h-3 w-3 text-neon-accent" /> {clan.memberCount} {t('clans.members')}</span>
                    <span>•</span>
                    <span className="flex items-center gap-1"><Award className="h-3 w-3 text-neon-accent" /> {clan.points} {t('clans.clanPoints')}</span>
                  </div>
                </div>
              </div>

              {/* Desc */}
              <p className="text-xs text-txt-muted leading-relaxed font-sans">
                {clan.description}
              </p>

              {/* Meta information tags */}
              <div className="p-3 bg-bg-main/50 border border-border-custom rounded-sm flex justify-between items-center text-[10px] font-mono uppercase text-txt-muted">
                <span>{t('clans.leader')} <span className="text-txt-main font-bold">{clan.leader}</span></span>
                <span>ID: {clan.id}</span>
              </div>
            </div>

            {/* Action CTA */}
            <div className="mt-6 flex gap-3">
              <button
                onClick={() => handleJoinClan(clan)}
                disabled={joiningTag === clan.tag}
                style={{ background: joiningTag === clan.tag ? undefined : 'var(--gradient-accent)' }}
                className="flex-1 py-2 px-4 disabled:bg-neon-dim disabled:opacity-50 disabled:cursor-wait text-black font-display text-xs font-black uppercase tracking-wider transition-all angled-top-right hover:scale-[1.01] cursor-pointer flex items-center justify-center gap-1.5"
              >
                <UserPlus className="h-4 w-4" /> {joiningTag === clan.tag ? t('clans.joining') : t('clans.joinClan')}
              </button>
              <button
                onClick={() => addToast(`"${clan.name}" ${t('clans.detailInfoStub')}`, 'info')}
                className="py-2 px-3 bg-transparent border border-border-custom text-txt-muted hover:text-txt-main hover:bg-txt-muted/5 rounded-sm transition-colors cursor-pointer"
                title={t('clans.detailTitle')}
              >
                <Info className="h-4 w-4" />
              </button>
            </div>
          </div>
        ))}
      </div>
      )}

      {!loading && filteredClans.length === 0 && (
        <div className="bg-bg-card border border-border-custom p-12 text-center angled-both max-w-md mx-auto space-y-4">
          <div className="w-16 h-16 bg-neon-accent/5 border border-neon-accent/20 rounded-full flex items-center justify-center mx-auto text-neon-accent shadow-[0_0_15px_rgba(255,106,26,0.05)] animate-pulse">
            <Users className="h-8 w-8" />
          </div>
          <div className="space-y-1">
            <h3 className="text-base font-display font-black uppercase tracking-wider text-txt-main">{t('clans.noClansFound')}</h3>
            <p className="text-xs text-txt-muted font-sans leading-relaxed">
              {t('clans.noClansHint')}
            </p>
          </div>
        </div>
      )}

    </div>
  );
};
export default ClansPage;
