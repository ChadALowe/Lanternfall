import test from 'node:test';
import assert from 'node:assert/strict';
import { Game, Party, at, dist, readyParty, upgradeSave } from '../web/js/rules.js';
import { rules, chapter, chapters, anims } from './load.js';
const fresh = (seed = 7) => new Game(rules, chapter, null, seed), chapel = (seed = 7) => new Game(rules, chapters[1], null, seed, { ...readyParty(rules, chapters[1].ready, 'gentle'), coins: 0 }), beside = (a, b) => { [b.x, b.y] = [a.x + 1, a.y]; }, who = (g, id) => g.s.units.find(u => u.id === id);

test('every unit starts on open ground and the boss can be reached', () => {
  const g = fresh(); g.s.units.forEach(u => assert.ok(g.open(u.x, u.y), `${u.id} at ${u.x},${u.y}`));
  chapter.events.forEach(e => e.units.forEach(u => assert.ok(g.open(u.x, u.y), `event ${u.id} at ${u.x},${u.y}`)));
  const f = g.field([who(g, 'warden')]); ['wren', 'bramwell', 'isk', 'oda'].forEach(id => assert.ok(f.has(at(who(g, id).x, who(g, id).y)))); assert.ok(f.has('18,2')); assert.ok(f.has('8,15'));
});
test('every lamp can be stood next to', () => { const g = fresh(), f = g.field([who(g, 'wren')]); g.s.lamps.forEach(l => assert.ok([[1, 0], [-1, 0], [0, 1], [0, -1]].some(([x, y]) => f.has(at(l.x + x, l.y + y))), `lamp ${l.x},${l.y}`)); });
test('movement respects cost, water and foes', () => {
  const g = fresh(), w = who(g, 'wren'), r = g.reach(w); assert.ok([...r.values()].every(t => t.cost <= w.move)); assert.ok(![...r.values()].some(t => g.terrain(t.x, t.y).id === 'w'));
  const foe = who(g, 'dripling'); [foe.x, foe.y] = [w.x + 1, w.y + 1]; assert.ok(!g.reach(w).has(at(foe.x, foe.y))); assert.ok(!g.stops(w).some(t => t.x === who(g, 'bramwell').x && t.y === who(g, 'bramwell').y));
});
test('weapon triangle, follow-up and counter range', () => {
  const g = fresh(), wren = who(g, 'wren'), hulk = who(g, 'hulk'), isk = who(g, 'isk'); const w = u => g.weapon(u); assert.equal(g.edge(w(wren), w(hulk)), 1); assert.equal(g.edge(w(hulk), w(wren)), -1); assert.equal(g.edge(w(isk), w(hulk)), 0); assert.equal(g.edge(null, w(hulk)), 0);
  [hulk.x, hulk.y] = [wren.x, wren.y - 1]; const f = g.forecast(wren, hulk); assert.equal(f.a.times, 2); assert.ok(f.d); [isk.x, isk.y] = [hulk.x + 2, hulk.y]; assert.equal(g.forecast(isk, hulk).d, null);
});
test('lantern light helps allies only', () => {
  const g = fresh(), b = who(g, 'bramwell'), d = who(g, 'dripling'); [d.x, d.y] = [b.x, b.y + 1]; d.speed = 14; d.power = 9; const warm = g.forecast(b, d); g.s.lamps.forEach(l => { l.lit = false; }); [who(g, 'wren').x, who(g, 'wren').y] = [0, 7]; const cold = g.forecast(b, d);
  assert.equal(warm.a.hit - cold.a.hit, Number(rules.keys['light.hit'])); assert.equal(cold.d.damage - warm.d.damage, Number(rules.keys['light.defense']));
});
test('forecast matches what happens over many fights', () => {
  let hits = 0, swings = 0, want = 0; for (let i = 0; i < 4000; i++) { const g = fresh(i * 977 + 1), a = who(g, 'snuffer'), b = who(g, 'bramwell'); [a.x, a.y] = [b.x, b.y + 1]; b.max = b.hp = 999; a.max = a.hp = 999; want = g.forecast(a, b).a.hit; g.fight(a, b).strikes.filter(s => s.by === a.uid).forEach(s => { swings++; hits += s.hit; }); }
  assert.ok(Math.abs(hits / swings * 100 - want) < 2.5, `${hits / swings * 100} vs ${want}`);
});
test('night hides foes in the dark, and walking into one is an ambush', () => {
  const g = fresh(), d = who(g, 'warden'); assert.ok(g.seen(d)); g.s.turn = 3; assert.ok(!g.seen(d)); const w = who(g, 'wren'), o = who(g, 'dripling'); g.s.lamps.forEach(l => { l.lit = false; }); assert.ok(g.lit(w.x, w.y));
  [o.x, o.y] = [w.x, w.y + 4]; const r = g.walk(w, [[w.x, w.y + 2], [w.x, w.y + 3], [w.x, w.y + 4]]); assert.ok(r.ambush);
});
test('levels carry over spare experience and always raise something', () => { const g = fresh(), w = who(g, 'wren'); w.xp = 90; const r = g.gain(w, 25); assert.equal(w.level, 2); assert.equal(w.xp, 15); assert.ok(r.up.some(Boolean)); });
test('healing never passes the maximum', () => { const g = fresh(), o = who(g, 'oda'), b = who(g, 'bramwell'); beside(b, o); b.hp = b.max - 3; assert.equal(g.heal(o, b).amount, 3); assert.equal(b.hp, b.max); });
test('a saved game continues exactly', () => { const a = fresh(3), b = new Game(rules, chapter, JSON.parse(JSON.stringify(a.s))); for (const g of [a, b]) { const x = who(g, 'wren'), y = who(g, 'dripling'); [y.x, y.y] = [x.x, x.y + 1]; } assert.deepEqual(a.fight(who(a, 'wren'), who(a, 'dripling')).strikes, b.fight(who(b, 'wren'), who(b, 'dripling')).strikes); });
test('reinforcements arrive on time', () => { const g = fresh(); g.begin('foe'); assert.equal(g.begin('ally').scene, null); g.begin('foe'); const e = g.begin('ally'); assert.equal(e.scene, 'night'); assert.equal(e.units[0].id, 'corvin'); });
test('every fighter has the sprites the game will ask for', () => { const looks = [...Object.values(rules.units).map(u => [u.of || u.id, u]), ...Object.values(rules.promotions).map(p => [p.look, rules.units[p.unit]])]; looks.forEach(([look, u]) => { const arm = String(u.items).split(' ').some(i => rules.items[i].kind === 'weapon' && !rules.items[i].heals); ['map_idle', 'map_walk', 'battle_idle', 'battle_hurt', ...(arm ? ['battle_attack'] : [])].forEach(k => assert.ok(anims[`${look}_${k}`], `${look}_${k}`)); if (arm) assert.ok(anims[`${look}_battle_attack`].frames.some(f => f.hit)); }); });
test('a landed blow costs one use, a miss with a blade costs none, a thrown weapon always wears', () => {
  for (let i = 0; i < 300; i++) for (const far of [false, true]) { const g = fresh(i * 31 + 1), b = who(g, 'bramwell'), d = who(g, 'dripling'); d.hp = d.max = 999; b.hp = b.max = 999; [d.x, d.y] = [b.x + (far ? 2 : 1), b.y]; const id = far ? 'marsh-dart' : 'hook-spear', full = rules.items[id].uses, r = g.fight(b, d), mine = r.strikes.filter(s => s.by === b.uid); assert.equal(b.items.find(t => t.id === id).uses, full - (far ? mine.length : mine.filter(s => s.hit).length)); }
});
test('a weapon breaks at zero, leaves the bag, ends the attack and the next one comes to hand', () => {
  const g = fresh(), b = who(g, 'bramwell'), d = who(g, 'dripling'); beside(b, d); d.hp = d.max = 999; d.speed = 0; b.speed = 30; b.skill = 90; b.items[0].uses = 1; const r = g.fight(b, d); assert.equal(r.forecast.a.times, 2); assert.equal(r.strikes.filter(s => s.by === b.uid).length, 1); assert.equal(r.strikes[0].broke, 'Lamp spear'); assert.equal(g.weapon(b).id, 'marsh-dart'); assert.equal(b.items.length, 1);
});
test('someone with nothing to fight with can be hit but cannot strike', () => { const g = fresh(), w = who(g, 'wren'), d = who(g, 'dripling'); beside(w, d); w.items = []; assert.equal(g.weapon(w), null); assert.equal(g.targets(w).length, 0); assert.equal(g.forecast(d, w).d, null); assert.ok(g.fight(d, w).strikes.every(s => s.by === d.uid)); assert.equal(g.threat(w).size, 0); });
test('staves wear out too', () => { const g = fresh(), o = who(g, 'oda'), b = who(g, 'bramwell'); beside(o, b); b.hp = 5; o.items[0].uses = 1; assert.equal(g.heal(o, b).broke, 'Salve kettle'); b.hp = 5; assert.equal(g.patients(o).length, 0); });
test('bane doubles might, songs pass half of armour, and only Wren can hold the brand', () => {
  const g = chapel(), c = who(g, 'corvin'), x = who(g, 'sexton'), s = who(g, 'chorister'), b = who(g, 'bramwell'); beside(c, x); c.items = [g.fresh('felling-axe'), g.fresh('bell-maul')]; const [axe, maul] = g.arms(c).map(w => g.forecast(c, x, c, w).a.damage); assert.equal(maul - axe, rules.items['bell-maul'].might * 2 - rules.items['felling-axe'].might);
  [s.x, s.y] = [b.x, b.y - 2]; g.s.lamps.forEach(l => { l.lit = false; }); [who(g, 'wren').x, who(g, 'wren').y] = [4, 5]; assert.equal(g.forecast(s, b).a.damage, s.power + rules.items.dirge.might - Math.floor(b.defense / 2)); assert.ok(g.can(who(g, 'wren'), g.def('ember-brand'))); assert.ok(!g.can(c, g.def('ember-brand')));
});
test('promotion needs the level and a wick, uses it up, and grants the class', () => {
  const g = chapel(), w = who(g, 'wren'); w.items.push(g.fresh('kindled-wick')); const i = w.items.length - 1; w.level = 3; assert.equal(g.usable(w, i), 'use.level'); w.level = 4; assert.equal(g.usable(w, i), 'ok'); const before = { ...w }, r = g.useItem(w, i), p = rules.promotions.wren; assert.equal(r.to, 'wren2'); assert.equal(g.role(w), 'Lightbearer'); assert.equal(w.power, before.power + p.power); assert.equal(w.max, before.max + p.hp); assert.equal(w.move, before.move + 1); assert.ok(!w.items.some(t => t.id === 'kindled-wick')); w.items.push(g.fresh('kindled-wick')); assert.equal(g.usable(w, w.items.length - 1), 'use.promoted');
});
test('each perk does what it says', () => {
  const g = chapel(), u = id => who(g, id), far = () => Math.max(...g.lights().filter(l => l.uid).map(l => l.r)), r0 = far(); g.promote(u('wren')); assert.equal(far() - r0, Number(rules.keys['perk.flame'])); const isk = u('isk'), hi = g.span(isk, g.weapon(isk))[1]; g.promote(isk); assert.equal(g.span(isk, g.weapon(isk))[1], hi + 1);
  const x = u('sexton'), o = u('oda'), b = u('bramwell'), c = u('corvin'); [o.x, o.y] = [4, 9]; [b.x, b.y] = [5, 9]; [x.x, x.y] = [3, 9]; const d0 = g.forecast(x, o).a.damage; g.promote(b); assert.equal(d0 - g.forecast(x, o).a.damage, Number(rules.keys['perk.shelter'])); [c.x, c.y] = [2, 9]; const k = g.forecast(c, x).a.damage, pw = c.power; g.promote(c); assert.equal(g.forecast(c, x).a.damage - k - (c.power - pw), Number(rules.keys['perk.breaker'])); g.promote(o); b.hp = 10; g.begin('foe'); const e = g.begin('ally'); assert.equal(b.hp, 10 + Number(rules.keys['perk.hearth'])); assert.ok(e.mended.some(m => m.uid === b.uid));
});
test('loot goes to the killer, or the wagon when the bag is full', () => { for (const full of [false, true]) { const g = chapel(), c = who(g, 'corvin'), f = g.s.units.find(u => u.drop && u.id === 'wickshot'); beside(c, f); f.hp = 1; f.speed = -90; c.skill = 90; while (full && !g.full(c)) c.items.push(g.fresh('honey-salve')); const n = c.items.length, r = g.fight(c, f); assert.equal(r.loot.item, 'honey-salve'); assert.equal(r.loot.packed, full); assert.equal(c.items.length, full ? n : n + 1); assert.equal(g.s.stock.length, full ? 1 : 0); } });
test('chapter 2: everything that matters can be reached', () => {
  const g = chapel(), f = g.field([who(g, 'wren')]), near = p => [[1, 0], [-1, 0], [0, 1], [0, -1]].some(([x, y]) => f.has(at(p.x + x, p.y + y))); g.s.units.forEach(u => assert.ok(g.open(u.x, u.y) && f.has(at(u.x, u.y)), `${u.id} at ${u.x},${u.y}`)); g.s.lamps.forEach(l => assert.ok(near(l), `brazier ${l.x},${l.y}`)); g.ch.chests.forEach(c => assert.ok(near(c), `chest ${c.x},${c.y}`)); g.ch.bell.forEach(([x, y]) => assert.ok(f.has(at(x, y)))); g.ch.events.forEach(e => e.units.forEach(u => assert.ok(f.has(at(u.x, u.y)), `event ${u.id}`))); assert.equal(new Set(g.s.units.map(u => at(u.x, u.y))).size, g.s.units.length);
  const c1 = fresh(), f1 = c1.field([who(c1, 'wren')]); chapter.chests.forEach(c => assert.ok([[1, 0], [-1, 0], [0, 1], [0, -1]].some(([x, y]) => f1.has(at(c.x + x, c.y + y))))); chapter.visits.forEach(v => assert.ok(f1.has(at(v.x, v.y))));
});
test('the bell tolls on time, stops with its ringer, and only Wren can silence it', () => {
  const g = chapel(); g.s.lamps.forEach(l => { l.lit = true; }); const tolls = []; for (let i = 0; i < 8; i++) { const due = g.tollIn(); g.begin('foe'); const e = g.begin('ally'); if (e.toll) { tolls.push(g.s.turn); assert.equal(due, 1); assert.ok(!e.toll.lit); } } assert.deepEqual(tolls, [4, 8]); assert.equal(g.result(), null); g.remove(g.boss()); assert.equal(g.tollIn(), 0); assert.equal(g.result(), null);
  const w = who(g, 'wren'), c = who(g, 'corvin'); [c.x, c.y] = [10, 3]; assert.ok(!g.canRing(c)); [w.x, w.y] = [11, 3]; assert.ok(g.canRing(w)); g.s.rung = true; assert.equal(g.result(), 'win');
});
test('the party carries on: gentle brings the fallen back, classic does not but keeps their things', () => { for (const mode of ['gentle', 'classic']) { const g = fresh(); g.s.mode = mode; who(g, 'bramwell').hp = 3; g.remove(who(g, 'isk')); const p = g.carry(); assert.equal(p.roster.some(u => u.id === 'isk'), mode === 'gentle'); assert.equal(p.stock.length, mode === 'gentle' ? 0 : 1); assert.ok(p.roster.every(u => u.hp === u.max)); const n = new Game(rules, chapters[1], null, 5, p); assert.equal(n.side('ally').length, p.roster.length); assert.equal(n.s.coins, Number(chapter.reward)); } });
test('a save from the first release still opens, with bags added', () => {
  const g = fresh(3), old = JSON.parse(JSON.stringify(g.s)); ['flares', 'downed', 'coins', 'stock', 'mode', 'chests', 'visits'].forEach(k => delete old[k]); old.units.forEach(u => { delete u.items; delete u.tier; delete u.drop; }); old.turn = 5; const s = upgradeSave(old, rules, chapters); assert.equal(s.v, 2); assert.equal(s.stage, 'map'); const n = new Game(rules, chapters[0], s.s); assert.equal(n.s.turn, 5); assert.equal(n.weapon(who(n, 'wren')).id, 'wick-knife'); assert.equal(who(n, 'warden').drop, 'kindled-wick'); n.begin('foe'); n.wake(); n.side('foe').forEach(f => n.plan(f)); assert.ok(n.begin('ally')); assert.equal(upgradeSave(null, rules, chapters), null); assert.equal(upgradeSave(s, rules, chapters), s);
});
test('worn goods sell for less', () => { const P = new Party(rules), it = P.fresh('hook-spear'), whole = P.price(it); it.uses /= 2; assert.equal(P.price(it), Math.round(whole / 2)); });
test('every item and icon named anywhere exists', () => { const ids = [...chapters.flatMap(c => [...c.shop, ...c.chests.map(x => x.item), ...c.visits.map(v => v.item), ...c.units.map(u => u.drop)]), ...Object.values(rules.units).flatMap(u => String(u.items).split(' '))].filter(Boolean); ids.forEach(i => assert.ok(rules.items[i], i)); });
