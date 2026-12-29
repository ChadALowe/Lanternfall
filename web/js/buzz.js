/* A short buzz with a few big moments. <buzz> entries in ui.xml share their id with a sound: ms is a browser pattern, style is for the phone app. */
import { buzzes } from './data.js';
export const feel = { on: true };
const native = () => window.Capacitor?.isNativePlatform?.() && window.Capacitor.Plugins?.Haptics;
export const canBuzz = () => Boolean(native() || (navigator.vibrate && matchMedia('(pointer: coarse)').matches));
export const buzz = id => { const b = buzzes[id]; if (!feel.on || !b || !canBuzz()) return; const h = native(); if (h) h.impact({ style: b.style }).catch(() => {}); else navigator.vibrate(String(b.ms).split(' ').map(Number)); };
