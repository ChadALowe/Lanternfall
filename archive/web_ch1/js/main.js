/* Lanternfall: input, turns and story. Rules live in rules.js, every number and word in data/*.xml. */
import { S, N, T, keys, texts, rules, chapter, loadData, loadImages } from './data.js';
import { Game, at, dist } from './rules.js';
import { View } from './view.js';
import { Battle } from './battle.js';
import { UI, $, el, button } from './ui.js';
import { clock, advance, tween, wait, ease } from './clock.js';
import { play, sound, unlock } from './sound.js';

const SAVE = 'lanternfall.save.1', PREFS = 'lanternfall.prefs';
const store = { get(k) { try { return JSON.parse(localStorage.getItem(k)); } catch { return null; } }, set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* storage may be off; the game still plays */ } }, drop(k) { try { localStorage.removeItem(k); } catch { /* same */ } } };
const prefs = { scenes: 'full', sound: true, ...store.get(PREFS) }; const keepPrefs = () => store.set(PREFS, prefs);
let G = null, view, ui, battle, mode = 'title', sel = null, plan = null, undo = null, foes = [], pickAt = 0, busy = false;

const save = () => store.set(SAVE, G.s);
const clear = () => { view.marks = {}; sel = null; plan = null; undo = null; foes = []; };
const xyOf = u => [u.x, u.y];

/* ---------- moving pieces ---------- */
const DIRV = (x0, y0, x1, y1) => (x1 > x0 ? 0 : y1 > y0 ? 1 : x1 < x0 ? 2 : 2 + 1);
const stroll = async (u, steps, ms) => { const v = view.vis.get(u.uid); for (const [x, y] of steps) { const [fx, fy] = [v.x, v.y]; v.face = DIRV(fx, fy, x, y); v.walk = true; play('step'); await tween(ms, k => { v.x = fx + (x - fx) * k; v.y = fy + (y - fy) * k; }); } v.walk = false; };
const faceTo = (u, t) => { const v = view.vis.get(u.uid), dx = t.x - u.x, dy = t.y - u.y; if (v) v.face = Math.abs(dx) >= Math.abs(dy) ? (dx >= 0 ? 0 : 2) : dy > 0 ? 1 : 2 + 1; };
const mapFight = async (a, b, r) => { for (const s of r.strikes) { const by = [a, b].find(u => u.uid === s.by), to = by === a ? b : a, v = view.vis.get(by.uid), t = view.vis.get(to.uid), n = Math.max(1, dist(by, to)); play(G.weapon(by).min > 1 ? 'bow' : 'swing'); let struck = false; await tween(N('map.bumpMs'), k => { const p = Math.sin(k * Math.PI) * N('map.bumpPx'); v.dx = (to.x - by.x) / n * p; v.dy = (to.y - by.y) / n * p; if (k >= 1 / 2 && !struck) { struck = true; play(s.hit ? (s.crit ? 'crit' : 'hit') : 'miss'); view.float(to.x, to.y, s.hit ? String(s.damage) : T('miss'), s.crit ? S('css.gold') : S('css.ink')); } }); v.dx = v.dy = 0; if (s.hit && t) await tween(N('map.bumpMs') / 2, k => { t.dx = Math.sin(k * Math.PI * 2) * 2; }); await wait(N('map.bumpMs')); } };

