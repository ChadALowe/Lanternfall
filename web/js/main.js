/* Lanternfall: input, turns and story. Rules live in rules.js, every number and word in data/*.xml. */
import { S, N, T, keys, texts, rules, chapters, themes, loadData, loadImages } from './data.js';
import { Game, at, dist, readyParty, upgradeSave, SAVE_VERSION } from './rules.js';
import { View, still } from './view.js';
import { Battle } from './battle.js';
import { UI, $, el, button, tool, icon, bust, applySkin } from './ui.js';
import { Camp } from './camp.js';
import { clock, advance, tween, wait, ease } from './clock.js';
import { play, sound, unlock, tune, setMusic } from './sound.js';

const SAVE = 'lanternfall.save.1', PREFS = 'lanternfall.prefs';
const store = { get(k) { try { return JSON.parse(localStorage.getItem(k)); } catch { return null; } }, set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* storage may be off; the game still plays */ } }, drop(k) { try { localStorage.removeItem(k); } catch { /* same */ } } };
const prefs = { scenes: 'full', sound: true, music: true, ...store.get(PREFS) }; const keepPrefs = () => store.set(PREFS, prefs);
let G = null, view, ui, battle, camp, mode = 'title', chapter = 0, party = null, sel = null, plan = null, undo = null, aimAt = null, showRange = false, busy = false;

/* stage: map = mid-battle, start = the opening of a chapter, camp = between chapters */
const keep = stage => store.set(SAVE, { v: SAVE_VERSION, chapter, stage, party, ...(stage === 'map' ? { s: G.s } : {}) });
const save = () => keep('map');
const clear = () => { view.marks = {}; sel = null; plan = null; undo = null; aimAt = null; };
const xyOf = u => [u.x, u.y];
const score = () => tune(G.s.seenBoss && G.boss() ? 'boss' : (G.night && G.ch.musicNight) || G.ch.music);      // the tune that belongs to the map right now

/* ---------- moving pieces ---------- */
const DIRV = (x0, y0, x1, y1) => (x1 > x0 ? 0 : y1 > y0 ? 1 : x1 < x0 ? 2 : 2 + 1);
const stroll = async (u, steps, ms) => { const v = view.vis.get(u.uid); for (const [x, y] of steps) { const [fx, fy] = [v.x, v.y]; v.face = DIRV(fx, fy, x, y); v.walk = true; play('step'); await tween(ms, k => { v.x = fx + (x - fx) * k; v.y = fy + (y - fy) * k; }); } v.walk = false; };
const faceTo = (u, t) => { const v = view.vis.get(u.uid), dx = t.x - u.x, dy = t.y - u.y; if (v) v.face = Math.abs(dx) >= Math.abs(dy) ? (dx >= 0 ? 0 : 2) : dy > 0 ? 1 : 2 + 1; };
const mapFight = async (a, b, r) => { for (const s of r.strikes) { const by = [a, b].find(u => u.uid === s.by), to = by === a ? b : a, v = view.vis.get(by.uid), t = view.vis.get(to.uid), n = Math.max(1, dist(by, to)); play(dist(by, to) > 1 ? 'bow' : 'swing'); let struck = false; await tween(N('map.bumpMs'), k => { const p = Math.sin(k * Math.PI) * N('map.bumpPx'); v.dx = (to.x - by.x) / n * p; v.dy = (to.y - by.y) / n * p; if (k >= 1 / 2 && !struck) { struck = true; play(s.hit ? (s.crit ? 'crit' : 'hit') : 'miss'); view.float(to.x, to.y, s.hit ? String(s.damage) : T('miss'), s.crit ? S('css.gold') : S('css.ink')); } }); v.dx = v.dy = 0; if (s.hit && t) await tween(N('map.bumpMs') / 2, k => { t.dx = Math.sin(k * Math.PI * 2) * 2; }); if (s.broke) play('break'); await wait(N('map.bumpMs')); } };

