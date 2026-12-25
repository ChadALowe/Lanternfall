"""The app icon and splash, drawn at 64x64 in the game's own colours and enlarged without smoothing. art/appicon.py <dst folder>
A lantern on a black fen, and something behind it that has noticed you."""
import sys, os, numpy as np
import xml.etree.ElementTree as ET
from math import hypot, sin
from PIL import Image
from portrait import Layer, vote
from icons import disc
N = 64
def eyes(P, x, y, k=1):
    for s in (-1, 1): disc(P, x + s*6.6*k, y, 3.6*k, 4.4*k, 'gloom', 2); disc(P, x + s*6.6*k, y, 2.9*k, 3.7*k, 'gloom', 4, False); disc(P, x + s*6.1*k, y + 1.0*k, 1.3*k, 2.0*k, 'ink', 0, False)
def draw():
    L = Layer(N, N); P, S = L.poly, L.stroke
    # the thing: a tall bell-hooded shape with too many fingers resting on the lantern
    P([(32, 3), (43, 6), (50, 15), (53, 30), (60, 50), (64, 64), (0, 64), (4, 50), (11, 30), (14, 15), (21, 6)], 'umbra', 1, True); P([(32, 7), (40, 9.6), (45, 17), (46, 28), (32, 33), (18, 28), (19, 17), (24, 9.6)], 'ink', 0, True); P([(21, 7), (25, 5), (17, 17), (13, 33), (6, 52), (3, 56), (11, 31), (14.6, 16)], 'umbra', 2); eyes(P, 32, 16.6)
    # the lantern
    S([(29, 28), (29.4, 25.6), (32, 24.6), (34.6, 25.6), (35, 28)], (1.4, 1.5, 1.5, 1.5, 1.4), 'brass', 3, True); P([(25, 27), (39, 27), (45, 34), (19, 34)], 'brass', 2, True, False); P([(25, 27), (32, 27), (28, 34), (19, 34)], 'brass', 3, False, False); S([(19.6, 34), (44.4, 34)], (1.4, 1.4), 'brass', 4, clip=['brass'])
    P([(21, 34.6), (43, 34.6), (45, 53), (19, 53)], 'flame', 1, True, False); P([(23.6, 36), (40.4, 36), (42, 52), (22, 52)], 'flame', 2, False, False)
    for l, q in ((3, 1), (4, .62)): P([(32.6, 52.6 - 16.6*q), (36.4*q + 32*(1 - q), 52.6 - 9*q), (32 + 5.8*q, 52.6 - 4*q), (32 + 3.4*q, 52.6), (32 - 3.4*q, 52.6), (32 - 5.8*q, 52.6 - 4*q), (32 - 3.8*q, 52.6 - 9*q)], 'flame', l)
    P([(30.8, 52), (32, 46), (33.2, 52)], 'white', 4)
    S([(21, 34.6), (19.4, 53)], (2.4, 2.4), 'brass', 2, True); S([(43, 34.6), (44.6, 53)], (2.4, 2.4), 'brass', 1, True); P([(16.6, 53), (47.4, 53), (49.4, 59.6), (14.6, 59.6)], 'brass', 2, True, False); S([(17.4, 54.2), (46.6, 54.2)], (1.5, 1.5), 'brass', 4, clip=['brass'])
    # fingers over the roof
    for s in (-1, 1):
        for i, (dx, up) in enumerate(((13.2, 0), (10.0, 1.8), (6.8, 2.8))): x = 32 + s*dx; S([(x + s*3.4, 30.4 - up), (x + s*.8, 28.4 - up), (x - s*.4, 32.6 - up*.3), (x - s*.2, 35.4)], (1.9, 2.0, 1.7, .9), 'bone', 3, True); S([(x + s*2.4, 29.2 - up), (x + s*.6, 28.2 - up)], (.7, .7), 'bone', 4, clip=['bone'])
    return np.array(vote(L)[0])
def ground(pal):      # warm glow into cold dark, in steps with a checker between them
    g = np.zeros((N, N, 4), np.uint8); steps = [('flame', 1), ('coat', 1), ('umbra', 1), ('ink', 2), ('ink', 1)]
    for y in range(N):
        for x in range(N): d = hypot(x - 31.5, y - 46) / 11.5 + (.28 if (x + y) % 2 else 0) - .9; r, l = steps[int(np.clip(d, 0, len(steps) - 1))]; g[y, x] = (*pal[r][l], 255)
    return g
if __name__ == '__main__':
    root = ET.parse(os.path.dirname(os.path.abspath(__file__)) + '/../data/palette.xml').getroot(); pal = {r.get('name'): [tuple(bytes.fromhex(c)) for c in r.get('colors').split()] for r in root.iter('ramp')}
    dst = sys.argv[1]; os.makedirs(dst, exist_ok=True); fig, back = Image.fromarray(draw()), Image.fromarray(ground(pal)); full = back.copy(); full.alpha_composite(fig); big = lambda im, k: im.resize((im.width*k, im.height*k), Image.NEAREST)
    big(full, 16).convert('RGB').save(dst + '/icon.png'); big(back, 16).convert('RGB').save(dst + '/icon-background.png')
    tall = Image.new('RGBA', (96, 96)); tall.alpha_composite(fig, (16, 16)); foot = fig.crop((0, 63, 64, 64)); [tall.paste(foot, (16, 80 + i)) for i in range(16)]; fore = tall
    yy, xx = np.mgrid[:96, :96]; ring = np.hypot(xx - 47.5, yy - 45.5) + ((xx + yy) % 2)*2.6; disc_ = np.array(tall); glow = Image.new('RGBA', (96, 96)); glow.paste(back, (16, 16)); g = np.array(glow); cut = ring < 33; medal = np.where((disc_[..., 3:] > 0), disc_, g); medal[~cut] = 0; medal = Image.fromarray(medal.astype(np.uint8))
    big(fore, 11).crop((16, 16, 1040, 1040)).save(dst + '/icon-foreground.png')      # Android crops to a circle: keep the picture inside the middle two thirds
    dark = Image.new('RGBA', (228, 228), (*pal['ink'][1], 255)); dark.alpha_composite(medal, (66, 66)); big(dark, 12).convert('RGB').save(dst + '/splash.png'); big(dark, 12).convert('RGB').save(dst + '/splash-dark.png'); print('icon, background, foreground, splash')
