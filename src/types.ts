/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */

export type Theme = 'dark' | 'light';

export interface UserStats {
  elo: number;
  level: number;
  matchesPlayed: number;
  winRate: number; // e.g. 58.4 (representing %)
  kdRatio: number; // e.g. 1.24
  headshotPct: number; // e.g. 42.1
  longestStreak: number;
  trustScore: 'Excellent' | 'Good' | 'Medium' | 'Low';
  rankName: string; // e.g. "Diamond Elite"
}

export interface UserProfile {
  id: string;
  email: string;
  nickname: string;
  avatarUrl: string;
  country: string; // ISO code, e.g. "UZ", "US"
  clans: string[];
  stats: UserStats;
  joinedDate: string;
  isOnline: boolean;
  isPremium: boolean;
  steamId: string | null;
  preferredLanguage: 'uz' | 'ru' | 'en';
}

export interface WeaponSkin {
  id: number;
  weaponClassname: string;
  name: string;
  paintKitId: number;
  imageUrl: string;
  displayOrder: number;
}

export interface UserSkinSelection {
  weaponClassname: string;
  skin: number;
  skinDetail: WeaponSkin;
  updatedAt: string;
}

export interface MatchHistoryItem {
  id: string;
  gameMode: string; // e.g. "5v5 Competitive"
  mapName: string; // e.g. "Mirage", "Dust II", "Haven"
  result: 'win' | 'loss';
  score: string; // e.g. "16-12" or "13-10"
  kills: number;
  deaths: number;
  assists: number;
  kd: number;
  date: string;
  eloDiff: number; // e.g. +25 or -18
}

export interface MatchTeamPlayer {
  nickname: string;
  elo: number;
  kills: number;
  deaths: number;
  assists: number;
  adr: number; // Average Damage per Round
}

export interface MatchDetailItem {
  id: string;
  gameMode: string;
  mapName: string;
  result: 'win' | 'loss';
  score: string;
  date: string;
  duration: string; // e.g. "42 mins"
  eloChange: number;
  teamA: MatchTeamPlayer[];
  teamB: MatchTeamPlayer[];
}

export interface LeaderboardItem {
  rank: number;
  nickname: string;
  elo: number;
  winRate: number;
  kdRatio: number;
  matchesPlayed: number;
  country: string;
  isCurrentUser?: boolean;
}

export interface QueueState {
  isActive: boolean;
  timeElapsed: number; // in seconds
  estimatedTime: number; // in seconds
  playersInQueue: number;
  selectedGameMode: string;
  region: string;
}

export interface Clan {
  id: string;
  name: string;
  tag: string;
  logoColor: string;
  memberCount: number;
  points: number;
  leader: string;
  description: string;
}

export interface Tournament {
  id: string;
  title: string;
  game: string;
  prizePool: string;
  teamsCount: number;
  maxTeams: number;
  status: 'Open' | 'Live' | 'Finished';
  startDate: string;
}

export interface SiteBanner {
  id: number;
  image: string;
  title: string;
  subtitle: string;
  linkUrl: string;
  displayOrder: number;
}

export interface SpectatorStream {
  id: string;
  title: string;
  streamer: string;
  viewers: number;
  gameMode: string;
  live: boolean;
  teams: {
    teamA: string;
    teamB: string;
    scoreA: number;
    scoreB: number;
  };
}

export interface ToastMessage {
  id: string;
  message: string;
  type: 'success' | 'error' | 'info';
  duration?: number;
}