/* a street lamp lets go of its shape */
const unfold = async f => { view.sync(); const v = view.vis.get(f.uid); v.show = true; view.focus(f.x, f.y); play('unmask'); ui.hud(G); await tween(N('unmask.ms'), k => { v.dx = still ? 0 : Math.round(Math.sin(k * Math.PI * N('unmask.shakes')) * N('unmask.px') * (1 - k)); }); v.dx = 0; v.show = false; await ui.toast(T('unmasked', { name: G.base(f).name }), 'fingers'); if (!G.s.unmasked) { G.s.unmasked = true; if (G.ch.scenes.unmask) await ui.talk(G, G.ch.scenes.unmask, xyOf(f)); } };
const fight = async (a, b, arm) => {
  view.marks = {}; ui.panel(); if ([a, b].some(u => G.base(u).boss) && !G.s.seenBoss) { G.s.seenBoss = true; play('bell'); await ui.talk(G, G.ch.scenes.boss, xyOf([a, b].find(u => G.base(u).boss))); }
  faceTo(a, b); faceTo(b, a); const hpA = a.hp, hpB = b.hp, far = dist(a, b) > 1, r = G.fight(a, b, arm);
  if (prefs.scenes === 'off') { const [ha, hb] = [a.hp, b.hp];[a.hp, b.hp] = [hpA, hpB]; await mapFight(a, b, r);[a.hp, b.hp] = [ha, hb]; } else { clock.speed = prefs.scenes === 'fast' ? N('battle.fast') : 1; $('hud').hidden = true; tune([a, b].some(u => G.base(u).boss) ? 'boss' : 'battle'); await battle.run(a, b, hpA, hpB, r, G.night, far); $('hud').hidden = false; clock.speed = 1; score(); }
  for (const k of r.strikes.filter(q => q.broke && G.unit(q.by)?.side === 'ally')) await ui.toast(T('broke.item', { name: k.broke }), 'shards');
  for (const d of r.dead) { const v = view.vis.get(d.uid); if (v) { view.vis.delete(d.uid); } if (prefs.scenes === 'off') play('fall'); await ui.toast(T('fallen', { name: G.base(d).name })); }
  if (r.born) { await ui.talk(G, G.ch.scenes.change.slice(0, 2)); $('hud').hidden = true; tune('boss', true); await battle.promote(G.look(r.dead.find(d => G.base(d).becomes)), G.look(r.born), true); $('hud').hidden = false; view.sync(); await ui.talk(G, G.ch.scenes.change.slice(2), xyOf(r.born)); }
  view.sync(); ui.hud(G); if (r.loot) await got(r.loot); if (r.gain && !G.result()) await gained(r.gain);
};
const gained = async g => { const u = G.unit(g.uid); if (!u) return; view.float(u.x, u.y, T('xp.gain', { n: g.xp }), S('css.gold')); await wait(N('hold.ms')); if (g.up) await ui.levelUp(G, u, g.up); };
const got = async l => { play('chest'); if (l.coins) await ui.toast(T('got.coins', { n: l.coins }), 'coins'); else await ui.toast(T(l.packed ? 'got.wagon' : 'got', { name: G.def(l.item).name }), G.def(l.item).icon); };

