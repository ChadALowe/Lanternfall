"""Interface pieces: window frames, buttons, the moth cursor, lamp pips. art/skin.py <dst>
Every piece goes into one sheet; data/ui.xml <skin id x y w h slice> says where."""
import numpy as np, sys, os
import xml.etree.ElementTree as ET
from PIL import Image
from terrain import col
C = lambda s: col(*s) if s else np.array([0, 0, 0, 0], np.uint8)
def frame(w, h, rings, fill, cut=2, rivet=None):
    """rings: outside in, each (top/left, bottom/right) colours; corners cut by `cut` pixels."""
    im = np.zeros((h, w, 4), np.uint8); y, x = np.mgrid[0:h, 0:w]; d = np.minimum.reduce([x, y, w-1-x, h-1-y]); k = np.minimum.reduce([x + y, w-1-x + y, x + h-1-y, w-1-x + h-1-y]) - cut; d = np.minimum(d, k)
    tl = (np.minimum(x, y) < np.minimum(w-1-x, h-1-y)); im[d >= 0] = C(fill)
    for i, (a, b) in enumerate(rings): m = d == i; im[m & tl] = C(a); im[m & ~tl] = C(b)
    if rivet:
        for X, Y in ((4, 4), (w-5, 4), (4, h-5), (w-5, h-5)): im[Y-1:Y+2, X-1:X+2] = C(rivet[1]); im[Y, X] = C(rivet[2]); im[Y-1, X-1:X+1] = C(rivet[0])
    return im
INK = ('ink', 0)
def art(rows, key):
    im = np.zeros((len(rows), max(map(len, rows)), 4), np.uint8)
    for y, r in enumerate(rows):
        for x, c in enumerate(r):
            if c in key: im[y, x] = C(key[c])
    return im
MK = {'k': INK, 'a': ('linen', 4), 'b': ('linen', 3), 'c': ('linen', 2), 'd': ('leather', 2), 'e': ('leather', 3), 'r': ('coat', 3), 'y': ('flame', 3), 's': ('straw', 3), 'o': ('amber', 3), 'g': ('brass', 3), 'G': ('brass', 2), 'h': ('brass', 4), 'n': ('brass', 1), 'f': ('flame', 2), 'F': ('flame', 4), 't': ('cloth', 2), 'T': ('cloth', 1), 'v': ('cloth', 3), 'u': ('scarf', 3), 'U': ('scarf', 4), 'q': ('coat', 4), 'm': ('coat', 2), 'i': ('scarf', 2)}
MOTH1 = ["....k......k....", ".kk..k....k..kk.", "kaakk.k..k.kkaak", "kabbbkkeekkbbbak", ".kabobbeebboba k".replace(' ', ''), ".kbabbbdebbbabk.", "..kkbbkeekbbkk..", "...kcbkdekbck...", "..kbcckeekccbk..", "...kkk.kk.kkk..."]
MOTH2 = ["....k......k....", ".....k....k.....", "...kk.k..k.kk...", "..kabkkeekkbak..", "..kabbkeekbbak..", "..kbobbdebbobk..", "...kbbkeekbbk...", "...kcbkdekbck...", "...kcckeekcck...", "....kk.kk.kk...."]
LIT = ["...kk...", "..kggk..", ".kgGGgk.", "kgkkkkgk", "kgfyyfgk", "kgyFFygk", "kgyFFygk", "kgfyyfgk", ".kgggGk.", "..kkkk.."]
OUT = ["...kk...", "..kttk..", ".ktTTtk.", "ktkkkktk", "ktTTTTtk", "ktTkTTtk", "ktTkTTtk", "ktTTTTtk", ".ktttTk.", "..kkkk.."]
UP = ["...kk...", "..kUUk..", ".kUuuUk.", "kUuuuuik", "kkkuukkk", "..kuuk..", "..kuuk..", "..kiik..", "...kk..."]
DOWN = ["...kk...", "..kqqk..", "..krrk..", "..krrk..", "kkkrrkkk", "kqrrrrmk", ".krrrmk.", "..krmk..", "...kk..."]
BAG = [".kkkkkk.", "kGggggnk", "kgkkkkgk", "kghhhhgk", "kgggGGnk", "kGGnnnnk", ".kkkkkk."]
PIECES = {
 'paper': lambda: frame(24, 24, [(INK, INK), (('brass', 3), ('brass', 2)), (('brass', 2), ('brass', 1)), (INK, INK), (('linen', 2), ('linen', 3))], ('linen', 3), 2, (('brass', 4), ('brass', 1), INK)),
 'plate': lambda: frame(24, 24, [(INK, INK), (('scarf', 2), ('scarf', 0)), (('scarf', 1), ('scarf', 1)), (('linen', 2), ('linen', 1))], ('scarf', 1), 2),
 'plate_foe': lambda: frame(24, 24, [(INK, INK), (('shroud', 3), ('shroud', 0)), (('shroud', 1), ('shroud', 1)), (('gloom', 3), ('gloom', 2))], ('shroud', 1), 2),
 'card': lambda: frame(16, 16, [(('linen', 1), ('linen', 1)), (('linen', 4), ('linen', 2))], ('linen', 4), 1),
 'card_on': lambda: frame(16, 16, [(INK, INK), (('coat', 4), ('coat', 2)), (('coat', 3), ('coat', 3))], ('coat', 3), 1),
 'button': lambda: frame(16, 16, [(INK, INK), (('scarf', 3), ('scarf', 1)), (('scarf', 2), ('scarf', 1))], ('scarf', 2), 1),
 'button_go': lambda: frame(16, 16, [(INK, INK), (('coat', 4), ('coat', 2)), (('coat', 3), ('coat', 2))], ('coat', 3), 1),
 'button_low': lambda: frame(16, 16, [(('linen', 1), ('linen', 1)), (('linen', 4), ('linen', 2))], ('linen', 3), 1),
 'button_in': lambda: frame(16, 16, [(INK, INK), (('scarf', 0), ('scarf', 1)), (('scarf', 0), ('scarf', 1))], ('scarf', 1), 1),
 'moth': lambda: np.concatenate([art(MOTH1, MK), art(MOTH2, MK)], 1), 'lit': lambda: art(LIT, MK), 'out': lambda: art(OUT, MK), 'up': lambda: art(UP, MK), 'down': lambda: art(DOWN, MK), 'loot': lambda: art(BAG, MK),
}
if __name__ == '__main__':
    root = ET.parse(os.path.dirname(os.path.abspath(__file__)) + '/../data/ui.xml').getroot(); S = {s.get('id'): {k: int(v) for k, v in s.items() if k != 'id'} for s in root.iter('skin')}
    sheet = np.zeros((max(s['y'] + s['h'] for s in S.values()), max(s['x'] + s['w'] for s in S.values()), 4), np.uint8)
    for n, s in S.items():
        im = PIECES[n](); assert im.shape[:2] == (s['h'], s['w']), (n, im.shape, s); sheet[s['y']:s['y']+s['h'], s['x']:s['x']+s['w']] = im
    Image.fromarray(sheet).save(sys.argv[1] + '/skin.png', optimize=True); print(len(S), 'pieces')
