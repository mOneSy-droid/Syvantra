/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */

import React, { createContext, useContext, useEffect, useState } from 'react';
import { ToastMessage } from '../types';

interface ToastContextType {
  toasts: ToastMessage[];
  addToast: (message: string, type?: ToastMessage['type'], duration?: number) => void;
  removeToast: (id: string) => void;
  isOnline: boolean;
  isDegradedMode: boolean;
  setDegradedMode: (active: boolean) => void;
}

const ToastContext = createContext<ToastContextType | undefined>(undefined);

export const ToastProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [toasts, setToasts] = useState<ToastMessage[]>([]);
  const [isOnline, setIsOnline] = useState<boolean>(true);
  const [isDegradedMode, setDegradedMode] = useState<boolean>(false);

  // Monitor real-world network connectivity
  useEffect(() => {
    if (typeof window !== 'undefined') {
      setIsOnline(navigator.onLine);

      const handleOnline = () => {
        setIsOnline(true);
        addToast("Tarmoq aloqasi tiklandi. Tizim online holatda.", "success", 4000);
      };

      const handleOffline = () => {
        setIsOnline(false);
        addToast("Tarmoq aloqasi uzildi. Ba'zi funksiyalar cheklangan bo'lishi mumkin (Offline rejim).", "error", 6000);
      };

      window.addEventListener('online', handleOnline);
      window.addEventListener('offline', handleOffline);

      return () => {
        window.removeEventListener('online', handleOnline);
        window.removeEventListener('offline', handleOffline);
      };
    }
  }, []);

  const addToast = (message: string, type: ToastMessage['type'] = 'info', duration = 3500) => {
    const id = Math.random().toString(36).substring(2, 9);
    const newToast: ToastMessage = { id, message, type, duration };

    setToasts((prev) => [...prev, newToast]);

    if (duration > 0) {
      setTimeout(() => {
        removeToast(id);
      }, duration);
    }
  };

  const removeToast = (id: string) => {
    setToasts((prev) => prev.filter((toast) => toast.id !== id));
  };

  return (
    <ToastContext.Provider
      value={{
        toasts,
        addToast,
        removeToast,
        isOnline,
        isDegradedMode,
        setDegradedMode,
      }}
    >
      {children}

      {/* Render simple absolute floating notifications inside provider */}
      <div className="fixed bottom-5 right-5 z-50 flex flex-col gap-3 max-w-sm w-full pointer-events-none">
        {toasts.map((toast) => (
          <div
            key={toast.id}
            className={`pointer-events-auto p-4 shadow-lg border text-sm font-sans flex justify-between items-start transition-all duration-300 transform translate-y-0 opacity-100 angled-top-right ${
              toast.type === 'success'
                ? 'bg-bg-card border-ok text-ok'
                : toast.type === 'error'
                ? 'bg-bg-card border-error text-error'
                : 'bg-bg-card border-neon-dim text-txt-main'
            }`}
            style={{
              boxShadow: toast.type === 'success' 
                ? '0 0 10px rgba(59, 255, 160, 0.15)' 
                : toast.type === 'error' 
                ? '0 0 10px rgba(255, 59, 78, 0.15)' 
                : '0 0 10px rgba(0, 255, 252, 0.15)'
            }}
          >
            <span className="flex-1 pr-3">{toast.message}</span>
            <button
              onClick={() => removeToast(toast.id)}
              className="text-txt-muted hover:text-txt-main text-xs font-bold font-mono focus:outline-none"
            >
              [X]
            </button>
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  );
};

export const useToast = () => {
  const context = useContext(ToastContext);
  if (!context) {
    throw new Error('useToast must be used within a ToastProvider');
  }
  return context;
};