/* ---------- choosing ---------- */
const idle = () => {
  clear(); mode = 'idle'; view.danger = showRange ? G.danger() : null; ui.hud(G); const goal = G.ch.win === 'bell' && G.s.bossDown ? T('goal.bell') : G.ch.goalLate && G.side('foe').some(f => G.base(f).ward) ? G.ch.goalLate : G.ch.goal;
  ui.panel('bar', el('p', { class: 'plate goal' }, goal), el('div', { class: 'tools' }, tool('eye', T('act.range'), () => { showRange = !showRange; idle(); }, showRange ? 'on' : '', 'range'), tool('arrow', T('act.nexthero'), nextHero, '', 'nexthero'), tool(G.night ? 'moon' : 'sun', T('end'), askEnd, 'go', 'end')));
};
let cycled = 0;
const nextHero = () => { const list = G.side('ally').filter(a => !a.done); if (list.length) select(list[cycled++ % list.length]); };
const select = u => {
  clear(); sel = u; mode = 'selected'; view.danger = showRange ? G.danger() : null; const reach = G.reach(u), stops = G.stops(u, reach); plan = { reach, stops: new Set(stops.map(s => at(s.x, s.y))) }; const beyond = tools => (tools.length ? new Set([...G.threat(u, tools, stops)].filter(k => !plan.stops.has(k))) : null);
  view.marks = { move: plan.stops, hit: beyond(G.arms(u)), heal: beyond(G.staves(u)), cursor: xyOf(u) };
  ui.panel('paper', ui.unit(G, u), el('p', { class: 'note' }, T(G.litFor(u, u) ? 'light.in' : 'light.out')), el('div', { class: 'row' }, button(T('act.back'), idle, 'low', 'back'), button(T('act.status'), () => ui.status(G, u, () => ui.close()), '', 'status'), button(T('act.here'), () => arrive([]), 'go', 'stay'))); view.ensure(u.x, u.y);
};
const guard = f => async (...a) => { if (busy) return; busy = true; try { await f(...a); } finally { busy = false; } };
/* one tap walks; Undo takes it back */
const arrive = guard(async (path, target, arm) => {
  const u = sel; undo = { x: u.x, y: u.y, face: view.vis.get(u.uid).face }; view.marks = {}; ui.panel(); const w = G.walk(u, path); if (w.steps.length) await stroll(u, w.steps, N('map.stepMs')); view.sync();
  if (w.ambush) { undo = null; play('snuff'); await ui.toast(T('ambush'), 'eye'); }
  const woken = G.unmask(u); if (woken) { undo = null; await unfold(woken); view.focus(u.x, u.y); }
  busy = false; if (target && !w.ambush) { const foe = target.side !== u.side, list = foe ? G.targets(u) : G.patients(u); if (list.includes(target)) { aim(list, list.indexOf(target), arm); return; } } menu();
});
const commands = u => {
  const out = [], add = (id, pic, run, cls = '') => out.push(tool(pic, T(`act.${id}`), run, cls, id)), foes = G.targets(u), sick = G.patients(u), dead = G.base(u).keeper ? G.lampsNear(u, false) : [], chests = G.chestsNear(u), spot = G.visitHere(u);
  if (G.canRing(u)) add('ring', 'bell', () => ring(), 'go'); if (foes.length) add('attack', G.armsFor(u, u, foes[0])[0].icon, () => aim(foes, 0), 'go'); if (sick.length) add('heal', G.stavesFor(u, u, sick[0])[0].icon, () => aim(sick, 0), 'go'); if (dead.length) add('lamp', 'lantern', () => light(dead[0]), 'go'); if (chests.length) add('open', 'chest', () => open(chests[0]), 'go'); if (spot >= 0) add('visit', 'door', () => visit(spot), 'go');
  add('items', 'satchel', () => bag(null)); if (G.friends(u).length) add('trade', 'swap', () => trade(0)); add('wait', 'glass', () => finish()); if (undo) add('undo', 'undo', back); return out;
};
const menu = () => { const u = sel; mode = 'menu'; aimAt = null; view.marks = { cursor: xyOf(u), targets: G.targets(u).map(xyOf) }; ui.panel('paper', ui.unit(G, u), el('div', { class: 'grid' }, commands(u))); view.ensure(u.x, u.y); };
const back = () => { const u = sel, v = view.vis.get(u.uid); if (!undo) return; [u.x, u.y] = [undo.x, undo.y]; v.face = undo.face; view.sync(); select(u); };
/* the last look before committing: pick a target and a weapon */
const aim = (list, pick, arm = null) => {
  const u = sel, t = list[pick], foe = t.side !== u.side, arms = foe ? G.armsFor(u, u, t) : G.stavesFor(u, u, t), k = Math.max(0, arms.findIndex(w => w.i === arm)); mode = 'target'; aimAt = { list, pick, arm: arms[k].i }; view.marks = { targets: [xyOf(t)], cursor: xyOf(u) }; faceTo(u, t);
  const row = [button(T('act.back'), () => (undo ? back() : menu()), 'low', 'back'), button(T('act.more'), menu, '', 'more'), list.length > 1 ? button(T('act.next'), () => aim(list, (pick + 1) % list.length), '', 'next') : null, button(T(foe ? 'act.fight' : 'act.heal'), () => strike(), 'go', 'fight')];
  if (foe) ui.forecast(G, u, t, G.forecast(u, t, u, arms[k]), arms, k, i => aim(list, pick, arms[i].i), row); else { const n = Math.min(G.healing(u, arms[k]), t.max - t.hp); ui.panel('paper', ui.unit(G, t), el('p', { class: 'note' }, T('heal.done', { name: G.base(t).name, n })), el('div', { class: 'row' }, row)); } view.ensure(t.x, t.y);
};
const strike = guard(async () => {
  const u = sel, { list, pick, arm } = aimAt, t = list[pick]; undo = null;
  if (t.side === u.side) { view.marks = {}; ui.panel(); const r = G.heal(u, t, arm); play('heal'); view.float(t.x, t.y, `+${r.amount}`, S('css.ally')); await wait(N('hold.ms')); if (r.broke) { play('break'); await ui.toast(T('broke.item', { name: r.broke }), 'shards'); } await gained(r.gain); } else await fight(u, t, arm); await done(u);
});
const act = f => guard(async (...a) => { const u = sel; undo = null; view.marks = {}; ui.panel(); await f(u, ...a); await done(u); });
const light = act(async (u, l) => { faceTo(u, l); const gain = G.setLamp(u, l, true); play('lamp'); ui.hud(G); ui.toast(T('lamp.relit'), 'lantern'); await wait(N('hold.ms')); await gained(gain); });
const open = act(async (u, c) => { faceTo(u, c); await got(G.openChest(u, c.i)); });
const visit = act(async (u, i) => { const v = G.visit(u, i); await ui.talk(G, G.ch.scenes[v.scene], xyOf(u)); await got(v); });
const ring = act(async () => { G.s.rung = true; play('bell'); await wait(N('hold.ms')); });
const finish = act(async () => {});
const done = async u => { if (G.unit(u.uid)) u.done = true; clear(); if (await over()) return; save(); if (G.side('ally').every(a => a.done)) await foeTurn(); else { busy = false; idle(); } };

