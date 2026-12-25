/* The rules of Lanternfall. No drawing and no page access, so tests can play whole chapters. */
import { percent } from './rng.js';

export const DIRS = [[1, 0], [0, 1], [-1, 0], [0, -1]];      // same order as the sprite rows
export const at = (x, y) => `${x},${y}`;
export const dist = (a, b) => Math.abs(a.x - b.x) + Math.abs(a.y - b.y);
export const STATS = ['hp', 'power', 'skill', 'speed', 'defense'];
export const SAVE_VERSION = 2;

/* ---- heroes and their bags: shared by the battle map and the camp ---- */
export class Party {
  constructor(rules) { this.rules = rules; }
  n(k) { const v = this.rules.keys[k]; if (v === undefined) throw new Error(`Missing rule ${k}`); return Number(v); }
  base(u) { return this.rules.units[u.id]; }
  def(id) { const d = this.rules.items[id]; if (!d) throw new Error(`Missing item ${id}`); return d; }
  promo(u) { return this.rules.promotions[u.id]; }
  look(u) { return u.tier ? this.promo(u).look : u.id; }
  role(u) { return u.tier ? this.promo(u).role : this.base(u).role; }
  perk(u, id) { return Boolean(u.tier) && this.promo(u).perk === id; }
  fresh(id) { return { id, uses: this.def(id).uses }; }
  can(u, d) { return d.kind === 'weapon' && this.base(u).wields === d.type && (!d.for || d.for === u.id); }
  held(u) { return u.items.map((it, i) => ({ ...this.def(it.id), left: it.uses, i })).filter(d => this.can(u, d)); }
  arms(u) { return this.held(u).filter(d => !d.heals); }
  staves(u) { return this.held(u).filter(d => d.heals); }
  weapon(u) { return this.arms(u)[0] || null; }      // the first usable weapon in the bag is the one in hand
  equip(u, i) { u.items.unshift(...u.items.splice(i, 1)); }
  full(u) { return u.items.length >= this.n('bag.size'); }
  spend(u, i) { const it = u.items[i]; it.uses -= 1; if (it.uses > 0) return null; u.items.splice(i, 1); return this.def(it.id).name; }
  healing(u) { return this.n('heal.base') + u.power; }
  usable(u, i) {      // why an item can or can't be used right now
    const d = this.def(u.items[i].id); if (d.kind === 'weapon') return null;
    if (d.kind === 'tonic') return u.hp < u.max ? 'ok' : 'use.full'; if (d.kind === 'promote') return u.tier ? 'use.promoted' : u.level < this.n('promote.level') ? 'use.level' : 'ok'; return 'ok';
  }
  use(u, i) {
    const d = this.def(u.items[i].id), out = { kind: d.kind, item: d.id };
    if (d.kind === 'tonic') { out.amount = Math.min(d.amount, u.max - u.hp); u.hp += out.amount; }
    if (d.kind === 'boost') { u[d.stat] += d.amount; out.stat = d.stat; out.amount = d.amount; }
    if (d.kind === 'promote') { out.from = this.look(u); out.up = this.promote(u); out.to = this.look(u); }
    this.spend(u, i); return out;
  }
  promote(u) { const p = this.promo(u); u.tier = 1; STATS.forEach(k => { u[k] += p[k]; }); u.max += p.hp; u.move += p.move; return [...STATS.map(k => p[k]), p.move]; }
  gain(u, amount) {
    const xp = Math.max(this.n('xp.min'), Math.round(amount)), cap = this.n('xp.level'), g = { uid: u.uid, xp, before: u.xp, up: null }; u.xp += xp;
    if (u.xp >= cap) { u.xp -= cap; u.level += 1; g.up = this.grow(u, r => percent(this.s) < r); } return g;
  }
  grow(u, roll) { const rates = this.base(u).growth, up = rates.map(r => (roll(r) ? 1 : 0)); if (!up.some(Boolean)) up[rates.indexOf(Math.max(...rates))] = 1; STATS.forEach((k, i) => { u[k] += up[i]; }); u.max += up[0]; return up; }
  recruit(id, level, uid) {
    const b = this.base({ id }); return { uid, id, side: b.side, tier: 0, level: level || b.level, xp: 0, max: b.hp, hp: b.hp, power: b.power, skill: b.skill, speed: b.speed, defense: b.defense, move: b.move, done: false, items: String(b.items).split(' ').map(i => this.fresh(i)) };
  }
  price(it) { return Math.round(this.def(it.id).price * this.n('sell.rate') * it.uses / this.def(it.id).uses); }
}

