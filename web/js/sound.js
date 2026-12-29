/* Everything you hear. Effects are described in ui.xml, tunes and instruments in music.xml; all of it is synthesised here. */
import { N, sfx, music } from './data.js';
import { buzz } from './buzz.js';
let ctx = null, noise = null, out = null; const waves = new Map(); export const sound = { sfx: 0, music: 0, track: null, want: null };      // sfx and music are volumes, 0 to volume.max
const M = k => Number(music.keys[k]);
const { PI } = Math, A4_HZ = 440, OCTAVE = 12, MS = 1000, QUIET = 0.0001, MINUTE = 60;
const hz = semis => A4_HZ * 2 ** (semis / OCTAVE);

/* the mixing desk: effects and music meet in a limiter, with one shared room echo */
export const desk = c => {
  const end = c.createDynamicsCompressor(); end.connect(c.destination); const bus = g => { const n = c.createGain(); n.gain.value = g; n.connect(end); return n; };
  const len = Math.floor(c.sampleRate * M('reverb.seconds')), ir = c.createBuffer(2, len, c.sampleRate); for (let ch = 0; ch < 2; ch++) { const d = ir.getChannelData(ch); for (let i = 0; i < len; i++) d[i] = (Math.random() * 2 - 1) * (1 - i / len) ** M('reverb.decay'); }
  const wet = c.createConvolver(); wet.buffer = ir; const back = bus(M('reverb.gain')); wet.connect(back);
  const hiss = c.createBuffer(1, c.sampleRate * 2, c.sampleRate), h = hiss.getChannelData(0); for (let i = 0; i < h.length; i++) h[i] = Math.random() * 2 - 1; const send = () => { const n = c.createGain(); n.connect(wet); return n; }; return { sfx: bus(M('sfx.gain')), music: bus(M('music.gain')), wet, hiss, send: { sfx: send(), music: send() } };
};
const waveOf = (c, id, duty = 1 / 2) => {      // pulse waves of any width, and a small organ stop
  const k = `${id}${duty}`; if (waves.has(k) && waves.get(k).c === c) return waves.get(k).w; const n = M('wave.partials'), im = new Float32Array(n + 1), re = new Float32Array(n + 1); for (let i = 1; i <= n; i++) { if (id === 'organ') im[i] = Number.isInteger(Math.log2(i)) ? 1 / Math.sqrt(i) : 0; else re[i] = 2 / (i * PI) * Math.sin(PI * i * duty); }
  const w = c.createPeriodicWave(re, im); waves.set(k, { c, w }); return w;
};
/* one note of one instrument, scheduled ahead of time; returns when it has died away */
export const note = (c, d, inst, pitch, at, len, gain, dest) => {
  const v = c.createGain(), end = at + Math.max(len, inst.a), stop = end + inst.r, src = [], top = inst.gain * gain, held = Math.max(QUIET, top * inst.s); v.gain.setValueAtTime(QUIET, at); v.gain.linearRampToValueAtTime(top, at + inst.a);
  const settled = at + inst.a + inst.d; if (end >= settled) { v.gain.exponentialRampToValueAtTime(held, settled); v.gain.setValueAtTime(held, end); } else v.gain.exponentialRampToValueAtTime(top * (held / top) ** ((end - at - inst.a) / inst.d), end); v.gain.exponentialRampToValueAtTime(QUIET, stop);
  let into = v; if (inst.open) { const f = c.createBiquadFilter(); f.type = 'lowpass'; f.frequency.setValueAtTime(inst.open, at); f.frequency.exponentialRampToValueAtTime(inst.cut, at + inst.a + inst.d); f.connect(v); into = f; }
  if (inst.noise) { const n = c.createBufferSource(); n.buffer = d.hiss; n.loop = true; n.connect(into); src.push(n); } else for (const off of inst.two ? [-inst.two / 2, inst.two / 2] : [0]) {
    const o = c.createOscillator(); if (['pulse', 'organ'].includes(inst.wave)) o.setPeriodicWave(waveOf(c, inst.wave, inst.duty)); else o.type = inst.wave; o.detune.value = off; o.connect(into); src.push(o);
    if (inst.drum) { const [f, t] = inst.drum.split(':').map(Number); o.frequency.setValueAtTime(f, at); o.frequency.exponentialRampToValueAtTime(t, at + inst.d); } else o.frequency.value = hz(pitch);
    if (inst.fm) { const [ratio, depth] = inst.fm.split(':').map(Number), m = c.createOscillator(), a = c.createGain(); m.frequency.value = hz(pitch) * ratio; a.gain.setValueAtTime(hz(pitch) * depth, at); a.gain.exponentialRampToValueAtTime(1, at + inst.d); m.connect(a); a.connect(o.frequency); src.push(m); }
    if (inst.vib) { const [rate, cents] = inst.vib.split(':').map(Number), m = c.createOscillator(), a = c.createGain(); m.frequency.value = rate; a.gain.value = cents; m.connect(a); a.connect(o.detune); src.push(m); }
  }
  v.connect(dest.dry); if (inst.rev) { const w = c.createGain(); w.gain.value = inst.rev; v.connect(w); w.connect(dest.wet); } src.forEach(s => { s.start(at); s.stop(stop); }); src[0].onended = () => v.disconnect(); return stop;
};

