/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */

import React from 'react';

interface LogoProps {
  className?: string;
  size?: number;
  showText?: boolean;
}

export const Logo: React.FC<LogoProps> = ({ className = '', size = 42, showText = true }) => {
  return (
    <div className={`flex items-center gap-3 font-display select-none ${className}`}>
      <div className="relative" style={{ width: size, height: size }}>
        {/* Glowing backdrop shadow */}
        <div className="absolute inset-0 bg-neon-accent opacity-25 blur-md pointer-events-none animate-pulse"></div>

        <svg
          width="100%"
          height="100%"
          viewBox="0 0 100 100"
          fill="none"
          xmlns="http://www.w3.org/2000/svg"
        >
          <defs>
            <linearGradient id="syvantra-logo-gradient" x1="0%" y1="0%" x2="100%" y2="100%">
              <stop offset="0%" stopColor="#7C5CFF" />
              <stop offset="100%" stopColor="#22D3EE" />
            </linearGradient>
          </defs>

          {/* Outer diamond (rotated square) */}
          <rect
            x="18" y="18" width="64" height="64"
            transform="rotate(45 50 50)"
            fill="var(--color-bg-surface)"
            stroke="url(#syvantra-logo-gradient)"
            strokeWidth="5"
          />

          {/* Inner diamond, thinner accent line */}
          <rect
            x="30" y="30" width="40" height="40"
            transform="rotate(45 50 50)"
            fill="none"
            stroke="var(--color-accent-dim)"
            strokeWidth="1.5"
            strokeDasharray="4 2"
            opacity="0.6"
          />

          {/* Letter 'S' stylized as a sharp contour */}
          <path
            d="M 62,25
               H 42
               C 35,25 32,30 32,38
               C 32,45 38,48 46,50
               L 54,52
               C 62,54 68,58 68,66
               C 68,74 61,78 52,78
               H 34"
            stroke="url(#syvantra-logo-gradient)"
            strokeWidth="7"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
      </div>

      {showText && (
        <span className="text-xl md:text-2xl font-black uppercase tracking-widest text-txt-main">
          Syvantra<span className="text-neon-accent">.</span>
        </span>
      )}
    </div>
  );
};
export default Logo;