export class Game extends Party {
  constructor(rules, chapter, saved, seed, party) {
    super(rules); this.ch = chapter; this.h = chapter.rows.length; this.w = chapter.rows[0].length;
    this.walls = new Set([...chapter.props.flatMap(p => p.solid || []), ...chapter.chests.map(c => [c.x, c.y])].map(p => at(...p)));
    if (saved) { this.s = saved; return; }
    const p = party || {}; this.s = { turn: 1, phase: 'ally', seed, units: [], lamps: chapter.lamps.map((l, id) => ({ id, x: l.x, y: l.y, lit: Boolean(l.lit) })), chests: chapter.chests.map(() => false), visits: chapter.visits.map(() => false), flares: [], next: 1, seenBoss: false, fallen: [], downed: [], coins: p.coins || 0, stock: p.stock || [], mode: p.mode || 'gentle' };
    (p.roster || []).forEach((u, i) => { const [x, y] = chapter.deploy[i]; this.s.units.push({ ...u, uid: this.s.next++, x, y, hp: u.max, done: false, ai: null }); });
    chapter.units.filter(u => !(p.roster && this.base(u).side === 'ally')).forEach(u => this.spawn(u));
  }
  spawn({ id, x, y, ai, level, drop }) {
    const [X, Y] = this.unitAt(x, y) ? this.nearestFree(x, y) : [x, y], u = { ...this.recruit(id, this.base({ id }).level, this.s.next++), x: X, y: Y, ai: ai || null };
    if (level) { const more = level - u.level, step = this.n('foe.growth'); if (more > 0) { u.level = level; STATS.forEach(k => { u[k] += Math.round(more * step * (k === 'hp' ? 2 : 1)); }); u.max = u.hp; } }
    if (drop) u.drop = drop; this.s.units.push(u); return u;
  }
  nearestFree(x, y) {
    const q = [[x, y]], seen = new Set([at(x, y)]);
    while (q.length) { const c = q.shift(); if (this.open(...c) && !this.unitAt(...c)) return c; for (const [dx, dy] of DIRS) { const n = [c[0] + dx, c[1] + dy]; if (!seen.has(at(...n)) && this.inside(...n)) { seen.add(at(...n)); q.push(n); } } }
    return [x, y];
  }
  unit(uid) { return this.s.units.find(u => u.uid === uid); }
  unitAt(x, y) { return this.s.units.find(u => u.x === x && u.y === y); }
  side(s) { return this.s.units.filter(u => u.side === s); }
  boss() { return this.s.units.find(u => this.base(u).boss); }
  lampAt(x, y) { return this.s.lamps.find(l => l.x === x && l.y === y); }
  chestAt(x, y) { return this.ch.chests.findIndex(c => c.x === x && c.y === y); }
  inside(x, y) { return x >= 0 && y >= 0 && x < this.w && y < this.h; }
  terrain(x, y) { return this.rules.terrain[this.ch.rows[y][x]]; }
  open(x, y) { return this.inside(x, y) && this.terrain(x, y).cost > 0 && !this.walls.has(at(x, y)) && !this.lampAt(x, y); }

  /* ---- light and sight ---- */
  get night() { return this.s.turn >= this.ch.night; }
  lights() {
    return [...this.s.units.filter(u => this.base(u).keeper).map(u => ({ x: u.x, y: u.y, r: this.n('light.radius') + (this.perk(u, 'flame') ? this.n('perk.flame') : 0), keeper: true })), ...this.s.lamps.filter(l => l.lit).map(l => ({ x: l.x, y: l.y, r: this.n('lamp.radius') })), ...this.ch.props.filter(p => p.light).map(p => ({ x: p.x, y: p.y, r: p.light })), ...this.s.flares.map(f => ({ x: f.x, y: f.y, r: f.r, flare: true }))];
  }
  lit(x, y) { return this.lights().some(l => Math.hypot(l.x - x, l.y - y) <= l.r); }
  seen(u) { return u.side === 'ally' || !this.night || this.lit(u.x, u.y) || this.side('ally').some(a => dist(a, u) <= this.n('sight.radius')); }
  litFor(u, p) { return this.base(u).keeper ? true : this.lit(p.x, p.y); }      // the keeper's light moves with the keeper

