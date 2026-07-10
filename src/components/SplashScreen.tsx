/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */

import React, { useEffect, useState } from 'react';
import { motion, AnimatePresence } from 'motion/react';

const SESSION_KEY = 'syvantra_splash_shown';
const TOTAL_MS = 1900;

interface SplashScreenProps {
  children: React.ReactNode;
}

export const SplashScreen: React.FC<SplashScreenProps> = ({ children }) => {
  const [visible, setVisible] = useState(() => !sessionStorage.getItem(SESSION_KEY));

  useEffect(() => {
    if (!visible) return;
    sessionStorage.setItem(SESSION_KEY, '1');
    const timer = setTimeout(() => setVisible(false), TOTAL_MS);
    return () => clearTimeout(timer);
  }, [visible]);

  return (
    <>
      {children}
      <AnimatePresence>
        {visible && (
          <motion.div
            className="fixed inset-0 z-[100] flex items-center justify-center bg-bg-main cursor-pointer"
            initial={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.5 }}
            onClick={() => setVisible(false)}
          >
            <div className="flex flex-col items-center">
              <svg width="90" height="90" viewBox="0 0 100 100" fill="none" xmlns="http://www.w3.org/2000/svg">
                <defs>
                  <linearGradient id="splash-gradient" x1="0%" y1="0%" x2="100%" y2="100%">
                    <stop offset="0%" stopColor="#7C5CFF" />
                    <stop offset="100%" stopColor="#22D3EE" />
                  </linearGradient>
                </defs>
                <motion.rect
                  x="18" y="18" width="64" height="64"
                  transform="rotate(45 50 50)"
                  fill="none"
                  stroke="url(#splash-gradient)"
                  strokeWidth="5"
                  initial={{ opacity: 0, scale: 0.7 }}
                  animate={{ opacity: 1, scale: 1 }}
                  transition={{ duration: 0.5, ease: 'easeOut' }}
                  style={{ transformOrigin: '50px 50px' }}
                />
                <motion.path
                  d="M 62,25 H 42 C 35,25 32,30 32,38 C 32,45 38,48 46,50 L 54,52 C 62,54 68,58 68,66 C 68,74 61,78 52,78 H 34"
                  stroke="url(#splash-gradient)"
                  strokeWidth="7"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  fill="none"
                  initial={{ pathLength: 0 }}
                  animate={{ pathLength: 1 }}
                  transition={{ duration: 0.9, delay: 0.3, ease: 'easeInOut' }}
                />
              </svg>

              <motion.span
                initial={{ opacity: 0, y: 6 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.4, delay: 1.0 }}
                className="mt-4 text-2xl font-display font-black uppercase tracking-widest text-txt-main"
              >
                Syvantra<span className="text-neon-accent">.</span>
              </motion.span>

              <motion.div
                initial={{ width: 0 }}
                animate={{ width: '100%' }}
                transition={{ duration: 0.6, delay: 1.3, ease: 'easeInOut' }}
                className="h-[2px] mt-3 rounded-full"
                style={{ background: 'var(--gradient-accent)', maxWidth: 160 }}
              />
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </>
  );
};
export default SplashScreen;
