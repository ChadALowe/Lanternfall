/* Panels, dialogue and menus: ordinary page elements over the canvas. */
import { N, T, img, sheets } from './data.js';
import { still } from './view.js';
import { play } from './sound.js';
import { wait } from './clock.js';
export const $ = id => document.getElementById(id);
export const el = (tag, props = {}, ...kids) => { const e = document.createElement(tag); for (const [k, v] of Object.entries(props)) if (k === 'on') e.addEventListener('click', v); else if (k === 'class') e.className = v; else if (k in e && k !== 'style') e[k] = v; else e.setAttribute(k, v); e.append(...kids.flat().filter(c => c !== null && c !== undefined && c !== false)); return e; };
export const button = (label, on, cls = '', id = '') => el('button', { type: 'button', class: cls, on: ev => { ev.stopPropagation(); play('tap'); on(); }, ...(id ? { id } : {}) }, label);
export const face = (who, zoom) => { const p = sheets.portrait, c = el('canvas', { width: p.w, height: p.h, class: 'face' }), g = c.getContext('2d'); g.imageSmoothingEnabled = false; const im = img[`${who}_portrait`]; if (im) g.drawImage(im, 0, 0, p.w, p.h, 0, 0, p.w, p.h); c.style.width = `${p.w * zoom}px`; c.style.height = `${p.h * zoom}px`; return c; };

export class UI {
  constructor(view) { this.view = view; }
  panel(...kids) { $('panel').replaceChildren(...kids.flat().filter(Boolean)); $('panel').hidden = !kids.flat().filter(Boolean).length; this.measure($('panel')); }
  /* tells the camera how much of the screen a panel is covering */
  measure(box) { const r = box.getBoundingClientRect(), side = document.body.classList.contains('dock') && box.id === 'panel'; this.view.inset = r.height ? { r: side ? innerWidth - r.left : 0, b: side ? 0 : innerHeight - r.top } : { r: 0, b: 0 }; }
  meter(u) { const fill = el('i'); fill.style.width = `${u.hp / u.max * 100}%`; return el('div', { class: `meter ${u.side}` }, fill); } // eslint-disable-line no-magic-numbers -- percent
  card(G, u, hint) {
    const b = G.base(u), w = G.weapon(u), stat = (k, v) => el('div', {}, el('dt', {}, T(`stat.${k}`)), el('dd', {}, String(v)));
    return el('div', { class: 'card' }, img[`${u.id}_portrait`] ? face(u.id, this.view.fixed / 2) : null, el('div', { class: 'info' },
      el('div', { class: 'name' }, el('b', {}, b.name), el('span', {}, `${b.role}, ${T('level', { level: u.level })}`)), el('div', { class: 'hp' }, this.meter(u), el('span', {}, `${u.hp}/${u.max}`)),
      el('dl', {}, stat('attack', w.heals ? G.healing(u) : u.power + w.might), stat('skill', u.skill), stat('speed', u.speed), stat('defense', u.defense), stat('move', u.move)),
      el('p', {}, w.name, u.side === 'ally' && G.litFor(u, u) ? el('em', {}, T('light.in')) : null), hint ? el('p', { class: 'hint' }, hint) : null));
  }
  forecast(G, a, d, f, buttons) {
    const col = (u, q) => el('div', { class: `side ${u.side}` }, el('b', {}, G.base(u).name), el('div', { class: 'hp' }, this.meter(u), el('span', {}, `${u.hp}/${u.max}`)), q ? el('dl', {}, ...[['damage', q.times > 1 ? `${q.damage} × ${q.times}` : q.damage], ['hit', `${q.hit}%`], ['crit', `${q.crit}%`]].map(([k, v]) => el('div', {}, el('dt', {}, T(`stat.${k}`)), el('dd', {}, String(v))))) : el('p', {}, T('stat.nocounter')), q && q.edge ? el('p', { class: q.edge > 0 ? 'good' : 'bad' }, T(q.edge > 0 ? 'edge.good' : 'edge.bad')) : null);
    this.panel(el('div', { class: 'versus' }, col(a, f.a), col(d, f.d)), el('div', { class: 'row' }, buttons));
  }
  hud(G) { $('turn').textContent = T('turn', { turn: G.s.turn }); $('lamps').textContent = T('lamps', { lit: G.s.lamps.filter(l => l.lit).length, all: G.s.lamps.length }); }
  async banner(text, side) { const b = $('banner'); b.textContent = text; b.className = side; b.hidden = false; await this.pause(N('banner.ms')); b.hidden = true; }
  async toast(text) { const b = $('toast'); b.textContent = text; b.hidden = false; const mine = this.toasting = Symbol('toast'); await this.pause(N('toast.ms')); if (this.toasting === mine) b.hidden = true; }
  pause(ms) { return wait(ms); }

