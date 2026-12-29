/* Windows, bars and lists. Frames and icons are pixel art; every word and number comes from data/*.xml. */
import { S, N, T, img, sheets, skins, texts, anims, rules } from './data.js';
import { still, layer, shadeOf } from './view.js';
import { play } from './sound.js';
import { wait } from './clock.js';
import { STATS } from './rules.js';
export const $ = id => document.getElementById(id);
export const el = (tag, props = {}, ...kids) => { const e = document.createElement(tag); for (const [k, v] of Object.entries(props)) if (k === 'on') e.addEventListener('click', v); else if (k === 'class') e.className = v; else if (k in e && k !== 'style') e[k] = v; else e.setAttribute(k, v); e.append(...kids.flat(2).filter(c => c !== null && c !== undefined && c !== false)); return e; };
export const button = (label, on, cls = '', id = '') => el('button', { type: 'button', class: cls, on: ev => { ev.stopPropagation(); play('tap'); on(); }, ...(id ? { id } : {}) }, label);
export const icon = name => { const i = el('i', { class: 'ico', 'aria-hidden': 'true' }); i.style.setProperty('--i', sheets.icons.order.indexOf(name)); return i; };
export const pip = id => el('i', { class: `pip p-${id}`, 'aria-hidden': 'true' });
/* a button with a picture over its word */
export const tool = (name, label, on, cls = '', id = '') => button([icon(name), el('span', {}, label)], on, `tool ${cls}`, id);

/* Frames are cut from the sheet and enlarged by a whole number of screen pixels, so they stay crisp at any size. */
export const applySkin = () => {
  const dpr = devicePixelRatio || 1, k = Math.max(1, Math.round(dpr * N(Math.min(innerWidth, innerHeight) < N('zoom.breakpoint') ? 'ui.small' : 'ui.large'))), root = document.documentElement.style; if (applySkin.k === k && applySkin.dpr === dpr) return; Object.assign(applySkin, { k, dpr, u: k / dpr }); root.setProperty('--u', `${k / dpr}px`);
  for (const [id, s] of Object.entries(skins)) { const g = layer(s.w * k, s.h * k); g.drawImage(img.skin, s.x, s.y, s.w, s.h, 0, 0, s.w * k, s.h * k); const url = `url(${g.canvas.toDataURL()})`; if (s.slice) root.setProperty(`--f-${id}`, `${url} ${s.slice * k} fill / ${s.slice * k / dpr}px stretch`); else { root.setProperty(`--p-${id}`, url); root.setProperty(`--p-${id}-w`, s.w); root.setProperty(`--p-${id}-h`, s.h); } }
};
const canvasOf = (w, h, k, cls) => { const c = el('canvas', { width: w, height: h, class: cls }), g = c.getContext('2d'); g.imageSmoothingEnabled = false; c.style.width = `${w * k}px`; c.style.height = `${h * k}px`; return [c, g]; };
export const face = (who, zoom) => { const p = sheets.portrait, [c, g] = canvasOf(p.w, p.h, zoom, 'face'), im = img[`${who}_portrait`]; if (im) g.drawImage(im, 0, 0, p.w, p.h, 0, 0, p.w, p.h); return c; };
/* a small framed likeness: a painted face for people, the map figure for everything else */
export const bust = (who, look = who) => {
  const { k, dpr } = applySkin, im = img[`${who}_portrait`], b = im ? sheets[`bust.${who}`] || sheets.bust : sheets.token, [c, g] = canvasOf(b.w, b.h, Math.max(1, im ? Math.floor(k / 2) : k) / dpr, 'bust'), id = `${look}_map_idle`;
  if (im) g.drawImage(im, b.x, b.y, b.w, b.h, 0, 0, b.w, b.h); else g.drawImage(rules.units[who]?.of ? shadeOf(id) : img[id], b.x, b.y + anims[id].h, b.w, b.h, 0, 0, b.w, b.h); return c;
};
const speaker = (G, who) => ({ name: G.rules.units[who] ? G.rules.units[who].name : T(`who.${who}`), side: G.rules.units[who] ? G.rules.units[who].side : 'ally' });

