/* The rules of Lanternfall. No drawing and no page access, so tests can play whole chapters. */
import { percent } from './rng.js';

export const DIRS = [[1, 0], [0, 1], [-1, 0], [0, -1]];      // same order as the sprite rows
export const at = (x, y) => `${x},${y}`;
export const dist = (a, b) => Math.abs(a.x - b.x) + Math.abs(a.y - b.y);
const STATS = ['hp', 'power', 'skill', 'speed', 'defense'];

export class Game {
  constructor(rules, chapter, saved, seed) {
    this.rules = rules; this.ch = chapter; this.h = chapter.rows.length; this.w = chapter.rows[0].length;
    this.walls = new Set(chapter.props.flatMap(p => p.solid || []).map(p => at(...p)));
    if (saved) { this.s = saved; return; }
    this.s = { turn: 1, phase: 'ally', seed, units: [], lamps: chapter.lamps.map((l, id) => ({ id, x: l.x, y: l.y, lit: Boolean(l.lit) })), next: 1, seenBoss: false, fallen: [], relit: 0, felled: 0 };
    chapter.units.forEach(u => this.spawn(u));
  }
  n(k) { const v = this.rules.keys[k]; if (v === undefined) throw new Error(`Missing rule ${k}`); return Number(v); }

  spawn({ id, x, y, ai }) {
    const b = this.rules.units[id]; let spot = [x, y];
    if (this.unitAt(x, y)) spot = this.nearestFree(x, y);
    const u = { uid: this.s.next++, id, x: spot[0], y: spot[1], ai: ai || null, side: b.side, level: b.level, xp: 0, max: b.hp, hp: b.hp, power: b.power, skill: b.skill, speed: b.speed, defense: b.defense, move: b.move, done: false };
    this.s.units.push(u); return u;
  }
  nearestFree(x, y) {
    const q = [[x, y]], seen = new Set([at(x, y)]);
    while (q.length) { const c = q.shift(); if (this.open(...c) && !this.unitAt(...c)) return c; for (const [dx, dy] of DIRS) { const n = [c[0] + dx, c[1] + dy]; if (!seen.has(at(...n)) && this.inside(...n)) { seen.add(at(...n)); q.push(n); } } }
    return [x, y];
  }
  base(u) { return this.rules.units[u.id]; }
  weapon(u) { return this.rules.weapons[this.base(u).weapon]; }
  unit(uid) { return this.s.units.find(u => u.uid === uid); }
  unitAt(x, y) { return this.s.units.find(u => u.x === x && u.y === y); }
  side(s) { return this.s.units.filter(u => u.side === s); }
  lampAt(x, y) { return this.s.lamps.find(l => l.x === x && l.y === y); }
  inside(x, y) { return x >= 0 && y >= 0 && x < this.w && y < this.h; }
  terrain(x, y) { return this.rules.terrain[this.ch.rows[y][x]]; }
  open(x, y) { return this.inside(x, y) && this.terrain(x, y).cost > 0 && !this.walls.has(at(x, y)) && !this.lampAt(x, y); }