/* ---------- the bag ---------- */
const bag = (pick, sure = false) => {
  const u = sel, it = pick === null ? null : u.items[pick], d = it && G.def(it.id), use = it && G.usable(u, pick), w = G.weapon(u); mode = 'bag';
  ui.panel('paper bagged', el('h2', {}, T('bag.title', { name: G.base(u).name })), ui.bag(G, u, pick, i => bag(i === pick ? null : i)), el('p', { class: 'note' }, it ? ui.facts(G, d) : T('bag.help')), use && use !== 'ok' ? el('p', { class: 'note bad' }, T(use, { level: G.n('promote.level') })) : null,
    el('div', { class: 'row' }, button(T('act.back'), menu, 'low', 'back'), it ? button(T(sure ? 'act.drop.sure' : 'act.drop'), () => { if (!sure) { bag(pick, true); return; } u.items.splice(pick, 1); undo = null; bag(null); }, sure ? 'go' : '', 'drop') : null, it && G.can(u, d) && !d.heals && w.i !== pick ? button(T('act.equip'), () => { G.equip(u, pick); bag(null); }, 'go', 'equip') : null, use === 'ok' ? button(T(d.kind === 'promote' ? 'act.promote' : 'act.use'), () => useUp(pick), 'go', 'use') : null));
};
const useUp = act(async (u, i) => {
  const r = G.useItem(u, i), name = G.base(u).name; if (r.kind === 'tonic') { play('heal'); view.float(u.x, u.y, `+${r.amount}`, S('css.ally')); await wait(N('hold.ms')); } if (r.kind === 'flare') { play('lamp'); await ui.toast(T('flare.lit'), 'flare'); } if (r.kind === 'boost') { play('level'); await ui.toast(T('stat.raised', { name, stat: T(`stat.${r.stat}`), n: r.amount }), G.def(r.item).icon); }
  if (r.kind === 'promote') { $('hud').hidden = true; await battle.promote(r.from, r.to); $('hud').hidden = false; await ui.grow(G, u, r.up, T('promoted', { role: G.role(u) }), T('perk.has', rules.perks[G.promo(u).perk])); }
});
const trade = (who, held = null) => {
  const u = sel, all = G.friends(u), t = all[who]; mode = 'trade'; view.marks = { cursor: xyOf(u), targets: [xyOf(t)] };
  const hand = (from, i) => { const to = from === u ? t : u; if (held && held.from === to) { [to.items[held.i], from.items[i]] = [from.items[i], to.items[held.i]]; undo = null; trade(who); } else if (!G.full(to)) { to.items.push(...from.items.splice(i, 1)); undo = null; trade(who); } else trade(who, { from, i }); };
  const col = o => el('div', { class: 'side' }, el('h2', {}, G.base(o).name), ui.bag(G, o, held && held.from === o ? held.i : null, i => hand(o, i), o === u ? 'mine' : 'theirs'));
  ui.panel('paper versus trade', el('div', { class: 'cols' }, col(u), col(t)), el('p', { class: 'note' }, T(held ? 'trade.swap' : 'trade.help')), el('div', { class: 'row' }, all.length > 1 ? button(T('trade.other'), () => trade((who + 1) % all.length), '', 'other') : null, button(T('act.done'), menu, 'go', 'tradeok')));
};