export class UI {
  constructor(view) { this.view = view; this.changed = () => {}; }
  panel(cls, ...kids) { const box = $('panel'), list = kids.flat().filter(Boolean); box.className = cls || ''; box.replaceChildren(...list); box.hidden = !list.length; box.scrollTop = 0; this.measure(box); this.changed(list.length > 0); }
  /* tells the camera how much of the screen a panel is covering */
  measure(box) { const r = box.getBoundingClientRect(), side = document.body.classList.contains('dock') && box.id !== 'say'; this.view.inset = r.height ? { r: side ? innerWidth - r.left : 0, b: side ? 0 : innerHeight - r.top } : { r: 0, b: 0 }; }
  meter(u, after = u.hp) { const now = el('i'), left = el('b'), pc = v => `${Math.max(0, v) / u.max * 100}%`; now.style.width = pc(u.hp); left.style.width = pc(after); return el('div', { class: `meter ${u.side}` }, now, left); } // eslint-disable-line no-magic-numbers -- percent
  hp(u, after) { return el('div', { class: 'hp' }, el('span', {}, T('stat.hp')), this.meter(u, after), el('b', {}, `${u.hp}/${u.max}`)); }
  uses(it, d) { return el('span', { class: `uses${it.uses <= Math.max(1, d.uses * N('wear.low')) ? ' low' : ''}` }, `${it.uses}/${d.uses}`); }

  /* the plate that heads every unit panel */
  unit(P, u, more) {
    const w = P.weapon(u) || P.staves(u)[0], it = w && u.items[w.i];
    return el('div', { class: 'unit' }, bust(u.id, P.look(u)), el('div', { class: 'who' }, el('div', { class: 'name' }, el('b', {}, P.base(u).name), el('span', {}, `${P.role(u)} · ${T('level', { level: u.level })}`)), this.hp(u), el('div', { class: 'held' }, w ? [icon(w.icon), el('span', {}, w.name), u.side === 'ally' ? this.uses(it, w) : null] : el('span', {}, T('unarmed')))), more || null);
  }
  stats(P, u, up) { return el('dl', { class: 'stats' }, [...STATS, 'move'].map((k, i) => el('div', { class: up && up[i] ? 'up' : '' }, el('dt', {}, T(`stat.${k}`)), el('dd', {}, String(k === 'hp' ? u.max : u[k]), up && up[i] ? [pip('up'), el('em', {}, `+${up[i]}`)] : null)))); }
  facts(P, d) {
    if (d.kind !== 'weapon') return T('item.one', { text: d.text.replace('{level}', P.n('promote.level')) }); if (d.heals) return T('item.staff', { text: d.text, max: d.max });
    return `${d.text} ${T('item.weapon', { might: d.might, hit: `${d.hit >= 0 ? '+' : ''}${d.hit}`, crit: d.crit, range: d.min === d.max ? d.min : `${d.min}–${d.max}` })}`;
  }
  row(P, it, { on, picked, tag, price, id }) { const d = P.def(it.id); return button([icon(d.icon), el('span', { class: 'what' }, el('b', {}, d.name), tag ? el('em', {}, tag) : null), price !== undefined ? el('span', { class: 'price' }, icon('coins'), String(price)) : null, this.uses(it, d)], on, `item${picked ? ' on' : ''}`, id); }
  tagOf(P, u, i) { const w = P.weapon(u), d = P.def(u.items[i].id); return w && w.i === i ? T('tag.equipped') : d.kind === 'weapon' && !P.can(u, d) ? T('tag.cannot') : ''; }
  bag(P, u, picked, on, prefix = 'item') { const n = P.n('bag.size'); return el('div', { class: 'bag' }, Array.from({ length: n }, (_, i) => (u.items[i] ? this.row(P, u.items[i], { on: () => on(i), picked: picked === i, tag: this.tagOf(P, u, i), id: `${prefix}-${i}` }) : el('div', { class: 'item empty' }, T('slot.empty'))))); }