  /* ---- movement ---- */
  reach(u) {      // cheapest cost to every tile; unseen foes don't block a plan, they spring an ambush instead
    const best = new Map([[at(u.x, u.y), { x: u.x, y: u.y, cost: 0, from: null }]]), q = [best.get(at(u.x, u.y))];
    while (q.length) {
      q.sort((a, b) => a.cost - b.cost); const c = q.shift();
      for (const [dx, dy] of DIRS) {
        const x = c.x + dx, y = c.y + dy; if (!this.open(x, y)) continue;
        const o = this.unitAt(x, y); if (o && o.side !== u.side && (u.side === 'foe' || this.seen(o))) continue;
        const cost = c.cost + this.terrain(x, y).cost, k = at(x, y); if (cost > u.move || (best.has(k) && best.get(k).cost <= cost)) continue;
        const node = { x, y, cost, from: at(c.x, c.y) }; best.set(k, node); q.push(node);
      }
    }
    return best;
  }
  stops(u, reach = this.reach(u)) { return [...reach.values()].filter(t => { const o = this.unitAt(t.x, t.y); return !o || o === u || (u.side === 'ally' && !this.seen(o)); }); }
  path(reach, x, y) { const out = []; let c = reach.get(at(x, y)); while (c && c.from) { out.unshift([c.x, c.y]); c = reach.get(c.from); } return out; }
  walk(u, path) {      // returns the tiles really walked; an unseen foe on the way cuts the move short
    const done = [];
    for (const [x, y] of path) { const o = this.unitAt(x, y); if (o && o.side !== u.side) break; done.push([x, y]); }
    while (done.length && this.unitAt(...done[done.length - 1])) done.pop();
    if (done.length) [u.x, u.y] = done[done.length - 1];
    return { steps: done, ambush: done.length < path.length };
  }
  span(u, w) { const more = this.perk(u, 'reach') && w.type === 'bow' ? this.n('perk.reach') : 0; return [w.min, w.max + more]; }
  inRange(u, p, t, w) { if (!w) return false; const d = dist(p, t), [lo, hi] = this.span(u, w); return d >= lo && d <= hi; }
  armsFor(u, p, t) { return this.arms(u).filter(w => this.inRange(u, p, t, w)); }
  stavesFor(u, p, t) { return this.staves(u).filter(w => this.inRange(u, p, t, w)); }
  targets(u, p = u) { return this.s.units.filter(t => t.side !== u.side && (u.side === 'foe' || this.seen(t)) && this.armsFor(u, p, t).length); }
  patients(u, p = u) { return this.s.units.filter(t => t !== u && t.side === u.side && t.hp < t.max && this.stavesFor(u, p, t).length); }
  friends(u) { return this.side('ally').filter(a => a !== u && dist(a, u) === 1); }
  lampsNear(u, lit, p = u) { return this.s.lamps.filter(l => l.lit === lit && dist(l, p) === 1); }
  chestsNear(u) { return this.ch.chests.map((c, i) => ({ ...c, i })).filter(c => !this.s.chests[c.i] && dist(c, u) === 1); }
  visitHere(u) { return this.ch.visits.findIndex((v, i) => !this.s.visits[i] && v.x === u.x && v.y === u.y); }
  canRing(u) { return this.ch.win === 'bell' && this.s.bossDown && Boolean(this.base(u).keeper) && this.ch.bell.some(([x, y]) => x === u.x && y === u.y); }
  threat(u, tools = [...this.arms(u), ...this.staves(u)], stops = this.stops(u)) {
    const out = new Set();
    for (const w of tools) { const [lo, hi] = this.span(u, w); for (const t of stops) for (let dx = -hi; dx <= hi; dx++) for (let dy = -hi; dy <= hi; dy++) { const d = Math.abs(dx) + Math.abs(dy); if (d >= lo && d <= hi && this.inside(t.x + dx, t.y + dy)) out.add(at(t.x + dx, t.y + dy)); } }
    return out;
  }
  danger() { const out = new Set(); this.side('foe').filter(f => this.seen(f)).forEach(f => this.threat(f, this.arms(f), f.ai === 'hold' ? [f] : undefined).forEach(k => out.add(k))); return out; }