const fight = async (a, b) => {
  view.marks = {}; ui.panel(); if ([a, b].some(u => G.base(u).boss) && !G.s.seenBoss) { G.s.seenBoss = true; play('bell'); await ui.talk(G, chapter.scenes.boss, xyOf([a, b].find(u => G.base(u).boss))); }
  faceTo(a, b); faceTo(b, a); const hpA = a.hp, hpB = b.hp, r = G.fight(a, b);
  if (prefs.scenes === 'off') { const [ha, hb] = [a.hp, b.hp];[a.hp, b.hp] = [hpA, hpB]; await mapFight(a, b, r);[a.hp, b.hp] = [ha, hb]; } else { clock.speed = prefs.scenes === 'fast' ? N('battle.fast') : 1; $('hud').hidden = true; await battle.run(a, b, hpA, hpB, r, G.night); $('hud').hidden = false; clock.speed = 1; }
  for (const d of r.dead) { const v = view.vis.get(d.uid); if (v) { view.vis.delete(d.uid); } if (prefs.scenes === 'off') play('fall'); await ui.toast(T('fallen', { name: G.base(d).name })); }
  view.sync(); ui.hud(G); if (r.gain && !G.result()) await gained(r.gain);
};
const gained = async g => { const u = G.unit(g.uid); if (!u) return; view.float(u.x, u.y, T('xp.gain', { n: g.xp }), S('css.gold')); await wait(N('hold.ms')); if (g.up) await ui.levelUp(G, u, g.up); };

/* ---------- choosing ---------- */
const idle = () => { clear(); mode = 'idle'; ui.panel(el('p', { class: 'hint' }, T('hint.idle', { goal: chapter.goal }))); ui.hud(G); $('end').hidden = false; };
const select = u => {
  clear(); sel = u; mode = 'selected'; const reach = G.reach(u), stops = G.stops(u, reach), w = G.weapon(u); plan = { reach, stops: new Set(stops.map(s => at(s.x, s.y))) };
  const hit = new Set([...G.threat(u)].filter(k => !plan.stops.has(k))); view.marks = { move: plan.stops, [w.heals ? 'heal' : 'hit']: hit, cursor: xyOf(u) };
  ui.panel(ui.card(G, u, T('hint.select')), el('div', { class: 'row' }, button(T('act.stay'), () => arrive([], null), '', 'stay'), button(T('act.back'), idle, 'quiet', 'back'))); view.ensure(u.x, u.y);
};
const preview = (x, y, target) => {
  mode = 'preview'; const path = G.path(plan.reach, x, y); plan.to = [x, y]; plan.target = target || null; plan.path = path; view.marks.path = [xyOf(sel), ...path]; view.marks.cursor = [x, y]; view.marks.targets = target ? [xyOf(target)] : null;
  const land = G.terrain(x, y); ui.panel(el('div', { class: 'hint' }, el('p', {}, T('terrain.line', land)), el('em', {}, T(G.litFor(sel, { x, y }) ? 'light.help' : 'light.out'))), el('div', { class: 'row' }, button(T(target ? (G.weapon(sel).heals ? 'act.heal' : 'act.attack') : path.length ? 'act.move' : 'act.stay'), () => arrive(path, plan.target), 'go', 'go'), button(T('act.back'), () => select(sel), 'quiet', 'back')));
};
const guard = f => async (...a) => { if (busy) return; busy = true; $('end').hidden = true; try { await f(...a); } finally { busy = false; } };
const arrive = guard(async (path, target) => {
  const u = sel; undo = { x: u.x, y: u.y, face: view.vis.get(u.uid).face }; view.marks = {}; ui.panel(); const w = G.walk(u, path); if (w.steps.length) await stroll(u, w.steps, N('map.stepMs')); view.sync();
  if (w.ambush) { undo = null; play('snuff'); await ui.toast(T('ambush')); }
  busy = false; if (target && !w.ambush && G.targets(u).includes(target)) { foes = G.targets(u); pickAt = foes.indexOf(target); aim(); } else menu();
});
const menu = () => {
  const u = sel; mode = 'menu'; foes = G.targets(u); pickAt = 0; const heals = G.weapon(u).heals, dead = G.base(u).keeper ? G.lampsNear(u, false) : [];
  view.marks = { cursor: xyOf(u), targets: foes.map(xyOf) };
  ui.panel(ui.card(G, u), el('div', { class: 'row' }, foes.length ? button(T(heals ? 'act.heal' : 'act.attack'), aim, 'go', 'attack') : null, dead.length ? button(T('act.lamp'), () => light(dead[0]), 'go', 'lamp') : null, button(T('act.wait'), () => finish(), '', 'wait'), undo ? button(T('act.undo'), back, 'quiet', 'undo') : null)); view.ensure(u.x, u.y);
};
const back = () => { const u = sel, v = view.vis.get(u.uid); if (!undo) return; [u.x, u.y] = [undo.x, undo.y]; v.face = undo.face; view.sync(); select(u); };
const aim = () => {
  const u = sel, t = foes[pickAt], heals = G.weapon(u).heals; mode = 'target'; view.marks = { targets: [xyOf(t)], cursor: xyOf(u) }; faceTo(u, t);
  const row = [button(T(heals ? 'act.heal' : 'act.fight'), () => strike(t), 'go', 'fight'), foes.length > 1 ? button(T('act.next'), () => { pickAt = (pickAt + 1) % foes.length; aim(); }, '', 'next') : null, button(T('act.back'), menu, 'quiet', 'back')];
  if (heals) ui.panel(ui.card(G, t, T('heal.done', { name: G.base(t).name, n: Math.min(G.healing(u), t.max - t.hp) })), el('div', { class: 'row' }, row)); else ui.forecast(G, u, t, G.forecast(u, t), row); view.ensure(t.x, t.y);
};
const strike = guard(async t => { const u = sel; undo = null; if (G.weapon(u).heals) { view.marks = {}; ui.panel(); const r = G.heal(u, t); play('heal'); view.float(t.x, t.y, `+${r.amount}`, S('css.ally')); await wait(N('hold.ms')); await gained(r.gain); } else await fight(u, t); await done(u); });
const light = guard(async l => { const u = sel; undo = null; view.marks = {}; ui.panel(); faceTo(u, l); const gain = G.setLamp(u, l, true); play('lamp'); ui.hud(G); ui.toast(T('lamp.relit')); await wait(N('hold.ms')); await gained(gain); await done(u); });
const finish = guard(async () => { undo = null; await done(sel); });
const done = async u => { if (G.unit(u.uid)) u.done = true; clear(); if (await over()) return; save(); if (G.side('ally').every(a => a.done)) await foeTurn(); else { busy = false; idle(); } };

