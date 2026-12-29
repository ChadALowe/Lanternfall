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
  look(u) { const id = this.base(u).of || u.id; return u.tier ? this.rules.promotions[id].look : id; }
  role(u) { return u.tier && this.promo(u) ? this.promo(u).role : this.base(u).role; }
  perk(u, id) { return Boolean(u.tier && this.promo(u)) && this.promo(u).perk === id; }
  fresh(id) { return { id, uses: this.def(id).uses }; }
  can(u, d) { return d.kind === 'weapon' && this.base(u).wields === d.type && (!d.for || d.for === u.id); }
  held(u) { return u.items.map((it, i) => ({ ...this.def(it.id), left: it.uses, i })).filter(d => this.can(u, d)); }
  arms(u) { return this.held(u).filter(d => !d.heals); }
  staves(u) { return this.held(u).filter(d => d.heals); }
  weapon(u) { return this.arms(u)[0] || null; }      // the first usable weapon in the bag is the one in hand
  equip(u, i) { u.items.unshift(...u.items.splice(i, 1)); }
  full(u) { return u.items.length >= this.n('bag.size'); }
  spend(u, i) { const it = u.items[i]; it.uses -= 1; if (it.uses > 0) return null; u.items.splice(i, 1); return this.def(it.id).name; }
  healing(u, d = {}) { return this.n('heal.base') + u.power + (d.bonus || 0); }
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
  /* average growth up to a level, with nothing left to luck */
  train(u, level) {
    const owed = this.base(u).growth.map(() => 0), full = this.n('xp.level'); while (u.level < level) { u.level += 1; this.base(u).growth.forEach((r, j) => { owed[j] += r; if (owed[j] >= full) { owed[j] -= full; u[STATS[j]] += 1; if (!j) u.max += 1; } }); }
  }
  /* camp drills: nobody is left hopelessly behind for the next chapter */
  drill(party, floor) { return party.roster.filter(u => u.level < (floor || 0)).map(u => { this.train(u, floor); u.hp = u.max; return this.base(u).name; }); }
  /* nobody marches empty-handed: Nib lends each unarmed hero what they first carried */
  lend(party) { return party.roster.filter(u => !this.held(u).length && !party.stock.some(s => this.can(u, this.def(s.id)))).map(u => { const it = this.fresh(String(this.base(u).items).split(' ')[0]); if (this.full(u)) party.stock.push(u.items.pop()); u.items.unshift(it); return this.base(u).name; }); }
  recruit(id, level, uid) {
    const b = this.base({ id }); return { uid, id, side: b.side, tier: 0, level: level || b.level, xp: 0, max: b.hp, hp: b.hp, power: b.power, skill: b.skill, speed: b.speed, defense: b.defense, move: b.move, done: false, items: String(b.items).split(' ').map(i => this.fresh(i)) };
  }
  /* ---- friendships: { 'wren-oda': { p: points, r: rank } } ---- */
  bondOf(p) { return (this.s.bonds || {})[p.id] || { p: 0, r: 0 }; }
  rank(a, b) { const p = this.rules.pairOf[`${a}-${b}`]; return p ? this.bondOf(p).r : 0; }
  next(p) { return this.rules.ranks[this.bondOf(p).r]; }      // the rank this pair is working towards
  talks(party) { const here = new Set(party.roster.map(u => u.id)); return this.rules.pairs.filter(p => here.has(p.a) && here.has(p.b) && this.next(p) && this.bondOf(p).p >= this.next(p).points); }      // pairs with something to say tonight
  befriend(p) { const b = this.bondOf(p), rank = this.next(p); this.s.bonds = { ...this.s.bonds, [p.id]: { ...b, r: b.r + 1 } }; return rank; }
  friendsOf(u) { return this.rules.pairs.filter(p => [p.a, p.b].includes(u.id) && this.bondOf(p).r).map(p => ({ id: p.a === u.id ? p.b : p.a, rank: this.rules.ranks[this.bondOf(p).r - 1] })); }
  /* what a pair would have by now if they had marched together from the start */
  oldFriends(done) { return Object.fromEntries(this.rules.pairs.map(p => [p.id, { p: Math.max(0, done - p.since + 1) * this.n('bond.ready'), r: 0 }]).filter(([, b]) => b.p)); }
  price(it) { return Math.round(this.def(it.id).price * this.n('sell.rate') * it.uses / this.def(it.id).uses); }
}

