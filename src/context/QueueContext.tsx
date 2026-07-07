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
}

const QueueContext = createContext<QueueContextType | undefined>(undefined);

// Real matchmaking backend groups players in pools of 10 (see
// apps.matchmaking.consumers.QueueConsumer.MATCH_SIZE) — kept in sync here
// purely for the "X / 10 ready" display, not to fake anything server-side.
const MATCH_SIZE = 10;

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
    addToast('Navbat bekor qilindi.', 'info', 3000);
  };

  const acceptMatch = () => {
    setMatchAccepted(true);
    addToast("O'yin qabul qilindi! Server manzili tez orada o'yin mijoziga yuboriladi.", 'success', 4000);
    closeSocket();
    setTimeout(() => {
      setQueue((prev) => ({ ...prev, isActive: false, timeElapsed: 0, playersInQueue: 0 }));
      setMatchFound(false);
      setMatchAccepted(false);
      setMatchedPlayerIds([]);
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
