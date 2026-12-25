import { readFileSync } from 'node:fs';
import { DOMParser } from '@xmldom/xmldom';
import { parseRules, parseChapter, parseAnims } from '../web/js/parse.js';
const doc = f => new DOMParser().parseFromString(readFileSync(new URL(`../data/${f}.xml`, import.meta.url), 'utf8'), 'text/xml');
export const rules = parseRules(doc('rules')), chapters = [parseChapter(doc('chapter1')), parseChapter(doc('chapter2'))], chapter = chapters[0], anims = parseAnims(doc('sprites'));