/* ---------- turns ---------- */
const story = async e => { if (!e) return; view.sync(); const spot = e.units.length ? xyOf(e.units[0]) : null; if (spot) view.focus(...spot); await wait(N('hold.ms')); await ui.talk(G, chapter.scenes[e.scene], spot); };
const foeTurn = async () => {
  busy = true; clear(); ui.panel(); $('end').hidden = true; mode = 'foe'; G.begin('foe'); G.wake(); await ui.banner(T('phase.foe'), 'foe');
  for (const f of G.side('foe')) {
    if (!G.unit(f.uid)) continue; const v = view.vis.get(f.uid), p = G.plan(f), before = G.seen(f), from = xyOf(f), w = G.walk(f, p.path), glimpsed = before || G.seen(f) || w.steps.some(([x, y]) => G.lit(x, y));
    if (glimpsed && w.steps.length) { view.focus(...from); await wait(N('map.panMs')); v.show = true; await stroll(f, w.steps, N('map.foeStepMs')); v.show = false; } view.sync();
    if (p.act === 'attack') { const t = G.unit(p.target); if (t && G.inRange(f, f.x, f.y, t)) { v.show = true; view.focus(f.x, f.y); view.marks = { targets: [xyOf(t)] }; faceTo(f, t); await wait(N('map.foePauseMs')); await fight(f, t); if (view.vis.get(f.uid)) v.show = false; if (await over()) return; } }
    if (p.act === 'snuff') { const l = G.s.lamps.find(o => o.id === p.lamp); if (l.lit && dist(l, f) === 1) { view.focus(l.x, l.y); v.show = true; faceTo(f, l); await wait(N('map.foePauseMs')); G.setLamp(f, l, false); play('snuff'); ui.hud(G); await ui.toast(T('lamp.snuffed')); v.show = false; } }
    f.done = true;
  }
  const wasNight = G.night, e = G.begin('ally'); view.sync(); ui.hud(G); const lead = G.side('ally').find(a => G.base(a).keeper); view.focus(lead.x, lead.y); if (G.night && !wasNight) { play('bell'); tween(N('light.turnMs'), k => { view.dark = ease(k); }); await ui.banner(T('phase.night'), 'foe'); } else await ui.banner(T('phase.ally'), 'ally');
  await story(e); view.focus(lead.x, lead.y); save(); busy = false; idle();
};
const askEnd = () => { if (busy || mode === 'title') return; const left = G.side('ally').filter(a => !a.done).length; clear(); mode = 'ask'; ui.panel(el('p', { class: 'hint' }, T('end.ask', { n: left })), el('div', { class: 'row' }, button(T('end.yes'), () => { if (!busy) foeTurn(); }, 'go', 'endyes'), button(T('act.back'), idle, 'quiet', 'back'))); };
const over = async () => {
  const r = G.result(); if (!r) return false; busy = true; clear(); ui.panel(); $('end').hidden = true; mode = 'over'; store.drop(SAVE); if (r === 'win') { G.s.lamps.forEach(l => { l.lit = true; }); ui.hud(G); play('lamp'); view.focus(chapter.lamps[0].x, chapter.lamps[0].y); }
  const lit = G.s.lamps.filter(l => l.lit).length; await ui.talk(G, chapter.scenes[r]); play(r === 'win' ? 'level' : 'snuff');
  ui.modal(`over ${r}`, el('h2', {}, T(`${r}.title`)), el('p', {}, T('over.turns', { n: G.s.turn })), el('p', {}, T('over.lamps', { lit, all: G.s.lamps.length })), el('p', {}, G.s.fallen.length ? T('over.fallen', { names: G.s.fallen.map(f => rules.units[f].name).join(', ') }) : T('over.nofallen')), r === 'win' ? el('p', { class: 'soft' }, T('over.more')) : null, button(T(r === 'win' ? 'over.again' : 'over.retry'), () => { ui.close(); start(null); }, 'go', 'again')); return true;
};

