/* reads the game's own code and data, and checks that every name they mention is really there */
import test from 'node:test'; import assert from 'node:assert/strict'; import { readFileSync, readdirSync, existsSync } from 'node:fs'; import { ui, uiKeys, chapters, rules, anims, music } from './load.js';
const here = f => new URL(`../${f}`, import.meta.url), code = readdirSync(here('web/js')).filter(f => f.endsWith('.js')).map(f => [f, readFileSync(here(`web/js/${f}`), 'utf8')]);
const ids = (tag, at = 'id') => new Set(Array.from(ui.getElementsByTagName(tag)).map(e => e.getAttribute(at))), texts = ids('text', 'name'), sprites = ids('sprite'), icons = new Set(ui.getElementsByTagName('icons')[0].getAttribute('order').split(' ')), sfx = ids('sfx');
/* every whole quoted name inside a call such as T(high ? 'tide.out' : 'tide.in'), but not what it is compared with */
const named = fn => code.flatMap(([f, s]) => [...s.matchAll(new RegExp(`(?<![\\w.$])${fn}\\(((?:[^()]|\\([^()]*\\))*)`, 'g'))].flatMap(m => { const a = m[1].split(', {')[0].replace(/[!=]==? '[^']*'/g, '').replace(/\([^()]*\)/g, ''); return [...a.matchAll(/(?<![\w`])'([a-z][\w.]*)'/g)].map(q => [q[1], `${f}: ${fn}(${m[1].slice(0, 60)}`]); }));
const all = (fn, set, more = 20) => { const got = named(fn); assert.ok(got.length >= more, `${fn} calls found: ${got.length}`); assert.deepEqual(got.filter(([n]) => !set.has(n)).map(g => g.join(' in ')), []); };
test('every text the code asks for is written', () => all('T', texts, 60));
test('every clock above the map has its text', () => { const s = code.find(([f]) => f === 'ui.js')[1], c = s.match(/clocks = (\[\[.*?\]\])\.filter/); assert.ok(c); const n = [...c[1].matchAll(/'([a-z]+\.[a-z]+)'/g)].map(m => m[1]); assert.ok(n.length >= 6); n.forEach(k => assert.ok(texts.has(k), k)); });
test('every value the code asks for is a key', () => { const keys = new Set(Object.keys({ ...uiKeys })); all('N', keys, 60); });
test('every sound and icon the code asks for is there', () => { all('play', sfx, 5); all('icon', icons, 5); [...Object.values(rules.items)].forEach(i => assert.ok(icons.has(i.icon), i.icon)); });
test('every chapter has its tiles, backdrop, scenery, lamps and music', () => {
  const themes = Object.fromEntries(Array.from(ui.getElementsByTagName('theme')).map(t => [t.getAttribute('id'), t])), png = f => assert.ok(existsSync(here(`web/assets/${f}.png`)), `${f}.png`), stands = p => { assert.ok(sprites.has(p), `where ${p} stands`); png(p); };
  chapters.forEach(c => { const t = themes[c.theme]; assert.ok(t, c.theme); png(t.getAttribute('tiles')); png(t.getAttribute('bg')); c.props.forEach(p => stands(p.id)); [t.getAttribute('lamp'), ...c.lamps.map(l => l.sprite).filter(Boolean)].forEach(l => { stands(l); stands(`${l}_off`); }); [c.music, c.musicNight].filter(Boolean).forEach(m => assert.ok(music.tracks[m], m)); });
});
test('every speaker has a face, and every fighter a picture file', () => {
  chapters.forEach(c => Object.values(c.scenes).flat().forEach(l => { const w = l.who || l.speaker; if (w && w !== 'narrator') assert.ok(existsSync(here(`web/assets/${w}_portrait.png`)) || rules.units[w] || texts.has(`who.${w}`), w); }));
  Object.entries(anims).forEach(([id, a]) => assert.ok(existsSync(here(`web/assets/${a.sheet || id}.png`)), `${id}.png`));
});