  /* ---- light and sight ---- */
  get night() { return this.s.turn >= this.n('night.turn'); }
  lights() {
    return [...this.s.units.filter(u => this.base(u).keeper).map(u => ({ x: u.x, y: u.y, r: this.n('light.radius'), keeper: true })), ...this.s.lamps.filter(l => l.lit).map(l => ({ x: l.x, y: l.y, r: this.n('lamp.radius') })), ...this.ch.props.filter(p => p.light).map(p => ({ x: p.x, y: p.y, r: p.light }))];
  }
  lit(x, y) { return this.lights().some(l => Math.hypot(l.x - x, l.y - y) <= l.r); }
  seen(u) { return u.side === 'ally' || !this.night || this.lit(u.x, u.y) || this.side('ally').some(a => dist(a, u) <= this.n('sight.radius')); }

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
  inRange(u, x, y, t) { const w = this.weapon(u), d = dist({ x, y }, t); return d >= w.min && d <= w.max; }
  targets(u, x = u.x, y = u.y) {
    const w = this.weapon(u);
    return this.s.units.filter(t => t !== u && this.inRange(u, x, y, t) && (w.heals ? t.side === u.side && t.hp < t.max : t.side !== u.side && (u.side === 'foe' || this.seen(t))));
  }
  lampsNear(u, lit, x = u.x, y = u.y) { return this.s.lamps.filter(l => l.lit === lit && dist(l, { x, y }) === 1); }
  threat(u) {
    const w = this.weapon(u), out = new Set();
    for (const t of this.stops(u)) for (let dx = -w.max; dx <= w.max; dx++) for (let dy = -w.max; dy <= w.max; dy++) { const d = Math.abs(dx) + Math.abs(dy); if (d >= w.min && d <= w.max && this.inside(t.x + dx, t.y + dy)) out.add(at(t.x + dx, t.y + dy)); }
    return out;
  }

  /* ---- combat ---- */
  edge(a, b) { const wa = this.weapon(a).type, wb = this.weapon(b).type; if (this.rules.beats.some(r => r.weapon === wa && r.over === wb)) return 1; return this.rules.beats.some(r => r.weapon === wb && r.over === wa) ? -1 : 0; }
  strike(a, d, ap, dp) {
    const w = this.weapon(a), e = this.edge(a, d), land = this.terrain(dp.x, dp.y), warmA = a.side === 'ally' && this.litFor(a, ap), warmD = d.side === 'ally' && this.litFor(d, dp);
    const damage = Math.max(0, a.power + w.might + e * this.n('triangle.damage') - d.defense - land.defense - (warmD ? this.n('light.defense') : 0));
    const raw = this.n('hit.base') + w.hit + a.skill * this.n('hit.perSkill') + e * this.n('triangle.hit') + (warmA ? this.n('light.hit') : 0) - d.speed * this.n('avoid.perSpeed') - land.avoid - (warmD ? this.n('light.avoid') : 0);
    return { damage, hit: Math.round(Math.min(this.n('hit.max'), Math.max(this.n('hit.min'), raw))), crit: Math.floor(w.crit + a.skill * this.n('crit.perSkill')), times: a.speed - d.speed >= this.n('follow.speedMargin') ? 2 : 1, edge: e, lit: warmA };
  }
  litFor(u, p) { return this.base(u).keeper ? true : this.lit(p.x, p.y); }      // the keeper's light moves with the keeper
  forecast(a, d, p = a) {
    const back = !this.weapon(d).heals && this.inRange(d, d.x, d.y, p);
    return { a: this.strike(a, d, p, d), d: back ? this.strike(d, a, d, p) : null };
  }
  fight(a, d) {
    const f = this.forecast(a, d), order = [[a, d, f.a]]; if (f.d) order.push([d, a, f.d]); if (f.a.times > 1) order.push([a, d, f.a]); if (f.d && f.d.times > 1) order.push([d, a, f.d]);
    const strikes = [];
    for (const [x, y, q] of order) {
      if (a.hp <= 0 || d.hp <= 0) break;
      const hit = percent(this.s) < q.hit, crit = hit && percent(this.s) < q.crit, damage = hit ? q.damage * (crit ? this.n('crit.multiplier') : 1) : 0;
      y.hp = Math.max(0, y.hp - damage); strikes.push({ by: x.uid, to: y.uid, hit, crit, damage, hp: y.hp });
    }
    const hero = a.side === 'ally' ? a : d, foe = hero === a ? d : a, dealt = strikes.some(s => s.by === hero.uid && s.hit); let gain = null;
    if (hero.hp > 0 && strikes.some(s => s.by === hero.uid)) gain = this.gain(hero, dealt ? (foe.hp <= 0 ? this.n('xp.kill') : this.n('xp.hit')) + (foe.level - hero.level) * this.n('xp.perLevelGap') + (foe.hp <= 0 && this.base(foe).boss ? this.n('xp.boss') : 0) : this.n('xp.miss'));
    const dead = [a, d].filter(u => u.hp <= 0); dead.forEach(u => this.remove(u)); return { strikes, gain, dead, forecast: f };
  }
  remove(u) { this.s.units = this.s.units.filter(o => o !== u); if (u.side === 'ally') this.s.fallen.push(u.id); else { this.s.felled += 1; if (this.base(u).boss) this.s.bossDown = true; } }
  gain(u, amount) {
    const xp = Math.max(this.n('xp.min'), Math.round(amount)), cap = this.n('xp.level'), g = { uid: u.uid, xp, before: u.xp, up: null }; u.xp += xp;
    if (u.xp >= cap) {
      u.xp -= cap; u.level += 1; const rates = this.base(u).growth, up = rates.map(r => (percent(this.s) < r ? 1 : 0));
      if (!up.some(Boolean)) up[rates.indexOf(Math.max(...rates))] = 1;
      STATS.forEach((k, i) => { u[k] += up[i]; }); u.max += up[0]; g.up = up;
    }
    return g;
  }
  healing(u) { return this.n('heal.base') + u.power; }
  heal(u, t) { const amount = Math.min(this.healing(u), t.max - t.hp); t.hp += amount; return { amount, gain: this.gain(u, this.n('xp.heal')) }; }
  setLamp(u, l, lit) { l.lit = lit; if (!lit) return null; this.s.relit += 1; return this.gain(u, this.n('xp.lamp')); }

