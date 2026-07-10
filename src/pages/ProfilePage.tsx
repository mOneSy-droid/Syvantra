/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */

import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { useLanguage } from '../context/LanguageContext';
import { getMatchHistory, getMatchDetail, getRecentHighlights, getActiveBanners, updateProfileWithCooldown } from '../api/client';
import { MatchHistoryItem, MatchDetailItem, Highlight, SiteBanner } from '../types';
import { Skeleton } from '../components/Skeleton';
import { CountUp } from '../components/CountUp';
import { LevelBadge } from '../components/LevelBadge';
import { HeroCarousel } from '../components/HeroCarousel';
import { eloToLevel } from '../utils/level';
import { Shield, Trophy, Activity, Target, Flame, Calendar, Award, Globe, ThumbsUp, ChevronRight, Eye, RefreshCw, X, Clock, TrendingUp, Pencil } from 'lucide-react';

const PROFILE_EDIT_COOLDOWN_DAYS = 30;

export const ProfilePage: React.FC = () => {
  const { user, refreshUser } = useAuth();
  const { addToast } = useToast();
  const { t } = useLanguage();
  const navigate = useNavigate();

  const [matches, setMatches] = useState<MatchHistoryItem[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [selectedMatch, setSelectedMatch] = useState<MatchDetailItem | null>(null);
  const [loadingDetail, setLoadingDetail] = useState<boolean>(false);
  const [recentHighlights, setRecentHighlights] = useState<Highlight[]>([]);
  const [banners, setBanners] = useState<SiteBanner[]>([]);
  const [editOpen, setEditOpen] = useState<boolean>(false);
  const [editNickname, setEditNickname] = useState<string>('');
  const [editAvatarFile, setEditAvatarFile] = useState<File | null>(null);
  const [editAvatarPreview, setEditAvatarPreview] = useState<string | null>(null);
  const [saving, setSaving] = useState<boolean>(false);

  useEffect(() => {
    const fetchMatches = async () => {
      try {
        const data = await getMatchHistory(1);
        // Slice the last 5 matches as requested
        setMatches(data.items.slice(0, 5));
      } catch (err: any) {
        addToast(t('profile.loadHistoryError'), "error");
      } finally {
        setLoading(false);
      }
    };

    fetchMatches();
    getRecentHighlights(1).then((data) => setRecentHighlights(data.items.slice(0, 5))).catch(() => {});
    getActiveBanners().then(setBanners).catch(() => {});
  }, [addToast]);

  const handleMatchClick = async (id: string) => {
    setLoadingDetail(true);
    setSelectedMatch(null);
    try {
      const detail = await getMatchDetail(id);
      setSelectedMatch(detail);
    } catch (err: any) {
      addToast(t('profile.loadDetailError'), "error");
    } finally {
      setLoadingDetail(false);
    }
  };

  if (!user) {
    return (
      <div className="flex flex-col items-center justify-center py-20">
        <Skeleton type="profile" />
      </div>
    );
  }

  const { stats } = user;

  // Level Badge Calculation helper
  const levelProgress = ((stats.elo % 250) / 250) * 100;

  const cooldownDaysRemaining = (() => {
    if (!user.lastProfileEditAt) return 0;
    const elapsedMs = Date.now() - new Date(user.lastProfileEditAt).getTime();
    const remaining = PROFILE_EDIT_COOLDOWN_DAYS - Math.floor(elapsedMs / (1000 * 60 * 60 * 24));
    return Math.max(remaining, 0);
  })();
  const onCooldown = cooldownDaysRemaining > 0;

  const openEditModal = () => {
    setEditNickname(user.nickname);
    setEditAvatarFile(null);
    setEditAvatarPreview(null);
    setEditOpen(true);
  };

  const handleAvatarPick = (file: File | null) => {
    setEditAvatarFile(file);
    setEditAvatarPreview(file ? URL.createObjectURL(file) : null);
  };

  const handleSaveProfile = async () => {
    setSaving(true);
    try {
      const fields: { nickname?: string; avatar?: File } = {};
      if (editNickname.trim() && editNickname.trim() !== user.nickname) fields.nickname = editNickname.trim();
      if (editAvatarFile) fields.avatar = editAvatarFile;
      await updateProfileWithCooldown(fields);
      await refreshUser();
      addToast(t('profile.editSuccess'), 'success');
      setEditOpen(false);
    } catch (err: any) {
      addToast(err.message || t('profile.editError'), 'error');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-6">

      {/* Hero image (admin-managed, spec §15.4.1) — auto-rotates through
          every active banner every few seconds, so an admin only needs to
          add/toggle entries in "Hero images" to keep the dashboard fresh. */}
      <HeroCarousel banners={banners} />

      {/* 1. Header Profile Panel with customized Angled corners */}
      {loading ? (
        <Skeleton type="profile" />
      ) : (
        <div className="bg-bg-card border border-border-custom p-6 md:p-8 rounded-2xl shadow-[0_4px_20px_rgba(0,0,0,0.15)] relative overflow-hidden">
          {/* Subtle cyan glow accent inside profile */}
          <div className="absolute top-0 right-0 w-48 h-48 bg-neon-accent opacity-[0.02] rounded-full blur-2xl pointer-events-none"></div>

          <div className="flex flex-col md:flex-row items-center gap-6 relative">
            
            {/* Avatar & Level Frame */}
            <div className="relative">
              {user.avatarUrl ? (
                <img
                  src={user.avatarUrl}
                  alt={user.nickname}
                  className="h-24 w-24 object-cover border-2 border-neon-accent"
                />
              ) : (
                <div className="h-24 w-24 flex items-center justify-center border-2 border-neon-accent bg-bg-main">
                  <span className="text-3xl font-display font-black text-neon-accent">
                    {user.nickname.charAt(0).toUpperCase()}
                  </span>
                </div>
              )}
              <div className="absolute -bottom-2 -right-2">
                <LevelBadge level={stats.level} size="md" />
              </div>
              <button
                onClick={openEditModal}
                className="absolute -top-1.5 -left-1.5 p-1.5 bg-bg-card border border-border-custom hover:border-neon-accent text-txt-muted hover:text-neon-accent rounded-full transition-colors cursor-pointer"
                title={t('profile.editProfile')}
              >
                <Pencil className="h-3.5 w-3.5" />
              </button>
            </div>

            {/* Profile Core Info */}
            <div className="flex-1 min-w-0 text-center md:text-left space-y-2">
              <div className="flex flex-col md:flex-row md:items-center gap-3">
                <h1 className="text-2xl sm:text-3xl font-display font-black uppercase tracking-wider text-txt-main break-words">
                  {user.nickname}
                </h1>
                <div className="flex items-center gap-2 justify-center md:justify-start">
                  <span className="flex items-center gap-1 px-2.5 py-0.5 text-[10px] font-mono uppercase bg-neon-accent/10 text-neon-accent border border-neon-accent/20 rounded-sm">
                    <Globe className="h-3 w-3" /> {user.country}
                  </span>
                  <span className={`flex items-center gap-1 px-2.5 py-0.5 text-[10px] font-mono uppercase rounded-sm border ${
                    stats.trustScore === 'Excellent'
                      ? 'bg-ok/10 text-ok border-ok/20'
                      : 'bg-neon-dim/10 text-neon-accent border-neon-dim/20'
                  }`}>
                    <ThumbsUp className="h-3 w-3" /> {t('profile.trust')} {t(`common.${stats.trustScore.toLowerCase()}`)}
                  </span>
                </div>
              </div>

              <div className="text-xs font-mono text-txt-muted flex flex-wrap justify-center md:justify-start gap-x-4 gap-y-1">
                <span className="flex items-center gap-1"><Calendar className="h-3.5 w-3.5" /> {t('profile.joined')} {user.joinedDate}</span>
                <span>•</span>
                <span className="flex items-center gap-1"><Award className="h-3.5 w-3.5" /> {t('profile.clan')} {user.clans.join(', ')}</span>
              </div>

              {/* High-tech XP/ELO level slider indicator */}
              <div className="pt-2 max-w-md">
                <div className="flex justify-between text-[10px] font-mono text-txt-muted uppercase tracking-wider mb-1">
                  <span>{t('profile.eloProgress')}</span>
                  <span>{stats.elo % 250} {t('profile.xpToLevelUp')}</span>
                </div>
                <div className="h-1.5 w-full bg-bg-main border border-border-custom rounded-sm overflow-hidden">
                  <div className="bg-gradient-to-r from-neon-dim to-neon-accent h-full transition-all duration-500" style={{ width: `${levelProgress}%` }}></div>
                </div>
              </div>
            </div>

            {/* Premium Rank Frame */}
            <div className="p-4 bg-bg-main/60 border border-border-custom text-center min-w-[140px] md:self-stretch flex flex-col justify-center rounded-2xl">
              <div className="text-[10px] font-mono text-txt-muted uppercase tracking-wider">{t('profile.rankTiers')}</div>
              <div className="text-lg font-display font-black text-neon-accent uppercase tracking-wider mt-1">
                {stats.rankName}
              </div>
              <div className="text-xs font-mono text-txt-main font-bold mt-1">
                {stats.elo} ELO
              </div>
            </div>

          </div>
        </div>
      )}

      {/* 2. Bento Grid of Player statistics cards with subtle hover glowing effects */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        
        <div className="bg-bg-card border border-border-custom p-5 rounded-2xl neon-glow relative hover:scale-[1.02] hover:shadow-[0_0_15px_rgba(139,92,246,0.1)] transition-all duration-200 cursor-default">
          <div className="absolute top-2 right-2 text-neon-accent/40"><Trophy className="h-5 w-5" /></div>
          <div className="text-[10px] font-mono text-txt-muted uppercase tracking-widest">{t('profile.eloLabel')}</div>
          <div className="text-2xl font-display font-black text-neon-accent mt-2 font-mono">
            <CountUp value={stats.elo} />
          </div>
          <p className="text-[10px] font-mono text-txt-muted/70 mt-1 uppercase">{t('profile.globalRating')}</p>
        </div>

        <div className="bg-bg-card border border-border-custom p-5 rounded-2xl neon-glow relative hover:scale-[1.02] hover:shadow-[0_0_15px_rgba(139,92,246,0.1)] transition-all duration-200 cursor-default">
          <div className="absolute top-2 right-2 text-neon-accent/40"><Activity className="h-5 w-5" /></div>
          <div className="text-[10px] font-mono text-txt-muted uppercase tracking-widest">{t('profile.winrate')}</div>
          <div className="text-2xl font-display font-black text-ok mt-2 font-mono">
            <CountUp value={stats.winRate} decimals={1} suffix="%" />
          </div>
          <p className="text-[10px] font-mono text-txt-muted/70 mt-1 uppercase">{stats.matchesPlayed} {t('profile.totalMatches')}</p>
        </div>

        <div className="bg-bg-card border border-border-custom p-5 rounded-2xl neon-glow relative hover:scale-[1.02] hover:shadow-[0_0_15px_rgba(139,92,246,0.1)] transition-all duration-200 cursor-default">
          <div className="absolute top-2 right-2 text-neon-accent/40"><Target className="h-5 w-5" /></div>
          <div className="text-[10px] font-mono text-txt-muted uppercase tracking-widest">{t('profile.kdRatio')}</div>
          <div className="text-2xl font-display font-black text-txt-main mt-2 font-mono">
            <CountUp value={stats.kdRatio} decimals={2} />
          </div>
          <p className="text-[10px] font-mono text-txt-muted/70 mt-1 uppercase">+0.12 {t('profile.kdChange')}</p>
        </div>

        <div className="bg-bg-card border border-border-custom p-5 rounded-2xl neon-glow relative hover:scale-[1.02] hover:shadow-[0_0_15px_rgba(139,92,246,0.1)] transition-all duration-200 cursor-default">
          <div className="absolute top-2 right-2 text-neon-accent/40"><Flame className="h-5 w-5" /></div>
          <div className="text-[10px] font-mono text-txt-muted uppercase tracking-widest">{t('profile.headshotPct')}</div>
          <div className="text-2xl font-display font-black text-txt-main mt-2 font-mono">
            <CountUp value={stats.headshotPct} decimals={1} suffix="%" />
          </div>
          <p className="text-[10px] font-mono text-txt-muted/70 mt-1 uppercase">{t('profile.streak')} {stats.longestStreak} {t('profile.winMax')}</p>
        </div>

      </div>

      {/* 3. Bottom Row: Last 5 Matches (Mini-list) */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        
        {/* Left Col: Matches list */}
        <div className="lg:col-span-2 bg-bg-card border border-border-custom p-5 rounded-2xl flex flex-col">
          <div className="flex items-center justify-between mb-4 border-b border-border-custom pb-3">
            <h2 className="text-lg font-display font-black uppercase tracking-wider text-txt-main">
              {t('profile.recentMatches')}
            </h2>
            <button
              onClick={() => navigate('/matches')}
              className="text-xs font-mono text-neon-accent hover:underline flex items-center gap-1 uppercase"
            >
              {t('profile.allMatches')} <ChevronRight className="h-4.5 w-4.5" />
            </button>
          </div>

          <div className="space-y-3 flex-1">
            {loading ? (
              <Skeleton type="row" count={5} />
            ) : matches.length === 0 ? (
              <div className="text-center py-12 text-xs font-mono text-txt-muted uppercase">
                {t('profile.noMatches')}
              </div>
            ) : (
              matches.map((match) => (
                <div
                  key={match.id}
                  onClick={() => handleMatchClick(match.id)}
                  className={`p-3 bg-bg-main border-l-2 cursor-pointer transition-colors flex items-center justify-between gap-4 hover:bg-bg-card/40 ${
                    match.result === 'win' ? 'border-ok' : 'border-error'
                  }`}
                >
                  <div className="flex items-center space-x-3">
                    <span className={`text-[10px] font-black uppercase tracking-wider ${
                      match.result === 'win' ? 'text-ok' : 'text-error'
                    }`}>
                      {match.result === 'win' ? t('common.win') : t('common.loss')}
                    </span>
                    <div>
                      <p className="text-xs font-bold text-txt-main">{match.mapName}</p>
                      <p className="text-[10px] text-txt-muted uppercase font-mono">{match.date} • {match.gameMode}</p>
                    </div>
                  </div>

                  <div className="flex items-center gap-6 font-mono text-right">
                    <div className="hidden sm:block text-right">
                      <p className="text-[9px] text-txt-muted uppercase">K / D / A</p>
                      <p className="text-xs text-txt-main font-bold">
                        {match.kills}/{match.deaths}/{match.assists}
                      </p>
                    </div>

                    <div className="text-right">
                      <p className="text-xs font-bold text-txt-main">{match.score}</p>
                      <p className={`text-[10px] ${match.eloDiff > 0 ? 'text-ok' : 'text-error'}`}>
                        {match.eloDiff > 0 ? `+${match.eloDiff}` : match.eloDiff} ELO
                      </p>
                    </div>

                    <ChevronRight className="h-4 w-4 text-txt-muted" />
                  </div>
                </div>
              ))
            )}
          </div>
        </div>

        {/* Right Col: Instant Live match-details overlay panel if loaded */}
        <div className="bg-bg-card border border-border-custom p-5 rounded-2xl flex flex-col justify-between">
          <div>
            <div className="flex items-center gap-1.5 mb-4 border-b border-border-custom pb-3">
              <Eye className="h-4 w-4 text-neon-accent animate-pulse" />
              <h2 className="text-lg font-display font-black uppercase tracking-wider text-txt-main">
                {t('profile.matchDetails')}
              </h2>
            </div>

            {loadingDetail ? (
              <div className="flex flex-col items-center justify-center py-20 text-xs font-mono text-neon-accent uppercase gap-2">
                <RefreshCw className="h-8 w-8 animate-spin" />
                <span>{t('profile.loadingDetails')}</span>
              </div>
            ) : selectedMatch ? (
              <div className="space-y-4 font-sans text-xs">
                
                {/* Score panel */}
                <div className="bg-bg-main p-3 border border-border-custom rounded-sm text-center font-display">
                  <div className="text-[10px] font-mono text-txt-muted uppercase tracking-widest">{selectedMatch.mapName}</div>
                  <div className="text-2xl font-black uppercase tracking-widest my-1 text-txt-main">
                    {selectedMatch.score}
                  </div>
                  <div className="text-[10px] font-mono uppercase text-neon-accent">
                    {selectedMatch.result === 'win' ? t('profile.victoryAchieved') : t('profile.defeat')} ({selectedMatch.duration})
                  </div>
                </div>

                {/* Team roster previews */}
                <div className="space-y-3">
                  <div>
                    <span className="text-[9px] font-mono text-ok uppercase font-bold tracking-wider">{t('profile.teamAlfa')}</span>
                    <div className="mt-1 space-y-1">
                      {selectedMatch.teamA.slice(0, 3).map((p, idx) => (
                        <div key={idx} className="flex justify-between items-center bg-bg-main/30 p-1.5 rounded-sm font-mono text-[10px]">
                          <span className="flex items-center gap-1.5">
                            <LevelBadge level={eloToLevel(p.elo)} size="sm" />
                            <span className={p.nickname === user.nickname ? 'text-neon-accent font-bold' : 'text-txt-main'}>{p.nickname}</span>
                          </span>
                          <span className="text-txt-muted">KDA: {p.kills}/{p.deaths} • ADR: {p.adr}</span>
                        </div>
                      ))}
                    </div>
                  </div>

                  <div>
                    <span className="text-[9px] font-mono text-error uppercase font-bold tracking-wider">{t('profile.teamBravo')}</span>
                    <div className="mt-1 space-y-1">
                      {selectedMatch.teamB.slice(0, 3).map((p, idx) => (
                        <div key={idx} className="flex justify-between items-center bg-bg-main/30 p-1.5 rounded-sm font-mono text-[10px]">
                          <span className="flex items-center gap-1.5">
                            <LevelBadge level={eloToLevel(p.elo)} size="sm" />
                            <span className="text-txt-main">{p.nickname}</span>
                          </span>
                          <span className="text-txt-muted">KDA: {p.kills}/{p.deaths} • ADR: {p.adr}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>

              </div>
            ) : (
              <div className="text-center py-16 text-xs font-mono text-txt-muted uppercase border-2 border-dashed border-border-custom p-4">
                {t('profile.selectMatchPrompt')}
              </div>
            )}
          </div>

          {selectedMatch && (
            <button
              onClick={() => navigate(`/matches?id=${selectedMatch.id}`)}
              className="w-full mt-4 py-2 bg-bg-main border border-neon-dim text-neon-accent font-display text-xs font-bold uppercase tracking-wider hover:bg-neon-accent/10 transition-colors cursor-pointer text-center"
            >
              {t('profile.fullReport')}
            </button>
          )}
        </div>

      </div>

      {/* Recent site-wide highlights feed */}
      {recentHighlights.length > 0 && (
        <div className="bg-bg-card border border-border-custom p-5 rounded-2xl">
          <h2 className="text-sm font-display font-black uppercase tracking-wider text-txt-main mb-3">
            {t('highlights.recentTitle')}
          </h2>
          <div className="space-y-2">
            {recentHighlights.map((h) => (
              <div key={h.id} className="flex items-center justify-between bg-bg-main/50 border border-border-custom rounded-sm p-2.5 text-xs font-mono">
                <span className="flex items-center gap-2">
                  {h.highlightType === 'mvp_performance' ? (
                    <Trophy className="h-3.5 w-3.5 text-neon-accent flex-shrink-0" />
                  ) : (
                    <TrendingUp className="h-3.5 w-3.5 text-neon-accent flex-shrink-0" />
                  )}
                  <span className="text-txt-main">{h.description}</span>
                </span>
                <span className="text-txt-muted uppercase text-[10px]">{h.matchMapName}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Profile self-edit modal (nickname + avatar, once every 30 days) */}
      {editOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-bg-main/90 backdrop-blur-md p-4" onClick={() => setEditOpen(false)}>
          <div
            className="bg-bg-card border border-border-custom p-6 rounded-2xl max-w-sm w-full space-y-4"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-display font-black uppercase tracking-wider text-txt-main">
                {t('profile.editProfile')}
              </h2>
              <button onClick={() => setEditOpen(false)} className="p-1.5 text-txt-muted hover:text-txt-main rounded-lg cursor-pointer">
                <X className="h-4 w-4" />
              </button>
            </div>

            {onCooldown && (
              <p className="text-[10px] font-mono uppercase text-error bg-error/10 border border-error/30 rounded-xl p-2.5">
                {t('profile.cooldownNotice')} {cooldownDaysRemaining} {t('profile.daysRemaining')}
              </p>
            )}

            <div className="flex justify-center">
              {editAvatarPreview || user.avatarUrl ? (
                <img
                  src={editAvatarPreview || user.avatarUrl}
                  alt={user.nickname}
                  className="h-20 w-20 rounded-full object-cover border-2 border-neon-accent"
                />
              ) : (
                <div className="h-20 w-20 rounded-full flex items-center justify-center border-2 border-neon-accent bg-bg-main">
                  <span className="text-2xl font-display font-black text-neon-accent">{user.nickname.charAt(0).toUpperCase()}</span>
                </div>
              )}
            </div>

            <label className="block">
              <span className="text-[10px] font-mono text-txt-muted uppercase tracking-wider">{t('profile.changeAvatar')}</span>
              <input
                type="file"
                accept="image/*"
                disabled={onCooldown}
                onChange={(e) => handleAvatarPick(e.target.files?.[0] || null)}
                className="mt-1 w-full text-xs text-txt-muted file:mr-3 file:py-1.5 file:px-3 file:rounded-lg file:border-0 file:bg-neon-accent/10 file:text-neon-accent file:text-xs file:uppercase file:cursor-pointer disabled:opacity-50"
              />
            </label>

            <label className="block">
              <span className="text-[10px] font-mono text-txt-muted uppercase tracking-wider">{t('profile.editNickname')}</span>
              <input
                type="text"
                value={editNickname}
                disabled={onCooldown}
                onChange={(e) => setEditNickname(e.target.value)}
                className="mt-1 w-full bg-bg-main border border-border-custom focus:border-neon-accent focus:ring-1 focus:ring-neon-accent/30 py-2 px-3 text-sm text-txt-main focus:outline-none transition-colors rounded-xl disabled:opacity-50"
              />
            </label>

            <div className="flex gap-3 pt-2">
              <button
                onClick={handleSaveProfile}
                disabled={onCooldown || saving}
                style={{ background: onCooldown || saving ? undefined : 'var(--gradient-accent)' }}
                className="flex-1 py-2.5 disabled:bg-neon-dim disabled:opacity-50 disabled:cursor-not-allowed text-black font-display text-xs font-black uppercase tracking-wider rounded-xl transition-all cursor-pointer"
              >
                {saving ? '...' : t('profile.save')}
              </button>
              <button
                onClick={() => setEditOpen(false)}
                className="px-4 py-2.5 bg-transparent border border-border-custom text-txt-muted hover:text-txt-main rounded-xl transition-colors cursor-pointer text-xs font-display font-bold uppercase tracking-wider"
              >
                {t('profile.cancel')}
              </button>
            </div>
          </div>
        </div>
      )}

    </div>
  );
};
export default ProfilePage;