/* ---------- turns ---------- */
const story = async e => { if (!e || !e.scene) return; view.sync(); const spot = e.units.length ? xyOf(e.units[0]) : null; if (spot) view.focus(...spot); await wait(N('hold.ms')); await ui.talk(G, G.ch.scenes[e.scene], spot); };
const foeTurn = async () => {
  busy = true; clear(); view.danger = null; ui.panel(); mode = 'foe'; const { risen } = G.begin('foe'); if (await over()) return; G.wake(); await ui.banner(T('phase.foe'), 'foe');
  for (const u of risen) { view.sync(); view.vis.get(u.uid).show = true; view.focus(u.x, u.y); play('cry.toll'); ui.hud(G); await ui.toast(T('twin.back', { name: G.base(u).name }), 'twin'); view.vis.get(u.uid).show = false; }
  for (const f of G.side('foe')) {
    if (!G.unit(f.uid)) continue; const v = view.vis.get(f.uid), p = G.plan(f), before = G.seen(f), from = xyOf(f), w = G.walk(f, p.path), glimpsed = before || G.seen(f) || w.steps.some(([x, y]) => G.lit(x, y));
    if (glimpsed && w.steps.length) { view.focus(...from); await wait(N('map.panMs')); v.show = true; await stroll(f, w.steps, N('map.foeStepMs')); v.show = false; } view.sync();
    if (p.act === 'attack') { const t = G.unit(p.target); if (t && G.armsFor(f, f, t).length) { v.show = true; view.focus(f.x, f.y); view.marks = { targets: [xyOf(t)] }; faceTo(f, t); await wait(N('map.foePauseMs')); await fight(f, t, p.arm); if (view.vis.get(f.uid)) v.show = false; if (await over()) return; } }
    if (p.act === 'snuff') { const l = G.s.lamps.find(o => o.id === p.lamp); if (l.lit && dist(l, f) === 1) { view.focus(l.x, l.y); v.show = true; faceTo(f, l); await wait(N('map.foePauseMs')); G.setLamp(f, l, false); play('snuff'); ui.hud(G); await ui.toast(T('lamp.snuffed'), 'deadlamp'); v.show = false; } }
    f.done = true;
  }
  const wasNight = G.night, e = G.begin('ally'); view.sync(); ui.hud(G); if (await over()) return; const lead = G.side('ally').find(a => G.base(a).keeper); view.focus(lead.x, lead.y); if (G.night && !wasNight) { play('bell'); score(); tween(N('light.turnMs'), k => { view.dark = ease(k); }); await ui.banner(T('phase.night'), 'foe'); } else await ui.banner(T('phase.ally'), 'ally');
  if (e.tide) { play('tide'); const from = view.swell, to = e.tide === 'in' ? 1 : 0; tween(N('tide.ms'), k => { view.swell = from + (to - from) * ease(k); }); await ui.banner(T(`phase.tide.${e.tide}`), e.tide === 'in' ? 'foe' : 'ally'); view.swell = to; }
  if (e.soaked.length) { e.soaked.forEach(m => { const u = G.unit(m.uid); if (G.seen(u)) view.float(u.x, u.y, `-${m.n}`, S('css.foe')); }); play('miss'); await wait(N('hold.ms')); }
  for (const f of e.unfolded) await unfold(f);
  if (e.mended.length) { play('heal'); e.mended.forEach(m => { const u = G.unit(m.uid); view.float(u.x, u.y, `+${m.n}`, S('css.ally')); }); await wait(N('hold.ms')); }
  if (e.toll) { view.focus(e.toll.x, e.toll.y); play('bell'); await ui.toast(T('toll.rings'), 'bell'); } await story(e); view.focus(lead.x, lead.y); save(); busy = false; idle();
};
const askEnd = () => { if (busy || mode === 'title') return; const left = G.side('ally').filter(a => !a.done).length; clear(); mode = 'ask'; ui.panel('paper', el('p', {}, T(left === 1 ? 'end.ask.one' : 'end.ask', { n: left })), el('div', { class: 'row' }, button(T('act.back'), idle, 'low', 'back'), button(T('end.yes'), () => { if (!busy) foeTurn(); }, 'go', 'endyes'))); };
let bossSeenDown = false, drilled = [];
const over = async () => {
  const r = G.result(); if (!r) { if (G.s.bossDown && !bossSeenDown) { bossSeenDown = true; if (G.ch.scenes.bossdown) await ui.talk(G, G.ch.scenes.bossdown, G.ch.bell[0]); } return false; }
  busy = true; clear(); view.danger = null; ui.panel(); mode = 'over'; if (r === 'win') { if (G.ch.win === 'dawn' || !chapters[chapter + 1]) { play('dawn'); tween(N('dawn.ms'), k => { view.sun = ease(k); }); await ui.banner(T('phase.dawn'), 'ally'); } G.s.lamps.forEach(l => { l.lit = true; }); ui.hud(G); play('lamp'); const c = G.ch.win === 'bell' ? G.ch.bell[0] : xyOf(G.ch.lamps[0]); view.focus(...c); }
  const lit = G.s.lamps.filter(l => l.lit && !l.fake).length, more = r === 'win' && chapters[chapter + 1], s = G.s; await ui.talk(G, G.ch.scenes[r]); if (r === 'win' && !more) { await finale(); return true; } tune(r, true); if (r === 'win') party = G.carry(); if (more) { chapter += 1; drilled = G.drill(party, more.floor); reached(chapter); keep('camp'); } else if (r === 'win') store.drop(SAVE); else keep('start');
  const lines = [T('over.turns', { n: s.turn }), r === 'win' ? T(G.ch.gift ? 'over.gift' : 'over.reward', { n: G.ch.reward, item: G.ch.gift && G.def(G.ch.gift).name }) : T('over.lamps', { lit, all: s.lamps.filter(l => !l.fake).length }), s.fallen.length ? T(r === 'win' && s.mode === 'gentle' ? 'over.back' : 'over.fallen', { names: s.fallen.map(f => rules.units[f].name).join(', ') }) : T('over.nofallen')];
  ui.modal(`over ${r}`, el('h2', {}, T(r === 'win' ? 'win.title' : 'lose.title', { name: G.ch.name })), ...lines.map(l => el('p', {}, l)), button(T(more ? 'over.camp' : 'over.retry'), () => { ui.close(); if (more) toCamp(true); else start(null); }, 'go', 'again')); return true;
};
/* the last lamp is lit: goodbyes, then the credits */
const finale = async () => {
  tune('ending'); party = G.carry(); store.drop(SAVE); await ui.talk(G, G.ch.scenes.epilogue); const away = new Set(G.lost()), who = party.roster.filter(u => !away.has(u.id));
  ui.modal('over ending', el('h2', {}, T('ending.title')), el('div', { class: 'parade' }, who.map(u => el('div', {}, bust(u.id, G.look(u)), el('b', {}, G.base(u).name), el('small', {}, G.role(u)), el('small', {}, T('level', { level: u.level }))))), ...['ending.1', 'ending.2', 'ending.3'].map(k => el('p', {}, T(k))), button(T('over.title'), () => { ui.close(); title(); }, 'go', 'again'));
};
const reached = n => { prefs.reached = Math.max(prefs.reached || 0, n); keepPrefs(); };