  /* ---- foes think ---- */
  value(u, t, spot) {
    const f = this.forecast(u, t, spot), hurt = f.a.damage * f.a.hit / this.n('hit.max') * f.a.times, back = f.d ? f.d.damage * f.d.hit / this.n('hit.max') * f.d.times : 0;
    return hurt + (f.a.damage * f.a.times >= t.hp ? this.n('ai.kill') * f.a.hit / this.n('hit.max') : 0) + (this.base(t).keeper ? this.n('ai.keeper') : 0) - back * this.n('ai.counter') + this.terrain(spot.x, spot.y).avoid * this.n('ai.terrain');
  }
  plan(u) {
    const reach = this.reach(u), stops = u.ai === 'hold' ? [{ x: u.x, y: u.y }] : this.stops(u, reach); let best = { score: 0, act: 'wait', x: u.x, y: u.y };
    for (const s of stops) for (const t of this.targets(u, s.x, s.y)) { const score = this.value(u, t, s); if (score > best.score || best.act === 'wait') best = { score, act: 'attack', x: s.x, y: s.y, target: t.uid }; }
    if (this.base(u).snuffs && u.ai !== 'wait') for (const s of stops) for (const l of this.lampsNear(u, true, s.x, s.y)) if (this.n('ai.snuff') > best.score) best = { score: this.n('ai.snuff'), act: 'snuff', x: s.x, y: s.y, lamp: l.id };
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

  /* ---- turns ---- */
  begin(phase) {      // returns the story event that fires, if any
    this.s.phase = phase; this.side(phase).forEach(u => { u.done = false; }); if (phase !== 'ally') return null;
    this.s.turn += 1; const e = this.ch.events.find(o => o.turn === this.s.turn); return e ? { scene: e.scene, units: e.units.map(u => this.spawn(u)) } : null;
  }
  wake() { this.side('foe').filter(u => u.ai === 'wait').forEach(u => { if (u.hp < u.max || this.side('ally').some(a => dist(a, u) <= u.move + this.weapon(u).max + 1)) u.ai = 'charge'; }); }
  result() { if (this.s.fallen.some(id => this.rules.units[id].keeper)) return 'lose'; return this.s.bossDown ? 'win' : null; }
}
