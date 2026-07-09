/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */

import {
  UserProfile,
  MatchHistoryItem,
  MatchDetailItem,
  LeaderboardItem,
  Clan,
  Tournament,
  SiteBanner,
  WeaponSkin,
  UserSkinSelection,
} from '../types';

// API_BASE_URL variable with fallback
export const API_BASE_URL = (import.meta as any).env?.VITE_API_BASE_URL || 'http://localhost:8000/api/v1';

// Derived WebSocket origin (ws://host:port), used by QueueContext for the
// real-time matchmaking queue connection.
export const WS_BASE_URL =
  (import.meta as any).env?.VITE_WS_BASE_URL || API_BASE_URL.replace(/^http/, 'ws').replace(/\/api\/v1\/?$/, '');

/**
 * Token management functions
 */
export const getAuthToken = (): string | null => {
  return localStorage.getItem('syvantra-token');
};

export const setAuthToken = (token: string) => {
  localStorage.setItem('syvantra-token', token);
};

export const removeAuthToken = () => {
  localStorage.removeItem('syvantra-token');
};

/**
 * Automatic logout subscription logic
 */
let logoutListener: (() => void) | null = null;
export const registerLogoutListener = (callback: () => void) => {
  logoutListener = callback;
};

const triggerLogout = () => {
  removeAuthToken();
  if (logoutListener) {
    logoutListener();
  }
};

/**
 * Extracts a readable message out of a DRF error body, which can be:
 *  - {"detail": "..."}
 *  - {"field_name": ["error 1", "error 2"], ...}
 *  - {"non_field_errors": ["..."]}
 */
function extractErrorMessage(errBody: any, fallback: string): string {
  if (!errBody || typeof errBody !== 'object') return fallback;
  if (typeof errBody.detail === 'string') return errBody.detail;
  const firstKey = Object.keys(errBody)[0];
  if (firstKey) {
    const value = errBody[firstKey];
    if (Array.isArray(value) && typeof value[0] === 'string') return value[0];
    if (typeof value === 'string') return value;
  }
  return fallback;
}

/**
 * Centralized fetch/request wrapper for AUTHENTICATED / token-bearing
 * endpoints. A 401 here means "your session expired" (not "wrong
 * password" — login/register never go through this, see below), so it's
 * safe to auto-logout on 401.
 */
async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getAuthToken();
  const headers = new Headers(options.headers || {});
  headers.set('Content-Type', 'application/json');
  if (token) {
    headers.set('Authorization', `Bearer ${token}`);
  }

  const config: RequestInit = {
    ...options,
    headers,
  };

  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, config);
  } catch (networkErr) {
    throw new Error("Server bilan bog'lanib bo'lmadi. Internet aloqasini tekshiring.");
  }

  if (response.status === 401) {
    triggerLogout();
    throw new Error('Sessiya muddati tugadi. Iltimos qaytadan kiring.');
  }

  if (!response.ok) {
    const errBody = await response.json().catch(() => ({}));
    throw new Error(extractErrorMessage(errBody, `So'rov xato bilan tugadi (${response.status})`));
  }

  if (response.status === 204) return undefined as unknown as T;
  return response.json() as Promise<T>;
}

/**
 * Unauthenticated POST helper for login/register — a 401/400 here means
 * "wrong credentials" / "validation failed", NOT "session expired", so it
 * must never trigger the global auto-logout side effect.
 */
async function publicPost<T>(path: string, body: unknown): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });
  } catch (networkErr) {
    throw new Error("Server bilan bog'lanib bo'lmadi. Internet aloqasini tekshiring.");
  }

  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(extractErrorMessage(data, "Amal bajarilmadi. Ma'lumotlaringizni tekshiring."));
  }
  return data as T;
}

// Paginated shapes returned by the two different pagination styles the
// backend uses: {items, totalPages} (matches/leaderboard — custom
// pagination) vs {count, next, previous, results} (clans/tournaments —
// DRF's stock PageNumberPagination).
interface ItemsPage<T> {
  items: T[];
  totalPages: number;
}
interface DrfPage<T> {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
}

// 1. login(nickname, password) — nickname is the login identifier, not email
export async function login(nickname: string, password: string): Promise<{ token: string; user: UserProfile }> {
  if (!nickname || !password) {
    throw new Error('Nickname va parol kiritilishi shart!');
  }
  const response = await publicPost<{ token: string; user: UserProfile }>('/auth/login/', { nickname, password });
  setAuthToken(response.token);
  return response;
}

// 2. register(email, password, nickname)
export async function register(
  email: string,
  password: string,
  nickname: string
): Promise<{ token: string; user: UserProfile }> {
  if (!email || !password || !nickname) {
    throw new Error("Barcha maydonlarni to'ldirish shart!");
  }
  const response = await publicPost<{ token: string; user: UserProfile }>('/auth/register/', {
    email,
    password,
    nickname,
  });
  setAuthToken(response.token);
  return response;
}

// 3. getMe()
export async function getMe(): Promise<UserProfile> {
  return request<UserProfile>('/auth/me/');
}

// 4. getPublicProfile(nickname)
export async function getPublicProfile(nickname: string): Promise<UserProfile> {
  return request<UserProfile>(`/players/${encodeURIComponent(nickname)}/`);
}