  /* who does what to whom, before anyone commits */
  forecast(G, a, d, f, arms, pick, choose, buttons) {
    const col = (u, q, foe, p) => {
      const w = q && G.def(q.weapon), most = foe ? foe.damage * foe.times : 0, after = Math.max(0, u.hp - most), line = (k, v, cls = '') => el('div', { class: cls }, el('dt', {}, T(`stat.${k}`)), el('dd', {}, v));
      return el('div', { class: `side ${u.side}` }, el('div', { class: 'name' }, bust(u.id, G.look(u)), el('b', {}, G.base(u).name)), this.hp(u, after), el('div', { class: 'held' }, w ? [icon(w.icon), el('span', {}, w.name), q.edge ? pip(q.edge > 0 ? 'up' : 'down') : null] : el('span', {}, T(G.weapon(u) ? 'stat.nocounter' : 'unarmed'))),
        q ? el('dl', {}, line('damage', q.times > 1 ? `${q.damage} × ${q.times}` : String(q.damage), q.bane ? 'bane' : ''), line('hit', `${q.hit}%`), line('crit', `${q.crit}%`)) : null, p);
    };
    const notes = [f.a.bane && T(G.base(d).of ? 'note.echo' : 'note.bane'), f.a.ward > 0 && T('note.ward', { n: f.a.ward }), G.base(d).lured && !G.litFor(a, a) && T('note.unseen'), f.a.pal && T('note.pal', { name: G.rules.units[f.a.pal.id].name, hit: f.a.pal.rank.hit }), f.a.edge > 0 && T('edge.good'), f.a.edge < 0 && T('edge.bad'), f.a.left <= f.a.times && T('note.breaks', { name: G.def(f.a.weapon).name })].filter(Boolean);
    this.panel('paper versus', el('div', { class: 'cols' }, col(a, f.a, f.d), col(d, f.d, f.a)), arms.length > 1 ? el('div', { class: 'arms' }, arms.map((w, i) => { const b = button([icon(w.icon), this.uses({ uses: w.left }, w)], () => choose(i), i === pick ? 'chip on' : 'chip', `arm-${i}`); b.setAttribute('aria-label', w.name); b.setAttribute('aria-pressed', i === pick); return b; })) : null, notes.length ? el('p', { class: 'note' }, notes.join('. ')) : null, el('div', { class: 'row' }, buttons));
  }
  /* turn, lamps, and whatever this chapter is counting down to */
  hud(G) {
    $('turn').textContent = T('turn', { turn: G.s.turn }); const lit = G.s.lamps.filter(l => l.lit).length, clocks = [['toll.in', 'bell', G.tollIn()], [G.high ? 'tide.out' : 'tide.in', 'tide', G.tideIn()], ['dawn.in', 'sunrise', G.dawnIn()], ['twin.in', 'twin', G.riseIn()], ['ward.in', 'ward', Math.max(0, ...G.side('foe').map(f => G.ward(f)))], ['nets.in', 'net', G.s.freed.filter(f => !f).length], ['out.in', 'rungs', G.ch.win === 'escape' ? G.side('ally').length : 0]].filter(c => c[2]);
    $('lamps').replaceChildren(...G.s.lamps.map(l => pip(l.lit ? 'lit' : 'out')), ...clocks.map(([, pic, n]) => el('span', { class: 'toll' }, icon(pic), String(n)))); $('lamps').setAttribute('aria-label', [T('lamps', { lit, all: G.s.lamps.length }), ...clocks.map(([id, , n]) => T(id, { n }))].join('. '));
  }
  async banner(text, side, sub) { const b = $('banner'); b.replaceChildren(el('b', {}, text), ...(sub ? [el('span', {}, sub)] : [])); b.className = side; b.hidden = false; await wait(N(sub ? 'title.ms' : 'banner.ms')); b.hidden = true; }
  async toast(text, pic) { const b = $('toast'); b.replaceChildren(...(pic ? [icon(pic)] : []), el('span', {}, text)); b.hidden = false; const mine = this.toasting = Symbol('toast'); await wait(N('toast.ms')); if (this.toasting === mine) b.hidden = true; }

  /* Dialogue: tap once to finish the line, again for the next */
  talk(G, all, spot) {
    const lost = new Set(G.lost ? G.lost() : []), lines = all.filter(l => !lost.has(l.who)); if (!lines.length) return Promise.resolve();
    return new Promise(done => {
      const box = $('talk'), zoom = applySkin.u; let i = -1, shown = 0, last = 0, raf = 0, text = '', cv = null, who = ''; box.hidden = false; document.body.classList.add('talking');
      const body = el('span', { class: 'line' }), name = el('b', { class: 'plate' }), next = el('button', { type: 'button', id: 'say', class: 'say paper' }, body, pip('moth')), holder = el('div', { class: 'holder' }), skip = button(T('talk.skip'), () => finish(), '', 'skip'); box.replaceChildren(el('div', { class: 'stand' }, holder, skip), name, next);
      const finish = () => { cancelAnimationFrame(raf); box.hidden = true; document.body.classList.remove('talking'); this.measure($('panel')); done(); };
      const step = () => { if (shown < text.length) { shown = text.length; return; } i += 1; if (i >= lines.length) { finish(); return; } play('tap'); ({ who, text } = lines[i]); shown = still ? text.length : 0; const s = speaker(G, who); name.textContent = s.name; cv = face(who, zoom); holder.replaceChildren(cv); box.className = s.side; };
      const tick = now => { const dt = last ? now - last : 0; last = now; shown = Math.min(text.length, shown + dt / N('talk.charMs')); const s = text.slice(0, Math.floor(shown)); if (body.textContent !== s) body.textContent = s; const p = sheets.portrait, f = !still && now % N('talk.blinkEveryMs') < N('talk.blinkMs') ? 1 : shown < text.length && Math.floor(now / N('talk.mouthMs')) % 2 ? 2 : 0, g = cv.getContext('2d'); g.clearRect(0, 0, p.w, p.h); g.drawImage(img[`${who}_portrait`], f * p.w, 0, p.w, p.h, 0, 0, p.w, p.h); next.classList.toggle('ready', shown >= text.length); raf = requestAnimationFrame(tick); };
      next.addEventListener('click', step); step(); raf = requestAnimationFrame(tick); next.focus({ preventScroll: true }); this.measure(next); if (spot) this.view.focus(...spot);
    });
  }
  modal(cls, ...kids) { const m = $('modal'); const fresh = m.hidden || m.dataset.kind !== cls; m.dataset.kind = cls; m.className = cls; m.replaceChildren(el('div', { class: 'sheet paper' }, ...kids)); m.hidden = false; if (fresh) m.scrollTop = 0; const f = m.querySelector('.go') || m.querySelector('button'); if (f) f.focus({ preventScroll: true }); }
  close() { $('modal').hidden = true; }