  /* ---- combat ---- */
  edge(a, b) { if (!a || !b) return 0; if (this.rules.beats.some(r => r.weapon === a.type && r.over === b.type)) return 1; return this.rules.beats.some(r => r.weapon === b.type && r.over === a.type) ? -1 : 0; }
  strike(a, d, ap, dp, w = this.weapon(a), v = this.weapon(d)) {
    const e = this.edge(w, v), land = this.terrain(dp.x, dp.y), warmA = a.side === 'ally' && this.litFor(a, ap), warmD = d.side === 'ally' && this.litFor(d, dp), bane = Boolean(w.bane) && this.base(d).kin === w.bane;
    const shelter = d.side === 'ally' && this.side('ally').some(o => o !== d && this.perk(o, 'shelter') && dist(o, dp) === 1) ? this.n('perk.shelter') : 0, breaker = this.perk(a, 'breaker') && this.base(d).kin === 'bell' ? this.n('perk.breaker') : 0;
    const guard = Math.floor((d.defense + land.defense) * (1 - (w.pierce || 0))) + (warmD ? this.n('light.defense') : 0) + shelter;
    const damage = Math.max(0, a.power + w.might * (bane ? this.n('bane.multiplier') : 1) + breaker + e * this.n('triangle.damage') - guard);
    const raw = this.n('hit.base') + w.hit + a.skill * this.n('hit.perSkill') + e * this.n('triangle.hit') + (warmA ? this.n('light.hit') : 0) - d.speed * this.n('avoid.perSpeed') - land.avoid - (warmD ? this.n('light.avoid') : 0);
    return { weapon: w.id, i: w.i, left: w.left, damage, hit: Math.round(Math.min(this.n('hit.max'), Math.max(this.n('hit.min'), raw))), crit: Math.floor(w.crit + a.skill * this.n('crit.perSkill')), times: a.speed - d.speed >= this.n('follow.speedMargin') ? 2 : 1, edge: e, bane, lit: warmA };
  }
  forecast(a, d, p = a, w = this.armsFor(a, p, d)[0] || this.weapon(a)) { const v = this.weapon(d); return { a: this.strike(a, d, p, d, w, v), d: this.inRange(d, d, p, v) ? this.strike(d, a, d, p, v, w) : null }; }
  fight(a, d, i) {
    const pick = i ?? (this.armsFor(a, a, d)[0] || {}).i; if (pick) this.equip(a, pick);
    const f = this.forecast(a, d, a, this.weapon(a)), order = [[a, d, f.a]]; if (f.d) order.push([d, a, f.d]); if (f.a.times > 1) order.push([a, d, f.a]); if (f.d && f.d.times > 1) order.push([d, a, f.d]);
    const strikes = [], empty = new Set();
    for (const [x, y, q] of order) {
      if (a.hp <= 0 || d.hp <= 0) break; if (empty.has(x)) continue;
      const hit = percent(this.s) < q.hit, crit = hit && percent(this.s) < q.crit, damage = hit ? q.damage * (crit ? this.n('crit.multiplier') : 1) : 0, slot = x.items.findIndex(t => t.id === q.weapon), worn = hit || this.def(q.weapon).wear === 'shot';
      y.hp = Math.max(0, y.hp - damage); const broke = worn ? this.spend(x, slot) : null; if (broke) empty.add(x);
      strikes.push({ by: x.uid, to: y.uid, hit, crit, damage, hp: y.hp, broke });
    }
    const hero = a.side === 'ally' ? a : d, foe = hero === a ? d : a, dealt = strikes.some(s => s.by === hero.uid && s.hit); let gain = null;
    if (hero.hp > 0 && strikes.some(s => s.by === hero.uid)) gain = this.gain(hero, dealt ? (foe.hp <= 0 ? this.n('xp.kill') : this.n('xp.hit')) + (foe.level - hero.level - (hero.tier ? this.n('xp.promoted') : 0)) * this.n('xp.perLevelGap') + (foe.hp <= 0 && this.base(foe).boss ? this.n('xp.boss') : 0) : this.n('xp.miss'));
    const dead = [a, d].filter(u => u.hp <= 0), loot = foe.hp <= 0 && foe.drop && hero.hp > 0 ? this.give(hero, foe.drop) : null; dead.forEach(u => this.remove(u)); return { strikes, gain, dead, loot, forecast: f };
  }
  remove(u) { this.s.units = this.s.units.filter(o => o !== u); if (u.side === 'ally') { this.s.fallen.push(u.id); this.s.downed.push(u); } else if (this.base(u).boss) this.s.bossDown = true; }
  give(u, id) { const it = this.fresh(id), packed = this.full(u); (packed ? this.s.stock : u.items).push(it); return { item: id, packed }; }
  heal(u, t, i = (this.stavesFor(u, u, t)[0] || {}).i) { const amount = Math.min(this.healing(u), t.max - t.hp); t.hp += amount; const broke = this.spend(u, i); return { amount, broke, gain: this.gain(u, this.n('xp.heal')) }; }
  setLamp(u, l, lit) { l.lit = lit; return lit ? this.gain(u, this.n('xp.lamp')) : null; }
  openChest(u, i) { const c = this.ch.chests[i]; this.s.chests[i] = true; if (c.coins) { this.s.coins += c.coins; return { coins: c.coins }; } return this.give(u, c.item); }
  visit(u, i) { const v = this.ch.visits[i]; this.s.visits[i] = true; return { scene: v.scene, ...this.give(u, v.item) }; }
  useItem(u, i) { const d = this.def(u.items[i].id), r = this.use(u, i); if (d.kind === 'flare') this.s.flares.push({ x: u.x, y: u.y, r: d.radius, turns: d.turns }); return r; }

