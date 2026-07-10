/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */

import React from 'react';

interface LevelBadgeProps {
  level: number;
  size?: 'sm' | 'md';
  className?: string;
}

// FACEIT-style tiered level shield: each tier gets its own colour + glow,
// independent of the app's own accent gradient — this is what makes the
// badge read as a real rank marker rather than a decorative chip.
const TIER_COLORS: Record<number, { fill: string; glow: string; text: string }> = {
  1: { fill: '#9CA3AF', glow: 'rgba(156, 163, 175, 0.45)', text: '#14121A' },
  2: { fill: '#8A93A6', glow: 'rgba(138, 147, 166, 0.45)', text: '#14121A' },
  3: { fill: '#22D3EE', glow: 'rgba(34, 211, 238, 0.45)', text: '#0A0A10' },
  4: { fill: '#2DD4BF', glow: 'rgba(45, 212, 191, 0.45)', text: '#0A0A10' },
  5: { fill: '#22DD88', glow: 'rgba(34, 221, 136, 0.45)', text: '#0A0A10' },
  6: { fill: '#F2B93B', glow: 'rgba(242, 185, 59, 0.5)', text: '#14121A' },
  7: { fill: '#F0932E', glow: 'rgba(240, 147, 46, 0.5)', text: '#14121A' },
  8: { fill: '#F0542E', glow: 'rgba(240, 84, 46, 0.5)', text: '#FFFFFF' },
  9: { fill: '#E9483C', glow: 'rgba(233, 72, 60, 0.5)', text: '#FFFFFF' },
  10: { fill: '#8B5CF6', glow: 'rgba(139, 92, 246, 0.6)', text: '#FFFFFF' },
};

const SIZE_PX: Record<'sm' | 'md', { w: number; h: number }> = {
  sm: { w: 18, h: 21 },
  md: { w: 26, h: 30 },
};

export const LevelBadge: React.FC<LevelBadgeProps> = ({ level, size = 'sm', className = '' }) => {
  const clamped = Math.min(Math.max(Math.round(level) || 1, 1), 10);
  const tier = TIER_COLORS[clamped];
  const { w, h } = SIZE_PX[size];

  return (
    <span
      className={`inline-flex items-center justify-center flex-shrink-0 ${className}`}
      style={{ width: w, height: h, filter: `drop-shadow(0 0 4px ${tier.glow})` }}
      title={`Level ${clamped}`}
    >
      <svg viewBox="0 0 40 46" width="100%" height="100%" xmlns="http://www.w3.org/2000/svg">
        <path
          d="M20 1 L37 8 V22 C37 33 30 41 20 45 C10 41 3 33 3 22 V8 Z"
          fill={tier.fill}
        />
        <text
          x="20"
          y="28"
          textAnchor="middle"
          fontFamily="var(--font-mono)"
          fontWeight="700"
          fontSize="20"
          fill={tier.text}
        >
          {clamped}
        </text>
      </svg>
    </span>
  );
};
export default LevelBadge;
