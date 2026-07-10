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
  lastProfileEditAt: string | null;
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
  ownerId: string;
  description: string;
}

export interface ClanJoinRequest {
  id: number;
  clan: number;
  clanTag: string;
  clanName: string;
  user: string;
  nickname: string;
  elo: number;
  status: 'pending' | 'accepted' | 'rejected';
  createdAt: string;
}

export interface ClanChallenge {
  id: number;
  challengerClan: number;
  challengerTag: string;
  challengerName: string;
  opponentClan: number;
  opponentTag: string;
  opponentName: string;
  status: 'pending' | 'accepted' | 'declined';
  createdAt: string;
  resultingMatch: number | null;
}

export interface ClanChallengeAcceptResult {
  detail: string;
  matchId: number;
  mapName: string;
  serverHost: string | null;
  serverPort: number | null;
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

export interface Sponsor {
  id: number;
  name: string;
  logo: string;
  websiteUrl: string;
  tier: 'title' | 'gold' | 'silver' | 'community';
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

export interface Friendship {
  id: number;
  fromUser: string;
  toUser: string;
  fromNickname: string;
  toNickname: string;
  status: 'pending' | 'accepted' | 'declined' | 'blocked';
  createdAt: string;
}

export interface PartyMember {
  id: number;
  user: string;
  nickname: string;
  elo: number;
  joinedAt: string;
}

export interface Party {
  id: number;
  leader: string;
  leaderNickname: string;
  status: 'open' | 'in_queue' | 'disbanded';
  members: PartyMember[];
  createdAt: string;
}

export interface PartyChatMsg {
  id: number;
  senderId?: string;
  senderNickname: string;
  message: string;
  createdAt: string;
}

export interface SeasonTier {
  tierNumber: number;
  xpRequired: number;
  freeRewardDescription: string;
  premiumRewardDescription: string;
}

export interface Season {
  id: number;
  name: string;
  startDate: string;
  endDate: string;
  isActive: boolean;
  tiers: SeasonTier[];
}

export interface UserSeasonProgress {
  season: number;
  xp: number;
  currentTier: number;
  hasPremiumPass: boolean;
}

export interface Highlight {
  id: number;
  match: string;
  matchMapName: string;
  user: string | null;
  nickname: string | null;
  highlightType: 'biggest_comeback' | 'mvp_performance';
  description: string;
  clipUrl: string;
  createdAt: string;
}

export interface Transaction {
  id: number;
  provider: 'payme' | 'click';
  amount: string;
  status: 'pending' | 'succeeded' | 'failed' | 'refunded';
  purpose: string;
  externalId: string;
  createdAt: string;
}

export interface InvoiceResult {
  invoice?: { [key: string]: unknown };
  transaction: Transaction;
  detail?: string;
}

