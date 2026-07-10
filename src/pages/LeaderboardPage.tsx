/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */

import React, { useEffect, useState } from 'react';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { useLanguage } from '../context/LanguageContext';
import { getLeaderboard } from '../api/client';
import { LeaderboardItem } from '../types';
import { Skeleton } from '../components/Skeleton';
import { CountUp } from '../components/CountUp';
import { LevelBadge } from '../components/LevelBadge';
import { eloToLevel } from '../utils/level';
import { Trophy, Search, ChevronLeft, ChevronRight, Award, Globe, HelpCircle } from 'lucide-react';

export const LeaderboardPage: React.FC = () => {
  const { user } = useAuth();
  const { addToast } = useToast();
  const { t } = useLanguage();

  const [players, setPlayers] = useState<LeaderboardItem[]>([]);
  const [currentPage, setCurrentPage] = useState<number>(1);
  const [totalPages, setTotalPages] = useState<number>(1);
  const [loading, setLoading] = useState<boolean>(true);
  const [searchQuery, setSearchQuery] = useState<string>('');

  const fetchLeaderboard = async (page: number) => {
    setLoading(true);
    try {
      const data = await getLeaderboard(page);
      setPlayers(data.items);
      setTotalPages(data.totalPages);
    } catch (err) {
      addToast(t('leaderboard.loadError'), 'error');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchLeaderboard(currentPage);
  }, [currentPage]);

  // Filter players locally if search query is entered
  const filteredPlayers = searchQuery
    ? players.filter(p => p.nickname.toLowerCase().includes(searchQuery.toLowerCase()))
    : players;

  return (
    <div className="space-y-6">

      {/* Page Title */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-border-custom pb-4">
        <div>
          <h1 className="text-2xl md:text-3xl font-display font-black uppercase tracking-wider text-txt-main">
            {t('leaderboard.title')}
          </h1>
          <p className="text-xs font-mono text-txt-muted uppercase tracking-widest">
            {t('leaderboard.subtitle')}
          </p>
        </div>

        {/* Search box */}
        <div className="relative max-w-xs w-full">
          <span className="absolute inset-y-0 left-0 flex items-center pl-3 text-txt-muted">
            <Search className="h-4 w-4" />
          </span>
          <input
            type="text"
            placeholder={t('leaderboard.searchPlaceholder')}
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="w-full bg-bg-card border border-border-custom focus:border-neon-accent focus:ring-1 focus:ring-neon-accent/30 py-2 pl-10 pr-4 text-xs text-txt-main placeholder-txt-muted/50 focus:outline-none transition-colors rounded-sm font-mono"
          />
        </div>
      </div>

      {/* Podium: top 3 players */}
      {!loading && !searchQuery && filteredPlayers.length >= 3 && (
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          {[filteredPlayers[1], filteredPlayers[0], filteredPlayers[2]].map((player, idx) => {
            const rank = player.rank;
            const medal = rank === 1 ? '🥇' : rank === 2 ? '🥈' : '🥉';
            const podiumGradient =
              rank === 1
                ? 'from-yellow-400 to-amber-600'
                : rank === 2
                ? 'from-slate-300 to-slate-500'
                : 'from-amber-600 to-amber-800';
            return (
              <div
                key={player.nickname}
                className={`bg-bg-card border border-border-custom p-5 angled-both text-center flex flex-col items-center gap-2 ${
                  rank === 1 ? 'sm:order-2 sm:-translate-y-3 shadow-[0_0_20px_rgba(250,204,21,0.1)]' : rank === 2 ? 'sm:order-1' : 'sm:order-3'
                }`}
              >
                <div className={`h-14 w-14 rounded-full bg-gradient-to-br ${podiumGradient} flex items-center justify-center text-2xl shadow-inner`}>
                  {medal}
                </div>
                <div className="flex items-center gap-1.5">
                  <LevelBadge level={eloToLevel(player.elo)} size="sm" />
                  <span className="text-sm font-display font-black uppercase tracking-wider text-txt-main truncate max-w-[140px]">
                    {player.nickname}
                  </span>
                </div>
                <div className="text-lg font-mono font-black text-neon-accent">{player.elo} ELO</div>
                <div className="text-[10px] font-mono text-txt-muted uppercase">{player.winRate}% {t('leaderboard.winrate')}</div>
              </div>
            );
          })}
        </div>
      )}

      {/* Leaderboard Table Card */}
      <div className="bg-bg-card border border-border-custom p-5 angled-top-right shadow-[0_4px_20px_rgba(0,0,0,0.15)] overflow-x-auto">
        <table className="w-full text-left border-collapse font-sans text-xs min-w-[640px]">
          <thead>
            <tr className="border-b border-border-custom text-[10px] font-mono text-txt-muted uppercase tracking-wider">
              <th className="py-3 px-4 text-center">{t('leaderboard.rank')}</th>
              <th className="py-3 px-4">{t('leaderboard.player')}</th>
              <th className="py-3 px-4">{t('leaderboard.elo')}</th>
              <th className="py-3 px-4">{t('leaderboard.winrate')}</th>
              <th className="py-3 px-4">{t('leaderboard.kdRatio')}</th>
              <th className="py-3 px-4">{t('leaderboard.matchesPlayed')}</th>
              <th className="py-3 px-4 text-center">{t('leaderboard.country')}</th>
            </tr>
          </thead>
          <tbody>
            {loading ? (
              <tr>
                <td colSpan={7} className="py-4">
                  <Skeleton type="row" count={5} />
                </td>
              </tr>
            ) : filteredPlayers.length === 0 ? (
              <tr>
                <td colSpan={7} className="text-center py-12 text-xs font-mono text-txt-muted uppercase">
                  {t('leaderboard.noPlayers')}
                </td>
              </tr>
            ) : (
              filteredPlayers.map((player) => {
                const isMe = player.isCurrentUser || (user && player.nickname.toLowerCase() === user.nickname.toLowerCase());

                // Get style based on rank for top 3 distinction
                let rankRowStyle = '';
                if (player.rank === 1) {
                  rankRowStyle = 'bg-yellow-500/[0.04] border-l-4 border-l-yellow-400 hover:bg-yellow-500/[0.08] font-bold shadow-[0_0_12px_rgba(250,204,21,0.05)]';
                } else if (player.rank === 2) {
                  rankRowStyle = 'bg-slate-300/[0.04] border-l-4 border-l-slate-400 hover:bg-slate-300/[0.08] font-semibold';
                } else if (player.rank === 3) {
                  rankRowStyle = 'bg-amber-700/[0.04] border-l-4 border-l-amber-700 hover:bg-amber-700/[0.08] font-semibold';
                } else if (isMe) {
                  rankRowStyle = 'bg-neon-accent/5 border-l-4 border-l-neon-accent shadow-[inset_0_0_15px_rgba(255,106,26,0.04)] font-semibold';
                } else {
                  rankRowStyle = 'hover:bg-txt-muted/5 hover:translate-x-[2px]';
                }

                return (
                  <tr
                    key={player.nickname}
                    className={`border-b border-border-custom/50 transition-all duration-150 ${rankRowStyle}`}
                  >
                    {/* Rank cell */}
                    <td className="py-3.5 px-4 text-center font-mono font-bold text-sm">
                      {player.rank === 1 ? (
                        <span className="inline-block p-1 bg-gradient-to-br from-yellow-400 to-amber-600 text-bg-main font-black">
                          🥇 01
                        </span>
                      ) : player.rank === 2 ? (
                        <span className="inline-block p-1 bg-gradient-to-br from-slate-300 to-slate-500 text-bg-main font-black">
                          🥈 02
                        </span>
                      ) : player.rank === 3 ? (
                        <span className="inline-block p-1 bg-gradient-to-br from-amber-600 to-amber-800 text-bg-main font-black">
                          🥉 03
                        </span>
                      ) : (
                        <span className="text-txt-muted">{player.rank.toString().padStart(2, '0')}</span>
                      )}
                    </td>

                    {/* Nickname */}
                    <td className="py-3.5 px-4">
                      <div className="flex items-center gap-2">
                        <LevelBadge level={eloToLevel(player.elo)} size="sm" />
                        {isMe && (
                          <span className="px-1.5 py-0.5 text-[8px] font-mono font-black uppercase bg-neon-accent text-bg-main rounded-sm">
                            {t('leaderboard.you')}
                          </span>
                        )}
                        <span className="text-txt-main text-xs font-bold hover:text-neon-accent cursor-pointer">
                          {player.nickname}
                        </span>
                      </div>
                    </td>

                    {/* ELO */}
                    <td className="py-3.5 px-4 font-mono font-bold text-neon-accent">
                      {player.elo} ELO
                    </td>

                    {/* Winrate */}
                    <td className="py-3.5 px-4 font-mono">
                      <div className="flex items-center gap-1.5">
                        <span className="text-ok font-bold">{player.winRate}%</span>
                        <div className="w-16 bg-bg-main h-1.5 rounded-sm overflow-hidden hidden sm:block border border-border-custom">
                          <div className="bg-ok h-full" style={{ width: `${player.winRate}%` }}></div>
                        </div>
                      </div>
                    </td>

                    {/* KD */}
                    <td className="py-3.5 px-4 font-mono">
                      <span className={player.kdRatio >= 1.2 ? 'text-txt-main font-bold' : 'text-txt-muted'}>
                        {player.kdRatio.toFixed(2)}
                      </span>
                    </td>

                    {/* Matches */}
                    <td className="py-3.5 px-4 font-mono text-txt-muted">
                      {player.matchesPlayed}
                    </td>

                    {/* Country */}
                    <td className="py-3.5 px-4 text-center font-mono text-txt-main">
                      <span className="px-2 py-0.5 bg-bg-main border border-border-custom text-[10px] uppercase rounded-sm">
                        {player.country}
                      </span>
                    </td>

                  </tr>
                );
              })
            )}
          </tbody>
        </table>

        {/* Pagination Controls */}
        {totalPages > 1 && (
          <div className="flex items-center justify-between border-t border-border-custom mt-6 pt-4 font-mono text-xs">
            <button
              disabled={currentPage === 1 || loading}
              onClick={() => setCurrentPage((p) => Math.max(1, p - 1))}
              className="px-3 py-1.5 border border-border-custom bg-bg-main hover:bg-neon-accent/5 disabled:opacity-30 disabled:hover:bg-transparent text-txt-muted hover:text-txt-main rounded-sm flex items-center gap-1 cursor-pointer"
            >
              <ChevronLeft className="h-4 w-4" /> {t('leaderboard.prev')}
            </button>
            <span className="text-txt-muted">
              {t('leaderboard.page')} <span className="text-txt-main font-bold">{currentPage}</span> / {totalPages}
            </span>
            <button
              disabled={currentPage === totalPages || loading}
              onClick={() => setCurrentPage((p) => Math.min(totalPages, p + 1))}
              className="px-3 py-1.5 border border-border-custom bg-bg-main hover:bg-neon-accent/5 disabled:opacity-30 disabled:hover:bg-transparent text-txt-muted hover:text-txt-main rounded-sm flex items-center gap-1 cursor-pointer"
            >
              {t('leaderboard.next')} <ChevronRight className="h-4 w-4" />
            </button>
          </div>
        )}

      </div>

    </div>
  );
};
export default LeaderboardPage;