/* ---------- starting ---------- */
const start = async saved => {
  G = new Game(rules, chapter, saved, N('chapter.seed') || Date.now() | 0); view.setGame(G); clear(); $('title').hidden = true; $('hud').hidden = false; ui.hud(G); busy = true; const lead = G.side('ally').find(a => G.base(a).keeper); view.focus(lead.x, lead.y, true); $('end').hidden = true;
  if (!saved) { mode = 'story'; await wait(N('hold.ms')); await ui.talk(G, chapter.scenes.intro); save(); await ui.banner(T('phase.ally'), 'ally'); } busy = false; if (G.side('ally').every(a => a.done)) await foeTurn(); else idle();
};
const title = () => {
  const s = store.get(SAVE), box = $('titlebox'); mode = 'title'; $('hud').hidden = true; ui.panel(); $('title').hidden = false;
  box.replaceChildren(...[el('h1', {}, T('title')), el('p', {}, T('title.sub')), s ? button(T('title.continue', { turn: s.turn }), () => { unlock(); start(s); }, 'go', 'continue') : null, button(T('title.new'), () => { unlock(); start(null); }, s ? '' : 'go', 'new'), button(T('title.how'), () => ui.how(() => ui.close()), 'quiet', 'how')].filter(Boolean));
};
const options = () => {
  if (mode === 'title' || mode === 'over' || !$('talk').hidden) return; let sure = false; const names = ['full', 'fast', 'off'];
  const draw = () => ui.modal('menu', el('h2', {}, T('menu')), el('div', { class: 'opt' }, el('span', {}, T('menu.scenes')), el('div', { class: 'seg' }, ...names.map(n => { const b = button(T(`menu.scenes.${n}`), () => { prefs.scenes = n; keepPrefs(); draw(); }, prefs.scenes === n ? 'on' : '', `scenes-${n}`); b.setAttribute('aria-pressed', prefs.scenes === n); return b; }))),
    el('div', { class: 'opt' }, el('span', {}, T('menu.sound')), el('div', { class: 'seg' }, ...[true, false].map(v => { const b = button(T(v ? 'menu.on' : 'menu.off'), () => { prefs.sound = sound.on = v; keepPrefs(); draw(); }, prefs.sound === v ? 'on' : '', `sound-${v}`); b.setAttribute('aria-pressed', prefs.sound === v); return b; }))),
    button(T('title.how'), () => ui.how(draw), '', 'how'), button(T(sure ? 'menu.restart.sure' : 'menu.restart'), () => { if (busy) return; if (!sure) { sure = true; draw(); return; } ui.close(); store.drop(SAVE); start(null); }, sure ? 'go' : '', 'restart'), button(T('act.close'), () => ui.close(), 'quiet', 'close'));
  draw();
};