  /* Dialogue: tap once to finish the line, again for the next */
  talk(G, lines, spot) {
    return new Promise(done => {
      const box = $('talk'); let i = -1, shown = 0, last = 0, raf = 0, text = '', cv = null, who = ''; box.hidden = false;
      const body = el('span', { class: 'line' }), name = el('b'), next = el('button', { type: 'button', id: 'say', class: 'say' }, name, body), holder = el('div', { class: 'holder' }), skip = button(T('talk.skip'), () => finish(), 'quiet', 'skip'); box.replaceChildren(el('div', { class: 'stand' }, holder, skip), next);
      const finish = () => { cancelAnimationFrame(raf); box.hidden = true; this.measure($('panel')); done(); };
      const step = () => { if (shown < text.length) { shown = text.length; return; } i += 1; if (i >= lines.length) { finish(); return; } play('tap'); ({ who, text } = lines[i]); shown = still ? text.length : 0; name.textContent = G.rules.units[who].name; cv = face(who, this.view.fixed); holder.replaceChildren(cv); box.className = G.rules.units[who].side; };
      const tick = now => { const dt = last ? now - last : 0; last = now; shown = Math.min(text.length, shown + dt / N('talk.charMs')); const s = text.slice(0, Math.floor(shown)); if (body.textContent !== s) body.textContent = s; const p = sheets.portrait, f = !still && now % N('talk.blinkEveryMs') < N('talk.blinkMs') ? 1 : shown < text.length && Math.floor(now / N('talk.mouthMs')) % 2 ? 2 : 0, g = cv.getContext('2d'); g.clearRect(0, 0, p.w, p.h); g.drawImage(img[`${who}_portrait`], f * p.w, 0, p.w, p.h, 0, 0, p.w, p.h); raf = requestAnimationFrame(tick); };
      next.addEventListener('click', step); step(); raf = requestAnimationFrame(tick); next.focus({ preventScroll: true }); this.measure(next); if (spot) this.view.focus(...spot);
    });
  }
  modal(cls, ...kids) { const m = $('modal'); const fresh = m.hidden || m.className !== cls; m.className = cls; m.replaceChildren(el('div', { class: 'sheet' }, ...kids)); m.hidden = false; if (fresh) m.scrollTop = 0; const f = m.querySelector('button'); if (f) f.focus({ preventScroll: true }); }
  close() { $('modal').hidden = true; }
  levelUp(G, u, up) {
    return new Promise(done => { play('level'); const keys = ['hp', 'power', 'skill', 'speed', 'defense'], now = [u.max, u.power, u.skill, u.speed, u.defense];
      this.modal('level', el('div', { class: 'card' }, face(u.id, this.view.fixed / 2), el('div', { class: 'info' }, el('h2', {}, T('levelup', { name: G.base(u).name, level: u.level })), el('dl', {}, ...keys.map((k, i) => el('div', { class: up[i] ? 'up' : '' }, el('dt', {}, T(`stat.${k}`)), el('dd', {}, String(now[i]), up[i] ? el('em', {}, ` +${up[i]}`) : null)))))), button(T('talk.next'), () => { this.close(); done(); }, 'go', 'levelok')); });
  }
  how(back) { this.modal('how', el('h2', {}, T('how.title')), el('ol', {}, ...Object.keys(this.howKeys()).map(k => el('li', {}, T(k)))), button(T('act.close'), back, 'go', 'howok')); }
  howKeys() { const out = {}; for (let i = 1; ; i++) { try { T(`how.${i}`); } catch { return out; } out[`how.${i}`] = 1; } }
}