// Partial self-profile update — steamId (Premium skin changer) and
// preferredLanguage (uz/ru interface language switcher).
export async function updateProfile(patch: { steamId?: string; preferredLanguage?: 'uz' | 'ru' | 'en' }): Promise<UserProfile> {
  return request<UserProfile>('/auth/me/', { method: 'PATCH', body: JSON.stringify(patch) });
}

// --- Skin changer (Premium-only, spec: server-side, no client file changes) ---
export async function getSkinCatalog(): Promise<WeaponSkin[]> {
  return request<WeaponSkin[]>('/skins/catalog/');
}

export async function getMySkinSelections(): Promise<UserSkinSelection[]> {
  return request<UserSkinSelection[]>('/skins/my-selections/');
}

export async function setSkinSelection(weaponClassname: string, skinId: number): Promise<UserSkinSelection> {
  return request<UserSkinSelection>(`/skins/my-selections/${encodeURIComponent(weaponClassname)}/`, {
    method: 'PUT',
    body: JSON.stringify({ skin: skinId }),
  });
}

// 5. getMatchHistory(page)
export async function getMatchHistory(page: number = 1): Promise<{ items: MatchHistoryItem[]; totalPages: number }> {
  return request<ItemsPage<MatchHistoryItem>>(`/matches/history/?page=${page}`);
}

// 6. getMatchDetail(id)
export async function getMatchDetail(id: string): Promise<MatchDetailItem> {
  return request<MatchDetailItem>(`/matches/${id}/detail/`);
}

// 7. getLeaderboard(page)
export async function getLeaderboard(page: number = 1): Promise<{ items: LeaderboardItem[]; totalPages: number }> {
  return request<ItemsPage<LeaderboardItem>>(`/leaderboard/?page=${page}`);
}

// 8. getActiveBanners() — dashboard hero banner (spec §15.4.1)
export async function getActiveBanners(): Promise<SiteBanner[]> {
  return request<SiteBanner[]>('/banners/active/');
}

// --- Clans ---
// Backend ClanSerializer fields don't include cosmetic-only frontend
// concepts like `logoColor` — derived here from the clan tag so every
// clan gets a stable, distinct gradient without a backend field for it.
const CLAN_GRADIENTS = [
  'from-cyan-500 to-blue-600',
  'from-purple-600 to-pink-500',
  'from-amber-500 to-red-600',
  'from-green-500 to-teal-600',
  'from-fuchsia-600 to-indigo-600',
  'from-orange-500 to-rose-600',
];

function gradientForTag(tag: string): string {
  let hash = 0;
  for (let i = 0; i < tag.length; i++) hash = (hash * 31 + tag.charCodeAt(i)) >>> 0;
  return CLAN_GRADIENTS[hash % CLAN_GRADIENTS.length];
}

interface RawClan {
  id: number;
  name: string;
  tag: string;
  clanType: string;
  description: string;
  isVerified: boolean;
  owner: number;
  ownerNickname: string;
  memberCount: number;
  averageElo: number;
  createdAt: string;
}

function mapClan(raw: RawClan): Clan {
  return {
    id: String(raw.id),
    name: raw.name,
    tag: raw.tag,
    logoColor: gradientForTag(raw.tag),
    memberCount: raw.memberCount,
    points: raw.averageElo,
    leader: raw.ownerNickname,
    description: raw.description,
  };
}

export async function getClans(): Promise<Clan[]> {
  const page = await request<DrfPage<RawClan>>('/clans/');
  return page.results.map(mapClan);
}

export async function joinClan(clanId: string): Promise<void> {
  await request(`/clans/${clanId}/join/`, { method: 'POST' });
}

// --- Tournaments ---
interface RawTournament {
  id: number;
  title: string;
  tournamentType: string;
  startDate: string;
  endDate: string;
  entryFee: string;
  prizePool: string;
  maxTeams: number;
  status: 'upcoming' | 'open' | 'live' | 'finished' | 'cancelled';
  registeredCount: number;
}

const TOURNAMENT_STATUS_MAP: Record<RawTournament['status'], Tournament['status']> = {
  upcoming: 'Open',
  open: 'Open',
  live: 'Live',
  finished: 'Finished',
  cancelled: 'Finished',
};

function formatSom(amount: string): string {
  const n = Number(amount);
  if (!Number.isFinite(n) || n <= 0) return "Sovrin jamg'armasi yo'q";
  return `${n.toLocaleString('uz-UZ')} so'm`;
}

function mapTournament(raw: RawTournament): Tournament {
  return {
    id: String(raw.id),
    title: raw.title,
    game: `CS2 (${raw.tournamentType})`,
    prizePool: formatSom(raw.prizePool),
    teamsCount: raw.registeredCount,
    maxTeams: raw.maxTeams,
    status: TOURNAMENT_STATUS_MAP[raw.status] ?? 'Open',
    startDate: raw.startDate?.slice(0, 10) ?? '',
  };
}

export async function getTournaments(): Promise<Tournament[]> {
  const page = await request<DrfPage<RawTournament>>('/tournaments/');
  return page.results.map(mapTournament);
}

export async function registerForTournament(tournamentId: string): Promise<void> {
  await request(`/tournaments/${tournamentId}/register/`, { method: 'POST', body: JSON.stringify({}) });
}

// Helper logout to be used by App state
export function logout() {
  removeAuthToken();
  if (logoutListener) {
    logoutListener();
  }
}
