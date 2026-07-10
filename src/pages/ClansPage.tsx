/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */

import React, { useEffect, useState } from 'react';
import { useToast } from '../context/ToastContext';
import { useLanguage } from '../context/LanguageContext';
import { useAuth } from '../context/AuthContext';
import {
  getClans, requestJoinClan, getMyClanJoinRequests, getClanJoinRequests, respondClanJoinRequest,
  challengeClan, getMyClanChallenges, acceptClanChallenge, declineClanChallenge,
} from '../api/client';
import { Clan, ClanJoinRequest, ClanChallenge } from '../types';
import { Skeleton } from '../components/Skeleton';
import { Users, Search, Award, UserPlus, Info, Check, X, Clock, Swords } from 'lucide-react';

export const ClansPage: React.FC = () => {
  const { addToast } = useToast();
  const { t } = useLanguage();
  const { user } = useAuth();
  const [clans, setClans] = useState<Clan[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [joiningTag, setJoiningTag] = useState<string | null>(null);
  const [search, setSearch] = useState<string>('');
  const [myRequests, setMyRequests] = useState<ClanJoinRequest[]>([]);
  const [incomingRequests, setIncomingRequests] = useState<ClanJoinRequest[]>([]);
  const [respondingId, setRespondingId] = useState<number | null>(null);
  const [myChallenges, setMyChallenges] = useState<ClanChallenge[]>([]);
  const [opponentId, setOpponentId] = useState<string>('');
  const [challenging, setChallenging] = useState<boolean>(false);
  const [respondingChallengeId, setRespondingChallengeId] = useState<number | null>(null);

  const myClan = clans.find((c) => c.ownerId === user?.id);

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
    getMyClanJoinRequests().then(setMyRequests).catch(() => {});
  }, [addToast]);

  useEffect(() => {
    if (!myClan) {
      setIncomingRequests([]);
      setMyChallenges([]);
      return;
    }
    getClanJoinRequests(myClan.id).then(setIncomingRequests).catch(() => {});
    getMyClanChallenges().then(setMyChallenges).catch(() => {});
  }, [myClan?.id]);

  const handleSendChallenge = async () => {
    if (!opponentId) return;
    setChallenging(true);
    try {
      const challenge = await challengeClan(opponentId);
      setMyChallenges((prev) => [challenge, ...prev]);
      setOpponentId('');
      addToast(t('clans.challengeSentToast'), 'success');
    } catch (err: any) {
      addToast(err.message || t('clans.challengeError'), 'error');
    } finally {
      setChallenging(false);
    }
  };

  const handleRespondChallenge = async (challenge: ClanChallenge, accept: boolean) => {
    setRespondingChallengeId(challenge.id);
    try {
      if (accept) {
        const result = await acceptClanChallenge(challenge.id);
        addToast(`${t('clans.warStartedToast')} ${result.mapName}`, 'success');
        setMyChallenges((prev) => prev.map((c) => (c.id === challenge.id ? { ...c, status: 'accepted' } : c)));
      } else {
        await declineClanChallenge(challenge.id);
        setMyChallenges((prev) => prev.map((c) => (c.id === challenge.id ? { ...c, status: 'declined' } : c)));
      }
    } catch (err: any) {
      addToast(err.message || t('clans.challengeError'), 'error');
    } finally {
      setRespondingChallengeId(null);
    }
  };

  const handleJoinClan = async (clan: Clan) => {
    setJoiningTag(clan.tag);
    try {
      const joinRequest = await requestJoinClan(clan.id);
      setMyRequests((prev) => [...prev, joinRequest]);
      addToast(t('clans.requestSentToast'), 'success');
    } catch (err: any) {
      addToast(err.message || t('clans.joinError'), 'error');
    } finally {
      setJoiningTag(null);
    }
  };

  const handleRespond = async (req: ClanJoinRequest, accept: boolean) => {
    setRespondingId(req.id);
    try {
      await respondClanJoinRequest(req.id, accept);
      setIncomingRequests((prev) => prev.filter((r) => r.id !== req.id));
      addToast(accept ? t('clans.requestAccepted') : t('clans.requestRejected'), 'success');
      if (accept) {
        setClans((prev) => prev.map((c) => (c.id === String(req.clan) ? { ...c, memberCount: c.memberCount + 1 } : c)));
      }
    } catch (err: any) {
      addToast(err.message || t('clans.joinError'), 'error');
    } finally {
      setRespondingId(null);
    }
  };

  const filteredClans = clans.filter(c =>
    c.name.toLowerCase().includes(search.toLowerCase()) ||
    c.tag.toLowerCase().includes(search.toLowerCase())
  );

  const pendingRequestClanIds = new Set(myRequests.map((r) => String(r.clan)));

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
            className="w-full bg-bg-card border border-border-custom focus:border-neon-accent focus:ring-1 focus:ring-neon-accent/30 py-2 pl-10 pr-4 text-xs text-txt-main placeholder-txt-muted/50 focus:outline-none transition-colors rounded-xl font-mono"
          />
        </div>
      </div>

      {/* Incoming join requests (clan leader only) */}
      {myClan && (
        <div className="bg-bg-card border border-border-custom rounded-2xl p-5">
          <h2 className="text-xs font-mono text-txt-muted uppercase tracking-widest mb-3 flex items-center gap-1.5">
            <UserPlus className="h-3.5 w-3.5 text-neon-accent" /> {t('clans.incomingRequests')} — {myClan.tag}
          </h2>
          {incomingRequests.length === 0 ? (
            <p className="text-xs font-mono text-txt-muted uppercase text-center py-4">{t('clans.noIncomingRequests')}</p>
          ) : (
            <div className="space-y-2">
              {incomingRequests.map((req) => (
                <div key={req.id} className="flex items-center justify-between gap-3 bg-bg-main/50 border border-border-custom rounded-xl p-3">
                  <div className="min-w-0">
                    <div className="text-sm font-bold text-txt-main truncate">{req.nickname}</div>
                    <div className="text-[10px] font-mono text-txt-muted uppercase">{req.elo} ELO</div>
                  </div>
                  <div className="flex items-center gap-2 flex-shrink-0">
                    <button
                      onClick={() => handleRespond(req, true)}
                      disabled={respondingId === req.id}
                      className="p-2 bg-ok/10 hover:bg-ok/20 text-ok border border-ok/30 rounded-lg transition-colors disabled:opacity-50 cursor-pointer"
                      title={t('clans.accept')}
                    >
                      <Check className="h-4 w-4" />
                    </button>
                    <button
                      onClick={() => handleRespond(req, false)}
                      disabled={respondingId === req.id}
                      className="p-2 bg-error/10 hover:bg-error/20 text-error border border-error/30 rounded-lg transition-colors disabled:opacity-50 cursor-pointer"
                      title={t('clans.reject')}
                    >
                      <X className="h-4 w-4" />
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Clan wars: challenge another clan to a 5v5 (clan leader only) */}
      {myClan && (
        <div className="bg-bg-card border border-border-custom rounded-2xl p-5 space-y-4">
          <h2 className="text-xs font-mono text-txt-muted uppercase tracking-widest flex items-center gap-1.5">
            <Swords className="h-3.5 w-3.5 text-neon-accent" /> {t('clans.warsTitle')}
          </h2>

          <div className="flex flex-col sm:flex-row gap-2">
            <select
              value={opponentId}
              onChange={(e) => setOpponentId(e.target.value)}
              className="flex-1 bg-bg-main border border-border-custom focus:border-neon-accent focus:ring-1 focus:ring-neon-accent/30 py-2 px-3 text-xs text-txt-main focus:outline-none transition-colors rounded-xl font-mono"
            >
              <option value="">{t('clans.selectOpponent')}</option>
              {clans.filter((c) => c.id !== myClan.id).map((c) => (
                <option key={c.id} value={c.id}>[{c.tag}] {c.name}</option>
              ))}
            </select>
            <button
              onClick={handleSendChallenge}
              disabled={!opponentId || challenging}
              style={{ background: !opponentId || challenging ? undefined : 'var(--gradient-accent)' }}
              className="px-4 py-2 disabled:bg-neon-dim disabled:opacity-50 disabled:cursor-not-allowed text-black font-display text-xs font-black uppercase tracking-wider rounded-xl hover:scale-[1.01] transition-all cursor-pointer flex items-center justify-center gap-1.5"
            >
              <Swords className="h-4 w-4" /> {t('clans.sendChallenge')}
            </button>
          </div>

          {myChallenges.length === 0 ? (
            <p className="text-xs font-mono text-txt-muted uppercase text-center py-4">{t('clans.noWars')}</p>
          ) : (
            <div className="space-y-2">
              <h3 className="text-[10px] font-mono text-txt-muted uppercase tracking-widest">{t('clans.myWars')}</h3>
              {myChallenges.map((c) => {
                const isReceiver = c.opponentClan === Number(myClan.id) && c.status === 'pending';
                return (
                  <div key={c.id} className="flex items-center justify-between gap-3 bg-bg-main/50 border border-border-custom rounded-xl p-3">
                    <div className="min-w-0 text-xs font-mono text-txt-main">
                      <span className="font-bold">{c.challengerTag}</span>
                      <span className="text-txt-muted"> vs </span>
                      <span className="font-bold">{c.opponentTag}</span>
                    </div>
                    <div className="flex items-center gap-2 flex-shrink-0">
                      {isReceiver ? (
                        <>
                          <button
                            onClick={() => handleRespondChallenge(c, true)}
                            disabled={respondingChallengeId === c.id}
                            className="p-1.5 bg-ok/10 hover:bg-ok/20 text-ok border border-ok/30 rounded-lg transition-colors disabled:opacity-50 cursor-pointer"
                            title={t('clans.accept')}
                          >
                            <Check className="h-3.5 w-3.5" />
                          </button>
                          <button
                            onClick={() => handleRespondChallenge(c, false)}
                            disabled={respondingChallengeId === c.id}
                            className="p-1.5 bg-error/10 hover:bg-error/20 text-error border border-error/30 rounded-lg transition-colors disabled:opacity-50 cursor-pointer"
                            title={t('clans.decline')}
                          >
                            <X className="h-3.5 w-3.5" />
                          </button>
                        </>
                      ) : (
                        <span className={`text-[9px] font-mono uppercase px-2 py-1 rounded-lg border ${
                          c.status === 'accepted' ? 'bg-ok/10 text-ok border-ok/30'
                            : c.status === 'declined' ? 'bg-error/10 text-error border-error/30'
                            : 'bg-txt-muted/10 text-txt-muted border-border-custom'
                        }`}>
                          {c.status === 'accepted' ? t('clans.warAccepted') : c.status === 'declined' ? t('clans.warDeclined') : t('clans.warPending')}
                        </span>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      )}

      {/* Grid List */}
      {loading ? (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <Skeleton type="card" count={4} />
        </div>
      ) : (
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {filteredClans.map((clan) => {
          const hasPendingRequest = pendingRequestClanIds.has(clan.id);
          return (
          <div
            key={clan.id}
            className="relative bg-bg-card border border-border-custom p-6 pt-7 rounded-2xl flex flex-col justify-between neon-glow hover:border-neon-accent/40 hover:scale-[1.015] hover:shadow-[0_0_15px_rgba(139,92,246,0.08)] transition-all duration-200 overflow-hidden"
          >
            <div className="absolute top-0 left-0 right-0 h-1" style={{ background: 'var(--gradient-accent)' }}></div>
            <div className="space-y-4">
              {/* Header */}
              <div className="flex items-center gap-4">
                <div className={`h-12 w-12 rounded-2xl bg-gradient-to-br ${clan.logoColor} flex items-center justify-center font-display font-black text-lg text-bg-main shadow-inner flex-shrink-0`}>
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
              <div className="p-3 bg-bg-main/50 border border-border-custom rounded-xl flex justify-between items-center text-[10px] font-mono uppercase text-txt-muted">
                <span>{t('clans.leader')} <span className="text-txt-main font-bold">{clan.leader}</span></span>
                <span>ID: {clan.id}</span>
              </div>
            </div>

            {/* Action CTA */}
            <div className="mt-6 flex gap-3">
              <button
                onClick={() => handleJoinClan(clan)}
                disabled={joiningTag === clan.tag || hasPendingRequest}
                style={{ background: joiningTag === clan.tag || hasPendingRequest ? undefined : 'var(--gradient-accent)' }}
                className="flex-1 py-2 px-4 disabled:bg-neon-dim disabled:opacity-50 disabled:cursor-not-allowed text-black font-display text-xs font-black uppercase tracking-wider transition-all rounded-2xl hover:scale-[1.01] cursor-pointer flex items-center justify-center gap-1.5"
              >
                {hasPendingRequest ? (
                  <><Clock className="h-4 w-4" /> {t('clans.requestSent')}</>
                ) : (
                  <><UserPlus className="h-4 w-4" /> {joiningTag === clan.tag ? t('clans.joining') : t('clans.joinClan')}</>
                )}
              </button>
              <button
                onClick={() => addToast(`"${clan.name}" ${t('clans.detailInfoStub')}`, 'info')}
                className="py-2 px-3 bg-transparent border border-border-custom text-txt-muted hover:text-txt-main hover:bg-txt-muted/5 rounded-xl transition-colors cursor-pointer"
                title={t('clans.detailTitle')}
              >
                <Info className="h-4 w-4" />
              </button>
            </div>
          </div>
          );
        })}
      </div>
      )}

      {!loading && filteredClans.length === 0 && (
        <div className="bg-bg-card border border-border-custom p-12 text-center rounded-2xl max-w-md mx-auto space-y-4">
          <div className="w-16 h-16 bg-neon-accent/5 border border-neon-accent/20 rounded-full flex items-center justify-center mx-auto text-neon-accent shadow-[0_0_15px_rgba(139,92,246,0.05)] animate-pulse">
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
