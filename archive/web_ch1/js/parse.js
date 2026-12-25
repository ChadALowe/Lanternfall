/* XML to plain objects. Uses only the DOM calls that browsers and the Node test parser share. */
const list = (doc, tag) => Array.from(doc.getElementsByTagName(tag));
const attrs = el => Object.fromEntries(Array.from(el.attributes).map(a => [a.name, a.value.trim() !== '' && !Number.isNaN(Number(a.value)) ? Number(a.value) : a.value]));
export const points = s => String(s || '').split(' ').filter(Boolean).map(p => p.split(',').map(Number));
export const keysOf = doc => Object.fromEntries(list(doc, 'key').map(k => [k.getAttribute('name'), k.getAttribute('value')]));
export const textsOf = doc => Object.fromEntries(list(doc, 'text').map(k => [k.getAttribute('name'), k.textContent]));
const byId = (doc, tag) => Object.fromEntries(list(doc, tag).map(e => [e.getAttribute('id'), attrs(e)]));

export const parseRules = doc => ({
  keys: keysOf(doc), terrain: byId(doc, 'terrain'), weapons: byId(doc, 'weapon'),
  units: Object.fromEntries(Object.entries(byId(doc, 'unit')).map(([k, u]) => [k, { ...u, growth: String(u.growth).split(' ').map(Number) }])),
  beats: list(doc, 'beats').map(attrs),
});
export const parseChapter = doc => {
  const root = doc.documentElement, kids = tag => Array.from(root.childNodes).filter(n => n.nodeName === tag);
  const props = list(doc, 'prop').flatMap(p => { const a = attrs(p); return a.at ? points(p.getAttribute('at')).map(([x, y]) => ({ id: a.id, x, y, solid: [[x, y]] })) : [{ ...a, solid: points(p.getAttribute('solid')) }]; });
  return {
    ...attrs(root), rows: list(doc, 'row').map(r => r.textContent), props, lamps: list(doc, 'lamp').map(attrs),
    decor: list(doc, 'decor').map(d => ({ id: d.getAttribute('id'), at: points(d.getAttribute('at')) })), units: kids('unit').map(attrs),
    events: list(doc, 'event').map(e => ({ ...attrs(e), units: Array.from(e.childNodes).filter(n => n.nodeName === 'unit').map(attrs) })),
    scenes: Object.fromEntries(list(doc, 'scene').map(s => [s.getAttribute('id'), Array.from(s.childNodes).filter(n => n.nodeName === 'line').map(l => ({ who: l.getAttribute('who'), text: l.textContent }))])),
  };
};
export const parseAnims = doc => {
  const raw = Object.fromEntries(list(doc, 'anim').map(a => [a.getAttribute('id'), a])), views = byId(doc, 'view');
  const frames = a => { const own = Array.from(a.childNodes).filter(n => n.nodeName === 'f').map(attrs); return own.length ? own : frames(raw[a.getAttribute('like')]); };
  return Object.fromEntries(Object.entries(raw).map(([id, a]) => {
    const v = views[a.getAttribute('view')], f = frames(a).map(o => ({ ms: o.ms, dx: o.dx || 0, hit: Boolean(o.hit) }));
    return [id, { id, frames: f, w: v.w, h: v.h, ox: v.originX, oy: v.groundY, total: f.reduce((s, o) => s + o.ms, 0) }];
  }));
};