/* A tune keeps its place when another one interrupts it, so the map music carries on after a fight. */
const decks = new Map();
class Deck {
  constructor(id) { this.t = music.tracks[id]; this.id = id; this.beat = 0; this.dry = ctx.createGain(); this.wet = ctx.createGain(); this.dry.connect(out.music); this.wet.connect(out.send.music); this.level(QUIET, 0); this.live = false; }
  level(v, secs) { for (const g of [this.dry.gain, this.wet.gain]) { const now = ctx.currentTime, was = Math.max(QUIET, g.value); g.cancelScheduledValues(now); g.setValueAtTime(was, now); g.linearRampToValueAtTime(v, now + secs); } }
  start(secs) { this.live = true; this.zero = ctx.currentTime + M('music.look') - this.beat * this.beatSec(); if (this.t.once) { this.beat = 0; this.zero = ctx.currentTime + M('music.look'); } this.next = this.t.parts.map(() => null); this.from = this.beat; this.level(1, secs); this.pump(); }
  stop(secs) { this.beat = this.t.once ? 0 : (ctx.currentTime - this.zero) / this.beatSec() % this.t.beats; this.live = false; this.level(QUIET, secs); }
  beatSec() { return MINUTE / this.t.bpm; }
  pump() {      // hand the next fraction of a second of notes to the audio clock
    const bs = this.beatSec(), until = (ctx.currentTime + M('music.ahead') - this.zero) / bs; if (this.t.once && this.from >= this.t.beats) { if (ctx.currentTime - this.zero > this.t.beats * bs) this.over = true; return; }
    for (const p of this.t.parts) { const lap0 = Math.floor(this.from / p.beats), lap1 = Math.floor(until / p.beats); for (let lap = lap0; lap <= lap1; lap++) for (const n of p.notes) { const b = lap * p.beats + n.at; if (b < this.from || b >= until || (this.t.once && b >= this.t.beats)) continue; const at = Math.max(ctx.currentTime, this.zero + b * bs), g = p.gain * (this.t.gain || 1); if (n.drum) note(ctx, out, music.insts[n.drum], 0, at, n.len * bs, g, this); else n.pitch.forEach(q => note(ctx, out, music.insts[p.inst], q, at, n.len * bs, g, this)); } }
    this.from = until;
  }
}
const settle = () => {      // make what is playing match what should be playing
  if (!ctx || ctx.state !== 'running') return; const id = sound.music ? sound.want : null, cur = sound.track; if (cur && cur.id === id) return; if (cur) cur.stop(id ? M('music.fade') : M('music.cut')); sound.track = null; if (!id) return;
  if (!music.tracks[id]) throw new Error(`Missing track ${id}`); if (!decks.has(id)) decks.set(id, new Deck(id)); const d = decks.get(id); d.over = false; sound.track = d; d.start(cur ? M('music.fade') : M('music.cut'));
};
export const tune = (id, fresh = false) => { sound.want = id; if (fresh && decks.has(id) && sound.track !== decks.get(id)) decks.get(id).beat = 0; settle(); };
/* volume.start is the level everything was mixed at */
const mix = () => { if (out) for (const k of ['sfx', 'music']) { const v = (sound[k] / N('volume.start')) ** N('volume.curve'); out[k].gain.value = M(`${k}.gain`) * v; out.send[k].gain.value = v; } };
export const setVolume = (kind, v) => { sound[kind] = v; mix(); settle(); };
export const unlock = () => {
  if (!ctx) { const A = window.AudioContext || window.webkitAudioContext; if (!A) return; ctx = new A(); out = desk(ctx); noise = out.hiss; mix(); setInterval(() => { if (ctx.state === 'running' && sound.track && sound.track.live) sound.track.pump(); }, M('music.lookMs')); document.addEventListener('visibilitychange', () => { if (document.hidden) ctx.suspend().catch(() => {}); else ctx.resume().then(settle).catch(() => {}); }); }
  if (ctx.state === 'suspended') ctx.resume().then(settle).catch(() => {}); else settle();
};
/* an effect is one or more layers: a swept tone or swept noise, optionally wobbling, late, or sent to the echo */
const layerOf = s => {
  const now = ctx.currentTime + (s.wait || 0) / MS, end = now + s.ms / MS, g = ctx.createGain(); if (s.soft) { g.gain.setValueAtTime(QUIET, now); g.gain.linearRampToValueAtTime(s.gain, now + s.soft / MS); } else g.gain.setValueAtTime(s.gain, now); g.gain.exponentialRampToValueAtTime(s.gain / MS, end); g.connect(out.sfx); if (s.echo) { const w = ctx.createGain(); w.gain.value = s.echo; g.connect(w); w.connect(out.send.sfx); }
  const f = ctx.createBiquadFilter(); let src, bend; if (s.noise) { src = ctx.createBufferSource(); src.buffer = noise; src.loop = true; f.type = s.band ? 'bandpass' : 'lowpass'; if (s.band) f.Q.value = s.band; bend = f.frequency; src.connect(f); f.connect(g); } else { src = ctx.createOscillator(); if (s.duty) src.setPeriodicWave(waveOf(ctx, 'pulse', s.duty)); else src.type = s.wave; bend = src.frequency; if (s.dull) { f.type = 'lowpass'; f.frequency.value = s.dull; src.connect(f); f.connect(g); } else src.connect(g); }
  bend.setValueAtTime(s.from, now); bend.exponentialRampToValueAtTime(s.to, end); if (s.wob) { const [rate, depth] = s.wob.split(':').map(Number), m = ctx.createOscillator(), a = ctx.createGain(); m.frequency.value = rate; a.gain.value = depth; m.connect(a); a.connect(s.noise ? f.detune : src.detune); m.start(now); m.stop(end); } src.start(now); src.stop(end);
};
export const play = id => { buzz(id); if (!sound.sfx || !ctx || ctx.state !== 'running') return; const s = sfx[id]; if (!s) throw new Error(`Missing sound ${id}`); s.forEach(layerOf); };
export const seconds = id => { const t = music.tracks[id]; return t.beats * MINUTE / t.bpm; };