export class Game extends Party {
  constructor(rules, chapter, saved, seed, party) {
    super(rules); this.ch = chapter; this.h = chapter.rows.length; this.w = chapter.rows[0].length;
    this.walls = new Set([...chapter.props.flatMap(p => p.solid || []), ...chapter.chests.map(c => [c.x, c.y]), ...chapter.captives.map(c => [c.x, c.y])].map(p => at(...p)));
    if (saved) { this.s = saved; return; }
    const p = party ? JSON.parse(JSON.stringify(party)) : {};      // its own copy, so starting again really does start again
    this.s = { turn: 1, phase: 'ally', seed, units: [], lamps: chapter.lamps.map((l, id) => ({ id, x: l.x, y: l.y, lit: Boolean(l.lit), ...(l.fake ? { fake: l.fake } : {}) })), risers: [], chests: chapter.chests.map(() => false), visits: chapter.visits.map(() => false), freed: chapter.captives.map(() => false), out: [], bonds: p.bonds || {}, near: {}, said: [], flares: [], next: 1, seenBoss: false, fallen: [], downed: [], coins: p.coins || 0, stock: p.stock || [], gone: p.gone || [], mode: p.mode || 'gentle' };
    (p.roster || []).forEach((u, i) => { const [x, y] = chapter.deploy[i]; this.s.units.push({ ...u, uid: this.s.next++, x, y, hp: u.max, done: false, ai: null }); });
    chapter.units.filter(u => !(p.roster && this.base(u).side === 'ally')).forEach(u => this.spawn(u)); chapter.echoes.forEach(e => this.reflect(e));
  }
  spawn({ id, x, y, ai, level, drop }) {
    const [X, Y] = this.unitAt(x, y) ? this.nearestFree(x, y) : [x, y], u = { ...this.recruit(id, this.base({ id }).level, this.s.next++), x: X, y: Y, ai: ai || null };
    if (level) { const more = level - u.level, step = this.n('foe.growth'); if (more > 0) { u.level = level; STATS.forEach(k => { u[k] += Math.round(more * step * (k === 'hp' ? 2 : 1)); }); u.max = u.hp; } }
    if (drop) u.drop = drop; this.s.units.push(u); return u;
  }
  reflect({ of, x, y, ai, drop }) {      // a foe with the shape, strength and weapon of one of your own
    const h = this.side('ally').find(u => u.id === of), e = this.spawn({ id: `echo-${of}`, x, y, ai, drop }), w = h && this.weapon(h); if (h) { ['level', 'max', 'power', 'skill', 'speed', 'defense', 'move', 'tier'].forEach(k => { e[k] = h[k]; }); STATS.slice(1).forEach(k => { e[k] = Math.max(0, e[k] - this.n('echo.weaker')); }); e.hp = e.max; }
    e.items = [this.fresh(w ? w.id : String(this.base(e).items).split(' ')[0])]; return e;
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
  /* the tide: low for a few turns, then high for as many */
  get high() { return Boolean(this.ch.tide) && Math.floor((this.s.turn - 1) / this.ch.tide) % 2 === 1; }
  tideIn() { return this.ch.tide ? this.ch.tide - (this.s.turn - 1) % this.ch.tide : 0; }
  terrain(x, y) { const t = this.rules.terrain[this.ch.rows[y][x]]; return t.high && this.high ? this.rules.terrain[t.high] : t; }
  cost(x, y, u) { const t = this.terrain(x, y), b = u ? this.base(u) : {}; return (b.flies && t.layer !== 'wall') || (b.swims && t.layer === 'water') ? 1 : t.cost; }
  open(x, y, u) { return this.inside(x, y) && this.cost(x, y, u) > 0 && !this.walls.has(at(x, y)) && !this.lampAt(x, y); }
  cover(u, p) { const b = this.base(u), t = this.terrain(p.x, p.y); return b.flies ? { avoid: 0, defense: 0 } : b.swims && t.layer === 'water' ? { avoid: this.n('swim.avoid'), defense: this.n('swim.defense') } : t; }

  /* ---- light and sight ---- */
  get night() { return this.s.turn >= this.ch.night; }
  lights() {
    return [...this.s.units.filter(u => this.base(u).keeper || this.base(u).glow).map(u => ({ x: u.x, y: u.y, r: (this.base(u).keeper ? this.n('light.radius') : this.base(u).glow) + (this.perk(u, 'flame') || this.perk(u, 'candles') ? this.n('perk.flame') : 0), uid: u.uid })), ...this.s.lamps.filter(l => l.lit).map(l => ({ x: l.x, y: l.y, r: this.n('lamp.radius') + (this.ch.lamps[l.id].guard ? this.n('hearth.more') : 0), fake: Boolean(l.fake) })), ...this.ch.props.filter(p => p.light).map(p => ({ x: p.x, y: p.y, r: p.light })), ...this.s.flares.map(f => ({ x: f.x, y: f.y, r: f.r, flare: true }))];
  }
  lit(x, y) { return this.lights().some(l => !l.fake && Math.hypot(l.x - x, l.y - y) <= l.r); }
  seen(u) { return u.side === 'ally' || !this.night || this.lit(u.x, u.y) || this.side('ally').some(a => dist(a, u) <= this.n('sight.radius')); }
  litFor(u, p) { return this.base(u).keeper || this.base(u).glow ? true : this.lit(p.x, p.y); }      // the keeper's light moves with the keeper

  /* ---- movement ---- */
  reach(u) {      // cheapest cost to every tile; unseen foes don't block a plan, they spring an ambush instead
    const best = new Map([[at(u.x, u.y), { x: u.x, y: u.y, cost: 0, from: null }]]), rings = [[best.get(at(u.x, u.y))]];      // rings[n] = tiles that cost n
    for (let n = 0; n < rings.length; n++) for (const c of rings[n] || []) {
      if (best.get(at(c.x, c.y)) !== c) continue; for (const [dx, dy] of DIRS) {
        const x = c.x + dx, y = c.y + dy; if (!this.open(x, y, u)) continue;
        const o = this.unitAt(x, y); if (o && o.side !== u.side && (u.side === 'foe' || this.seen(o))) continue;
        const cost = c.cost + this.cost(x, y, u), k = at(x, y); if (cost > u.move || (best.has(k) && best.get(k).cost <= cost)) continue;
        const node = { x, y, cost, from: at(c.x, c.y) }; best.set(k, node); (rings[cost] ||= []).push(node);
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
  targets(u, p = u) { return this.s.units.filter(t => t.side !== u.side && (u.side === 'foe' ? this.noticed(u, t) : this.seen(t)) && this.armsFor(u, p, t).length); }
  noticed(u, t) { return !this.base(u).lured || this.litFor(t, t); }      // moths only see what stands in the light
  patients(u, p = u) { return this.s.units.filter(t => t !== u && t.side === u.side && t.hp < t.max && this.stavesFor(u, p, t).length); }
  friends(u) { return this.side('ally').filter(a => a !== u && dist(a, u) === 1); }
  lampsNear(u, lit, p = u) { return this.s.lamps.filter(l => !l.fake && l.lit === lit && dist(l, p) === 1); }
  chestsNear(u) { return this.ch.chests.map((c, i) => ({ ...c, i })).filter(c => !this.s.chests[c.i] && dist(c, u) === 1); }
  /* some nets are held shut: they go slack once the holder is hurt badly enough, or gone */
  gripped(c) { return Boolean(c.grip) && this.s.units.some(u => u.id === c.grip && !this.reeling(u)); }
  reeling(u) { return u.hp <= u.max * this.n('boss.half'); }
  captivesNear(u) { return this.ch.captives.map((c, i) => ({ ...c, i })).filter(c => !this.s.freed[c.i] && !this.gripped(c) && dist(c, u) === 1); }
  captiveAt(x, y) { return this.ch.captives.findIndex(c => c.x === x && c.y === y); }
  /* the way out: anyone may take it, but whoever carries the light goes last */
  exitAt(x, y) { return this.ch.win === 'escape' && this.ch.exits.some(e => e[0] === x && e[1] === y); }
  canLeave(u) { return this.exitAt(u.x, u.y) && (!this.base(u).keeper || this.side('ally').length === 1); }
  leave(u) { this.s.units = this.s.units.filter(o => o !== u); this.s.out.push(u); }
  /* where this chapter wants the party to go right now */
  aims() {
    const spots = list => list.map(([x, y]) => ({ x, y })), hearth = this.s.lamps.find(l => this.ch.lamps[l.id].guard), boss = this.boss(); if (hearth) return [hearth]; if (this.ch.win === 'rescue') { const left = this.ch.captives.filter((c, i) => !this.s.freed[i]), loose = left.filter(c => !this.gripped(c)); return loose.length ? loose : this.s.units.filter(u => left.some(c => c.grip === u.id)); } if (this.ch.win === 'escape') return spots(this.ch.exits);
    return boss ? [boss] : spots(this.ch.bell);
  }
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
    const e = this.edge(w, v), land = this.cover(d, dp), warmA = a.side === 'ally' && this.litFor(a, ap), warmD = d.side === 'ally' && this.litFor(d, dp), bane = (Boolean(w.bane) && this.base(d).kin === w.bane) || this.base(d).of === a.id, ward = this.ward(d);
    const palA = this.pal(a, ap), palD = this.pal(d, dp), shelter = d.side === 'ally' && this.side('ally').some(o => o !== d && this.perk(o, 'shelter') && dist(o, dp) === 1) ? this.n('perk.shelter') : 0, breaker = this.perk(a, 'breaker') && this.base(d).kin === 'bell' ? this.n('perk.breaker') : 0;
    const guard = Math.floor((d.defense + land.defense + ward) * (1 - (w.pierce || 0))) + (warmD ? this.n('light.defense') : 0) + shelter;
    const damage = Math.max(0, a.power + w.might * (bane ? this.n('bane.multiplier') : 1) + breaker + this.chorus(a, ap) + (palA ? palA.rank.damage : 0) + e * this.n('triangle.damage') - guard);
    const raw = this.n('hit.base') + w.hit + a.skill * this.n('hit.perSkill') + e * this.n('triangle.hit') + (warmA ? this.n('light.hit') : 0) + (palA ? palA.rank.hit : 0) - (palD ? palD.rank.avoid : 0) - d.speed * this.n('avoid.perSpeed') - land.avoid - (warmD ? this.n('light.avoid') : 0);
    return { weapon: w.id, i: w.i, left: w.left, damage, hit: Math.round(Math.min(this.n('hit.max'), Math.max(this.n('hit.min'), raw))), crit: Math.floor(w.crit + a.skill * this.n('crit.perSkill')), times: a.speed - d.speed >= this.n('follow.speedMargin') ? 2 : 1, edge: e, bane, ward, lit: warmA, pal: palA };
  }
  /* the closest friend standing near enough to help */
  pal(u, p) {
    if (u.side !== 'ally') return null; let best = null;
    for (const o of this.s.units) if (o !== u && o.side === 'ally' && dist(o, p) <= this.n('bond.range')) { const r = this.rank(u.id, o.id); if (r && (!best || r > best.r)) best = { r, id: o.id, rank: this.rules.ranks[r - 1] }; } return best;
  }
  warm(a, b, n) { const p = this.rules.pairOf[`${a.id}-${b.id}`]; if (!p) return; const got = this.s.near[p.id] || 0, more = Math.min(n, this.n('bond.cap') - got); if (more <= 0) return; const o = this.bondOf(p); this.s.near[p.id] = got + more; this.s.bonds[p.id] = { ...o, p: o.p + more }; }
  ward(d) { return (this.base(d).ward || 0) * this.s.lamps.filter(l => !l.lit && !l.fake).length; }      // armour that every burning beacon strips away
  chorus(a, p) { return a.side === 'ally' && this.side('ally').some(o => o !== a && this.perk(o, 'chorus') && dist(o, p) === 1) ? this.n('perk.chorus') : 0; }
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
    if (hero.hp > 0 && strikes.some(s => s.by === hero.uid)) gain = this.gain(hero, dealt ? (foe.hp <= 0 ? this.n('xp.kill') : this.n('xp.hit')) + (foe.level - hero.level - (hero.tier ? this.n('xp.promoted') : 0)) * this.n('xp.perLevelGap') + (foe.hp <= 0 && this.base(foe).boss && !foe.again ? this.n('xp.boss') : 0) : this.n('xp.miss'));
    const dead = [a, d].filter(u => u.hp <= 0), loot = foe.hp <= 0 && foe.drop && hero.hp > 0 && !this.base(foe).becomes ? this.give(hero, foe.drop) : null, born = dead.map(u => this.remove(u)).find(Boolean) || null; return { strikes, gain, dead, loot, born, forecast: f };
  }
  remove(u) { this.s.units = this.s.units.filter(o => o !== u); if (u.side === 'ally') { this.s.fallen.push(u.id); this.s.downed.push(u); }  else if (this.base(u).boss) return this.toppled(u); return null; }
  toppled(u) {      // a boss falls: some change shape, and a twin gets back up unless the other is down too
    const b = this.base(u); if (b.becomes) return this.spawn({ id: b.becomes, x: u.x, y: u.y, ai: this.base({ id: b.becomes }).ai || u.ai, drop: u.drop });
    if (b.twin && this.s.units.some(o => o.id === b.twin)) { this.s.risers.push({ id: u.id, x: u.x, y: u.y, level: u.level, ai: u.ai, turn: this.s.turn + this.n('twin.turns') }); return null; }
    this.s.risers = []; this.s.bossDown = true; return null;
  }
  /* a lamp that was never a lamp: it lets go when a hero comes close */
  unmask(u) { const l = this.s.lamps.find(o => o.fake && dist(o, u) <= this.n('fake.wake')); return l ? this.unfold(l) : null; }
  unfold(l) { this.s.lamps = this.s.lamps.filter(o => o !== l); return this.spawn({ id: l.fake, x: l.x, y: l.y, ai: 'charge', level: this.ch.lamps[l.id].level }); }
  give(u, id) { const it = this.fresh(id), packed = this.full(u); (packed ? this.s.stock : u.items).push(it); return { item: id, packed }; }
  heal(u, t, i = (this.stavesFor(u, u, t)[0] || {}).i) { const amount = Math.min(this.healing(u, this.def(u.items[i].id)), t.max - t.hp); t.hp += amount; this.warm(u, t, this.n('bond.heal')); const broke = this.spend(u, i); return { amount, broke, gain: this.gain(u, this.n('xp.heal')) }; }
  setLamp(u, l, lit) { l.lit = lit; return lit ? this.gain(u, this.n('xp.lamp')) : null; }
  free(u, i) { this.s.freed[i] = true; return this.gain(u, this.n('xp.free')); }
  openChest(u, i) { const c = this.ch.chests[i]; this.s.chests[i] = true; if (c.coins) { this.s.coins += c.coins; return { coins: c.coins }; } return this.give(u, c.item); }
  visit(u, i) { const v = this.ch.visits[i]; this.s.visits[i] = true; return { scene: v.scene, ...this.give(u, v.item) }; }
  useItem(u, i) { const d = this.def(u.items[i].id), r = this.use(u, i); if (d.kind === 'flare') this.s.flares.push({ x: u.x, y: u.y, r: d.radius, turns: d.turns }); return r; }

  /* ---- foes think ---- */
  value(u, t, p, w) {
    const f = this.forecast(u, t, p, w), most = this.n('hit.max'), hurt = f.a.damage * f.a.hit / most * f.a.times, back = f.d ? f.d.damage * f.d.hit / most * f.d.times : 0;
    return hurt + (f.a.damage * f.a.times >= t.hp ? this.n('ai.kill') * f.a.hit / most : 0) + (this.base(t).keeper ? this.n('ai.keeper') : 0) - back * this.n('ai.counter') + this.cover(u, p).avoid * this.n('ai.terrain');
  }
  plan(u) {
    const reach = this.reach(u), stops = u.ai === 'hold' ? [{ x: u.x, y: u.y, cost: 0 }] : this.stops(u, reach); let best = { score: 0, act: 'wait', x: u.x, y: u.y };
    for (const s of stops) for (const t of this.targets(u, s)) for (const w of this.armsFor(u, s, t)) { const score = this.value(u, t, s, w); if (score > best.score || best.act === 'wait') best = { score, act: 'attack', x: s.x, y: s.y, target: t.uid, arm: w.i }; }
    if (this.base(u).snuffs && u.ai !== 'wait') for (const s of stops) for (const l of this.lampsNear(u, true, s)) if (this.n('ai.snuff') > best.score) best = { score: this.n('ai.snuff'), act: 'snuff', x: s.x, y: s.y, lamp: l.id };
    if (best.act === 'wait' && (u.ai === 'charge' || u.ai === 'snuff')) {
      const lamps = this.s.lamps.filter(l => l.lit && !l.fake), goals = u.ai === 'snuff' && lamps.length ? lamps : this.side(u.side === 'foe' ? 'ally' : 'foe').filter(t => this.noticed(u, t)), far = this.field(goals, u);
      const steps = stops.map(s => ({ ...s, d: far.get(at(s.x, s.y)) ?? Infinity })).sort((a, b) => a.d - b.d || a.cost - b.cost); if (steps.length && steps[0].d < Infinity) best = { ...best, x: steps[0].x, y: steps[0].y };
    }
    return { ...best, path: this.path(reach, best.x, best.y) };
  }
  field(goals, u) {      // walking distance from every tile to the nearest goal
    const d = new Map(goals.map(g => [at(g.x, g.y), 0])), rings = [goals.map(g => ({ x: g.x, y: g.y, c: 0 }))];
    for (let n = 0; n < rings.length; n++) for (const c of rings[n] || []) { if (d.get(at(c.x, c.y)) < c.c) continue; for (const [dx, dy] of DIRS) { const x = c.x + dx, y = c.y + dy; if (!this.open(x, y, u)) continue; const k = at(x, y), v = c.c + this.cost(x, y, u); if (!d.has(k) || d.get(k) > v) { d.set(k, v); (rings[v] ||= []).push({ x, y, c: v }); } } }
    return d;
  }
  wake() { this.side('foe').filter(u => u.ai === 'wait').forEach(u => { const far = Math.max(1, ...this.arms(u).map(w => w.max)); if (u.hp < u.max || this.side('ally').some(a => dist(a, u) <= u.move + far + 1)) u.ai = 'charge'; }); }

  /* ---- turns ---- */
  begin(phase) {      // returns whatever the new turn brings: a scene, arrivals, a toll, hearth healing
    this.s.phase = phase; this.side(phase).forEach(u => { u.done = false; });
    if (phase !== 'ally') {
      const us = this.side('ally'); us.forEach((a, i) => us.slice(i + 1).forEach(b => { if (dist(a, b) <= this.n('bond.range')) this.warm(a, b, this.n('bond.turn')); }));      // a turn spent side by side
      const g = this.s.lamps.find(l => this.ch.lamps[l.id].guard); if (g && !g.lit) this.s.lost = 'guard';
      const due = this.s.risers.filter(r => r.turn <= this.s.turn); this.s.risers = this.s.risers.filter(r => !due.includes(r)); return { risen: due.map(r => { const u = this.spawn(r); u.again = 1; u.hp = Math.max(1, Math.round(u.max * this.n('twin.back'))); return u; }) };
    }
    const wasHigh = this.high; this.s.turn += 1; this.s.flares = this.s.flares.map(f => ({ ...f, turns: f.turns - 1 })).filter(f => f.turns > 0);
    const out = { scene: null, units: [], toll: null, mended: [], tide: this.high === wasHigh ? null : this.high ? 'in' : 'out', soaked: [], unfolded: [] }, e = this.ch.events.find(o => o.turn === this.s.turn); if (e) { out.scene = e.scene; out.units = [...e.units.map(u => this.spawn(u)), ...e.echoes.map(o => this.reflect(o))]; }
    if (this.ch.dawn && this.s.turn >= this.ch.dawn) this.s.dawned = true;
    this.s.lamps.filter(l => l.fake && this.ch.lamps[l.id].wakes <= this.s.turn).forEach(l => out.unfolded.push(this.unfold(l)));
    if (this.high) this.s.units.filter(u => this.terrain(u.x, u.y).soaks && !this.base(u).swims && !this.base(u).flies && u.hp > 1).forEach(u => { const n = Math.min(this.n('tide.hurt'), u.hp - 1); u.hp -= n; out.soaked.push({ uid: u.uid, n }); });
    for (const o of this.side('ally').filter(u => this.perk(u, 'hearth'))) for (const a of this.friends(o).filter(u => u.hp < u.max)) { const n = Math.min(this.n('perk.hearth'), a.max - a.hp); a.hp += n; out.mended.push({ uid: a.uid, n }); }
    const b = this.boss(), lit = this.s.lamps.filter(l => l.lit && !l.fake); if (this.ch.toll && b && lit.length && this.s.turn % this.ch.toll === 0) { out.toll = lit.sort((p, q) => dist(p, b) - dist(q, b))[0]; out.toll.lit = false; }
    return out;
  }
  dawnIn() { return this.ch.dawn ? Math.max(0, this.ch.dawn - this.s.turn) : 0; }
  riseIn() { return this.s.risers.length ? Math.min(...this.s.risers.map(r => r.turn)) - this.s.turn + 1 : 0; }
  lost() { return this.s.mode === 'classic' ? [...(this.s.gone || []), ...this.s.fallen] : []; }      // who can no longer speak
  tollIn() { return this.ch.toll && this.boss() ? (this.ch.toll - this.s.turn % this.ch.toll) : 0; }
  result() {
    if (this.s.lost || this.s.fallen.some(id => this.rules.units[id].keeper)) return 'lose'; const won = { bell: this.s.rung, dawn: this.s.dawned, boss: this.s.bossDown, rescue: this.s.freed.length > 0 && this.s.freed.every(Boolean), escape: this.s.out.some(u => this.base(u).keeper) }[this.ch.win]; return won ? 'win' : null;
  }
  /* what goes on to the camp and the next chapter */
  carry() {
    const back = this.s.mode === 'gentle' ? this.s.downed : [], lost = this.s.mode === 'gentle' ? [] : this.s.downed.flatMap(u => u.items), order = Object.keys(this.rules.units);
    const roster = [...this.side('ally'), ...this.s.out, ...back].map(u => { const h = { ...u, hp: u.max, done: false }; ['x', 'y', 'ai'].forEach(k => delete h[k]); return h; }).sort((a, b) => order.indexOf(a.id) - order.indexOf(b.id));
    return { roster, coins: this.s.coins + (this.ch.reward || 0), stock: [...this.s.stock, ...lost, ...(this.ch.gift ? [this.fresh(this.ch.gift)] : [])], mode: this.s.mode, gone: this.lost(), seed: this.s.seed, bonds: this.s.bonds };
  }
}
/* A chapter's stock party, for starting a later chapter directly. */
export const readyParty = (rules, seeds, mode, done = 0) => {
  const P = new Party(rules); P.s = { seed: 1 };
  const roster = seeds.map(({ id, level, items, tier }, i) => { const u = P.recruit(id, null, i + 1); P.train(u, level); if (items) u.items = String(items).split(' ').map(x => P.fresh(x)); if (tier) { P.promote(u); u.hp = u.max; } return u; });
  return { roster, mode, stock: [], seed: 1, bonds: P.oldFriends(done) };
};
/* Saves from the first release hold a bare battle with no bags; give everyone their starting kit and carry on. */
export const upgradeSave = (raw, rules, chapters) => {
  if (!raw) return null; if (raw.v === SAVE_VERSION) { if (!chapters[raw.chapter]) return null; return fill(raw, rules, chapters[raw.chapter]); } if (!raw.units) return null;
  const P = new Party(rules), c = chapters[0]; raw.units.forEach(u => { u.tier = 0; u.items = String(P.base(u).items).split(' ').map(i => P.fresh(i)); const spot = c.units.find(o => o.id === u.id && o.drop); if (spot && u.side === 'foe') u.drop = spot.drop; });
  return fill({ v: SAVE_VERSION, chapter: 0, stage: 'map', s: { flares: [], risers: [], downed: [], coins: 0, stock: [], mode: 'gentle', chests: c.chests.map(() => false), visits: c.visits.map(() => false), ...raw } }, rules, c);
};
/* things later versions added. Friendships start from the chapters a party has already been through together */
const fill = (save, rules, ch) => {
  const old = () => new Party(rules).oldFriends(save.chapter); if (save.party && save.party.roster) save.party.bonds ||= old();
  if (save.s) { const s = save.s; s.risers ||= []; s.freed ||= ch.captives.map(() => false); s.out ||= []; s.bonds ||= old(); s.near ||= {}; s.said ||= []; } return save;
};
