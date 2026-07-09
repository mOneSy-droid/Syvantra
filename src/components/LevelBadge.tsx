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

const SIZE_CLASSES: Record<'sm' | 'md', string> = {
  sm: 'text-[9px] px-1.5 py-0.5 gap-0.5',
  md: 'text-xs px-2.5 py-1 gap-1',
};

export const LevelBadge: React.FC<LevelBadgeProps> = ({ level, size = 'sm', className = '' }) => {
  return (
    <span
      className={`inline-flex items-center justify-center font-mono font-black uppercase tracking-wider text-black angled-top-right ${SIZE_CLASSES[size]} ${className}`}
      style={{ background: 'var(--gradient-accent)' }}
    >
      LVL {level}
    </span>
  );
};
export default LevelBadge;
