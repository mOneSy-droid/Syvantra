/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */

import React, { useState } from 'react';
import { useAuth } from '../context/AuthContext';
import { useParty } from '../context/PartyContext';
import { useLanguage } from '../context/LanguageContext';
import { LevelBadge } from '../components/LevelBadge';
import { eloToLevel } from '../utils/level';
import { Users, UserPlus, Check, X, Trash2, Send } from 'lucide-react';

export const FriendsPage: React.FC = () => {
  const { user } = useAuth();
  const { friends, friendRequests, sendFriendReq, respondToRequest, removeFriendById } = useParty();
  const { t } = useLanguage();

  const [nicknameInput, setNicknameInput] = useState('');
  const [sending, setSending] = useState(false);

  const handleSend = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!nicknameInput.trim()) return;
    setSending(true);
    await sendFriendReq(nicknameInput.trim());
    setNicknameInput('');
    setSending(false);
  };

  const friendEntries = friends.map((f) => ({
    id: f.id,
    nickname: f.fromNickname === user?.nickname ? f.toNickname : f.fromNickname,
  }));

  return (
    <div className="space-y-6">
      <div className="border-b border-border-custom pb-4">
        <h1 className="text-2xl md:text-3xl font-display font-black uppercase tracking-wider text-txt-main flex items-center gap-3">
          <Users className="h-7 w-7 text-neon-accent" /> {t('party.title')}
        </h1>
        <p className="text-xs font-mono text-txt-muted uppercase tracking-widest">
          {t('party.subtitle')}
        </p>
      </div>

      {/* Add friend */}
      <div className="bg-bg-card border border-border-custom p-5 angled-top-right">
        <h2 className="text-sm font-display font-black uppercase tracking-wider text-txt-main mb-3">
          {t('party.addFriend')}
        </h2>
        <form onSubmit={handleSend} className="flex gap-3">
          <input
            type="text"
            value={nicknameInput}
            onChange={(e) => setNicknameInput(e.target.value)}
            placeholder={t('party.nicknamePlaceholder')}
            className="flex-1 bg-bg-main border border-border-custom focus:border-neon-accent focus:ring-1 focus:ring-neon-accent/30 py-2.5 px-4 text-sm text-txt-main placeholder-txt-muted/50 focus:outline-none transition-colors rounded-sm font-mono"
          />
          <button
            type="submit"
            disabled={sending}
            style={{ background: sending ? undefined : 'var(--gradient-accent)' }}
            className="px-5 py-2.5 disabled:bg-neon-dim disabled:opacity-50 text-black font-display font-black uppercase tracking-wider text-xs angled-top-right hover:scale-[1.02] transition-all flex items-center gap-2 cursor-pointer"
          >
            <Send className="h-4 w-4" /> {t('party.send')}
          </button>
        </form>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Incoming requests */}
        <div className="bg-bg-card border border-border-custom p-5 angled-top-right">
          <h2 className="text-sm font-display font-black uppercase tracking-wider text-txt-main mb-3">
            {t('party.incomingRequests')}
          </h2>
          {friendRequests.length === 0 ? (
            <p className="text-xs font-mono text-txt-muted uppercase py-4 text-center">{t('party.noRequests')}</p>
          ) : (
            <div className="space-y-2">
              {friendRequests.map((req) => (
                <div key={req.id} className="flex items-center justify-between bg-bg-main/50 border border-border-custom rounded-sm p-2.5">
                  <span className="text-sm font-bold text-txt-main">{req.fromNickname}</span>
                  <div className="flex gap-1.5">
                    <button
                      onClick={() => respondToRequest(req.id, true)}
                      className="p-1.5 bg-ok/15 text-ok hover:bg-ok/25 rounded-sm transition-colors"
                      title={t('party.accept')}
                    >
                      <Check className="h-4 w-4" />
                    </button>
                    <button
                      onClick={() => respondToRequest(req.id, false)}
                      className="p-1.5 bg-error/15 text-error hover:bg-error/25 rounded-sm transition-colors"
                      title={t('party.decline')}
                    >
                      <X className="h-4 w-4" />
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Friends list */}
        <div className="bg-bg-card border border-border-custom p-5 angled-top-right">
          <h2 className="text-sm font-display font-black uppercase tracking-wider text-txt-main mb-3">
            {t('party.friendsList')}
          </h2>
          {friendEntries.length === 0 ? (
            <p className="text-xs font-mono text-txt-muted uppercase py-4 text-center">{t('party.noFriends')}</p>
          ) : (
            <div className="space-y-2">
              {friendEntries.map((f) => (
                <div key={f.id} className="flex items-center justify-between bg-bg-main/50 border border-border-custom rounded-sm p-2.5">
                  <span className="text-sm font-bold text-txt-main">{f.nickname}</span>
                  <button
                    onClick={() => removeFriendById(f.id)}
                    className="p-1.5 text-txt-muted hover:text-error hover:bg-error/10 rounded-sm transition-colors"
                    title={t('party.remove')}
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
export default FriendsPage;