  /* ---- foes think ---- */
  value(u, t, p, w) {
    const f = this.forecast(u, t, p, w), most = this.n('hit.max'), hurt = f.a.damage * f.a.hit / most * f.a.times, back = f.d ? f.d.damage * f.d.hit / most * f.d.times : 0;
    return hurt + (f.a.damage * f.a.times >= t.hp ? this.n('ai.kill') * f.a.hit / most : 0) + (this.base(t).keeper ? this.n('ai.keeper') : 0) - back * this.n('ai.counter') + this.terrain(p.x, p.y).avoid * this.n('ai.terrain');
  }
  plan(u) {
    const reach = this.reach(u), stops = u.ai === 'hold' ? [{ x: u.x, y: u.y, cost: 0 }] : this.stops(u, reach); let best = { score: 0, act: 'wait', x: u.x, y: u.y };
    for (const s of stops) for (const t of this.targets(u, s)) for (const w of this.armsFor(u, s, t)) { const score = this.value(u, t, s, w); if (score > best.score || best.act === 'wait') best = { score, act: 'attack', x: s.x, y: s.y, target: t.uid, arm: w.i }; }
    if (this.base(u).snuffs && u.ai !== 'wait') for (const s of stops) for (const l of this.lampsNear(u, true, s)) if (this.n('ai.snuff') > best.score) best = { score: this.n('ai.snuff'), act: 'snuff', x: s.x, y: s.y, lamp: l.id };
    if (best.act === 'wait' && (u.ai === 'charge' || u.ai === 'snuff')) {
      const lamps = this.s.lamps.filter(l => l.lit), goals = u.ai === 'snuff' && lamps.length ? lamps : this.side(u.side === 'foe' ? 'ally' : 'foe'), far = this.field(goals);
      const steps = stops.map(s => ({ ...s, d: far.get(at(s.x, s.y)) ?? Infinity })).sort((a, b) => a.d - b.d || a.cost - b.cost); if (steps.length && steps[0].d < Infinity) best = { ...best, x: steps[0].x, y: steps[0].y };
    }
    return { ...best, path: this.path(reach, best.x, best.y) };
  }
  field(goals) {      // walking distance from every tile to the nearest goal
    const d = new Map(goals.map(g => [at(g.x, g.y), 0])), q = goals.map(g => ({ x: g.x, y: g.y, c: 0 }));
    while (q.length) { q.sort((a, b) => a.c - b.c); const c = q.shift(); if (d.get(at(c.x, c.y)) < c.c) continue; for (const [dx, dy] of DIRS) { const x = c.x + dx, y = c.y + dy; if (!this.open(x, y)) continue; const k = at(x, y), v = c.c + this.terrain(x, y).cost; if (!d.has(k) || d.get(k) > v) { d.set(k, v); q.push({ x, y, c: v }); } } }
    return d;
  }
  wake() { this.side('foe').filter(u => u.ai === 'wait').forEach(u => { const far = Math.max(1, ...this.arms(u).map(w => w.max)); if (u.hp < u.max || this.side('ally').some(a => dist(a, u) <= u.move + far + 1)) u.ai = 'charge'; }); }

