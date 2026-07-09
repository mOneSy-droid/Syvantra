/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */

import React, { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { useToast } from '../context/ToastContext';
import { useLanguage } from '../context/LanguageContext';
import { getMatchHistory, getMatchDetail } from '../api/client';
import { MatchHistoryItem, MatchDetailItem } from '../types';
import { Skeleton } from '../components/Skeleton';
import { LevelBadge } from '../components/LevelBadge';
import { eloToLevel } from '../utils/level';
import { Activity, Clock, Shield, Calendar, RefreshCw, ChevronLeft, ChevronRight, X, User } from 'lucide-react';

export const MatchesPage: React.FC = () => {
  const { addToast } = useToast();
  const { t } = useLanguage();
  const [searchParams, setSearchParams] = useSearchParams();
  const preselectedId = searchParams.get('id');

  // List State
  const [matches, setMatches] = useState<MatchHistoryItem[]>([]);
  const [currentPage, setCurrentPage] = useState<number>(1);
  const [totalPages, setTotalPages] = useState<number>(1);
  const [loadingList, setLoadingList] = useState<boolean>(true);

  // Detail State
  const [selectedDetail, setSelectedDetail] = useState<MatchDetailItem | null>(null);
  const [loadingDetail, setLoadingDetail] = useState<boolean>(false);

  // Fetch match list
  const fetchMatches = async (page: number) => {
    setLoadingList(true);
    try {
      const data = await getMatchHistory(page);
      setMatches(data.items);
      setTotalPages(data.totalPages);
    } catch (err) {
      addToast(t('matches.loadListError'), 'error');
    } finally {
      setLoadingList(false);
    }
  };

  useEffect(() => {
    fetchMatches(currentPage);
  }, [currentPage]);

  // Load selected match details
  const fetchDetail = async (id: string) => {
    setLoadingDetail(true);
    setSelectedDetail(null);
    try {
      const detail = await getMatchDetail(id);
      setSelectedDetail(detail);
    } catch (err) {
      addToast(t('matches.loadDetailError'), 'error');
    } finally {
      setLoadingDetail(false);
    }
  };

  useEffect(() => {
    if (preselectedId) {
      fetchDetail(preselectedId);
    } else {
      setSelectedDetail(null);
    }
  }, [preselectedId]);

  const handleSelectMatch = (id: string) => {
    setSearchParams({ id });
  };

  const handleCloseDetail = () => {
    setSearchParams({});
    setSelectedDetail(null);
  };

  return (
    <div className="space-y-6">

      {/* Page Title */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-border-custom pb-4">
        <div>
          <h1 className="text-2xl md:text-3xl font-display font-black uppercase tracking-wider text-txt-main">
            {t('matches.historyTitle')}
          </h1>
          <p className="text-xs font-mono text-txt-muted uppercase tracking-widest">
            {t('matches.historySubtitle')}
          </p>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">

        {/* Match history list (take 2 cols) */}
        <div className="lg:col-span-2 space-y-4">
          <div className="bg-bg-card border border-border-custom p-5 angled-top-right">

            <div className="space-y-3">
              {loadingList ? (
                <Skeleton type="row" count={5} />
              ) : matches.length === 0 ? (
                <div className="text-center py-20 text-xs font-mono text-txt-muted uppercase">
                  {t('matches.noMatches')}
                </div>
              ) : (
                matches.map((item) => {
                  const isActive = preselectedId === item.id;
                  return (
                    <div
                      key={item.id}
                      onClick={() => handleSelectMatch(item.id)}
                      className={`p-4 bg-bg-main/30 border cursor-pointer transition-all flex flex-col sm:flex-row sm:items-center justify-between gap-4 angled-top-right ${
                        isActive
                          ? 'border-neon-accent bg-neon-accent/5 shadow-[0_0_10px_rgba(255,106,26,0.1)]'
                          : 'border-border-custom hover:border-txt-muted/30'
                      }`}
                    >
                      {/* Left: Map & Mode */}
                      <div className="flex items-center gap-3">
                        <div className={`w-2.5 h-10 ${item.result === 'win' ? 'bg-ok' : 'bg-error'}`}></div>
                        <div>
                          <div className="text-sm font-bold text-txt-main font-sans">{item.mapName}</div>
                          <div className="text-[10px] text-txt-muted font-mono uppercase">{item.gameMode}</div>
                        </div>
                      </div>

                      {/* Middle: Stats */}
                      <div className="grid grid-cols-3 sm:flex items-center gap-4 sm:gap-8 font-mono text-center sm:text-right">
                        <div>
                          <div className="text-[9px] text-txt-muted uppercase">{t('matches.result')}</div>
                          <div className={`text-xs font-black uppercase ${item.result === 'win' ? 'text-ok' : 'text-error'}`}>
                            {item.result === 'win' ? t('common.win') : t('common.loss')} ({item.score})
                          </div>
                        </div>

                        <div>
                          <div className="text-[9px] text-txt-muted uppercase">K / D / A</div>
                          <div className="text-xs text-txt-main font-bold">
                            {item.kills}/{item.deaths}/{item.assists}
                          </div>
                        </div>

                        <div>
                          <div className="text-[9px] text-txt-muted uppercase">ELO</div>
                          <div className={`text-xs font-black ${item.eloDiff > 0 ? 'text-ok' : 'text-error'}`}>
                            {item.eloDiff > 0 ? `+${item.eloDiff}` : item.eloDiff}
                          </div>
                        </div>
                      </div>

                      {/* Right: Date */}
                      <div className="text-right flex items-center justify-between sm:justify-end gap-3 border-t sm:border-t-0 pt-2 sm:pt-0 border-border-custom">
                        <span className="text-[10px] font-mono text-txt-muted uppercase">{item.date}</span>
                        <ChevronRight className={`h-4 w-4 transition-transform ${isActive ? 'rotate-90 text-neon-accent' : 'text-txt-muted'}`} />
                      </div>

                    </div>
                  );
                })
              )}
            </div>

            {/* Pagination Controls */}
            {totalPages > 1 && (
              <div className="flex items-center justify-between border-t border-border-custom mt-6 pt-4 font-mono text-xs">
                <button
                  disabled={currentPage === 1 || loadingList}
                  onClick={() => setCurrentPage((p) => Math.max(1, p - 1))}
                  className="px-3 py-1.5 border border-border-custom bg-bg-main hover:bg-neon-accent/5 disabled:opacity-30 disabled:hover:bg-transparent text-txt-muted hover:text-txt-main rounded-sm flex items-center gap-1 cursor-pointer"
                >
                  <ChevronLeft className="h-4 w-4" /> {t('matches.prev')}
                </button>
                <span className="text-txt-muted">
                  {t('matches.page')} <span className="text-txt-main font-bold">{currentPage}</span> / {totalPages}
                </span>
                <button
                  disabled={currentPage === totalPages || loadingList}
                  onClick={() => setCurrentPage((p) => Math.min(totalPages, p + 1))}
                  className="px-3 py-1.5 border border-border-custom bg-bg-main hover:bg-neon-accent/5 disabled:opacity-30 disabled:hover:bg-transparent text-txt-muted hover:text-txt-main rounded-sm flex items-center gap-1 cursor-pointer"
                >
                  {t('matches.next')} <ChevronRight className="h-4 w-4" />
                </button>
              </div>
            )}

          </div>
        </div>

        {/* Right Match detail report card */}
        <div className="bg-bg-card border border-border-custom p-5 angled-top-right flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between mb-4 border-b border-border-custom pb-3">
              <div className="flex items-center gap-1.5">
                <Activity className="h-4.5 w-4.5 text-neon-accent animate-pulse" />
                <h2 className="text-lg font-display font-black uppercase tracking-wider text-txt-main">
                  {t('matches.analysisReport')}
                </h2>
              </div>
              {selectedDetail && (
                <button
                  onClick={handleCloseDetail}
                  className="p-1 text-txt-muted hover:text-txt-main hover:bg-bg-main border border-border-custom rounded-sm"
                >
                  <X className="h-4 w-4" />
                </button>
              )}
            </div>

            {loadingDetail ? (
              <div className="flex flex-col items-center justify-center py-24 text-xs font-mono text-neon-accent uppercase gap-2">
                <RefreshCw className="h-8 w-8 animate-spin" />
                <span>{t('matches.loadingReport')}</span>
              </div>
            ) : selectedDetail ? (
              <div className="space-y-6">

                {/* Score section */}
                <div className="bg-bg-main border border-border-custom p-4 angled-top-right text-center">
                  <div className="text-[10px] font-mono text-txt-muted uppercase tracking-widest mb-1">{selectedDetail.gameMode}</div>
                  <h3 className="text-xl font-display font-black text-txt-main uppercase tracking-widest">{selectedDetail.mapName}</h3>
                  <div className="text-3xl font-display font-black text-neon-accent my-2 tracking-widest">{selectedDetail.score}</div>

                  <div className="flex justify-between items-center text-[10px] font-mono text-txt-muted uppercase tracking-wider pt-2 border-t border-border-custom">
                    <span>{t('matches.duration')} {selectedDetail.duration}</span>
                    <span className={selectedDetail.eloChange > 0 ? 'text-ok' : 'text-error'}>
                      ELO: {selectedDetail.eloChange > 0 ? `+${selectedDetail.eloChange}` : selectedDetail.eloChange}
                    </span>
                  </div>
                </div>

                {/* Team roster breakdowns */}
                <div className="space-y-4">

                  {/* Team A */}
                  <div className="space-y-1.5">
                    <div className="flex justify-between items-center text-[10px] font-mono font-bold text-ok uppercase tracking-wider">
                      <span>{t('matches.teamAlfa')}</span>
                      <span>K / D / A (ADR)</span>
                    </div>
                    <div className="space-y-1">
                      {selectedDetail.teamA.map((p, idx) => (
                        <div key={idx} className="flex justify-between items-center bg-bg-main/30 p-2 border border-border-custom rounded-sm text-xs font-mono">
                          <span className="flex items-center gap-1.5 text-txt-main">
                            <LevelBadge level={eloToLevel(p.elo)} size="sm" />
                            <User className="h-3.5 w-3.5 text-neon-accent" />
                            {p.nickname}
                          </span>
                          <span className="text-txt-muted">
                            {p.kills}/{p.deaths}/{p.assists} <span className="text-[10px] text-txt-muted/60">({p.adr})</span>
                          </span>
                        </div>
                      ))}
                    </div>
                  </div>

                  {/* Team B */}
                  <div className="space-y-1.5">
                    <div className="flex justify-between items-center text-[10px] font-mono font-bold text-error uppercase tracking-wider">
                      <span>{t('matches.teamBravo')}</span>
                      <span>K / D / A (ADR)</span>
                    </div>
                    <div className="space-y-1">
                      {selectedDetail.teamB.map((p, idx) => (
                        <div key={idx} className="flex justify-between items-center bg-bg-main/30 p-2 border border-border-custom rounded-sm text-xs font-mono">
                          <span className="flex items-center gap-1.5 text-txt-main">
                            <LevelBadge level={eloToLevel(p.elo)} size="sm" />
                            <User className="h-3.5 w-3.5 text-error" />
                            {p.nickname}
                          </span>
                          <span className="text-txt-muted">
                            {p.kills}/{p.deaths}/{p.assists} <span className="text-[10px] text-txt-muted/60">({p.adr})</span>
                          </span>
                        </div>
                      ))}
                    </div>
                  </div>

                </div>

              </div>
            ) : (
              <div className="text-center py-20 text-xs font-mono text-txt-muted uppercase border-2 border-dashed border-border-custom p-4">
                {t('matches.selectMatchPrompt')}
              </div>
            )}
          </div>
        </div>

      </div>

    </div>
  );
};
export default MatchesPage;
