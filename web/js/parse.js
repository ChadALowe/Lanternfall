/* XML to plain objects. Uses only the DOM calls that browsers and the Node test parser share. */
const list = (doc, tag) => Array.from(doc.getElementsByTagName(tag));
const attrs = el => Object.fromEntries(Array.from(el.attributes).map(a => [a.name, a.value.trim() !== '' && !Number.isNaN(Number(a.value)) ? Number(a.value) : a.value]));
export const points = s => String(s || '').split(' ').filter(Boolean).map(p => p.split(',').map(Number));
export const keysOf = doc => Object.fromEntries(list(doc, 'key').map(k => [k.getAttribute('name'), k.getAttribute('value')]));
export const textsOf = doc => Object.fromEntries(list(doc, 'text').map(k => [k.getAttribute('name'), k.textContent]));
const byId = (doc, tag) => Object.fromEntries(list(doc, tag).map(e => [e.getAttribute('id'), attrs(e)]));

/* every hero has an echo: the same shape, on the wrong side */
const echoes = (units, seed) => Object.fromEntries(Object.values(units).filter(u => u.side === 'ally').map(u => [`echo-${u.id}`, { ...u, ...seed, id: `echo-${u.id}`, of: u.id, name: seed.name.replace('{name}', u.name), side: 'foe', keeper: 0, growth: u.growth.map(() => 0) }]));
export const parseRules = doc => { const r = readRules(doc), seed = list(doc, 'echo').map(attrs)[0]; if (seed) Object.assign(r.units, echoes(r.units, seed)); return r; };
const readRules = doc => ({
  keys: keysOf(doc), terrain: byId(doc, 'terrain'), perks: byId(doc, 'perk'),
  items: { ...Object.fromEntries(Object.entries(byId(doc, 'weapon')).map(([k, w]) => [k, { ...w, kind: 'weapon' }])), ...byId(doc, 'item') },
  promotions: Object.fromEntries(list(doc, 'promotion').map(attrs).map(p => [p.unit, p])),
  units: Object.fromEntries(Object.entries(byId(doc, 'unit')).map(([k, u]) => [k, { ...u, growth: String(u.growth).split(' ').map(Number) }])),
  beats: list(doc, 'beats').map(attrs),
});
/* friendships join the other rules: ranks, and pairs that can be looked up from either side */
export const withBonds = (rules, doc) => { const lines = t => Array.from(t.childNodes).filter(n => n.nodeName === 'line').map(l => ({ who: l.getAttribute('who'), text: l.textContent })); Object.assign(rules.keys, keysOf(doc)); rules.ranks = list(doc, 'rank').map(attrs); rules.pairs = list(doc, 'pair').map(p => ({ ...attrs(p), id: `${p.getAttribute('a')}-${p.getAttribute('b')}`, talks: list(p, 'talk').map(lines) })); rules.pairOf = Object.fromEntries(rules.pairs.flatMap(p => [[`${p.a}-${p.b}`, p], [`${p.b}-${p.a}`, p]])); return rules; };
export const parseChapter = doc => {
  const root = doc.documentElement, kids = tag => Array.from(root.childNodes).filter(n => n.nodeName === tag);
  const props = list(doc, 'prop').flatMap(p => { const a = attrs(p); return a.at ? points(p.getAttribute('at')).map(([x, y]) => ({ id: a.id, x, y, solid: [[x, y]] })) : [{ ...a, solid: points(p.getAttribute('solid')) }]; });
  return {
    ...attrs(root), rows: list(doc, 'row').map(r => r.textContent), props, chests: list(doc, 'chest').map(attrs), visits: list(doc, 'visit').map(attrs), bell: points(root.getAttribute('bell')), exits: points(root.getAttribute('exits')), captives: list(doc, 'captive').map(attrs), deploy: list(doc, 'deploy').flatMap(d => points(d.getAttribute('at'))), shop: list(doc, 'shop').flatMap(d => d.getAttribute('items').split(' ')), ready: list(doc, 'ready').map(attrs), lamps: list(doc, 'lamp').map(attrs),
    decor: list(doc, 'decor').map(d => ({ id: d.getAttribute('id'), at: points(d.getAttribute('at')) })), units: kids('unit').map(attrs), echoes: kids('echo').map(attrs),
    events: list(doc, 'event').map(e => ({ ...attrs(e), ...Object.fromEntries([['units', 'unit'], ['echoes', 'echo']].map(([k, tag]) => [k, Array.from(e.childNodes).filter(n => n.nodeName === tag).map(attrs)])) })),
    lessons: list(doc, 'lesson').map(attrs), scenes: Object.fromEntries(list(doc, 'scene').map(s => [s.getAttribute('id'), Array.from(s.childNodes).filter(n => n.nodeName === 'line').map(l => ({ who: l.getAttribute('who'), text: l.textContent }))])),
  };
};
export const parseAnims = (...docs) => {
  const raw = Object.fromEntries(docs.flatMap(d => list(d, 'anim')).map(a => [a.getAttribute('id'), a])), views = Object.assign({}, ...docs.map(d => byId(d, 'view')));
  const frames = a => { const own = Array.from(a.childNodes).filter(n => n.nodeName === 'f').map(attrs); return own.length ? own : frames(raw[a.getAttribute('like')]); };
  return Object.fromEntries(Object.entries(raw).map(([id, a]) => {
    const v = views[a.getAttribute('view')], turn = a.getAttribute('mirror') ? -1 : 1, f = frames(a).map(o => ({ ms: o.ms, dx: (o.dx || 0) * turn, hit: Boolean(o.hit) }));
    return [id, { id, figure: a.getAttribute('figure'), view: a.getAttribute('view'), rows: String(a.getAttribute('turns') || '0').split(' ').length, frames: f, w: v.w, h: v.h, ox: v.originX, oy: v.groundY, total: f.reduce((s, o) => s + o.ms, 0) }];
  }));
};

/* Music: each part becomes a list of notes timed in beats. */
const SEMI = { c: 0, d: 2, e: 4, f: 5, g: 7, a: 9, b: 11 }, OCTAVE = 12, A4 = 57;
export const pitchOf = n => { const m = /^([a-g])(s?)(\d)$/.exec(n); if (!m) throw new Error(`Bad note ${n}`); return Number(m[2 + 1]) * OCTAVE + SEMI[m[1]] + (m[2] ? 1 : 0) - A4; };      // semitones above A4
export const parseMusic = doc => ({
  keys: keysOf(doc), insts: byId(doc, 'inst'),
  tracks: Object.fromEntries(list(doc, 'track').map(t => {
    const parts = list(t, 'part').map(p => {
      const { inst, div, gain } = attrs(p), pats = Object.fromEntries(list(p, 'pat').map(q => [q.getAttribute('id'), q.textContent.replace(/\|/g, ' ').split(/\s+/).filter(Boolean)])), steps = p.getAttribute('order').split(' ').flatMap(o => pats[o]), notes = []; let on = null;
      steps.forEach((s, i) => { if (s === '.') { if (on) on.len += 1 / div; return; } on = null; if (s === '-') return; on = { at: i / div, len: 1 / div, ...(inst === 'drums' ? { drum: s } : { pitch: s.split('+').map(pitchOf) }) }; notes.push(on); });
      return { inst, gain: gain || 1, notes, beats: steps.length / div };
    }); return [t.getAttribute('id'), { ...attrs(t), parts, beats: Math.max(...parts.map(p => p.beats)) }];
  })),
});
