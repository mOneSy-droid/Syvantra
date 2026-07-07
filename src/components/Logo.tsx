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
        <div className="absolute inset-0 rounded-full bg-neon-accent opacity-20 blur-md pointer-events-none animate-pulse"></div>
        
        <svg
          width="100%"
          height="100%"
          viewBox="0 0 100 100"
          fill="none"
          xmlns="http://www.w3.org/2000/svg"
        >
          {/* Shield Shield Border */}
          <polygon
            points="50,5 90,20 90,60 50,95 10,60 10,20"
            fill="var(--color-bg-surface)"
            stroke="var(--color-accent)"
            strokeWidth="5"
            strokeLinejoin="round"
          />
          
          {/* Glowing internal lines */}
          <polygon
            points="50,12 82,24 82,56 50,85 18,56 18,24"
            fill="none"
            stroke="var(--color-accent-dim)"
            strokeWidth="1.5"
            strokeDasharray="4 2"
            opacity="0.6"
          />

          {/* Letter 'S' stylized as a thunderbolt / sharp contour */}
          <path
            d="M 62,25 
               H 42
               C 35,25 32,30 32,38
               C 32,45 38,48 46,50
               L 54,52
               C 62,54 68,58 68,66
               C 68,74 61,78 52,78
               H 34"
            stroke="var(--color-accent)"
            strokeWidth="7"
            strokeLinecap="round"
            strokeLinejoin="round"
          />

          {/* Core high-tech diagonal lightning strike */}
          <path
            d="M 52,22 L 35,50 H 51 L 43,76 L 68,46 H 49 L 58,22"
            fill="var(--color-accent)"
            opacity="0.95"
            style={{ mixBlendMode: 'screen' }}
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
