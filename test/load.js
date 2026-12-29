import { readFileSync } from 'node:fs'; import { pathToFileURL } from 'node:url';
import { DOMParser } from '@xmldom/xmldom';
import { keysOf, parseRules, parseChapter, parseAnims, parseMusic, withBonds } from '../web/js/parse.js';
/* DATA=folder tries out another copy of the data, for comparing ideas in the simulator */
const from = process.env.DATA ? pathToFileURL(`${process.env.DATA}/`) : new URL('../data/', import.meta.url), doc = f => new DOMParser().parseFromString(readFileSync(new URL(`${f}.xml`, from), 'utf8'), 'text/xml');
export const rules = withBonds(parseRules(doc('rules')), doc('bonds')), ui = doc('ui'), uiKeys = keysOf(ui), chapters = uiKeys.chapters.split(' ').map(c => parseChapter(doc(c))), chapter = chapters[0], anims = parseAnims(...uiKeys.sprites.split(' ').map(doc)), music = parseMusic(doc('music'));
