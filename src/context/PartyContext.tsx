/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */

import React, { createContext, useContext, useState, useEffect, useRef, useCallback } from 'react';
import { Party, PartyChatMsg, Friendship } from '../types';
import { useAuth } from './AuthContext';
import { useToast } from './ToastContext';
import { useLanguage } from './LanguageContext';
import {
  getAuthToken,
  WS_BASE_URL,
  getMyParty,
  createParty as apiCreateParty,
  inviteToParty,
  leaveParty as apiLeaveParty,
  kickFromParty,
  getPartyMessages,
  getFriends,
  getFriendRequests,
  sendFriendRequest as apiSendFriendRequest,
  respondFriendRequest,
  removeFriend as apiRemoveFriend,
} from '../api/client';

interface PartyContextType {
  party: Party | null;
  friends: Friendship[];
  friendRequests: Friendship[];
  chatMessages: PartyChatMsg[];
  loading: boolean;
  createMyParty: () => Promise<void>;
  leaveMyParty: () => Promise<void>;
  inviteFriendToParty: (nickname: string) => Promise<void>;
  kickMember: (userId: string) => Promise<void>;
  sendChatMessage: (text: string) => void;
  sendFriendReq: (nickname: string) => Promise<void>;
  respondToRequest: (id: number, accept: boolean) => Promise<void>;
  removeFriendById: (id: number) => Promise<void>;
  refreshFriends: () => Promise<void>;
}

const PartyContext = createContext<PartyContextType | undefined>(undefined);

export const PartyProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user } = useAuth();
  const { addToast } = useToast();
  const { t } = useLanguage();

  const [party, setParty] = useState<Party | null>(null);
  const [friends, setFriends] = useState<Friendship[]>([]);
  const [friendRequests, setFriendRequests] = useState<Friendship[]>([]);
  const [chatMessages, setChatMessages] = useState<PartyChatMsg[]>([]);
  const [loading, setLoading] = useState<boolean>(false);

  const socketRef = useRef<WebSocket | null>(null);

  const refreshFriends = useCallback(async () => {
    try {
      const [friendList, requests] = await Promise.all([getFriends(), getFriendRequests()]);
      setFriends(friendList);
      setFriendRequests(requests);
    } catch {
      // silent — friends panel just stays empty until next refresh
    }
  }, []);

  const refreshParty = useCallback(async () => {
    const mine = await getMyParty();
    setParty(mine);
  }, []);

  // Load party + friends once a user session exists; clear everything on logout.
  useEffect(() => {
    if (!user) {
      setParty(null);
      setFriends([]);
      setFriendRequests([]);
      setChatMessages([]);
      return;
    }
    setLoading(true);
    Promise.all([refreshParty(), refreshFriends()]).finally(() => setLoading(false));
  }, [user, refreshParty, refreshFriends]);

  const closeSocket = () => {
    if (socketRef.current) {
      socketRef.current.onclose = null;
      socketRef.current.close();
      socketRef.current = null;
    }
  };

  // Open the party WS whenever we're a member of one; tear it down otherwise.
  useEffect(() => {
    closeSocket();
    setChatMessages([]);
    if (!party) return;

    const token = getAuthToken();
    if (!token) return;

    getPartyMessages(party.id).then(setChatMessages).catch(() => {});

    const socket = new WebSocket(`${WS_BASE_URL}/ws/party/${party.id}/?token=${encodeURIComponent(token)}`);
    socketRef.current = socket;

    socket.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        if (data.type === 'chat_message') {
          setChatMessages((prev) => [
            ...prev,
            { id: data.id, senderId: data.sender_id, senderNickname: data.sender_nickname, message: data.message, createdAt: data.created_at },
          ]);
        } else if (data.type === 'party_update') {
          refreshParty();
        }
      } catch {
        // ignore malformed frames
      }
    };

    socket.onclose = () => {
      socketRef.current = null;
    };

    return () => closeSocket();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [party?.id]);

  const createMyParty = async () => {
    try {
      const created = await apiCreateParty();
      setParty(created);
    } catch (err: any) {
      addToast(err.message, 'error');
    }
  };

  const leaveMyParty = async () => {
    if (!party) return;
    try {
      await apiLeaveParty(party.id);
      setParty(null);
    } catch (err: any) {
      addToast(err.message, 'error');
    }
  };

  const inviteFriendToParty = async (nickname: string) => {
    if (!party) return;
    try {
      const updated = await inviteToParty(party.id, nickname);
      setParty(updated);
      addToast(`${nickname} ${t('party.invited')}`, 'success');
    } catch (err: any) {
      addToast(err.message, 'error');
    }
  };

  const kickMember = async (userId: string) => {
    if (!party) return;
    try {
      const updated = await kickFromParty(party.id, userId);
      setParty(updated);
    } catch (err: any) {
      addToast(err.message, 'error');
    }
  };

  const sendChatMessage = (text: string) => {
    const trimmed = text.trim();
    if (!trimmed || !socketRef.current || socketRef.current.readyState !== WebSocket.OPEN) return;
    socketRef.current.send(JSON.stringify({ type: 'chat_message', message: trimmed }));
  };

  const sendFriendReq = async (nickname: string) => {
    try {
      await apiSendFriendRequest(nickname);
      addToast(t('party.requestSent'), 'success');
      await refreshFriends();
    } catch (err: any) {
      addToast(err.message, 'error');
    }
  };

  const respondToRequest = async (id: number, accept: boolean) => {
    try {
      await respondFriendRequest(id, accept);
      await refreshFriends();
    } catch (err: any) {
      addToast(err.message, 'error');
    }
  };

  const removeFriendById = async (id: number) => {
    try {
      await apiRemoveFriend(id);
      await refreshFriends();
    } catch (err: any) {
      addToast(err.message, 'error');
    }
  };

  return (
    <PartyContext.Provider
      value={{
        party,
        friends,
        friendRequests,
        chatMessages,
        loading,
        createMyParty,
        leaveMyParty,
        inviteFriendToParty,
        kickMember,
        sendChatMessage,
        sendFriendReq,
        respondToRequest,
        removeFriendById,
        refreshFriends,
      }}
    >
      {children}
    </PartyContext.Provider>
  );
};

export const useParty = () => {
  const context = useContext(PartyContext);
  if (!context) {
    throw new Error('useParty must be used within a PartyProvider');
  }
  return context;
};
