/* The side-view battle scene. Heroes stand left, foes right, whoever started it. */
import { S, N, T, img, anims, sheets } from './data.js';
import { layer, drawAnim, frameAt, still } from './view.js';
import { tween, wait, ease } from './clock.js';
import { play } from './sound.js';

export class Battle {
  constructor(view) { this.view = view; this.on = false; }
  actor(u, hp) { const id = u.id, a = anims[`${id}_battle_idle`]; return { uid: u.uid, id, name: this.view.game.base(u).name, side: u.side, hp, shown: hp, max: u.max, anim: 'idle', i: 0, dx: 0, part: 1, x: N(u.side === 'ally' ? 'battle.allyX' : 'battle.foeX'), weapon: this.view.game.weapon(u).name, ranged: this.view.game.weapon(u).min > 1, buf: layer(a.w, a.h, true) }; }
  /* strikes come from the rules, already decided; this only shows them */
  async run(a, b, hpA, hpB, result, night) {
    const left = a.side === 'ally' ? a : b, right = left === a ? b : a; this.l = this.actor(left, left === a ? hpA : hpB); this.r = this.actor(right, right === a ? hpA : hpB); this.fx = []; this.shake = 0; this.flash = 0; this.wipe = 0; this.night = night; this.clock = 0;
    const f = result.forecast, info = q => q && { ...q }; this.l.info = info(left === a ? f.a : f.d); this.r.info = info(right === a ? f.a : f.d); this.on = true;
    await tween(N('battle.wipeMs'), k => { this.wipe = ease(k); }); await wait(N('battle.openMs'));
    for (const s of result.strikes) { const by = this.l.uid === s.by ? this.l : this.r; await this.strike(by, by === this.l ? this.r : this.l, s); await wait(N('battle.gapMs')); }
    await wait(N('battle.closeMs')); await tween(N('battle.wipeMs'), k => { this.wipe = 1 - ease(k); }); this.on = false;
  }
  async play(who, name, onHit) {
    const a = anims[`${who.id}_battle_${name}`]; who.anim = name;
    for (let i = 0; i < a.frames.length; i++) { who.i = i; const from = who.dx, to = a.frames[i].dx; if (a.frames[i].hit && onHit) onHit(); await tween(a.frames[i].ms, k => { who.dx = from + (to - from) * k; }); }
    who.anim = 'idle'; who.i = 0; who.dx = 0;
  }
  async strike(by, to, s) {
    let landed = null; play(by.ranged ? 'bow' : 'swing');
    await this.play(by, 'attack', () => { landed = this.land(by, to, s); }); await landed;
  }
  async land(by, to, s) {
    if (by.ranged) { const dir = by === this.l ? 1 : -1, arrow = { kind: 'arrow', x: by.x + dir * N('battle.arrowFrom'), dir }; this.fx.push(arrow); const from = arrow.x, end = to.x + (s.hit ? 0 : dir * this.view.cv.width / 2); await tween(N('battle.flightMs') * (s.hit ? 1 : 2), k => { arrow.x = from + (end - from) * k; }); this.fx = this.fx.filter(f => f !== arrow); }
    if (!s.hit) { play('miss'); this.fx.push({ kind: 'text', text: T('miss'), who: to, t: 0 }); const back = to === this.l ? -1 : 1; await tween(N('battle.dodgeMs'), k => { to.dx = back * Math.sin(k * Math.PI) * N('battle.dodgePx'); }); return; }
    play(s.crit ? 'crit' : 'hit'); this.fx.push({ kind: 'spark', who: to, t: 0 }, { kind: 'number', n: s.damage, who: to, t: 0 }); if (s.crit) this.fx.push({ kind: 'text', text: T('critical'), who: to, t: 0, high: true });
    const push = N(s.crit ? 'battle.critShakePx' : 'battle.shakePx'); if (!still) tween(N('battle.shakeMs'), k => { this.shake = k < 1 ? (Math.floor(k * (2 + 2)) % 2 ? push : -push) : 0; this.flash = s.crit ? 1 - k : 0; });
    const start = to.shown; to.hp = s.hp; const drain = tween(N('battle.barMs'), k => { to.shown = start + (s.hp - start) * ease(k); });
    await Promise.all([this.play(to, 'hurt'), drain]); if (s.hp <= 0) { play('fall'); await tween(N('battle.fadeMs'), k => { to.part = 1 - k; }); }
  }
  draw(dt) {
    const g = this.view.g, { width: w, height: h } = this.view.cv, H = N('battle.height'), mid = Math.round(w / 2), gy = N('battle.groundY'); this.clock += dt;
    const strip = h - H >= N('battle.stripH') ? N('battle.stripH') : 0, top = Math.max(0, Math.round((h - H - strip) / 2)), open = Math.round(H / 2 * this.wipe); if (open < 1) return;
    g.save(); g.globalAlpha = this.wipe * N('battle.surroundAlpha'); g.fillStyle = S('battle.surround'); g.fillRect(0, 0, w, h); g.globalAlpha = 1; if (strip && this.wipe >= 1) this.strip(mid, top + H); g.beginPath(); g.rect(0, top + H / 2 - open, w, open * 2); g.clip(); g.translate(0, top);
    if (!this.bgNight) { const n = layer(img.battle_bg.width, H); n.drawImage(img.battle_bg, 0, 0); n.globalCompositeOperation = 'multiply'; n.fillStyle = S('battle.nightTint'); n.fillRect(0, 0, n.canvas.width, H); this.bgNight = n.canvas; }
    g.save(); g.translate(this.shake, 0); this.scenery(this.night ? this.bgNight : img.battle_bg, mid, w);
    const order = this.r.anim === 'attack' ? [this.l, this.r] : [this.r, this.l];
    for (const o of order) {
      const x = mid + o.x + o.dx, name = `${o.id}_battle_${o.anim}`, a = anims[name]; if (o.part <= 0) continue; g.fillStyle = S('map.shadow'); g.beginPath(); g.ellipse(Math.round(x), gy, N('map.ringW') * 2 * o.part, N('map.ringH'), 0, 0, Math.PI * 2); g.fill();
      const i = o.anim === 'idle' ? (still ? 0 : frameAt(a, this.clock)) : o.i; if (o.part >= 1) { drawAnim(g, img[name], name, i, 0, x, gy); continue; }
      const b = o.buf, { width: W, height: D } = b.canvas; b.clearRect(0, 0, W, D); drawAnim(b, img[name], name, i, 0, a.ox, a.oy); const d = b.getImageData(0, 0, W, D); for (let q = 0; q < D; q++) for (let p = 0; p < W; p++) { const n = Math.sin(p * Math.E * Math.E + q * Math.PI * Math.PI * Math.E) * W; if (n - Math.floor(n) > o.part * 2 - q / D) d.data[(q * W + p) * 4 + 3] = 0; } b.putImageData(d, 0, 0); g.drawImage(b.canvas, Math.round(x) - a.ox, gy - a.oy); // eslint-disable-line no-magic-numbers -- RGBA layout
    }
    this.fx = this.fx.filter(f => {
      if (f.kind === 'arrow') { const y = gy + N('battle.arrowY'), L = N('battle.arrowLen'), x = Math.round(mid + f.x); g.fillStyle = S('battle.barFrame'); g.fillRect(f.dir > 0 ? x - L - 1 : x - 1, y - 1, L + 2, 2 + 2); g.fillStyle = S('battle.arrowColor'); g.fillRect(f.dir > 0 ? x - L : x, y, L, 2); g.fillStyle = S('battle.arrowTip'); g.fillRect(x - 2, y - 1, 2 + 2, 2 + 2); return true; }
      f.t += dt; const x = mid + f.who.x + f.who.dx;
      if (f.kind === 'spark') { const s = sheets.spark, i = Math.floor(f.t / N('battle.sparkMs')); if (i * s.w >= img.spark.width) return false; g.drawImage(img.spark, i * s.w, 0, s.w, s.h, Math.round(x - s.w / 2), Math.round(gy + N('battle.sparkY') - s.h / 2), s.w, s.h); return true; }
      const k = f.t / N('battle.numberMs'); if (k >= 1) return false; const rise = ease(Math.min(1, k * 2)) * N('battle.numberRise'), y = Math.round(gy + N('battle.numberY') - rise);
      if (f.kind === 'number') { const d = sheets.digits, str = String(f.n); [...str].forEach((c, j) => g.drawImage(img.digits, Number(c) * d.w, 0, d.w, d.h, Math.round(x + (j - str.length / 2) * d.w), y, d.w, d.h)); } else this.view.text(f.text, Math.round(x), f.high ? y - 2 : y + sheets.digits.h, S('css.gold')); return true;
    });
    g.restore(); if (this.flash > 0) { g.globalAlpha = this.flash; g.fillStyle = S('battle.critFlash'); g.fillRect(0, 0, w, H); g.globalAlpha = 1; }
    const pad = Math.max(N('battle.barMargin'), mid - Math.round(img.battle_bg.width / (2 + 1))), bw = N('battle.barW'); this.bar(this.l, pad, false); this.bar(this.r, w - pad - bw, true); g.restore();
  }
  scenery(bg, mid, w) { const g = this.view.g, span = Math.ceil((w / bg.width - 1) / 2) + 1; for (let i = -span; i <= span; i++) { g.save(); g.translate(mid + i * bg.width, 0); if (i % 2) g.scale(-1, 1); g.drawImage(bg, -bg.width / 2, 0); g.restore(); } }
  strip(mid, y) {      // what each side is rolling for
    const g = this.view.g, W = Math.min(mid, N('battle.stripMax')), H = N('battle.stripH'), pad = N('battle.stripPad'), line = N('battle.stripLine'); g.fillStyle = S('css.line'); g.fillRect(mid - W, y, W * 2, H); g.fillStyle = S('css.panel'); g.fillRect(mid - W, y, W - 1, H - 2); g.fillRect(mid + 1, y, W - 1, H - 2);
    for (const [o, x] of [[this.l, mid - W + pad], [this.r, mid + pad]]) { const q = o.info, rows = q ? [o.weapon, T(q.times > 1 ? 'battle.twice' : 'battle.damage', q), T('battle.odds', q)] : [o.weapon, T('stat.nocounter')]; rows.forEach((s, i) => this.view.text(s, x, y + line * (i + 1), S(i ? 'css.ink' : 'css.gold'), 'left')); }
  }
  title(now) {
    const g = this.view.g, { width: w, height: h } = this.view.cv, mid = Math.round(w / 2), gy = N('battle.groundY'); g.fillStyle = S('css.sky'); g.fillRect(0, 0, w, h); g.save(); g.translate(0, h - N('battle.height')); this.scenery(img.battle_bg, mid, w);
    for (const c of S('title.cast').split(' ')) { const [id, dx] = c.split(':'), name = `${id}_battle_idle`, x = mid + Number(dx); g.fillStyle = S('map.shadow'); g.beginPath(); g.ellipse(x, gy, N('map.ringW') * 2, N('map.ringH'), 0, 0, Math.PI * 2); g.fill(); drawAnim(g, img[name], name, still ? 0 : frameAt(anims[name], now - Number(dx) * 2), 0, x, gy); } g.restore();
  }
  bar(o, x, right) {
    const g = this.view.g, w = N('battle.barW'), h = N('battle.barH'), y = N('battle.barTop'); g.fillStyle = S('battle.barFrame'); g.fillRect(x - 2, y - 2, w + 2 + 2, h + 2 + 2); g.fillStyle = S('battle.barEmpty'); g.fillRect(x, y, w, h); const f = Math.round(w * Math.max(0, o.shown) / o.max); g.fillStyle = S(o.side === 'ally' ? 'css.ally' : 'css.foe'); g.fillRect(right ? x + w - f : x, y, f, h);
    this.view.text(o.name, right ? x + w : x, y - h, S('css.ink'), right ? 'right' : 'left'); this.view.text(String(Math.ceil(Math.max(0, o.shown))), right ? x : x + w, y - h, S('css.gold'), right ? 'left' : 'right');
  }
}
