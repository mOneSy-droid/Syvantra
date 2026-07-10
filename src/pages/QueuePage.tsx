/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */

import React, { useState } from 'react';
import { motion } from 'motion/react';
import { useQueue } from '../context/QueueContext';
import { useToast } from '../context/ToastContext';
import { useLanguage } from '../context/LanguageContext';
import { useAuth } from '../context/AuthContext';
import { useParty } from '../context/PartyContext';
import { LevelBadge } from '../components/LevelBadge';
import { eloToLevel } from '../utils/level';
import { Flame, Clock, Radio, Shield, Globe, Users, Play, Square, Settings, Wifi, Crown, UserPlus, LogOut, X, Send } from 'lucide-react';

export const QueuePage: React.FC = () => {
  const { queue, startQueue, stopQueue, matchFound } = useQueue();
  const { isOnline } = useToast();
  const { t } = useLanguage();
  const { user } = useAuth();
  const {
    party,
    friends,
    chatMessages,
    createMyParty,
    leaveMyParty,
    inviteFriendToParty,
    kickMember,
    sendChatMessage,
  } = useParty();

  const [selectedMode, setSelectedMode] = useState<string>('5v5 Competitive');
  const [inviteNickname, setInviteNickname] = useState<string>('');
  const [chatInput, setChatInput] = useState<string>('');

  // party.leader / member.user come back as raw numeric FKs from the API,
  // while UserProfile.id is a string — compare as strings to avoid a
  // permanent type mismatch that would hide the leader-only controls.
  const isLeader = party ? String(party.leader) === user?.id : false;
  const friendEntries = friends.map((f) => (f.fromNickname === user?.nickname ? f.toNickname : f.fromNickname));

  const handleInvite = (e: React.FormEvent) => {
    e.preventDefault();
    if (!inviteNickname.trim()) return;
    inviteFriendToParty(inviteNickname.trim());
    setInviteNickname('');
  };

  const handleSendChat = (e: React.FormEvent) => {
    e.preventDefault();
    if (!chatInput.trim()) return;
    sendChatMessage(chatInput);
    setChatInput('');
  };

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
                <motion.div
                  key={mode.id}
                  onClick={() => !queue.isActive && setSelectedMode(mode.id)}
                  whileHover={!queue.isActive ? { y: -3 } : undefined}
                  animate={isSelected ? { scale: 1.02 } : { scale: 1 }}
                  className={`p-5 bg-bg-card border cursor-pointer transition-colors flex flex-col justify-between h-48 rounded-2xl ${
                    isSelected
                      ? 'border-neon-accent bg-neon-accent/5 shadow-[0_0_15px_rgba(139,92,246,0.1)]'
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
                </motion.div>
              );
            })}
          </div>

          {/* Radar & High-tech specifications details */}
          <div className="bg-bg-card border border-border-custom p-5 rounded-2xl space-y-4">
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
        <div className="bg-bg-card border border-border-custom p-5 rounded-2xl flex flex-col justify-between min-h-[380px] relative overflow-hidden">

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
                {/* Searching radar animation — concentric pulse rings expanding/fading */}
                <div className="relative h-28 w-28 mx-auto flex items-center justify-center">
                  {[0, 0.6, 1.2].map((delay) => (
                    <motion.div
                      key={delay}
                      className="absolute inset-0 rounded-full border-2"
                      style={{ borderColor: 'var(--color-accent)' }}
                      initial={{ scale: 0.5, opacity: 0.7 }}
                      animate={{ scale: 1.4, opacity: 0 }}
                      transition={{ duration: 1.8, repeat: Infinity, delay, ease: 'easeOut' }}
                    />
                  ))}
                  <motion.div
                    animate={{ scale: [1, 1.12, 1] }}
                    transition={{ duration: 1.6, repeat: Infinity, ease: 'easeInOut' }}
                    className="h-12 w-12 rounded-full flex items-center justify-center"
                    style={{ background: 'var(--gradient-accent)' }}
                  >
                    <Flame className="h-6 w-6 text-white" />
                  </motion.div>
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
                className="w-full py-3 text-black font-display font-black uppercase tracking-wider text-center rounded-2xl transition-all flex items-center justify-center gap-1.5 cursor-pointer shadow-[0_0_20px_rgba(139,92,246,0.3)] hover:scale-[1.01] active:scale-[0.99]"
              >
                <Play className="h-4 w-4" /> {t('queue.joinQueue')}
              </button>
            )}
          </div>

        </div>

      </div>

      {/* Party panel: invite friends, queue together (same team guaranteed server-side) */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 bg-bg-card border border-border-custom p-5 rounded-2xl space-y-4">
          <div className="flex items-center justify-between border-b border-border-custom pb-3">
            <h2 className="text-sm font-display font-black uppercase tracking-wider text-txt-main flex items-center gap-1.5">
              <Users className="h-4.5 w-4.5 text-neon-accent" /> {t('party.partyTitle')}
            </h2>
            {party ? (
              <button
                onClick={leaveMyParty}
                className="px-2.5 py-1.5 text-[10px] font-mono font-black uppercase tracking-wider text-error hover:bg-error/10 border border-error/30 rounded-sm transition-colors flex items-center gap-1"
              >
                <LogOut className="h-3.5 w-3.5" /> {t('party.leaveParty')}
              </button>
            ) : (
              <button
                onClick={createMyParty}
                style={{ background: 'var(--gradient-accent)' }}
                className="px-3 py-1.5 text-[10px] font-mono font-black uppercase tracking-wider text-black rounded-2xl hover:scale-[1.02] transition-all flex items-center gap-1 cursor-pointer"
              >
                <UserPlus className="h-3.5 w-3.5" /> {t('party.createParty')}
              </button>
            )}
          </div>

          {!party ? (
            <p className="text-xs font-mono text-txt-muted uppercase py-4 text-center">{t('party.noParty')}</p>
          ) : (
            <>
              <div className="space-y-1.5">
                {party.members.map((m) => (
                  <div key={m.id} className="flex items-center justify-between bg-bg-main/50 border border-border-custom rounded-sm p-2.5">
                    <div className="flex items-center gap-2">
                      {party.leader === m.user && <Crown className="h-3.5 w-3.5 text-neon-accent" />}
                      <LevelBadge level={eloToLevel(m.elo)} size="sm" />
                      <span className="text-sm font-bold text-txt-main">{m.nickname}</span>
                    </div>
                    {isLeader && party.leader !== m.user && (
                      <button
                        onClick={() => kickMember(String(m.user))}
                        className="p-1 text-txt-muted hover:text-error hover:bg-error/10 rounded-sm transition-colors"
                        title={t('party.kick')}
                      >
                        <X className="h-3.5 w-3.5" />
                      </button>
                    )}
                  </div>
                ))}
              </div>

              {isLeader && (
                <form onSubmit={handleInvite} className="flex gap-2">
                  <input
                    type="text"
                    list="friend-nicknames"
                    value={inviteNickname}
                    onChange={(e) => setInviteNickname(e.target.value)}
                    placeholder={t('party.invitePrompt')}
                    className="flex-1 bg-bg-main border border-border-custom focus:border-neon-accent focus:ring-1 focus:ring-neon-accent/30 py-2 px-3 text-xs text-txt-main placeholder-txt-muted/50 focus:outline-none transition-colors rounded-sm font-mono"
                  />
                  <datalist id="friend-nicknames">
                    {friendEntries.map((nick) => <option key={nick} value={nick} />)}
                  </datalist>
                  <button
                    type="submit"
                    className="px-3 py-2 bg-bg-main border border-neon-dim hover:bg-neon-accent/10 text-neon-accent text-xs font-black uppercase rounded-sm transition-all flex items-center gap-1.5 cursor-pointer"
                  >
                    <UserPlus className="h-3.5 w-3.5" /> {t('party.invite')}
                  </button>
                </form>
              )}

              <p className="text-[10px] font-mono text-txt-muted/70 uppercase leading-relaxed">
                {t('party.queueHint')}
              </p>
            </>
          )}
        </div>

        {/* Mini party chat */}
        <div className="bg-bg-card border border-border-custom p-5 rounded-2xl flex flex-col justify-between min-h-[280px]">
          <div className="flex-1 overflow-y-auto space-y-2 mb-3 max-h-52">
            {!party ? (
              <p className="text-[10px] font-mono text-txt-muted/60 uppercase text-center py-8">{t('party.noParty')}</p>
            ) : chatMessages.length === 0 ? (
              <p className="text-[10px] font-mono text-txt-muted/60 uppercase text-center py-8">...</p>
            ) : (
              chatMessages.map((msg) => (
                <div key={msg.id} className="text-xs font-mono">
                  <span className="text-neon-accent font-bold">{msg.senderNickname}:</span>{' '}
                  <span className="text-txt-main">{msg.message}</span>
                </div>
              ))
            )}
          </div>
          <form onSubmit={handleSendChat} className="flex gap-2">
            <input
              type="text"
              disabled={!party}
              value={chatInput}
              onChange={(e) => setChatInput(e.target.value)}
              placeholder={t('party.chatPlaceholder')}
              className="flex-1 bg-bg-main border border-border-custom focus:border-neon-accent focus:ring-1 focus:ring-neon-accent/30 py-2 px-3 text-xs text-txt-main placeholder-txt-muted/50 focus:outline-none transition-colors rounded-sm font-mono disabled:opacity-40"
            />
            <button
              type="submit"
              disabled={!party}
              className="px-3 py-2 bg-bg-main border border-neon-dim hover:bg-neon-accent/10 text-neon-accent rounded-sm transition-all disabled:opacity-40 cursor-pointer"
            >
              <Send className="h-3.5 w-3.5" />
            </button>
          </form>
        </div>
      </div>

    </div>
  );
};
export default QueuePage;
