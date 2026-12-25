/* Loads every XML and image once, and hands out settings by name. A missing name fails loudly. */
import { keysOf, textsOf, parseRules, parseChapter, parseAnims } from './parse.js';
export let keys, texts, rules, chapter, anims, sprites, sheets, atlas, sfx; export const img = {};
export const S = n => { if (!(n in keys)) throw new Error(`Missing key ${n}`); return keys[n]; };
export const N = n => Number(S(n));
export const T = (n, v = {}) => { if (!(n in texts)) throw new Error(`Missing text ${n}`); return texts[n].replace(/\{(\w+)\}/g, (_, k) => v[k]); };
const xml = async f => { const r = await fetch(`data/${f}.xml`); if (!r.ok) throw new Error(f); return new DOMParser().parseFromString(await r.text(), 'text/xml'); };
const attrs = e => Object.fromEntries([...e.attributes].map(a => [a.name, Number.isNaN(Number(a.value)) ? a.value : Number(a.value)]));
const table = (doc, tag) => Object.fromEntries([...doc.getElementsByTagName(tag)].map(e => [e.getAttribute('id'), attrs(e)]));
export const loadData = async () => {
  const [ui, ru, ch, sp] = await Promise.all(['ui', 'rules', 'chapter1', 'sprites'].map(xml));
  keys = keysOf(ui); texts = textsOf(ui); rules = parseRules(ru); chapter = parseChapter(ch); anims = parseAnims(sp); sprites = table(ui, 'sprite'); sheets = table(ui, 'sheet'); sfx = table(ui, 'sfx'); atlas = attrs(ui.getElementsByTagName('atlas')[0]);
};
export const loadImages = async progress => {
  const cast = Object.keys(rules.units), names = ['tiles', 'battle_bg', 'digits', 'spark', ...Object.keys(sprites), ...cast.flatMap(c => ['map_idle', 'map_walk', 'battle_idle', 'battle_attack', 'battle_hurt'].map(k => `${c}_${k}`)).filter(k => anims[k]), ...new Set(Object.values(chapter.scenes).flat().map(l => `${l.who}_portrait`))];
  let done = 0; progress(0, names.length);
  await Promise.all(names.map(n => new Promise((ok, no) => { const i = new Image(); i.onload = () => { img[n] = i; progress(++done, names.length); ok(); }; i.onerror = () => no(new Error(n)); i.src = `assets/${n}.png`; })));
};
