/* Loads every XML and image once, and hands out settings by name. A missing name fails loudly. */
import { keysOf, textsOf, parseRules, parseChapter, parseAnims, parseMusic, withBonds } from './parse.js';
export let keys, texts, rules, chapters, anims, sprites, launches, sheets, atlas, themes, skins, sfx, buzzes, music; export const img = {};
export const S = n => { if (!(n in keys)) throw new Error(`Missing key ${n}`); return keys[n]; };
export const N = n => Number(S(n));
export const T = (n, v = {}) => { if (!(n in texts)) throw new Error(`Missing text ${n}`); return texts[n].replace(/\{(\w+)\}/g, (_, k) => v[k]); };
const xml = async f => { const r = await fetch(`data/${f}.xml`); if (!r.ok) throw new Error(f); return new DOMParser().parseFromString(await r.text(), 'text/xml'); };
const attrs = e => Object.fromEntries([...e.attributes].map(a => [a.name, Number.isNaN(Number(a.value)) ? a.value : Number(a.value)]));
const table = (doc, tag) => Object.fromEntries([...doc.getElementsByTagName(tag)].map(e => [e.getAttribute('id'), attrs(e)]));
export const loadData = async () => {
  const [ui, ru, bo] = await Promise.all(['ui', 'rules', 'bonds'].map(xml)); keys = keysOf(ui); texts = textsOf(ui); rules = withBonds(parseRules(ru), bo); anims = parseAnims(...await Promise.all(S('sprites').split(' ').map(xml)));
  sprites = table(ui, 'sprite'); launches = table(ui, 'launch'); sheets = table(ui, 'sheet'); themes = table(ui, 'theme'); skins = table(ui, 'skin'); buzzes = table(ui, 'buzz'); sfx = Object.fromEntries([...ui.getElementsByTagName('sfx')].map(e => [e.getAttribute('id'), [e, ...e.getElementsByTagName('layer')].map(attrs).filter(l => l.ms)])); music = parseMusic(await xml('music')); atlas = attrs(ui.getElementsByTagName('atlas')[0]); const ic = attrs(ui.getElementsByTagName('icons')[0]); sheets.icons = { ...ic, order: ic.order.split(' ') };
  chapters = (await Promise.all(S('chapters').split(' ').map(xml))).map(parseChapter);
};
/* pictures arrive in batches: what every screen needs, then each chapter as it is reached */
const KINDS = ['map_idle', 'map_walk', 'battle_idle', 'battle_attack', 'battle_hurt'], figures = ids => ids.flatMap(c => KINDS.map(k => `${c}_${k}`)).filter(k => anims[k]), faces = scenes => [...new Set(Object.values(scenes).flat().map(l => `${l.who}_portrait`))], held = new Map();
const common = () => { const heroes = Object.values(rules.units).filter(u => u.side === 'ally').map(u => u.id); return ['icons', 'skin', 'digits', 'spark', 'nib_portrait', themes[S('title.theme')].bg, ...figures([...heroes, ...Object.values(rules.promotions).map(p => p.look)]), ...heroes.map(h => `${h}_portrait`)]; };
const ofChapter = c => {
  const t = themes[c.theme], lamps = [t.lamp, ...c.lamps.map(l => l.sprite).filter(Boolean)], foes = [...c.units, ...c.events.flatMap(e => e.units)].map(u => u.id).concat(c.lamps.map(l => l.fake).filter(Boolean)), all = foes.concat(foes.map(f => rules.units[f].becomes).filter(Boolean));
  return [t.tiles, t.bg, 'chest', 'chest_open', ...(c.captives.length ? ['captive', 'captive_off'] : []), ...lamps.flatMap(l => [l, `${l}_off`]), ...c.props.map(p => p.id), ...figures([...new Set(all)]), ...faces(c.scenes)];
};
const fetchImage = n => { if (!held.has(n)) held.set(n, new Promise((ok, no) => { const i = new Image(); i.onload = () => { img[n] = i; ok(); }; i.onerror = () => { held.delete(n); no(new Error(n)); }; i.src = `assets/${n}.png`; })); return held.get(n); };
export const loadImages = async (progress, index = null) => { const names = [...new Set(index === null ? common() : ofChapter(chapters[index]))].filter(n => !img[n]); let done = 0; progress(0, names.length); await Promise.all(names.map(n => fetchImage(n).then(() => progress(++done, names.length)))); };
