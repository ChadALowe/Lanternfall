/* Short synthesised effects, described in ui.xml. */
import { sfx } from './data.js';
let ctx = null, noise = null; export const sound = { on: true };
export const unlock = () => { if (!ctx) { const A = window.AudioContext || window.webkitAudioContext; if (!A) return; ctx = new A(); noise = ctx.createBuffer(1, ctx.sampleRate * 2, ctx.sampleRate); const d = noise.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1; } if (ctx.state === 'suspended') ctx.resume().catch(() => {}); };
export const play = id => {
  if (!sound.on || !ctx || ctx.state !== 'running') return; const s = sfx[id]; if (!s) throw new Error(`Missing sound ${id}`);
  const now = ctx.currentTime, end = now + s.ms / 1000, g = ctx.createGain(); g.gain.setValueAtTime(s.gain, now); g.gain.exponentialRampToValueAtTime(s.gain / 1000, end); g.connect(ctx.destination); // eslint-disable-line no-magic-numbers -- ms to s, -60 dB
  let src; if (s.noise) { src = ctx.createBufferSource(); src.buffer = noise; const f = ctx.createBiquadFilter(); f.type = 'lowpass'; f.frequency.setValueAtTime(s.from, now); f.frequency.exponentialRampToValueAtTime(s.to, end); src.connect(f); f.connect(g); } else { src = ctx.createOscillator(); src.type = s.wave; src.frequency.setValueAtTime(s.from, now); src.frequency.exponentialRampToValueAtTime(s.to, end); src.connect(g); }
  src.start(now); src.stop(end);
};
