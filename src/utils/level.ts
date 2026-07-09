/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */

// Mirrors backend/apps/elo/calculator.py's elo_to_level table exactly —
// keep both in sync if the tier thresholds ever change.
const LEVEL_THRESHOLDS = [0, 800, 1000, 1200, 1400, 1600, 1800, 2000, 2300, 2600];

export function eloToLevel(elo: number): number {
  let level = 1;
  for (let i = 0; i < LEVEL_THRESHOLDS.length; i++) {
    if (elo >= LEVEL_THRESHOLDS[i]) level = i + 1;
  }
  return level;
}