/* ---------- starting ---------- */
/* pictures for a chapter, with a word on screen if they take a moment */
const fetchFor = async list => { const slow = setTimeout(() => { $('toast').replaceChildren(el('span', {}, T('loading.chapter'))); $('toast').hidden = false; }, N('hold.ms')); try { for (const i of list) await loadImages(() => {}, i); } catch (e) { $('err').hidden = false; throw e; } finally { clearTimeout(slow); $('toast').hidden = true; } };
const start = async saved => {
  busy = true; await fetchFor([chapter]); loadImages(() => {}, chapter + 1 < chapters.length ? chapter + 1 : chapter).catch(() => {});
  G = new Game(rules, chapters[chapter], saved, N('chapter.seed') || Date.now() | 0, party); bossSeenDown = Boolean(G.s.bossDown); score(); view.setGame(G); clear(); $('title').hidden = true; $('hud').hidden = false; ui.panel(); ui.hud(G); busy = true; const lead = G.side('ally').find(a => G.base(a).keeper); view.focus(lead.x, lead.y, true);
  if (!saved) { mode = 'story'; keep('start'); await wait(N('hold.ms')); await ui.banner(G.ch.name, 'ally chapter', T('chapter.n', { n: G.ch.id })); await ui.talk(G, G.ch.scenes.intro); save(); await ui.banner(T('phase.ally'), 'ally'); } busy = false; if (G.side('ally').every(a => a.done)) await foeTurn(); else idle();
};
const toCamp = async fresh => {
  busy = true; await fetchFor([Math.max(0, chapter - 1)]); loadImages(() => {}, chapter).catch(() => {});
  G = null; mode = 'camp'; busy = true; tune('camp'); $('title').hidden = true; $('hud').hidden = true; ui.panel(); const from = chapters[Math.max(0, chapter - 1)]; view.theme = themes[from.theme]; camp.next = chapters[chapter]; keep('camp'); const leave = camp.open(party, from, from.theme, () => keep('camp')); if (fresh && from.scenes.camp) await ui.talk({ rules, lost: () => party.gone || [] }, from.scenes.camp); camp.draw(); if (drilled.length) ui.toast(T('camp.drill', { names: drilled.join(', '), n: chapters[chapter].floor }), 'boot'); drilled = []; busy = false; await leave; await start(null);
};
const resume = s => { ({ chapter, party } = s); if (s.stage === 'camp') toCamp(false); else start(s.stage === 'map' ? s.s : null); };
const begin = (index, make) => ui.modal('mode', el('h2', {}, T('mode.title')), ...['gentle', 'classic'].map(m => button([el('b', {}, T(`mode.${m}`)), el('small', {}, T(`mode.${m}.text`))], () => { unlock(); ui.close(); chapter = index; party = make(m); if (index) toCamp(true); else start(null); }, 'pick', `mode-${m}`)), button(T('act.back'), () => ui.close(), 'low', 'modeback'));
/* any chapter can be opened with a party made ready for it */
const ready = (i, m) => { const c = chapters[i]; if (!i) return { mode: m, coins: 0, stock: [] }; return { ...readyParty(rules, c.ready, m), coins: c.coins, stock: c.stock.split(' ').map(id => ({ id, uses: rules.items[id].uses })) }; };
const pickChapter = () => ui.modal('chapters', el('h2', {}, T('title.skip')), el('p', { class: 'note' }, T('title.skip.text')), el('div', { class: 'list' }, chapters.map((c, i) => button([el('span', { class: 'num' }, String(c.id)), el('span', { class: 'what' }, el('b', {}, c.name), el('small', {}, c.goal)), i <= (prefs.reached || 0) ? icon('lantern') : icon('deadlamp')], () => begin(i, m => ready(i, m)), 'item', `chapter-${c.id}`))), button(T('act.back'), () => ui.close(), 'low', 'chaptersback'));
const title = () => {
  const s = upgradeSave(store.get(SAVE), rules, chapters), box = $('titlebox'); mode = 'title'; G = null; tune('title'); $('hud').hidden = true; ui.panel(); $('title').hidden = false; const where = s && chapters[s.chapter];
  box.replaceChildren(...[el('h1', {}, T('title')), s ? button([el('span', {}, T('title.continue')), el('small', {}, s.stage === 'map' ? T('title.where', { n: where.id, turn: s.s.turn }) : T(s.stage === 'camp' ? 'title.camp' : 'title.start', { n: where.id }))], () => { unlock(); resume(s); }, 'go', 'continue') : null, button(T('title.new'), () => begin(0, m => ready(0, m)), s ? '' : 'go', 'new'), button(T('title.skip'), pickChapter, '', 'skipto'), button(T('title.how'), () => ui.how(() => ui.close()), '', 'how')].filter(Boolean));
};
const options = () => {
  if (['title', 'over', 'camp'].includes(mode) || !$('talk').hidden) return; let sure = ''; const names = ['full', 'fast', 'off'];
  const seg = (label, list, now, name, set) => el('div', { class: 'opt' }, el('span', {}, T(label)), el('div', { class: 'seg' }, ...list.map(([v, word]) => { const b = button(T(word), () => { set(v); keepPrefs(); draw(); }, now === v ? 'on' : 'low', `${name}-${v}`); b.setAttribute('aria-pressed', now === v); return b; })));
  const twice = (id, run) => button(T(sure === id ? `menu.${id}.sure` : `menu.${id}`), () => { if (busy) return; if (sure !== id) { sure = id; draw(); return; } ui.close(); run(); }, sure === id ? 'go' : 'low', id);
  const draw = () => ui.modal('menu', el('h2', {}, T('menu')), el('p', { class: 'note' }, T('chapter.title', { n: G.ch.id, name: G.ch.name }), el('br'), G.ch.goal, el('br'), T('coins', { n: G.s.coins })), seg('menu.scenes', names.map(n => [n, `menu.scenes.${n}`]), prefs.scenes, 'scenes', v => { prefs.scenes = v; }), seg('menu.music', [[true, 'menu.on'], [false, 'menu.off']], prefs.music, 'music', v => { prefs.music = v; setMusic(v); }), seg('menu.sound', [[true, 'menu.on'], [false, 'menu.off']], prefs.sound, 'sound', v => { prefs.sound = sound.on = v; }),
    button(T('title.how'), () => ui.how(draw), 'low', 'how'), twice('restart', () => start(null)), twice('leave', () => { save(); title(); }), button(T('act.close'), () => ui.close(), 'go', 'close'));
  draw();
};

