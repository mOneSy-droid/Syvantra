/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */

import React, { createContext, useContext, useState, useEffect, useRef } from 'react';
import { QueueState } from '../types';
import { useToast } from './ToastContext';
import { getAuthToken, WS_BASE_URL } from '../api/client';

interface QueueContextType {
  queue: QueueState;
  startQueue: (mode: string) => void;
  stopQueue: () => void;
  acceptMatch: () => void;
  declineMatch: () => void;
  matchFound: boolean;
  matchAccepted: boolean;
  matchAcceptedCount: number;
  serverAddress: string | null;
}

const QueueContext = createContext<QueueContextType | undefined>(undefined);

// Real matchmaking backend groups players in pools of 10 (see
// apps.matchmaking.consumers.QueueConsumer.MATCH_SIZE) — kept in sync here
// purely for the "X / 10 ready" display, not to fake anything server-side.
const MATCH_SIZE = 10;

// CS2's Steam App ID — used to force-launch the right game (see below).
const CS2_APP_ID = 730;

/**
 * Opens a steam://run/<appid>//+connect <ip>:<port> link — the same
 * mechanism real matchmaking clients (FACEIT, ESEA) use to hand a player
 * off to their assigned game server.
 *
 * Deliberately NOT steam://connect/<ip>:<port>: that variant makes Steam
 * query the target server directly (A2S) to figure out which game/app it
 * belongs to before launching, and that query fails with "app id specified
 * by server is invalid" for servers without a registered Game Server Login
 * Token (GSLT) — which includes every local/LAN test server. Passing the
 * app id explicitly and launching CS2 with a +connect launch argument
 * skips that lookup entirely.
 *
 * No real server-orchestrator exists yet (spec §Bosqich 19), so this points
 * at whatever GAME_SERVER_HOST/PORT the backend is configured with; if
 * nothing is listening there, the connect attempt inside CS2 will simply
 * time out — that's expected until a real CS2 server exists.
 *
 * Works both inside the Tauri desktop shell (via the shell plugin, which
 * can invoke OS protocol handlers) and in a plain browser tab (via a
 * clicked <a> tag, which is more reliable for custom protocols than
 * setting location.href directly).
 */
async function openGameConnectLink(host: string, port: number) {
  const uri = `steam://run/${CS2_APP_ID}//+connect%20${host}:${port}/`;
  try {
    if (typeof window !== 'undefined' && (window as any).__TAURI_INTERNALS__) {
      const { open } = await import('@tauri-apps/plugin-shell');
      await open(uri);
      return;
    }
  } catch {
    // fall through to the browser fallback below
  }
  const link = document.createElement('a');
  link.href = uri;
  link.rel = 'noopener noreferrer';
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
}

export const QueueProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { addToast } = useToast();
  const [queue, setQueue] = useState<QueueState>({
    isActive: false,
    timeElapsed: 0,
    estimatedTime: 90,
    playersInQueue: 0,
    selectedGameMode: '5v5 Competitive',
    region: 'UZ-Tashkent',
  });

  const [matchFound, setMatchFound] = useState<boolean>(false);
  const [matchAccepted, setMatchAccepted] = useState<boolean>(false);
  const [matchedPlayerIds, setMatchedPlayerIds] = useState<string[]>([]);
  const [serverHost, setServerHost] = useState<string | null>(null);
  const [serverPort, setServerPort] = useState<number | null>(null);

  const timerRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const socketRef = useRef<WebSocket | null>(null);

  // Local elapsed-time ticker only — real queue size comes from the server.
  useEffect(() => {
    if (queue.isActive && !matchFound) {
      timerRef.current = setInterval(() => {
        setQueue((prev) => ({ ...prev, timeElapsed: prev.timeElapsed + 1 }));
      }, 1000);
    } else if (timerRef.current) {
      clearInterval(timerRef.current);
    }
    return () => {
      if (timerRef.current) clearInterval(timerRef.current);
    };
  }, [queue.isActive, matchFound]);

  const closeSocket = () => {
    if (socketRef.current) {
      socketRef.current.onclose = null;
      socketRef.current.close();
      socketRef.current = null;
    }
  };

  useEffect(() => () => closeSocket(), []);

  const startQueue = (mode: string) => {
    const token = getAuthToken();
    if (!token) {
      addToast('Navbatga turish uchun tizimga kiring.', 'error');
      return;
    }

    closeSocket();
    setMatchFound(false);
    setMatchAccepted(false);
    setMatchedPlayerIds([]);
    setServerHost(null);
    setServerPort(null);
    setQueue((prev) => ({
      ...prev,
      isActive: true,
      timeElapsed: 0,
      selectedGameMode: mode,
    }));

    const socket = new WebSocket(`${WS_BASE_URL}/ws/queue/?token=${encodeURIComponent(token)}`);
    socketRef.current = socket;

    socket.onopen = () => {
      addToast(`${mode} navbatiga qo'shildingiz.`, 'info', 3000);
    };

    socket.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        if (data.type === 'queue_update') {
          setQueue((prev) => ({ ...prev, playersInQueue: data.players_in_queue }));
        } else if (data.type === 'match_found') {
          setMatchedPlayerIds(data.player_ids || []);
          setServerHost(data.server_host ?? null);
          setServerPort(data.server_port ?? null);
          setMatchFound(true);
          addToast('MATCH TOPILDI! Jamoangiz shakllantirildi.', 'success', 10000);
        }
      } catch {
        // ignore malformed frames
      }
    };

    socket.onclose = () => {
      socketRef.current = null;
    };

    socket.onerror = () => {
      addToast("Navbat serveriga ulanishda xatolik yuz berdi.", 'error');
      setQueue((prev) => ({ ...prev, isActive: false, timeElapsed: 0 }));
    };
  };

  const stopQueue = () => {
    closeSocket();
    setQueue((prev) => ({ ...prev, isActive: false, timeElapsed: 0, playersInQueue: 0 }));
    setMatchFound(false);
    setMatchAccepted(false);
    setMatchedPlayerIds([]);
    setServerHost(null);
    setServerPort(null);
    addToast('Navbat bekor qilindi.', 'info', 3000);
  };

  const acceptMatch = () => {
    setMatchAccepted(true);
    closeSocket();
    if (serverHost && serverPort) {
      addToast("O'yin qabul qilindi! Serverga ulanmoqda...", 'success', 4000);
      openGameConnectLink(serverHost, serverPort);
    } else {
      addToast("O'yin qabul qilindi, lekin server manzili topilmadi.", 'error', 4000);
    }
    setTimeout(() => {
      setQueue((prev) => ({ ...prev, isActive: false, timeElapsed: 0, playersInQueue: 0 }));
      setMatchFound(false);
      setMatchAccepted(false);
      setMatchedPlayerIds([]);
      setServerHost(null);
      setServerPort(null);
    }, 2000);
  };

  const declineMatch = () => {
    stopQueue();
    addToast("O'yin rad etildi. Navbatdan chetlatildingiz.", 'error', 4000);
  };

  return (
    <QueueContext.Provider
      value={{
        queue,
        startQueue,
        stopQueue,
        acceptMatch,
        declineMatch,
        matchFound,
        matchAccepted,
        matchAcceptedCount: matchedPlayerIds.length || (matchFound ? MATCH_SIZE : 0),
        serverAddress: serverHost && serverPort ? `${serverHost}:${serverPort}` : null,
      }}
    >
      {children}
    </QueueContext.Provider>
  );
};

export const useQueue = () => {
  const context = useContext(QueueContext);
  if (!context) {
    throw new Error('useQueue must be used within a QueueProvider');
  }
  return context;
};
