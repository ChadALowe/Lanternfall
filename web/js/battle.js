/* The side-view battle scene. Heroes stand left, foes right, whoever started it. */
import { S, N, T, img, anims, launches, sheets, themes } from './data.js';
import { layer, drawAnim, frameAt, still, shadeOf } from './view.js';
import { tween, wait, ease } from './clock.js';
import { play, sound, tune } from './sound.js';

export class Battle {
  constructor(view) { this.view = view; this.on = false; }
  actor(u, hp, far) {
    const G = this.view.game, id = G.look(u), a = anims[`${id}_battle_idle`], w = G.weapon(u);
    return { uid: u.uid, id, name: G.base(u).name, side: u.side, hp, shown: hp, max: u.max, anim: 'idle', i: 0, dx: 0, part: 1, x: N(u.side === 'ally' ? 'battle.allyX' : 'battle.foeX'), weapon: w, left: 0, cry: G.base(u).cry, echo: Boolean(G.base(u).of), shot: !far || !w || w.lunge ? null : w.type === 'bow' ? 'arrow' : w.type === 'song' || w.orb ? 'orb' : 'thrown', buf: layer(a.w, a.h, true) };
  }
  /* strikes come from the rules, already decided; this only shows them */
  async run(a, b, hpA, hpB, result, night, far) {
    const left = a.side === 'ally' ? a : b, right = left === a ? b : a; this.solo = null; this.l = this.actor(left, left === a ? hpA : hpB, far); this.r = this.actor(right, right === a ? hpA : hpB, far); this.fx = []; this.shake = 0; this.flash = 0; this.wipe = 0; this.night = night; this.clock = 0;
    const f = result.forecast, G = this.view.game; for (const [o, u] of [[this.l, left], [this.r, right]]) { o.info = u === a ? f.a : f.d; if (o.info) { o.weapon = G.def(o.info.weapon); o.left = o.info.left; } } this.on = true;
    await tween(N('battle.wipeMs'), k => { this.wipe = ease(k); }); await wait(N('battle.openMs'));
    for (const s of result.strikes) { const by = this.l.uid === s.by ? this.l : this.r; await this.strike(by, by === this.l ? this.r : this.l, s); await wait(N('battle.gapMs')); }
    await wait(N('battle.closeMs')); await tween(N('battle.wipeMs'), k => { this.wipe = 1 - ease(k); }); this.on = false;
  }
  async play(who, name, onHit) {
    const a = anims[`${who.id}_battle_${name}`]; who.anim = name;
    for (let i = 0; i < a.frames.length; i++) { who.i = i; const from = who.dx, to = who.echo ? -a.frames[i].dx : a.frames[i].dx; if (a.frames[i].hit && onHit) onHit(); await tween(a.frames[i].ms, k => { who.dx = who.shot ? 0 : from + (to - from) * k; }); }
    who.anim = 'idle'; who.i = 0; who.dx = 0;
  }
  sheet(o, name) { return o.echo ? shadeOf(name) : img[name]; }
  /* an echo is a hero seen in a mirror, so it is drawn back to front */
  pose(g, o, name, i, x, y) { if (!o.echo) { drawAnim(g, this.sheet(o, name), name, i, 0, x, y); return; } g.save(); g.translate(Math.round(x), y); g.scale(-1, 1); drawAnim(g, this.sheet(o, name), name, i, 0, 0, 0); g.restore(); }
  async strike(by, to, s) {
    let landed = null; if (by.cry) play(by.cry); play(by.shot === 'orb' ? 'song' : by.shot ? 'bow' : 'swing');
    await this.play(by, 'attack', () => { landed = this.land(by, to, s); if (s.hit || by.weapon.wear === 'shot') by.left -= 1; }); await landed;
    if (s.broke) { play('break'); this.fx.push({ kind: 'text', text: T('broke'), who: by, t: 0, high: true }); await wait(N('battle.numberMs')); }
  }
  async land(by, to, s) {
    if (by.shot) { const dir = by === this.l ? 1 : -1, arrow = { kind: by.shot, icon: by.weapon.icon, colors: S(by.side === 'ally' ? 'battle.orbWarm' : by.weapon.orb ? 'battle.orbBlack' : 'battle.orbColors'), x: by.x + dir * (launches[by.id] ? launches[by.id].x : N('battle.arrowFrom')), y: launches[by.id] ? launches[by.id].y : N('battle.arrowY'), dir }; this.fx.push(arrow); const from = arrow.x, high = arrow.y, end = to.x + (s.hit ? 0 : dir * this.view.cv.width / 2); await tween(N('battle.flightMs') * (s.hit ? 1 : 2), k => { arrow.x = from + (end - from) * k; arrow.y = high + (N('battle.arrowY') - high) * Math.min(1, k); }); this.fx = this.fx.filter(f => f !== arrow); }
    if (!s.hit) { play('miss'); this.fx.push({ kind: 'text', text: T('miss'), who: to, t: 0 }); const back = to === this.l ? -1 : 1; await tween(N('battle.dodgeMs'), k => { to.dx = back * Math.sin(k * Math.PI) * N('battle.dodgePx'); }); return; }
    play(s.crit ? 'crit' : 'hit'); this.fx.push({ kind: 'spark', who: to, t: 0 }, { kind: 'number', n: s.damage, who: to, t: 0 }); if (s.crit) this.fx.push({ kind: 'text', text: T('critical'), who: to, t: 0, high: true });
    const push = N(s.crit ? 'battle.critShakePx' : 'battle.shakePx'); if (!still) tween(N('battle.shakeMs'), k => { this.shake = k < 1 ? (Math.floor(k * (2 + 2)) % 2 ? push : -push) : 0; this.flash = s.crit ? 1 - k : 0; });
    const start = to.shown; to.hp = s.hp; const drain = tween(N('battle.barMs'), k => { to.shown = start + (s.hp - start) * ease(k); });
    await Promise.all([this.play(to, 'hurt'), drain]); if (s.hp <= 0) { if (to.cry) play(to.cry); play('fall'); await tween(N('battle.fadeMs'), k => { to.part = 1 - k; }); }
  }
  draw(dt) {
    const g = this.view.g, { width: w, height: h } = this.view.cv, H = N('battle.height'), mid = Math.round(w / 2), gy = N('battle.groundY'); this.clock += dt;
    const need = N(this.stripW(mid) < N('battle.stripTight') ? 'battle.stripTall' : 'battle.stripH'), strip = h - H >= need ? need : 0, top = Math.max(0, Math.round((h - H - strip) / 2)), open = Math.round(H / 2 * this.wipe); if (open < 1) return;
    g.save(); g.globalAlpha = this.wipe * N('battle.surroundAlpha'); g.fillStyle = S('battle.surround'); g.fillRect(0, 0, w, h); g.globalAlpha = 1; if (strip && !this.solo && this.wipe >= 1) this.strip(mid, top + H, strip); g.beginPath(); g.rect(0, top + H / 2 - open, w, open * 2); g.clip(); g.translate(0, top);
    const bg = img[this.view.theme.bg]; if (this.bgOf !== bg) { this.bgOf = bg; this.bgNight = null; } if (!this.bgNight) { const n = layer(bg.width, H); n.drawImage(bg, 0, 0); n.globalCompositeOperation = 'multiply'; n.fillStyle = this.view.theme.battle; n.fillRect(0, 0, n.canvas.width, H); this.bgNight = n.canvas; }
    g.save(); g.translate(this.shake, 0); this.scenery(this.night ? this.bgNight : bg, mid, w); if (this.solo) { this.risen(dt, mid, gy); g.restore(); g.restore(); return; }
    const order = this.r.anim === 'attack' ? [this.l, this.r] : [this.r, this.l];
    for (const o of order) {
      const x = mid + o.x + o.dx, name = `${o.id}_battle_${o.anim}`, a = anims[name]; if (o.part <= 0) continue; g.fillStyle = S('map.shadow'); g.beginPath(); g.ellipse(Math.round(x), gy, N('map.ringW') * 2 * o.part, N('map.ringH'), 0, 0, Math.PI * 2); g.fill();
      const i = o.anim === 'idle' ? (still ? 0 : frameAt(a, this.clock)) : o.i; if (o.part >= 1) { this.pose(g, o, name, i, x, gy); continue; }
      const b = o.buf, { width: W, height: D } = b.canvas; b.clearRect(0, 0, W, D); this.pose(b, o, name, i, o.echo ? W - a.ox : a.ox, a.oy); const d = b.getImageData(0, 0, W, D); for (let q = 0; q < D; q++) for (let p = 0; p < W; p++) { const n = Math.sin(p * Math.E * Math.E + q * Math.PI * Math.PI * Math.E) * W; if (n - Math.floor(n) > o.part * 2 - q / D) d.data[(q * W + p) * 4 + 3] = 0; } b.putImageData(d, 0, 0); g.drawImage(b.canvas, Math.round(x) - (o.echo ? W - a.ox : a.ox), gy - a.oy); // eslint-disable-line no-magic-numbers -- RGBA layout
    }
    this.fx = this.fx.filter(f => {
      if (f.kind === 'orb') { const cs = f.colors.split(' '), R = N('battle.orb') + (still ? 0 : Math.round(Math.sin(this.clock / N('battle.sparkMs')))); cs.forEach((c, i) => { g.fillStyle = c; g.beginPath(); g.arc(Math.round(mid + f.x), Math.round(gy + f.y), R * (1 - i / cs.length), 0, Math.PI * 2); g.fill(); }); return true; }
      if (f.kind === 'thrown') { const z = sheets.icons.size; g.save(); g.translate(Math.round(mid + f.x), Math.round(gy + f.y)); g.rotate(Math.floor(this.clock / N('battle.throwTurnMs')) * f.dir * Math.PI / 2); this.view.icon(f.icon, -z / 2, -z / 2); g.restore(); return true; }
      if (f.kind === 'arrow') { const y = Math.round(gy + f.y), L = N('battle.arrowLen'), x = Math.round(mid + f.x); g.fillStyle = S('battle.barFrame'); g.fillRect(f.dir > 0 ? x - L - 1 : x - 1, y - 1, L + 2, 2 + 2); g.fillStyle = S('battle.arrowColor'); g.fillRect(f.dir > 0 ? x - L : x, y, L, 2); g.fillStyle = S('battle.arrowTip'); g.fillRect(x - 2, y - 1, 2 + 2, 2 + 2); return true; }
      f.t += dt; const x = mid + f.who.x + f.who.dx;
      if (f.kind === 'spark') { const s = sheets.spark, i = Math.floor(f.t / N('battle.sparkMs')); if (i * s.w >= img.spark.width) return false; g.drawImage(img.spark, i * s.w, 0, s.w, s.h, Math.round(x - s.w / 2), Math.round(gy + N('battle.sparkY') - s.h / 2), s.w, s.h); return true; }
      const k = f.t / N('battle.numberMs'); if (k >= 1) return false; const rise = ease(Math.min(1, k * 2)) * N('battle.numberRise'), y = Math.round(gy + N('battle.numberY') - rise);
      if (f.kind === 'number') { const d = sheets.digits, str = String(f.n); [...str].forEach((c, j) => g.drawImage(img.digits, Number(c) * d.w, 0, d.w, d.h, Math.round(x + (j - str.length / 2) * d.w), y, d.w, d.h)); } else this.view.text(f.text, Math.round(x), f.high ? y - 2 : y + sheets.digits.h, S('css.gold')); return true;
    });
    g.restore(); if (this.flash > 0) { g.globalAlpha = this.flash; g.fillStyle = S('battle.critFlash'); g.fillRect(0, 0, w, H); g.globalAlpha = 1; }
    g.restore(); if (this.wipe < 1) return; const high = top >= N('battle.plateH'), reach = Math.min(mid - N('battle.barMargin'), N(high ? 'battle.stripMax' : 'battle.wideMax')), W = Math.min(N('battle.plateW'), reach - N('battle.barMargin')), y = high ? top - N('battle.plateH') : top + N('battle.plateTop'); this.bar(this.l, mid - reach, y, false, W); this.bar(this.r, mid + reach - W, y, true, W);
  }
  scenery(bg, mid, w) { const g = this.view.g, span = Math.ceil((w / bg.width - 1) / 2) + 1; for (let i = -span; i <= span; i++) { g.save(); g.translate(mid + i * bg.width, 0); if (i % 2) g.scale(-1, 1); g.drawImage(bg, -bg.width / 2, 0); g.restore(); } }
  stripW(mid) { return Math.min(mid - N('battle.barMargin'), N('battle.stripMax')); }
  strip(mid, y, H) {      // what each side is holding, how much of it is left, and what it is rolling for
    const g = this.view.g, W = this.stripW(mid), tight = W < N('battle.stripTight'), pad = N('battle.stripPad'), line = N('battle.stripLine'), z = sheets.icons.size;
    for (const [o, x] of [[this.l, mid - W], [this.r, mid]]) {
      const q = o.info; this.view.frame(o.side === 'ally' ? 'plate' : 'plate_foe', x, y, W, H); if (tight) { const rows = [[o.weapon ? o.weapon.name : T('unarmed'), 'css.ink'], q ? [T(q.times > 1 ? 'battle.twice' : 'battle.damage', q), 'css.gold'] : [T('stat.nocounter'), 'css.soft'], q && [T('battle.odds', q), 'css.ink'], q && o.side === 'ally' && [T('battle.left', { n: Math.max(0, o.left) }), o.left <= 2 ? 'css.gold' : 'css.soft']].filter(Boolean); rows.forEach(([s, c], i) => this.view.text(s, x + pad, y + line * (i + 1) - 1, S(c), 'left')); continue; } if (o.weapon) this.view.icon(o.weapon.icon, x + pad, y + pad); const X = x + pad * 2 + z - 2; this.view.text(o.weapon ? o.weapon.name : T('unarmed'), X, y + line + 2, S('css.ink'), 'left'); if (q && o.side === 'ally') this.view.text(T('battle.left', { n: Math.max(0, o.left) }), X, y + line * 2, S(o.left <= 2 ? 'css.gold' : 'css.soft'), 'left');
      if (!q) { this.view.text(T('stat.nocounter'), x + pad, y + H - pad, S('css.soft'), 'left'); continue; } const odds = T('battle.odds', q), room = W - pad * (2 + 1) - this.view.width(odds), many = q.times > 1, full = T(many ? 'battle.twice' : 'battle.damage', q); this.view.text(this.view.width(full) <= room ? full : T(many ? 'battle.twice.short' : 'battle.damage.short', q), x + pad, y + H - pad, S('css.gold'), 'left'); this.view.text(odds, x + W - pad, y + H - pad, S('css.ink'), 'right');
    } g.globalAlpha = 1;
  }
  /* promotion: the old figure burns white, the new one steps out of it */
  async promote(from, to, dark = false) {
    const was = sound.want; if (dark) play('unmask'); else tune('rise', true);
    this.solo = { from, to, white: 0, swapped: false, k: 0, dark, glow: S(dark ? 'promote.dark' : 'promote.glow') }; this.fx = []; this.shake = 0; this.flash = 0; this.night = true; this.clock = 0; this.on = true; await tween(N('battle.wipeMs'), k => { this.wipe = ease(k); }); await wait(N('promote.holdMs')); play('lamp');
    await tween(N('promote.riseMs'), k => { this.solo.white = this.solo.k = k; }); this.solo.swapped = true; play(dark ? 'cry.hollow' : 'level'); await tween(N('promote.riseMs'), k => { this.solo.white = 1 - k; }); await wait(N('promote.holdMs') * 2); await tween(N('battle.wipeMs'), k => { this.wipe = 1 - ease(k); }); this.on = false; this.solo = null; if (!dark) tune(was);
  }
  risen(dt, mid, gy) {
    const g = this.view.g, o = this.solo, name = `${o.swapped ? o.to : o.from}_battle_idle`, a = anims[name], i = still ? 0 : frameAt(a, this.clock), b = layer(a.w, a.h); drawAnim(b, img[name], name, i, 0, a.ox, a.oy); b.globalCompositeOperation = 'source-atop'; b.globalAlpha = o.white; b.fillStyle = o.glow; b.fillRect(0, 0, a.w, a.h);
    g.globalCompositeOperation = o.dark ? 'multiply' : 'lighter'; g.fillStyle = o.dark ? o.glow : S('light.glowColor'); g.globalAlpha = o.white / 2; for (const k of [1, 1 / 2]) { g.beginPath(); g.ellipse(mid, gy - a.h * k / 2, a.h / 2 * k, a.h * k * (2 / (2 + 1)), 0, 0, Math.PI * 2); g.fill(); } g.globalAlpha = 1; g.globalCompositeOperation = 'source-over';
    g.fillStyle = S('map.shadow'); g.beginPath(); g.ellipse(mid, gy, N('map.ringW') * 2, N('map.ringH'), 0, 0, Math.PI * 2); g.fill(); g.drawImage(b.canvas, mid - a.ox, gy - a.oy);
    const n = N('promote.motes'); g.fillStyle = o.glow; for (let j = 0; j < n; j++) { const life = (this.clock / N('promote.riseMs') + j * Math.E) % 1; if (life > o.k && !o.swapped) continue; const x = mid + Math.sin(j * Math.PI * Math.E) * a.w / 2 / 2; g.fillRect(Math.round(x + Math.sin(life * Math.PI * 2 + j) * 2), Math.round(gy - life * a.h), life < 1 / 2 ? 2 : 1, life < 1 / 2 ? 2 : 1); }
  }
  /* the party round the fire between chapters */
  camp(now, party, theme) {
    const g = this.view.g, { width: w, height: h } = this.view.cv, gy = N('battle.groundY'), short = document.body.classList.contains('dock'), mid = Math.round(short ? (w - this.view.inset.r / this.view.px) / 2 : w / 2), step = Math.min(N('camp.step'), Math.floor(w / (party.length + 1))), y = short ? Math.max(0, Math.round((h - N('battle.height')) / 2)) : N('camp.height') - gy;
    g.fillStyle = S('css.sky'); g.fillRect(0, 0, w, h); g.save(); g.translate(0, y); this.scenery(img[themes[theme].bg], mid, w); g.fillStyle = S('css.ground'); g.fillRect(0, N('battle.height'), w, h);
    party.forEach((id, i) => { const name = `${id}_battle_idle`, x = Math.round(mid + (i - (party.length - 1) / 2) * step); g.fillStyle = S('map.shadow'); g.beginPath(); g.ellipse(x, gy, N('map.ringW') * 2, N('map.ringH'), 0, 0, Math.PI * 2); g.fill(); drawAnim(g, img[name], name, still ? 0 : frameAt(anims[name], now + i * N('map.panMs')), 0, x, gy); }); g.restore();
  }
  title(now) {
    const g = this.view.g, { width: w, height: h } = this.view.cv, mid = Math.round(w / 2), gy = N('battle.groundY'); g.fillStyle = S('css.sky'); g.fillRect(0, 0, w, h); g.save(); g.translate(0, h - N('battle.height')); this.scenery(img[themes[S('title.theme')].bg], mid, w);
    for (const c of S('title.cast').split(' ')) { const [id, dx] = c.split(':'), name = `${id}_battle_idle`, x = mid + Number(dx); g.fillStyle = S('map.shadow'); g.beginPath(); g.ellipse(x, gy, N('map.ringW') * 2, N('map.ringH'), 0, 0, Math.PI * 2); g.fill(); drawAnim(g, img[name], name, still ? 0 : frameAt(anims[name], now - Number(dx) * 2), 0, x, gy); } g.restore();
  }
  bar(o, x, y, right, w) {
    const g = this.view.g, H = N('battle.plateH'), p = N('battle.platePad'), bw = w - p * 2, bh = N('battle.barH'), by = y + H - p - bh, f = Math.round(bw * Math.max(0, o.shown) / o.max); this.view.frame(o.side === 'ally' ? 'plate' : 'plate_foe', x, y, w, H);
    g.fillStyle = S('battle.barFrame'); g.fillRect(x + p - 1, by - 1, bw + 2, bh + 2); g.fillStyle = S('battle.barEmpty'); g.fillRect(x + p, by, bw, bh); g.fillStyle = S(o.side === 'ally' ? 'css.ally' : 'css.foe'); g.fillRect(right ? x + p + bw - f : x + p, by, f, bh); g.fillStyle = S('battle.critFlash'); g.globalAlpha = 1 / 2; g.fillRect(right ? x + p + bw - f : x + p, by, f, 1); g.globalAlpha = 1;
    this.view.text(o.name, right ? x + w - p : x + p, by - 2 - 2, S('css.ink'), right ? 'right' : 'left'); this.view.text(String(Math.ceil(Math.max(0, o.shown))), right ? x + p : x + w - p, by - 2 - 2, S('css.gold'), right ? 'left' : 'right');
  }
}
