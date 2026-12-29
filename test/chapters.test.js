/* Every chapter must be sound: nothing buried in a wall, everything within walking distance, every name real. */
import test from 'node:test'; import assert from 'node:assert/strict';
import { Game, at, dist, readyParty } from '../web/js/rules.js';
import { rules, chapters, music, uiKeys, ui } from './load.js';
const ids = tag => new Set(Array.from(ui.getElementsByTagName(tag)).map(e => e.getAttribute('id'))), themes = Object.fromEntries(Array.from(ui.getElementsByTagName('theme')).map(e => [e.getAttribute('id'), e]));
for (const [n, ch] of chapters.entries()) {
  const party = ch.ready.length ? { ...readyParty(rules, ch.ready, 'gentle'), coins: 0 } : null, g = new Game(rules, ch, null, 1, party), home = g.side('ally')[0];
  const walk = g.field([home]), low = [...walk.keys()], near = (x, y) => [[1, 0], [0, 1], [-1, 0], [0, -1]].some(([a, b]) => walk.has(at(x + a, y + b)));
  test(`chapter ${n + 1}: the map holds together`, () => {
    assert.equal(ch.id, n + 1); assert.ok(ch.rows.every(r => r.length === ch.rows[0].length), 'rows differ in length'); ch.rows.forEach(r => [...r].forEach(c => assert.ok(rules.terrain[c], `unknown tile ${c}`))); assert.ok(low.length > 60);
    const used = new Map(), claim = (x, y, what) => { const k = at(x, y); assert.ok(x >= 0 && y >= 0 && x < g.w && y < g.h, `${what} off the map at ${k}`); assert.ok(!used.has(k), `${what} and ${used.get(k)} share ${k}`); used.set(k, what); };
    ch.props.forEach(p => (p.flat ? [] : p.solid).forEach(([x, y]) => claim(x, y, p.id))); ch.lamps.forEach(l => { claim(l.x, l.y, 'lamp'); if (l.lit !== 1 || l.guard) assert.ok(near(l.x, l.y), `lamp out of reach at ${at(l.x, l.y)}`); });
    ch.chests.forEach(c => { claim(c.x, c.y, 'chest'); assert.ok(near(c.x, c.y), `chest out of reach at ${at(c.x, c.y)}`); assert.ok(rules.terrain[ch.rows[c.y][c.x]].cost > 0, `chest in a wall at ${at(c.x, c.y)}`); if (c.item) assert.ok(rules.items[c.item], c.item); });
    ch.captives.forEach(c => { claim(c.x, c.y, 'captive'); assert.ok(near(c.x, c.y), `net out of reach at ${at(c.x, c.y)}`); assert.ok(rules.terrain[ch.rows[c.y][c.x]].cost > 0); if (c.grip) assert.ok(ch.units.some(u => u.id === c.grip)); }); ch.exits.forEach(([x, y]) => assert.ok(walk.has(at(x, y)), `exit out of reach at ${at(x, y)}`));
    ch.visits.forEach(v => { assert.ok(walk.has(at(v.x, v.y)), `door out of reach at ${at(v.x, v.y)}`); assert.ok(!ch.lamps.some(l => l.x === v.x && l.y === v.y)); assert.ok(rules.items[v.item]); assert.ok(ch.scenes[v.scene]); });
    ch.decor.forEach(d => { assert.ok(themes[ch.theme].getAttribute('decorOrder').split(' ').includes(d.id), `decor ${d.id}`); d.at.forEach(([x, y]) => { assert.ok(!used.has(at(x, y)), `${d.id} under ${used.get(at(x, y))} at ${at(x, y)}`); assert.ok(rules.terrain[ch.rows[y][x]].layer !== 'wall', `${d.id} on odd ground at ${at(x, y)}`); }); });
  });
  test(`chapter ${n + 1}: everyone starts somewhere sensible`, () => {
    const spots = new Set(), all = [...ch.units, ...ch.echoes.map(e => ({ ...e, id: `echo-${e.of}` })), ...ch.events.flatMap(e => [...e.units, ...(e.echoes || []).map(o => ({ ...o, id: `echo-${o.of}` }))])];
    all.forEach(u => { assert.ok(rules.units[u.id], u.id); const probe = { ...u, uid: -1 }; assert.ok(g.open(u.x, u.y, probe), `${u.id} is stuck at ${at(u.x, u.y)}`); assert.ok(walk.has(at(u.x, u.y)) || rules.units[u.id].swims || rules.units[u.id].flies || ch.tide, `${u.id} can't be reached at ${at(u.x, u.y)}`); if (u.drop) assert.ok(rules.items[u.drop], u.drop); if (u.level) assert.ok(u.level >= rules.units[u.id].level, `${u.id} is set to level ${u.level}, below its own ${rules.units[u.id].level}`); });
    [...ch.units, ...ch.echoes].forEach(u => { assert.ok(!spots.has(at(u.x, u.y)), `two units at ${at(u.x, u.y)}`); spots.add(at(u.x, u.y)); }); if (n) { assert.ok(ch.deploy.length >= ch.ready.length); ch.deploy.forEach(([x, y]) => { assert.ok(g.open(x, y), `deploy ${at(x, y)}`); assert.ok(walk.has(at(x, y))); assert.ok(!spots.has(at(x, y))); }); }
    ch.ready.forEach(r => { r.items.split(' ').forEach(i => assert.ok(rules.items[i], i)); const u = party.roster.find(o => o.id === r.id); assert.ok(g.weapon(u) || g.staves(u).length, `${r.id} starts with nothing to use`); assert.ok(u.items.length <= g.n('bag.size')); }); ch.shop.forEach(i => assert.ok(rules.items[i] && rules.items[i].price, i));
  });
  test(`chapter ${n + 1}: story, music and goals exist`, () => {
    ['intro', 'win', 'lose'].forEach(s => assert.ok(ch.scenes[s]?.length, s)); if (ch.win !== 'bell' && ch.units.concat(ch.events.flatMap(e => e.units)).some(u => rules.units[u.id].boss)) assert.ok(ch.scenes.boss); ch.events.forEach(e => { if (e.scene) assert.ok(ch.scenes[e.scene], e.scene); }); Object.values(ch.scenes).flat().forEach(l => assert.ok(l.who === 'nib' || rules.units[l.who], l.who));
    assert.ok(themes[ch.theme], `theme ${ch.theme}`); assert.ok(music.tracks[ch.music], ch.music); if (ch.musicNight) assert.ok(music.tracks[ch.musicNight]); assert.ok(ch.goal && ch.lose); assert.ok({ bell: ch.bell.length, dawn: ch.dawn, boss: 1, rescue: ch.captives.length, escape: ch.exits.length }[ch.win]); if (ch.captives.some(c => c.grip)) assert.ok(ch.goalLate);
    for (const k of Object.keys(ch.scenes)) { const [kind, a, b] = k.split('.'); if (kind === 'meet') { assert.ok(rules.units[a].boss, k); assert.equal(rules.units[b].side, 'ally', k); } if (kind === 'half') assert.ok(rules.units[a].boss, k); if (kind === 'freed') assert.ok(Number(a) < ch.captives.length, k); }
    ch.lamps.forEach(l => { if (l.fake) assert.ok(rules.units[l.fake] && l.lit); });
  });
}
test('no stranded land: the tide never cuts a hero off for good', () => { chapters.filter(c => c.tide).forEach(c => { const g = new Game(rules, c, null, 1, { ...readyParty(rules, c.ready, 'gentle'), coins: 0 }), low = g.field([g.side('ally')[0]]); g.s.turn = c.tide + 1; assert.ok(g.high); const high = g.field([g.side('ally')[0]]); assert.equal(low.size, high.size); }); });
test('every bar of music adds up and every sound has a home', () => {
  for (const t of Object.values(music.tracks)) for (const p of t.parts) { assert.ok(music.insts[p.inst] || p.inst === 'drums', p.inst); if (!t.once) assert.equal(p.beats % t.bar, 0, `${t.id}: ${p.inst} lasts ${p.beats} beats, which is not whole bars`); assert.equal((t.beats / p.beats) % 1, 0, `${t.id}: ${p.inst} loops out of step`); p.notes.filter(o => o.drum).forEach(o => assert.ok(music.insts[o.drum], o.drum)); }
  const have = ids('sfx'); Object.values(rules.units).forEach(u => { if (u.cry) assert.ok(have.has(u.cry), u.cry); }); assert.ok(uiKeys.chapters);
});
test('people talk at the start, the end and in every camp between chapters', () => chapters.forEach((c, i) => ['intro', 'win', 'lose', i < chapters.length - 1 ? 'camp' : 'epilogue'].forEach(k => assert.ok((c.scenes[k] || []).length, `chapter ${c.id} has no ${k} scene`))));
