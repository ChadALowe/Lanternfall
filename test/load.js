import { readFileSync } from 'node:fs';
import { DOMParser } from '@xmldom/xmldom';
import { keysOf, parseRules, parseChapter, parseAnims, parseMusic } from '../web/js/parse.js';
const doc = f => new DOMParser().parseFromString(readFileSync(new URL(`../data/${f}.xml`, import.meta.url), 'utf8'), 'text/xml');
export const rules = parseRules(doc('rules')), ui = doc('ui'), uiKeys = keysOf(ui), chapters = uiKeys.chapters.split(' ').map(c => parseChapter(doc(c))), chapter = chapters[0], anims = parseAnims(...uiKeys.sprites.split(' ').map(doc)), music = parseMusic(doc('music'));
