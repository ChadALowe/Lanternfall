/* Teaches a chapter while it is being played: one short tip at a time, each shown until it has been done once.
   The tips are <lesson> entries in the chapter: when = the moment it fits, until = the action that finishes it. */
import { N, T } from './data.js';
import { at, dist } from './rules.js';
import { $, el, button, icon } from './ui.js';

const xy = o => [o.x, o.y];
/* each moment answers with what to point at (a tile, or a button's id) and the words to fill in, or null when it isn't that moment */
const MOMENTS = {
  start: ({ G, mode }) => { const k = G.side('ally').find(a => G.base(a).keeper); return mode === 'idle' && !G.side('ally').some(a => a.done) && k ? { tile: xy(k), name: G.base(k).name } : null; },
  selected: ({ G, mode, sel }) => (mode === 'selected' ? { name: G.base(sel).name } : null),
  menu: ({ G, mode, sel }) => (mode === 'menu' && !G.targets(sel).length ? { button: 'wait', name: G.base(sel).name } : null),
  moved: ({ G, mode }) => (mode === 'idle' && G.side('ally').some(a => a.done) ? { button: 'end' } : null),
  reach: ({ G, mode }) => { if (mode !== 'idle') return null; for (const a of G.side('ally').filter(u => !u.done)) for (const s of G.stops(a)) { const [t] = G.targets(a, s); if (t) return { tile: xy(t), name: G.base(a).name, foe: G.base(t).name }; } return null; },
  odds: ({ mode, foe }) => (mode === 'target' && foe ? { button: 'fight' } : null),
  edge: ({ mode, foe, edge }) => (mode === 'target' && foe && edge ? {} : null),
  worn: ({ G, mode }) => { const a = mode === 'idle' && G.side('ally').find(u => { const w = G.weapon(u); return w && w.left < w.uses; }), w = a && G.weapon(a); return a ? { name: G.base(a).name, item: w.name, left: w.left } : null; },
  night: ({ G, mode }) => (mode === 'idle' && G.night ? {} : null),
  lamp: ({ G, mode }) => { const k = mode === 'idle' && G.side('ally').find(a => G.base(a).keeper && !a.done); for (const s of k ? G.stops(k) : []) { const [l] = G.lampsNear(k, false, s); if (l) return { tile: xy(l), name: G.base(k).name }; } return null; },
  hurt: ({ G, mode }, l) => { const h = mode === 'idle' && G.side('ally').find(a => !a.done && G.staves(a).length); for (const s of h ? G.stops(h) : []) { const p = G.patients(h, s).find(q => q.hp <= q.max * l.below); if (p) return { tile: xy(h), healer: G.base(h).name, name: G.base(p).name }; } return null; },
  chest: ({ G, mode }) => { if (mode !== 'idle') return null; const c = G.ch.chests.find((o, i) => !G.s.chests[i] && G.side('ally').some(a => !a.done && G.stops(a).some(s => dist(s, o) === 1))); return c ? { tile: xy(c) } : null; },
  door: ({ G, mode }) => { if (mode !== 'idle') return null; const v = G.ch.visits.find((o, i) => !G.s.visits[i] && G.side('ally').some(a => !a.done && G.stops(a).some(s => at(s.x, s.y) === at(o.x, o.y)))); return v ? { tile: xy(v) } : null; },
  boss: ({ G, mode }, l) => { const b = mode === 'idle' && G.boss(); return b && G.side('ally').some(a => dist(a, b) <= l.near) ? { tile: xy(b), foe: G.base(b).name } : null; },
};
export const moments = Object.keys(MOMENTS);

export class Coach {
  constructor(view, on) { this.view = view; this.on = on; this.shown = null; this.seen = new Set(); }
  /* known = the list of tips already learned; it lives with the party, so it is saved and a retry doesn't repeat them */
  begin(G, known) { this.G = G; this.known = known; this.seen.clear(); this.hide(); }
  hide() { this.shown = null; this.view.hint = null; this.view.top = 0; $('coach').hidden = true; document.querySelectorAll('.nudge').forEach(b => b.classList.remove('nudge')); }
  learn(l) { if (!this.known.includes(l.id)) this.known.push(l.id); }
  /* the player did something: whatever that teaches is learned, asked for or not. Tips that ask for nothing last until the turn ends */
  did(what) { if (this.G && this.known) this.G.ch.lessons.filter(l => (l.until ? l.until === what : what === 'end' && this.seen.has(l.id))).forEach(l => this.learn(l)); }
  /* called whenever the bottom panel changes; state = { mode, sel, foe, edge } */
  look(state) {
    this.hide(); const { G, known } = this; if (!G || !known || !this.on()) return;
    for (const l of G.ch.lessons) { if (known.includes(l.id)) continue; const m = MOMENTS[l.when]({ ...state, G }, l); if (m) { this.show(l, m); return; } }
  }
  show(l, m) {
    this.shown = l.id; this.seen.add(l.id); const box = $('coach'); box.replaceChildren(icon(l.icon), el('p', {}, T(`tip.${l.id}`, m)), button(T('tip.ok'), () => { this.learn(l); this.hide(); }, 'low', 'tipok')); box.style.top = `${$('hud').getBoundingClientRect().bottom + N('tip.gap')}px`; box.hidden = false; this.view.top = box.getBoundingClientRect().bottom;
    if (m.tile) { this.view.hint = m.tile; this.view.ensure(...m.tile); } if (m.button && $(m.button)) $(m.button).classList.add('nudge');
  }
}
