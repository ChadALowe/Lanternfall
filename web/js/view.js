/* Draws the map: ground, units, ranges, lantern light. Whole-pixel scaling throughout. */
import { S, N, T, img, anims, sprites, sheets, atlas, themes, skins } from './data.js';
import { DIRS, at } from './rules.js';
export const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
export const layer = (w, h, read = false) => { const c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d', { willReadFrequently: read }); g.imageSmoothingEnabled = false; return g; };
export const frameAt = (a, t) => { let k = t % a.total; for (let i = 0; i < a.frames.length; i++) { if (k < a.frames[i].ms) return i; k -= a.frames[i].ms; } return 0; };
export const drawAnim = (g, sheet, id, i, row, x, y) => { const a = anims[id]; g.drawImage(sheet, i * a.w, row * a.h, a.w, a.h, Math.round(x) - a.ox, Math.round(y) - a.oy, a.w, a.h); };
/* a hero seen in a black mirror */
const shades = new Map();
export const shadeOf = name => { if (!shades.has(name)) { const s = img[name], g = layer(s.width, s.height); g.drawImage(s, 0, 0); g.globalCompositeOperation = 'saturation'; g.fillStyle = S('echo.gray'); g.globalAlpha = N('echo.drain'); g.fillRect(0, 0, s.width, s.height); g.globalAlpha = 1; g.globalCompositeOperation = 'multiply'; g.fillStyle = S('echo.dark'); g.fillRect(0, 0, s.width, s.height); g.globalCompositeOperation = 'lighten'; g.fillStyle = S('echo.floor'); g.fillRect(0, 0, s.width, s.height); g.globalCompositeOperation = 'destination-in'; g.drawImage(s, 0, 0); shades.set(name, g.canvas); } return shades.get(name); };
const frac = v => v - Math.floor(v);
const CORNERS = [[0, 0], [1, 0], [0, 1], [1, 1]];
const rgb = hex => hex.slice(1).match(/../g).map(h => parseInt(h, 16));

export class View {
  constructor(canvas) { this.cv = canvas; this.g = canvas.getContext('2d'); this.cam = { x: 0, y: 0 }; this.aim = null; this.vis = new Map(); this.floats = []; this.zoom = null; this.dark = 0; this.halos = new Map(); this.gray = new Map(); this.marks = {}; this.inset = { r: 0, b: 0 }; this.top = 0; this.hint = null; }
  setGame(game) { this.game = game; this.theme = themes[game.ch.theme]; this.danger = null; this.tile = game.ch.tile; this.low = this.buildGround(false); this.flood = game.ch.tide ? this.buildGround(true) : null; this.swell = game.high ? 1 : 0; this.sun = 0; this.gray.clear(); this.vis.clear(); this.sync(); this.dark = game.night ? 1 : 0; }
  resize() {
    document.body.classList.toggle('dock', innerHeight <= N('dock.height') || innerWidth >= N('dock.width')); document.body.classList.toggle('short', innerHeight <= N('dock.height'));
    const dpr = devicePixelRatio || 1, w = this.cv.clientWidth, h = this.cv.clientHeight, auto = N(Math.min(w, h) < N('zoom.breakpoint') ? 'zoom.small' : 'zoom.large');
    const lo = Math.max(1, Math.round(dpr * N('zoom.min'))), hi = Math.max(lo, Math.round(dpr * N('zoom.max'))); this.zoom = Math.min(hi, Math.max(lo, this.zoom || Math.round(dpr * auto)));
    this.px = this.zoom / dpr; this.cv.width = Math.ceil(w / this.px); this.cv.height = Math.ceil(h / this.px); this.g.imageSmoothingEnabled = false; this.fixed = Math.max(1, Math.round(dpr * auto)) / dpr;
  }
  zoomBy(step) { const cx = this.cam.x + this.cv.width / 2, cy = this.cam.y + this.cv.height / 2; this.zoom += step; this.resize(); this.cam = this.clamp({ x: cx - this.cv.width / 2, y: cy - this.cv.height / 2 }); this.aim = null; }
  tileAt(cssX, cssY) { return [Math.floor((cssX / this.px + this.cam.x) / this.tile), Math.floor((cssY / this.px + this.cam.y) / this.tile)]; }
  clamp(c) {
    const m = N('view.margin') / this.px, W = this.game.w * this.tile, H = this.game.h * this.tile, w = this.cv.width, h = this.cv.height, lim = (v, view, size, lo, hi) => size + lo + hi <= view ? (size - view) / 2 : Math.min(Math.max(v, -lo), size - view + hi);
    return { x: lim(c.x, w, W, 0, this.inset.r / this.px), y: lim(c.y, h, H, Math.max(m / 2, this.top / this.px), Math.max(m, this.inset.b / this.px)) };
  }
  pan(dx, dy) { this.aim = null; this.cam = this.clamp({ x: this.cam.x - dx / this.px, y: this.cam.y - dy / this.px }); }
  focus(x, y, now = false) { const t = this.clamp({ x: (x + 1 / 2) * this.tile - (this.cv.width - this.inset.r / this.px) / 2, y: (y + 1 / 2) * this.tile - (this.cv.height + (this.top - this.inset.b) / this.px) / 2 }); if (now || still) { this.cam = t; this.aim = null; } else this.aim = t; }
  /* judged by where the camera is going, not where it is passing */
  onScreen(x, y) { const m = N('view.edge') / 2 * this.tile, c = this.aim || this.cam, X = (x + 1 / 2) * this.tile - c.x, Y = (y + 1 / 2) * this.tile - c.y; return X > m && Y > m + this.top / this.px && X < this.cv.width - m - this.inset.r / this.px && Y < this.cv.height - m - this.inset.b / this.px; }
  ensure(x, y) { if (!this.onScreen(x, y)) this.focus(x, y); }

  buildGround(high) {
    const G = this.game, TL = this.tile, HALF = TL / 2, rows = G.ch.rows, decor = this.theme.decorOrder.split(' '), art = img[this.theme.tiles], LAYERS = [['tall', () => [atlas.tall, atlas.tall]], ['path', () => [atlas.path, atlas.pathFull]], ['water', t => [atlas.water + t, atlas.waterFull + t]], ['top', () => [atlas.wallTop, atlas.wallTop]]], FULL = atlas.variants - 1;
    const kind = c => { const q = G.rules.terrain[c]; return high && q.high ? G.rules.terrain[q.high] : q; }, raw = (x, y) => kind(rows[Math.min(Math.max(y, 0), G.h - 1)][Math.min(Math.max(x, 0), G.w - 1)]).layer, face = (x, y) => raw(x, y) === 'wall' && raw(x, y + 1) !== 'wall', tileOf = (x, y) => (raw(x, y) === 'wall' && !face(x, y) ? 'top' : raw(x, y));
    const pick = (x, y) => { const s = Math.sin(x * Math.E + y * Math.PI * Math.E) * atlas.variants * TL; return Math.floor((s - Math.floor(s)) * atlas.variants); };
    return Array.from({ length: atlas.waterFrames }, (_, t) => {
      const g = layer(G.w * TL, G.h * TL), put = (c, r, x, y) => g.drawImage(art, c * TL, r * TL, TL, TL, x, y, TL, TL);
      for (let y = 0; y < G.h; y++) for (let x = 0; x < G.w; x++) put(pick(x, y), atlas.grass, x * TL, y * TL);
      for (const [ch, rowsOf] of LAYERS) { const [edge, full] = rowsOf(t); if (ch === 'top') for (let y = 0; y < G.h; y++) for (let x = 0; x < G.w; x++) if (face(x, y)) put(pick(x, y), atlas.wallFace, x * TL, y * TL); for (let y = -1; y < G.h; y++) for (let x = -1; x < G.w; x++) {
        const k = CORNERS.reduce((s, [dx, dy], i) => s + (tileOf(x + dx, y + dy) === ch ? 1 << i : 0), 0); if (k) put(k === FULL && full !== edge ? pick(x, y) : k, k === FULL ? full : edge, x * TL + HALF, y * TL + HALF);
      } }
      G.ch.decor.forEach(d => d.at.filter(([x, y]) => !(high && G.rules.terrain[rows[y][x]].high)).forEach(([x, y]) => put(decor.indexOf(d.id), atlas.decor, x * TL, y * TL))); return g.canvas;
    });
  }
  sync() { for (const u of this.game.s.units) { const v = this.vis.get(u.uid); if (!v) this.vis.set(u.uid, { x: u.x, y: u.y, face: u.side === 'ally' ? 0 : 2, walk: false, dx: 0, dy: 0, show: false }); else { v.x = u.x; v.y = u.y; } } for (const k of [...this.vis.keys()]) if (!this.game.unit(k)) this.vis.delete(k); }
  float(x, y, text, color) { this.floats.push({ x, y, text, color, t: 0 }); }
  grayOf(name) { if (!this.gray.has(name)) { const s = img[name], g = layer(s.width, s.height); g.drawImage(s, 0, 0); g.globalCompositeOperation = 'saturation'; g.fillStyle = S('css.ground'); g.globalAlpha = N('map.gray'); g.fillRect(0, 0, s.width, s.height); g.globalAlpha = 1; g.globalCompositeOperation = 'destination-in'; g.drawImage(s, 0, 0); this.gray.set(name, g.canvas); } return this.gray.get(name); }

  halo(r) {
    if (this.halos.has(r)) return this.halos.get(r);
    this.rings ||= S('light.rings').split(' ').map(o => { const [k, c] = o.split(':'); return { k: Number(k), rgb: rgb(c) }; });
    const g = layer(r * 2, r * 2, true), d = g.createImageData(r * 2, r * 2), band = N('light.ditherBand');
    for (let y = 0; y < r * 2; y++) for (let x = 0; x < r * 2; x++) { const wob = ((x + y) % 2 ? band / 2 : 0) + ((x % 2) && (y % 2) ? band / 2 : 0), q = (Math.hypot(x - r, y - r) + wob) / r, hit = this.rings.filter(o => q < o.k).pop(); if (hit) d.data.set([...hit.rgb, 255], (y * r * 2 + x) * 4); } // eslint-disable-line no-magic-numbers -- RGBA layout
    g.putImageData(d, 0, 0); this.halos.set(r, g.canvas); return g.canvas;
  }
  lightSpots() {
    const T_ = this.tile, foot = N('map.footY'), pad = N('light.pad');
    return this.game.lights().map(l => { const R = Math.round((l.r + pad) * T_); if (l.uid) { const v = this.vis.get(l.uid) || l; return [v.x * T_ + T_ / 2, v.y * T_ + foot - N('light.rise'), R]; } const lamp = this.game.lampAt(l.x, l.y), look = lamp && this.lampLook(lamp); return lamp ? [l.x * T_ + T_ / 2 + look.x, l.y * T_ + foot - look.y, R, l.fake] : [l.x * T_ + T_ / 2, l.y * T_ + foot - (l.flare ? N('light.rise') : N('light.towerY') / 2), R]; });
  }
  lampLook(l) { const own = this.game.ch.lamps[l.id].sprite, s = own && sprites[own]; return s ? { id: own, x: s.lightX, y: s.lightY } : { id: this.theme.lamp, x: this.theme.lampX, y: this.theme.lampY }; }
  /* dust, petals, leaves: whatever hangs in the air of this place */
  motes(now, cx, cy) {
    const h = this.theme, g = this.g, { width: W, height: H } = this.cv; if (!h.motes || still) return; const cs = h.moteColors.split(' '), t = now / 1000; // eslint-disable-line no-magic-numbers -- ms to seconds
    for (let i = 0; i < h.motes; i++) { const a = frac(Math.sin(i * Math.E + 1) * W), b = frac(Math.sin(i * Math.PI + 2) * H), pace = 1 / 2 + frac(a * Math.PI * 2 + b), z = i % h.moteSize + 1, wrap = (v, n) => ((v % n) + n) % n - z; g.globalAlpha = h.moteAlpha * (1 / 2 + Math.abs(Math.sin(t * pace + i)) / 2); g.fillStyle = cs[i % cs.length]; g.fillRect(Math.round(wrap(a * W + t * h.moteX * pace + Math.sin(t * pace + i) * h.moteSway - cx, W + z * 2)), Math.round(wrap(b * H + t * h.moteY * pace - cy, H + z * 2)), z, z > 1 && Math.sin(t * pace * 2 + i) > 0 ? z : 1); } g.globalAlpha = 1;
  }
  buildLight(now, cx, cy) {
    const { width: w, height: h } = this.cv; if (!this.shade || this.shade.canvas.width !== w || this.shade.canvas.height !== h) this.shade = layer(w, h); const s = this.shade, a = rgb(this.theme.dusk), b = rgb(this.theme.night), c = rgb(S('light.dawn'));
    s.globalCompositeOperation = 'source-over'; s.fillStyle = `rgb(${a.map((v, i) => { const n = v + (b[i] - v) * this.dark; return Math.round(n + (c[i] - n) * this.sun); }).join()})`; s.fillRect(0, 0, w, h); s.globalCompositeOperation = 'lighten'; const spots = this.lightSpots();
    spots.forEach(([x, y, r, steady], i) => { const R = r + (still || steady ? 0 : Math.round(Math.sin(now / N('light.flickerMs') + i * 2) * N('light.flickerPx') / 2)); if (x - cx > -R && y - cy > -R && x - cx < w + R && y - cy < h + R) s.drawImage(this.halo(R), Math.round(x) - cx - R, Math.round(y) - cy - R); }); return spots;
  }
  lightGround(spots, cx, cy) {
    const g = this.g; g.globalCompositeOperation = 'multiply'; g.drawImage(this.shade.canvas, 0, 0); g.globalCompositeOperation = 'lighter'; g.fillStyle = S('light.glowColor'); g.globalAlpha = N('light.glow'); for (const [x, y, r] of spots) { g.beginPath(); g.arc(Math.round(x) - cx, Math.round(y) - cy, r / 2, 0, Math.PI * 2); g.fill(); } g.globalAlpha = 1; g.globalCompositeOperation = 'source-over';
  }
  tiles(set, fill, edge, cx, cy) { const g = this.g, t = this.tile; for (const k of set) { const [x, y] = k.split(',').map(Number), X = x * t - cx, Y = y * t - cy; if (X < -t || Y < -t || X > this.cv.width || Y > this.cv.height) continue; g.fillStyle = S(fill); g.fillRect(X + 1, Y + 1, t - 2, t - 2); g.fillStyle = S(edge); g.fillRect(X + 1, Y + 1, t - 2, 1); g.fillRect(X + 1, Y + 1, 1, t - 2); g.fillRect(X + 1, Y + t - 2, t - 2, 1); g.fillRect(X + t - 2, Y + 1, 1, t - 2); } }
  drawPath(path, cx, cy) {
    if (!path || path.length < 2) return; const g = this.g, t = this.tile, p = path.map(([x, y]) => [x * t + t / 2 - cx, y * t + t / 2 - cy]), w = N('map.pathW');
    for (const [c, o, grow] of [[S('map.pathShade'), 1, 2], [S('map.pathColor'), 0, 0]]) { g.strokeStyle = c; g.lineWidth = w + grow; g.lineJoin = 'round'; g.lineCap = 'round'; g.beginPath(); p.forEach(([x, y], i) => (i ? g.lineTo(x, y + o) : g.moveTo(x, y + o))); g.stroke(); const [x, y] = p[p.length - 1], [q, r] = p[p.length - 2], a = Math.atan2(y - r, x - q); g.fillStyle = c; g.beginPath(); for (const [k, m] of [[0, w * 2], [Math.PI * 2 / (2 + 1), w * 2], [-Math.PI * 2 / (2 + 1), w * 2]]) g.lineTo(x + Math.cos(a + k) * m, y + o + Math.sin(a + k) * m); g.fill(); }
  }
  bracket(x, y, now, cx, cy) { const g = this.g, t = this.tile, i = N('map.markInset') + (still ? 0 : Math.floor(now / N('map.markMs')) % 2), a = N('map.markArm'), X0 = x * t - cx, Y0 = y * t - cy; for (const [c, o] of [[S('map.pathShade'), 1], [S('map.markColor'), 0]]) { g.fillStyle = c; for (const [sx, sy] of CORNERS) { const X = (sx ? X0 + t - i : X0 + i) + o, Y = (sy ? Y0 + t - i : Y0 + i) + o; g.fillRect(sx ? X - a : X, sy ? Y - 2 : Y, a, 2); g.fillRect(sx ? X - 2 : X, sy ? Y - a : Y, 2, a); } } }
  sprite(id, x, y, frame = 0, frames = 1) { const s = skins[id], w = s.w / frames; this.g.drawImage(img.skin, s.x + w * frame, s.y, w, s.h, Math.round(x - w / 2), Math.round(y - s.h), w, s.h); }
  icon(name, x, y) { const n = sheets.icons; this.g.drawImage(img.icons, n.order.indexOf(name) * n.size, 0, n.size, n.size, Math.round(x), Math.round(y), n.size, n.size); }
  /* a nine-slice window drawn straight onto the canvas */
  frame(id, x, y, w, h) { const s = skins[id], c = s.slice, X = [[0, c, x, c], [c, s.w - c * 2, x + c, w - c * 2], [s.w - c, c, x + w - c, c]], Y = [[0, c, y, c], [c, s.h - c * 2, y + c, h - c * 2], [s.h - c, c, y + h - c, c]]; for (const [sy, sh, dy, dh] of Y) for (const [sx, sw, dx, dw] of X) this.g.drawImage(img.skin, s.x + sx, s.y + sy, sw, sh, dx, dy, dw, dh); }
  width(str) { this.g.font = `${N('battle.font')}px "Jersey 15", monospace`; return this.g.measureText(str).width; }
  text(str, x, y, color, align = 'center', size = N('battle.font')) { const g = this.g; g.font = `${size}px "Jersey 15", monospace`; g.textAlign = align; g.textBaseline = 'alphabetic'; g.fillStyle = S('battle.barFrame'); for (const [dx, dy] of [...DIRS, ...CORNERS.map(([a, b]) => [a * 2 - 1, b * 2 - 1])]) g.fillText(str, x + dx, y + dy); g.fillStyle = color; g.fillText(str, x, y); }

  draw(now, dt) {
    const g = this.g, G = this.game, t = this.tile, HALF = t / 2, foot = N('map.footY'); if (this.aim) { const k = 1 - (1 - N('view.ease')) ** (dt * 60 / 1000); this.cam.x += (this.aim.x - this.cam.x) * k; this.cam.y += (this.aim.y - this.cam.y) * k; if (Math.hypot(this.aim.x - this.cam.x, this.aim.y - this.cam.y) < 1) { this.cam = this.aim; this.aim = null; } } // eslint-disable-line no-magic-numbers -- ms to 60 Hz ticks
    const cx = Math.round(this.cam.x), cy = Math.round(this.cam.y), m = this.marks; g.fillStyle = S('css.ground'); g.fillRect(0, 0, this.cv.width, this.cv.height); const wave = still ? 0 : Math.floor(now / N('map.waterMs')) % this.low.length; g.drawImage((this.swell >= 1 ? this.flood : this.low)[wave], -cx, -cy); if (this.swell > 0 && this.swell < 1) { g.globalAlpha = this.swell; g.drawImage(this.flood[wave], -cx, -cy); g.globalAlpha = 1; }
    const { width: w, height: h } = this.cv; if (!this.objs || this.objs.canvas.width !== w || this.objs.canvas.height !== h) { this.objs = layer(w, h); this.lit = layer(w, h); } const o = this.objs, lit = this.lit; o.clearRect(0, 0, w, h);
    const prop = (id, x, y, to = o) => to.drawImage(img[id], x - sprites[id].ox - cx, y - sprites[id].oy - cy); G.ch.props.filter(p => p.flat).forEach(p => prop(p.id, p.x * t + HALF, p.y * t + HALF, g));
    const spots = this.buildLight(now, cx, cy); this.lightGround(spots, cx, cy);      // ground first, so range colours stay readable on top of it
    if (this.danger) this.tiles(this.danger, 'map.dangerFill', 'map.dangerEdge', cx, cy); if (m.hit) this.tiles(m.hit, 'map.hitFill', 'map.hitEdge', cx, cy); if (m.heal) this.tiles(m.heal, 'map.healFill', 'map.healEdge', cx, cy); if (m.move) this.tiles(m.move, 'map.moveFill', 'map.moveEdge', cx, cy); this.drawPath(m.path, cx, cy);
    const things = [...G.ch.props.filter(p => !p.flat).map(p => ({ y: p.y * t + foot, draw: () => prop(p.id, p.x * t + HALF, p.y * t + foot) })), ...G.s.lamps.map(l => { const k = this.lampLook(l), tw = l.fake && !still && (now + l.id * N('map.fadeMs') * 2) % N('map.twitchEveryMs') < N('map.twitchMs') ? 1 : 0; return { y: l.y * t + foot, draw: () => prop(l.lit ? k.id : `${k.id}_off`, l.x * t + HALF + tw, l.y * t + foot) }; }), ...G.ch.chests.map((c, i) => ({ y: c.y * t + foot, draw: () => prop(G.s.chests[i] ? 'chest_open' : 'chest', c.x * t + HALF, c.y * t + foot) })), ...G.ch.captives.map((c, i) => ({ y: c.y * t + foot, draw: () => prop(G.s.freed[i] ? 'captive_off' : 'captive', c.x * t + HALF, c.y * t + foot) }))], bars = [];
    for (const u of G.s.units) {
      const v = this.vis.get(u.uid); if (!v || (!G.seen(u) && !v.show)) continue; const X = v.x * t + HALF + v.dx, Y = v.y * t + foot + v.dy;
      g.fillStyle = S('map.shadow'); g.beginPath(); g.ellipse(Math.round(X) - cx, Math.round(Y) - cy, N('map.ringW') + 1, N('map.ringH') + 1, 0, 0, Math.PI * 2); g.fill(); g.strokeStyle = S(u.side === 'ally' ? 'map.ringAlly' : 'map.ringFoe'); g.lineWidth = 2; g.beginPath(); g.ellipse(Math.round(X) - cx, Math.round(Y) - cy, N('map.ringW'), N('map.ringH'), 0, 0, Math.PI * 2); g.stroke();
      things.push({ y: Y, draw: () => { const id = `${G.look(u)}_map_${v.walk ? 'walk' : 'idle'}`; drawAnim(o, G.base(u).of ? shadeOf(id) : u.done && u.side === G.s.phase && !v.walk ? this.grayOf(id) : img[id], id, still && !v.walk ? 0 : frameAt(anims[id], now + (u.uid * t * t)), v.face, X - cx, Y - cy); } });
      bars.push([u, X, Y]);
    }
    things.sort((a, b) => a.y - b.y).forEach(q => q.draw());
    lit.globalCompositeOperation = 'copy'; lit.drawImage(o.canvas, 0, 0); lit.globalCompositeOperation = 'multiply'; lit.drawImage(this.shade.canvas, 0, 0); lit.globalCompositeOperation = 'destination-in'; lit.drawImage(o.canvas, 0, 0); g.drawImage(lit.canvas, 0, 0);
    this.motes(now, cx, cy);
    for (const [u, X, Y] of bars) { const w = N('map.barW'), x = Math.round(X) - cx - w / 2, y = Math.round(Y) - cy + N('map.barY'); if (u.hp < u.max) { g.fillStyle = S('map.barBack'); g.fillRect(x - 1, y - 1, w + 2, N('map.barH') + 2); g.fillStyle = S(u.side === 'ally' ? 'css.ally' : 'css.foe'); g.fillRect(x, y, Math.max(1, Math.round(w * u.hp / u.max)), N('map.barH')); } if (u.drop) this.sprite('loot', x + w + N('map.barH') + 2, y + N('map.barH') + 1); if (G.base(u).boss) { g.fillStyle = S('map.bossMark'); g.beginPath(); const s = N('map.barH') + 1, k = y + s * 2 + 1; g.moveTo(x + w / 2, k - s); g.lineTo(x + w / 2 + s, k); g.lineTo(x + w / 2, k + s); g.lineTo(x + w / 2 - s, k); g.fill(); } }
    const bob = still ? 0 : Math.round(Math.sin(now / N('map.markMs')) * N('map.bobPx')), point = (x, y) => this.sprite('down', x * t + HALF - cx, y * t + foot - N('map.pointY') + bob - cy); G.ch.visits.forEach((v, i) => { if (!G.s.visits[i]) point(v.x, v.y); }); G.ch.captives.forEach((c, i) => { if (!G.s.freed[i] && !G.gripped(c)) this.sprite('down', c.x * t + HALF - cx, c.y * t + foot - N('map.hintY') + bob - cy); }); if (G.ch.win === 'escape') G.ch.exits.forEach(([x, y]) => { if (!G.unitAt(x, y)) point(x, y); }); if (G.s.bossDown && G.ch.win === 'bell' && !G.s.rung) G.ch.bell.forEach(([x, y]) => { if (!G.unitAt(x, y)) point(x, y); }); G.s.flares.forEach(f => this.icon('flare', f.x * t + HALF - sheets.icons.size / 2 - cx, f.y * t + foot - sheets.icons.size - cy));
    if (this.hint) { const [x, y] = this.hint; this.bracket(x, y, now, cx, cy); this.sprite('down', x * t + HALF - cx, y * t + foot - N(G.unitAt(x, y) || G.lampAt(x, y) ? 'map.hintY' : 'map.pointY') + bob - cy); }
    if (m.targets) for (const k of m.targets) this.bracket(...k, now, cx, cy); if (m.cursor) { this.bracket(...m.cursor, now, cx, cy); const mt = N('map.mothMs'); this.sprite('moth', m.cursor[0] * t + HALF - cx + (still ? 0 : Math.round(Math.sin(now / mt / 2) * HALF / 2)), m.cursor[1] * t + foot - N('map.mothRise') - bob - cy, still ? 0 : Math.floor(now / mt) % 2, 2); }
    this.floats = this.floats.filter(f => { f.t += dt; const k = f.t / N('map.floatMs'); if (k >= 1) return false; this.text(f.text, Math.round(f.x * t + HALF - cx), Math.round(f.y * t + foot - N('map.floatY') - k * (2 - k) * N('map.floatRise') - cy), f.color); return true; });
  }
}
export { at, T, sheets };