/* ---------- input ---------- */
const tap = (x, y) => {
  if (battle.on) { clock.speed = N('battle.skip'); return; } if (busy || !G || !G.inside(x, y) || ['title', 'over', 'foe'].includes(mode)) return; const u = G.unitAt(x, y), shown = u && G.seen(u) ? u : null;
  if (mode === 'menu' || mode === 'target') { const i = foes.indexOf(shown); if (i >= 0) { if (mode === 'target' && i === pickAt) strike(shown); else { pickAt = i; aim(); } } return; }
  if (mode === 'selected' || mode === 'preview') {
    if (mode === 'preview' && ((plan.to[0] === x && plan.to[1] === y) || (plan.target && plan.target === shown))) { arrive(plan.path, plan.target); return; }
    if (shown === sel) { arrive([], null); return; }
    const w = G.weapon(sel); if (shown && shown !== sel && (w.heals ? shown.side === sel.side && shown.hp < shown.max : shown.side !== sel.side)) {
      const spots = G.stops(sel, plan.reach).filter(s => G.inRange(sel, s.x, s.y, shown) && !(G.unitAt(s.x, s.y) && G.unitAt(s.x, s.y) !== sel)); if (spots.length) { const best = spots.sort((a, b) => (w.heals ? a.cost - b.cost : G.value(sel, shown, b) - G.value(sel, shown, a)) || a.cost - b.cost)[0]; play('tap'); preview(best.x, best.y, shown); return; }
    }
    if (plan.stops.has(at(x, y)) && !shown) { play('tap'); preview(x, y); return; }
  }
  if (shown && shown.side === 'ally' && !shown.done) { play('tap'); select(shown); return; }
  idle(); view.marks.cursor = [x, y]; if (shown) { if (shown.side === 'foe') view.marks.hit = G.threat(shown); ui.panel(ui.card(G, shown)); return; }
  const l = G.lampAt(x, y); ui.panel(el('p', { class: 'hint' }, l ? T(l.lit ? 'lamp.lit' : 'lamp.out') : G.open(x, y) ? T('terrain.line', G.terrain(x, y)) : T('terrain.solid')));
};
const pointers = new Map(); let moved = false, spread = 0, cursor = null;
const wire = cv => {
  cv.addEventListener('pointerdown', e => { unlock(); pointers.set(e.pointerId, { x: e.clientX, y: e.clientY, sx: e.clientX, sy: e.clientY }); if (pointers.size === 1) moved = false; try { cv.setPointerCapture(e.pointerId); } catch { /* synthetic pointers can't be captured */ } if (pointers.size === 2) { const [a, b] = [...pointers.values()]; spread = Math.hypot(a.x - b.x, a.y - b.y); moved = true; } });
  cv.addEventListener('pointermove', e => {
    const p = pointers.get(e.pointerId); if (!p) return; const dx = e.clientX - p.x, dy = e.clientY - p.y; if (pointers.size === 1 && !moved && Math.hypot(e.clientX - p.sx, e.clientY - p.sy) < N('tap.slop')) return; p.x = e.clientX; p.y = e.clientY; if (!G || battle.on) return;
    if (pointers.size === 2) { const [a, b] = [...pointers.values()], d = Math.hypot(a.x - b.x, a.y - b.y), k = N('zoom.pinch'); if (d > spread * k) { view.zoomBy(1); spread = d; } else if (d < spread / k) { view.zoomBy(-1); spread = d; } return; } moved = true; view.pan(dx, dy);
  });
  const up = e => { const p = pointers.get(e.pointerId); pointers.delete(e.pointerId); if (!p || moved || e.type === 'pointercancel' || !G) return; const b = cv.getBoundingClientRect(); tap(...view.tileAt(e.clientX - b.left, e.clientY - b.top)); }; cv.addEventListener('pointerup', up); cv.addEventListener('pointercancel', up);
  cv.addEventListener('wheel', e => { e.preventDefault(); if (G && !battle.on) view.zoomBy(e.deltaY < 0 ? 1 : -1); }, { passive: false });
  addEventListener('keydown', e => {
    if (!G || !$('modal').hidden || !$('talk').hidden || mode === 'title') { if (e.key === 'Escape' && !$('modal').hidden && $('modal').className !== 'level' && mode !== 'over') ui.close(); return; }
    const i = ['ArrowRight', 'ArrowDown', 'ArrowLeft', 'ArrowUp'].indexOf(e.key); if (i >= 0) { e.preventDefault(); const c = cursor && view.marks.cursor ? cursor : view.marks.cursor || xyOf(G.side('ally')[0]); cursor = [Math.min(Math.max(c[0] + [1, 0, -1, 0][i], 0), G.w - 1), Math.min(Math.max(c[1] + [0, 1, 0, -1][i], 0), G.h - 1)]; view.marks.cursor = cursor; if (!view.onScreen(...cursor)) view.focus(...cursor); return; }
    if (e.key === 'Enter' && document.activeElement?.tagName !== 'BUTTON') { const c = view.marks.cursor; if (c) tap(...c); } else if (e.key === 'Escape' && !busy) { if (mode === 'menu' && undo) back(); else if (mode === 'target') menu(); else if (mode === 'preview') select(sel); else if (mode !== 'menu') idle(); } else if (e.key === 'e' && !busy) askEnd();
  });
};
const boot = async () => {
  try { await loadData(); } catch (e) { $('err').hidden = false; throw e; }
  Object.keys(keys).filter(k => k.startsWith('css.')).forEach(k => document.documentElement.style.setProperty(k.replace('css.', '--'), keys[k])); $('err').textContent = texts.error; const load = el('p', { class: 'load' }); $('titlebox').replaceChildren(el('h1', {}, T('title')), load);
  try { await loadImages((n, all) => { load.textContent = T('loading', { done: n, all }); }); } catch (e) { $('err').hidden = false; throw e; }
  view = new View($('screen')); ui = new UI(view); battle = new Battle(view); sound.on = prefs.sound; view.resize(); addEventListener('resize', () => { view.resize(); if (G) view.cam = view.clamp(view.cam); }); wire($('screen')); $('screen').setAttribute('aria-label', T('screen.alt')); $('end').textContent = T('end'); $('end').addEventListener('click', askEnd); $('menu').textContent = T('menu'); $('menu').addEventListener('click', options); $('title').className = 'ready';
  title(); let last = performance.now(); const cap = N('map.panMs'); const tick = now => { const dt = Math.min(now - last, cap); last = now; advance(dt); if (G && mode !== 'title') { view.draw(now, dt); if (battle.on) battle.draw(dt * clock.speed); } else battle.title(now); requestAnimationFrame(tick); }; requestAnimationFrame(tick);
  if (new URLSearchParams(location.search).has('test')) window.lantern = { get G() { return G; }, get mode() { return mode; }, get busy() { return busy; }, view, battle, tap, clock };
};
boot();