  /* ---- turns ---- */
  begin(phase) {      // returns whatever the new turn brings: a scene, arrivals, a toll, hearth healing
    this.s.phase = phase; this.side(phase).forEach(u => { u.done = false; }); if (phase !== 'ally') return null;
    this.s.turn += 1; this.s.flares = this.s.flares.map(f => ({ ...f, turns: f.turns - 1 })).filter(f => f.turns > 0);
    const out = { scene: null, units: [], toll: null, mended: [] }, e = this.ch.events.find(o => o.turn === this.s.turn); if (e) { out.scene = e.scene; out.units = e.units.map(u => this.spawn(u)); }
    for (const o of this.side('ally').filter(u => this.perk(u, 'hearth'))) for (const a of this.friends(o).filter(u => u.hp < u.max)) { const n = Math.min(this.n('perk.hearth'), a.max - a.hp); a.hp += n; out.mended.push({ uid: a.uid, n }); }
    const b = this.boss(), lit = this.s.lamps.filter(l => l.lit); if (this.ch.toll && b && lit.length && this.s.turn % this.ch.toll === 0) { out.toll = lit.sort((p, q) => dist(p, b) - dist(q, b))[0]; out.toll.lit = false; }
    return out;
  }
  tollIn() { return this.ch.toll && this.boss() ? (this.ch.toll - this.s.turn % this.ch.toll) : 0; }
  result() { if (this.s.fallen.some(id => this.rules.units[id].keeper)) return 'lose'; return this.ch.win === 'bell' ? (this.s.rung ? 'win' : null) : this.s.bossDown ? 'win' : null; }
  /* what goes on to the camp and the next chapter */
  carry() {
    const back = this.s.mode === 'gentle' ? this.s.downed : [], lost = this.s.mode === 'gentle' ? [] : this.s.downed.flatMap(u => u.items), order = Object.keys(this.rules.units);
    const roster = [...this.side('ally'), ...back].map(u => { const h = { ...u, hp: u.max, done: false }; ['x', 'y', 'ai'].forEach(k => delete h[k]); return h; }).sort((a, b) => order.indexOf(a.id) - order.indexOf(b.id));
    return { roster, coins: this.s.coins + (this.ch.reward || 0), stock: [...this.s.stock, ...lost], mode: this.s.mode, seed: this.s.seed };
  }
}
/* A chapter's stock party, for starting a later chapter directly. */
export const readyParty = (rules, seeds, mode) => {
  const P = new Party(rules); P.s = { seed: 1 };
  const roster = seeds.map(({ id, level, items }, i) => { const u = P.recruit(id, null, i + 1), n = level - u.level; let k = 0; const owed = P.base(u).growth.map(() => 0); for (; k < n; k++) { u.level += 1; P.base(u).growth.forEach((r, j) => { owed[j] += r; const up = owed[j] >= P.n('xp.level') ? 1 : 0; if (up) { owed[j] -= P.n('xp.level'); u[STATS[j]] += 1; if (!j) u.max += 1; } }); } if (items) u.items = String(items).split(' ').map(x => P.fresh(x)); return u; });
  return { roster, mode, stock: [], seed: 1 };
};
/* Saves from the first release hold a bare battle with no bags; give everyone their starting kit and carry on. */
export const upgradeSave = (raw, rules, chapters) => {
  if (!raw) return null; if (raw.v === SAVE_VERSION) return raw; if (!raw.units) return null;
  const P = new Party(rules), c = chapters[0]; raw.units.forEach(u => { u.tier = 0; u.items = String(P.base(u).items).split(' ').map(i => P.fresh(i)); const spot = c.units.find(o => o.id === u.id && o.drop); if (spot && u.side === 'foe') u.drop = spot.drop; });
  return { v: SAVE_VERSION, chapter: 0, stage: 'map', s: { flares: [], downed: [], coins: 0, stock: [], mode: 'gentle', chests: c.chests.map(() => false), visits: c.visits.map(() => false), ...raw } };
};
