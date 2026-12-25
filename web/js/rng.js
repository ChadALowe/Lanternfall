/* Small seeded random source, so a saved game replays the same way. The numbers are the algorithm (mulberry32), not tuning. */
/* eslint-disable no-magic-numbers */
export const next = s => {
  s.seed = (s.seed + 0x6D2B79F5) | 0;
  let t = Math.imul(s.seed ^ (s.seed >>> 15), 1 | s.seed);
  t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
  return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
};
export const percent = s => next(s) * 100;