  /* who a hero is close to, and what it does for them */
  friends(P, u) { const all = u.side === 'ally' ? P.friendsOf(u) : []; return all.length ? el('div', { class: 'friends' }, all.map(f => el('div', {}, bust(f.id), el('b', {}, P.rules.units[f.id].name), el('small', {}, T(f.rank.damage ? 'bond.gives.more' : 'bond.gives', { ...f.rank, rank: f.rank.name, n: P.n('bond.range') }))))) : null; }
  /* everything there is to know about one unit */
  status(P, u, back) {
    const b = P.base(u), promo = P.promo(u), perk = promo && P.rules.perks[promo.perk], art = img[`${u.id}_portrait`];
    this.modal('status', el('div', { class: 'top' }, art ? face(u.id, applySkin.u) : bust(u.id, P.look(u)), el('div', { class: 'who' }, el('h2', {}, b.name), el('p', {}, P.role(u)), el('p', {}, T('level', { level: u.level }), u.side === 'ally' ? el('em', {}, T('stat.xpof', { xp: u.xp, all: P.n('xp.level') })) : null), this.hp(u))), this.stats(P, u),
      el('div', { class: 'list' }, u.items.map((it, i) => el('div', { class: 'item' }, icon(P.def(it.id).icon), el('span', { class: 'what' }, el('b', {}, P.def(it.id).name), el('small', {}, this.tagOf(P, u, i) || this.facts(P, P.def(it.id)))), u.side === 'ally' ? this.uses(it, P.def(it.id)) : null))), u.drop ? el('p', {}, T('drops', { name: P.def(u.drop).name })) : null,
      perk ? el('p', {}, u.tier ? T('perk.has', perk) : T('perk.will', { role: promo.role, level: P.n('promote.level'), text: perk.text })) : null, this.friends(P, u), button(T('act.close'), back, 'go', 'statusok'));
  }
  /* stats tick up one at a time */
  async grow(P, u, up, title, note) {
    const now = [...STATS.map(k => (k === 'hp' ? u.max : u[k])), u.move], cells = [...STATS, 'move'].map((k, i) => { const dd = el('dd', {}, String(now[i] - (up[i] || 0))); return { k, i, dd, box: el('div', {}, el('dt', {}, T(`stat.${k}`)), dd) }; }); let quick = false, go = null; const ok = new Promise(r => { go = r; });
    this.modal('level', el('div', { class: 'top' }, face(u.id, applySkin.u), el('div', { class: 'who' }, el('h2', {}, P.base(u).name), el('p', {}, title))), el('dl', { class: 'stats' }, cells.map(c => c.box)), note ? el('p', { class: 'note' }, note) : null, button(T('talk.next'), () => { if (quick) { this.close(); go(); } quick = true; }, 'go', 'levelok'));
    for (const c of cells) if (up[c.i]) { if (!quick) await wait(N('level.tickMs')); play('tick'); c.dd.replaceChildren(String(now[c.i]), pip('up'), el('em', {}, `+${up[c.i]}`)); c.box.className = 'up'; } quick = true; await ok;
  }
  levelUp(G, u, up) { play('level'); return this.grow(G, u, up, T('levelup', { level: u.level })); }
  how(back) { const list = Object.keys(texts).filter(k => k.startsWith('how.') && k !== 'how.title'); this.modal('how', el('h2', {}, T('how.title')), el('ol', {}, ...list.map(k => el('li', {}, T(k, { level: rules.keys['promote.level'] })))), button(T('act.close'), back, 'go', 'howok')); }
  static gold() { return S('css.gold'); }
}