/* ---------- input ---------- */
const nearest = (goal, ok = () => true) => G.stops(sel, plan.reach).filter(s => !(G.unitAt(s.x, s.y) && G.unitAt(s.x, s.y) !== sel) && ok(s) && goal(s)).sort((a, b) => a.cost - b.cost);
const walkTo = (s, target, arm) => { play('tap'); arrive(G.path(plan.reach, s.x, s.y), target, arm); };
const tap = (x, y) => {
  if (battle.on) { clock.speed = N('battle.skip'); return; } if (busy || !G || !G.inside(x, y) || ['title', 'over', 'foe', 'camp', 'bag', 'trade'].includes(mode)) return; const u = G.unitAt(x, y), shown = u && G.seen(u) ? u : null;
  if (mode === 'target') { const i = aimAt.list.indexOf(shown); if (i === aimAt.pick) strike(); else if (i >= 0) aim(aimAt.list, i); return; }
  if (mode === 'menu') { for (const list of [G.targets(sel), G.patients(sel)]) if (list.includes(shown)) aim(list, list.indexOf(shown)); return; }
  if (mode === 'selected') {
    if (shown === sel) { arrive([]); return; }
    if (shown && shown.side !== sel.side) { const best = nearest(s => G.armsFor(sel, s, shown).length).flatMap(s => G.armsFor(sel, s, shown).map(w => ({ s, w, v: G.value(sel, shown, s, w) }))).sort((a, b) => b.v - a.v || a.s.cost - b.s.cost)[0]; if (best) { walkTo(best.s, shown, best.w.i); return; } }
    if (shown && shown.side === sel.side && shown.hp < shown.max) { const s = nearest(q => G.stavesFor(sel, q, shown).length)[0]; if (s) { walkTo(s, shown); return; } }
    const chest = G.chestAt(x, y), lamp = G.lampAt(x, y); if ((chest >= 0 && !G.s.chests[chest]) || (lamp && !lamp.lit && G.base(sel).keeper)) { const s = nearest(q => dist(q, { x, y }) === 1)[0]; if (s) { walkTo(s); return; } }
    if (plan.stops.has(at(x, y)) && !shown) { walkTo({ x, y }); return; }
  }
  if (shown && shown.side === 'ally' && !shown.done) { play('tap'); select(shown); return; }
  idle(); view.marks.cursor = [x, y]; if (shown) { if (shown.side === 'foe') { const w = G.arms(shown); view.marks.hit = G.threat(shown, w, shown.ai === 'hold' ? [shown] : undefined); } mode = 'look'; ui.panel('paper', ui.unit(G, shown), shown.drop ? el('p', { class: 'note' }, T('drops', { name: G.def(shown.drop).name })) : null, el('div', { class: 'row' }, button(T('act.back'), idle, 'low', 'back'), button(T('act.status'), () => ui.status(G, shown, () => ui.close()), '', 'status'))); return; }
  const l = G.lampAt(x, y), c = G.chestAt(x, y), goal = document.querySelector('.goal'); if (goal) goal.textContent = l ? T(l.fake ? 'lamp.fake' : G.ch.lamps[l.id].guard ? (l.lit ? 'hearth.lit' : 'hearth.out') : l.lit ? 'lamp.lit' : 'lamp.out') : c >= 0 ? T(G.s.chests[c] ? 'chest.empty' : 'chest.full') : G.ch.visits.some((v, i) => v.x === x && v.y === y && !G.s.visits[i]) ? T('visit.here') : G.open(x, y) ? T('terrain.line', G.terrain(x, y)) : T('terrain.solid');
};
/* one step back, the same for Escape and for a phone's Back button; false when there is nowhere left to go */
const goBack = () => {
  if (!$('modal').hidden) { if ($('modal').dataset.kind !== 'level' && mode !== 'over') ui.close(); return true; } if (['title', 'camp'].includes(mode) && $('talk').hidden) return false; if (busy || battle.on || !$('talk').hidden || !G) return true;
  if (mode === 'menu' && undo) back(); else if (['target', 'bag', 'trade'].includes(mode)) menu(); else if (mode === 'idle') options(); else if (mode !== 'menu') idle(); return true;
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
    if (!G || battle.on || !$('modal').hidden || !$('talk').hidden || mode === 'title') { if (e.key === 'Escape') goBack(); return; }
    const i = ['ArrowRight', 'ArrowDown', 'ArrowLeft', 'ArrowUp'].indexOf(e.key); if (i >= 0) { e.preventDefault(); const c = cursor && view.marks.cursor ? cursor : view.marks.cursor || xyOf(G.side('ally')[0]); cursor = [Math.min(Math.max(c[0] + [1, 0, -1, 0][i], 0), G.w - 1), Math.min(Math.max(c[1] + [0, 1, 0, -1][i], 0), G.h - 1)]; view.marks.cursor = cursor; if (!view.onScreen(...cursor)) view.focus(...cursor); return; }
    if (e.key === 'Enter' && document.activeElement?.tagName !== 'BUTTON') { const c = view.marks.cursor; if (c) tap(...c); } else if (e.key === 'Escape') { if (mode !== 'idle') goBack(); } else if (!busy && ['idle', 'selected', 'look'].includes(mode)) { if (e.key === 'e') askEnd(); else if (e.key === 'n') nextHero(); else if (e.key === 'r') { showRange = !showRange; idle(); } }
  });
};
const boot = async () => {
  try { await loadData(); } catch (e) { $('err').hidden = false; throw e; }
  Object.keys(keys).filter(k => k.startsWith('css.')).forEach(k => document.documentElement.style.setProperty(k.replace('css.', '--'), keys[k])); $('err').textContent = texts.error; const load = el('p', { class: 'load' }); document.documentElement.style.setProperty('--icons', 'url(assets/icons.png)'); $('titlebox').replaceChildren(el('h1', {}, T('title')), load);
  try { await loadImages((n, all) => { load.textContent = T('loading', { done: n, all }); }); } catch (e) { $('err').hidden = false; throw e; }
  view = new View($('screen')); ui = new UI(view); battle = new Battle(view); camp = new Camp(ui, view, battle); sound.on = prefs.sound; sound.music = prefs.music; addEventListener('pointerdown', unlock, true); addEventListener('keydown', unlock, true); applySkin(); view.resize(); addEventListener('resize', () => { applySkin(); view.resize(); ui.measure($('panel')); if (camp.on) camp.draw(); if (G) view.cam = view.clamp(view.cam); }); wire($('screen')); $('screen').setAttribute('aria-label', T('screen.alt')); $('menu').append(tool('book', T('menu'), options));  $('title').className = 'ready';
  const shell = window.Capacitor?.Plugins?.App; if (shell) shell.addListener('backButton', () => { if (goBack()) return; shell.minimizeApp(); });      // the Back button on Android phones
  title(); let last = performance.now(); const cap = N('map.panMs'); const tick = now => { requestAnimationFrame(tick); const dt = Math.min(now - last, cap); last = now; advance(dt); if (G) view.draw(now, dt); else if (camp.on) camp.tick(now); else battle.title(now); if (battle.on) battle.draw(dt * clock.speed); }; requestAnimationFrame(tick);
  if (new URLSearchParams(location.search).has('test')) window.lantern = { get G() { return G; }, get mode() { return mode; }, get busy() { return busy; }, get party() { return party; }, get chapter() { return chapter; }, get aim() { return aimAt; }, view, battle, camp, tap, clock, sound, foeTurn, ready, jump(c, st, p) { chapter = c; party = p; if (st === 'camp') toCamp(false); else start(null); } };
};
boot();
