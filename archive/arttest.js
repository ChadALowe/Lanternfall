/* Lanternfall art test. No tunable value lives here: text, colours, timings and layout come from data/*.xml. */
'use strict';
(async () => {
  const $ = id => document.getElementById(id);
  const xml = async f => {
    const r = await fetch(`data/${f}.xml`);
    if (!r.ok) throw new Error(f);
    return new DOMParser().parseFromString(await r.text(), 'text/xml');
  };
  const image = n => new Promise((ok, no) => { const i = new Image(); i.onload = () => ok(i); i.onerror = () => no(new Error(n)); i.src = `assets/${n}.png`; });
  const num = (el, a) => Number(el.getAttribute(a));
  const pair = s => s.split(',').map(Number);
  const layer = (w, h) => { const c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d'); g.imageSmoothingEnabled = false; return g; };
  const still = matchMedia('(prefers-reduced-motion: reduce)').matches;

  let ui, pal, spr, mapx;
  try { [ui, pal, spr, mapx] = await Promise.all(['ui', 'palette', 'sprites', 'map'].map(xml)); }
  catch (e) { $('err').hidden = false; throw e; }
  const keys = Object.fromEntries([...ui.querySelectorAll('key')].map(k => [k.getAttribute('name'), k.getAttribute('value')]));
  const texts = Object.fromEntries([...ui.querySelectorAll('text')].map(t => [t.getAttribute('name'), t.textContent]));
  const S = n => { if (!(n in keys)) throw new Error(`Missing key ${n}`); return keys[n]; };
  const N = n => Number(S(n));
  const T = n => { if (!(n in texts)) throw new Error(`Missing text ${n}`); return texts[n]; };
  Object.keys(keys).filter(k => k.startsWith('css.')).forEach(k => document.documentElement.style.setProperty(k.replace('css.', '--'), keys[k]));
  document.querySelectorAll('[data-t]').forEach(e => { e.textContent = T(e.dataset.t); });
  document.querySelectorAll('[data-label]').forEach(e => e.setAttribute('aria-label', T(e.dataset.label)));

  // Animations: frame lists straight from sprites.xml
  const anims = {};
  for (const a of spr.querySelectorAll('anim')) {
    const v = spr.querySelector(`view[id="${a.getAttribute('view')}"]`);
    const frames = [...a.querySelectorAll('f')].map(f => ({ ms: num(f, 'ms'), dx: num(f, 'dx'), hit: f.hasAttribute('hit') }));
    anims[a.getAttribute('id')] = { id: a.getAttribute('id'), frames, w: num(v, 'w'), h: num(v, 'h'), ox: num(v, 'originX'), oy: num(v, 'groundY'), total: frames.reduce((s, f) => s + f.ms, 0), turns: (a.getAttribute('turns') || '0').split(' ') };
  }
  const props = Object.fromEntries([...ui.querySelectorAll('sprite')].map(p => [p.getAttribute('id'), { ox: num(p, 'ox'), oy: num(p, 'oy'), light: p.hasAttribute('lights') ? pair(p.getAttribute('lights')) : null }]));
  const sheet = id => { const e = ui.querySelector(`sheet[id="${id}"]`); return { w: num(e, 'w'), h: num(e, 'h') }; };
  const names = ['tiles', 'battle_bg', 'wren_portrait', 'digits', 'spark', ...Object.keys(anims).filter(k => !(k in props)), ...Object.keys(props)];
  const img = {};
  try { (await Promise.all(names.map(image))).forEach((im, i) => { img[names[i]] = im; }); }
  catch (e) { $('err').hidden = false; $('err').textContent = T('error'); throw e; }
  document.querySelector('main').hidden = false;

  const frameAt = (a, t) => { let k = t % a.total; for (let i = 0; i < a.frames.length; i++) { if (k < a.frames[i].ms) return i; k -= a.frames[i].ms; } return 0; };
  const drawAnim = (g, id, i, row, x, y) => { const a = anims[id]; g.drawImage(img[id], i * a.w, row * a.h, a.w, a.h, Math.round(x) - a.ox, Math.round(y) - a.oy, a.w, a.h); };

  // Whole-pixel scaling: one art pixel always covers the same number of screen pixels
  const fit = (cv, artH) => {
    const dpr = devicePixelRatio || 1, css = cv.parentElement.clientWidth, small = css < N('zoom.breakpoint');
    const px = Math.max(1, Math.round(dpr * N(small ? 'zoom.small' : 'zoom.large')));
    cv.width = Math.ceil(css * dpr / px); cv.height = artH; cv.style.width = `${cv.width * px / dpr}px`; cv.style.height = `${artH * px / dpr}px`;
    const g = cv.getContext('2d'); g.imageSmoothingEnabled = false; return { g, px: px / dpr, small };
  };

  /* ---------- map ---------- */
  const m = mapx.documentElement, TILE = num(m, 'tile'), HALF = TILE / 2, rows = [...m.querySelectorAll('row')].map(r => r.textContent), MH = rows.length, MW = rows[0].length;
  const at = (x, y) => rows[Math.min(Math.max(y, 0), MH - 1)][Math.min(Math.max(x, 0), MW - 1)];
  const atlas = ui.querySelector('atlas'), A = n => num(atlas, n), decor = atlas.getAttribute('decorOrder').split(' ');
  const pick = (x, y) => { const s = Math.sin(x * Math.E + y * Math.PI * Math.E) * A('variants') * TILE; return Math.floor((s - Math.floor(s)) * A('variants')); };
  const FULL = A('variants') - 1, CORNERS = [[0, 0], [1, 0], [0, 1], [1, 1]];
  const ground = Array.from({ length: A('waterFrames') }, (_, t) => {
    const g = layer(MW * TILE, MH * TILE), put = (c, r, x, y) => g.drawImage(img.tiles, c * TILE, r * TILE, TILE, TILE, x, y, TILE, TILE);
    for (let y = 0; y < MH; y++) for (let x = 0; x < MW; x++) put(pick(x, y), A('grass'), x * TILE, y * TILE);
    for (const [ch, edge, full] of [['t', A('tall'), A('tall')], ['p', A('path'), A('pathFull')], ['w', A('water') + t, A('waterFull') + t]])
      for (let y = -1; y < MH; y++) for (let x = -1; x < MW; x++) {
        const k = CORNERS.reduce((s, [dx, dy], i) => s + (at(x + dx, y + dy) === ch ? 1 << i : 0), 0);
        if (k) put(k === FULL && full !== edge ? pick(x, y) : k, k === FULL ? full : edge, x * TILE + HALF, y * TILE + HALF);
      }
    m.querySelectorAll('decor').forEach(d => d.getAttribute('at').split(' ').map(pair).forEach(([x, y]) => put(decor.indexOf(d.getAttribute('id')), A('decor'), x * TILE, y * TILE)));
    return g.canvas;
  });
  const items = [...m.querySelectorAll('prop')].map(p => ({ id: p.getAttribute('id'), x: num(p, 'x') * TILE + HALF, y: num(p, 'y') * TILE + (p.hasAttribute('flat') ? HALF : N('map.footY')), flat: p.hasAttribute('flat') }));
  const foe = m.querySelector('enemy'), foeAt = [num(foe, 'x'), num(foe, 'y')];
  const solid = new Set([...m.querySelectorAll('prop[solid]')].flatMap(p => p.getAttribute('solid').split(' '))); solid.add(foeAt.join());
  const bridge = new Set(m.getAttribute('bridge').split(' '));
  const open = (x, y) => x >= 0 && y >= 0 && x < MW && y < MH && !solid.has(`${x},${y}`) && (!m.getAttribute('blocked').includes(at(x, y)) || bridge.has(`${x},${y}`));
  const DIRS = [[1, 0], [0, 1], [-1, 0], [0, -1]];      // same order as the sprite rows
  const wren = { x: num(m, 'startX'), y: num(m, 'startY'), face: 1, path: [], t: 0 }; let mark = null, mode = S('light.start');
  const route = (tx, ty) => {
    const from = [wren.x, wren.y], came = new Map([[from.join(), null]]), q = [from];
    while (q.length) {
      const c = q.shift(); if (c[0] === tx && c[1] === ty) { const out = []; let k = c; while (came.get(k.join())) { out.unshift(k); k = came.get(k.join()); } return out; }
      for (const [dx, dy] of DIRS) { const n = [c[0] + dx, c[1] + dy]; if (open(...n) && !came.has(n.join())) { came.set(n.join(), c); q.push(n); } }
    }
    return [];
  };
  let mv, cam = null;
  const go = (x, y) => { const rest = wren.path.slice(0, 1); if (rest.length) { const [hx, hy] = [wren.x, wren.y];[wren.x, wren.y] = rest[0]; const r = route(x, y);[wren.x, wren.y] = [hx, hy]; wren.path = [...rest, ...r]; } else wren.path = route(x, y); mark = wren.path.length ? [x, y] : null; };
  $('map').addEventListener('click', e => { const b = $('map').getBoundingClientRect(); go(Math.floor(((e.clientX - b.left) / mv.px + cam.x) / TILE), Math.floor(((e.clientY - b.top) / mv.px + cam.y) / TILE)); });
  $('map').addEventListener('keydown', e => { const i = ['ArrowRight', 'ArrowDown', 'ArrowLeft', 'ArrowUp'].indexOf(e.key); if (i < 0) return; e.preventDefault(); if (!wren.path.length) { wren.face = i; const n = [wren.x + DIRS[i][0], wren.y + DIRS[i][1]]; if (open(...n)) go(...n); } });
  const lightBtns = ['day', 'dusk', 'night'].map(k => { const b = document.createElement('button'); b.id = `light-${k}`; b.textContent = T(`light.${k}`); b.onclick = () => { mode = k; lightBtns.forEach(o => o.setAttribute('aria-pressed', o === b)); }; b.setAttribute('aria-pressed', k === mode); $('lights').append(b); return b; });

  // Lantern light: hard rings with dithered seams, so lit scenes still read as pixel art
  const rings = S('light.rings').split(' ').map(r => { const [k, c] = r.split(':'); return { k: Number(k), rgb: c.slice(1).match(/../g).map(h => parseInt(h, 16)) }; });
  const halo = r => {
    const g = layer(r * 2, r * 2), d = g.createImageData(r * 2, r * 2), band = N('light.ditherBand');
    for (let y = 0; y < r * 2; y++) for (let x = 0; x < r * 2; x++) {
      const wob = ((x + y) % 2 ? 1 : 0) * band / 2 + ((x % 2) && (y % 2) ? band / 2 : 0), q = (Math.hypot(x - r, y - r) + wob) / r, hit = rings.filter(o => q < o.k).pop();
      if (hit) d.data.set([...hit.rgb, 255], (y * r * 2 + x) * 4); // eslint-disable-line no-magic-numbers -- RGBA layout
    }
    g.putImageData(d, 0, 0); return g.canvas;
  };
  const halos = new Map(), haloFor = r => { if (!halos.has(r)) halos.set(r, halo(r)); return halos.get(r); };
  let shade = null;
  const drawLight = (g, now, lights) => {
    if (mode === 'day') return;
    const { width: w, height: h } = g.canvas; if (!shade || shade.canvas.width !== w || shade.canvas.height !== h) shade = layer(w, h);
    shade.globalCompositeOperation = 'source-over'; shade.fillStyle = S(`light.${mode}.tint`); shade.fillRect(0, 0, w, h); shade.globalCompositeOperation = 'lighten';
    lights.forEach(([x, y, r], i) => { const f = still ? 0 : Math.round(Math.sin(now / N('light.flickerMs') + i * 2) * N('light.flickerPx') / 2); const c = haloFor(r + f); shade.drawImage(c, Math.round(x) - r - f, Math.round(y) - r - f); });
    g.globalCompositeOperation = 'multiply'; g.drawImage(shade.canvas, 0, 0); g.globalCompositeOperation = 'lighter'; g.fillStyle = S('light.glowColor');
    for (const [x, y, r] of lights) for (const k of [1, 2]) { g.globalAlpha = N(`light.${mode}.glow`) / (k + 1); g.beginPath(); g.arc(Math.round(x), Math.round(y), r / (k * 2 + 1), 0, Math.PI * 2); g.fill(); }
    g.globalAlpha = 1; g.globalCompositeOperation = 'source-over';
  };
  const drawMap = (now, dt) => {
    const g = mv.g, { width: w, height: h } = g.canvas; let wx = wren.x, wy = wren.y, moving = false;
    if (wren.path.length) {
      wren.t += dt / N('map.stepMs');
      while (wren.t >= 1 && wren.path.length) { [wren.x, wren.y] = wren.path.shift(); wren.t -= 1; }
      if (wren.path.length) { const [nx, ny] = wren.path[0]; wren.face = DIRS.findIndex(d => d[0] === nx - wren.x && d[1] === ny - wren.y); wx = wren.x + (nx - wren.x) * wren.t; wy = wren.y + (ny - wren.y) * wren.t; moving = true; }
      else { wren.t = 0; mark = null; wx = wren.x; wy = wren.y; }
    }
    const px = wx * TILE + HALF, py = wy * TILE + N('map.footY'), lim = (v, view, size) => size <= view ? (size - view) / 2 : Math.min(Math.max(v, 0), size - view);
    const goal = { x: lim(px - w / 2, w, MW * TILE), y: lim(py - h / 2 - HALF, h, MH * TILE) }, e = still ? 1 : 1 - (1 - N('map.cameraEase')) ** (dt * 60 / 1000); // eslint-disable-line no-magic-numbers -- ms to 60 Hz ticks
    cam = cam ? { x: cam.x + (goal.x - cam.x) * e, y: cam.y + (goal.y - cam.y) * e } : goal; const cx = Math.round(cam.x), cy = Math.round(cam.y);
    g.fillStyle = S('css.panel'); g.fillRect(0, 0, w, h); g.drawImage(ground[still ? 0 : Math.floor(now / N('map.waterMs')) % ground.length], -cx, -cy);
    const sprite = p => g.drawImage(img[p.id], p.x - props[p.id].ox - cx, p.y - props[p.id].oy - cy); items.filter(p => p.flat).forEach(sprite);
    if (mark) { const i = N('map.markInset') + (Math.floor(now / N('map.markMs')) % 2), a = N('map.markArm'), x = mark[0] * TILE - cx, y = mark[1] * TILE - cy; g.fillStyle = S('map.markColor'); for (const [sx, sy] of CORNERS) { const X = sx ? x + TILE - i : x + i, Y = sy ? y + TILE - i : y + i; g.fillRect(sx ? X - a : X, sy ? Y - 2 : Y, a, 2); g.fillRect(sx ? X - 2 : X, sy ? Y - a : Y, 2, a); } }
    const shadow = (x, y) => { g.fillStyle = S('map.shadowColor'); g.beginPath(); g.ellipse(Math.round(x) - cx, Math.round(y) - cy, N('map.shadowW'), N('map.shadowH'), 0, 0, Math.PI * 2); g.fill(); };
    const fx = foeAt[0] * TILE + HALF, fy = foeAt[1] * TILE + N('map.footY'), id = moving ? 'wren_map_walk' : 'wren_map_idle', t = still && !moving ? 0 : now;
    [...items.filter(p => !p.flat).map(p => ({ y: p.y, draw: () => sprite(p) })), { y: py, draw: () => { shadow(px, py); drawAnim(g, id, frameAt(anims[id], t), wren.face, px - cx, py - cy); } }, { y: fy, draw: () => { shadow(fx, fy); drawAnim(g, 'snuffer_map_idle', frameAt(anims.snuffer_map_idle, still ? 0 : now), 0, fx - cx, fy - cy); } }].sort((a, b) => a.y - b.y).forEach(o => o.draw());
    drawLight(g, now, [[px - cx, py - N('light.wrenRise') - cy, N('light.wrenRadius')], ...items.filter(p => props[p.id].light).map(p => { const [lx, ly, r] = props[p.id].light; return [p.x - props[p.id].ox + lx - cx, p.y - props[p.id].oy + ly - cy, r]; })]);
  };

  /* ---------- battle ---------- */
  let bv, slow = false, foeHp = N('battle.foeHp'), clock = 0, ally = null, hurt = null, blow = null, gone = null; const veil = layer(anims.snuffer_battle_idle.w, anims.snuffer_battle_idle.h);
  $('hit').onclick = () => { if (!ally && !gone) ally = { t: 0, landed: false }; };
  $('slow').onclick = () => { slow = !slow; $('slow').setAttribute('aria-pressed', slow); };
  const once = (a, t) => { let k = t; for (let i = 0; i < a.frames.length; i++) { if (k < a.frames[i].ms) return i; k -= a.frames[i].ms; } return -1; };
  const bar = (g, x, hp, max, color, label, right) => {
    const w = N('battle.barW'), h = N('battle.barH'), y = N('battle.barTop'); g.fillStyle = S('battle.barFrame'); g.fillRect(x - 2, y - 2, w + 2 * 2, h + 2 * 2); g.fillStyle = S('battle.barEmpty'); g.fillRect(x, y, w, h);
    const f = Math.round(w * hp / max); g.fillStyle = color; g.fillRect(right ? x + w - f : x, y, f, h); g.font = `${TILE / 2}px "Jersey 15", monospace`; g.textAlign = right ? 'right' : 'left'; g.textBaseline = 'alphabetic'; const tx = right ? x + w : x, ty = y - h;
    g.fillStyle = S('battle.barFrame'); for (const [dx, dy] of DIRS) g.fillText(label, tx + dx, ty + dy); g.fillStyle = S('css.ink'); g.fillText(label, tx, ty);
  };
  const drawBattle = (now, real) => {
    const g = bv.g, { width: w, height: h } = g.canvas, dt = real / (slow ? N('battle.slowFactor') : 1), mid = Math.round(w / 2), gy = N('battle.groundY'); clock += dt;
    let shx = 0, wi = still ? 0 : frameAt(anims.wren_battle_idle, clock), wid = 'wren_battle_idle', wdx = 0;
    if (ally) {
      ally.t += dt; const a = anims.wren_battle_attack, i = once(a, ally.t);
      if (i < 0) ally = null; else { wid = a.id; wi = i; wdx = a.frames[i].dx; if (!ally.landed && i >= a.frames.findIndex(f => f.hit)) { ally.landed = true; hurt = { t: 0 }; blow = { t: 0 }; foeHp = Math.max(0, foeHp - N('battle.damage')); } }
    }
    if (blow) { blow.t += dt; if (blow.t > N('battle.numberMs')) { blow = null; if (!foeHp) gone = { t: 0 }; } else if (!still && blow.t < N('battle.shakeMs')) shx = Math.floor(blow.t / (N('battle.shakeMs') / (2 + 2))) % 2 ? N('battle.shakePx') : -N('battle.shakePx'); }
    const bg = img.battle_bg, scale = Math.max(1, Math.ceil(w / bg.width)); g.save(); g.translate(shx, 0);
    if (scale === 1) g.drawImage(bg, mid - bg.width / 2, 0); else for (let i = -1; i <= 1; i++) { g.save(); g.translate(mid + i * bg.width, 0); if (i) g.scale(-1, 1); g.drawImage(bg, -bg.width / 2, 0); g.restore(); }
    let fid = 'snuffer_battle_idle', fi = still ? 0 : frameAt(anims[fid], clock), fdx = 0;
    if (hurt) { hurt.t += dt; const a = anims.snuffer_battle_hurt, i = once(a, hurt.t); if (i < 0) hurt = null; else { fid = a.id; fi = i; fdx = a.frames[i].dx; } }
    let part = 1;
    if (gone) { gone.t += dt; const f = N('battle.fadeMs'), r = N('battle.returnMs'); if (gone.t < f) part = 1 - gone.t / f; else if (gone.t < f + r) part = 0; else if (gone.t < f + r + f) { foeHp = N('battle.foeHp'); part = (gone.t - f - r) / f; } else gone = null; }
    const a = anims[fid], v = veil.canvas; veil.clearRect(0, 0, v.width, v.height); drawAnim(veil, fid, fi, 0, a.ox, a.oy);
    if (part < 1) { const d = veil.getImageData(0, 0, v.width, v.height); for (let y = 0; y < v.height; y++) for (let x = 0; x < v.width; x++) { const n = Math.sin(x * Math.E * Math.E + y * Math.PI * Math.PI * Math.E) * v.width; if (n - Math.floor(n) > part * 2 - y / v.height) d.data[(y * v.width + x) * 4 + 3] = 0; } veil.putImageData(d, 0, 0); } // eslint-disable-line no-magic-numbers -- RGBA layout
    const sh = (x, k) => { g.fillStyle = S('map.shadowColor'); g.beginPath(); g.ellipse(x, gy, N('map.shadowW') * 2 * k, N('map.shadowH'), 0, 0, Math.PI * 2); g.fill(); }, ax = mid + N('battle.allyX') + wdx, ex = mid + N('battle.foeX') + fdx;
    sh(ax, 1); if (part > 0) sh(ex, part); g.drawImage(v, ex - a.ox, gy - a.oy); drawAnim(g, wid, wi, 0, ax, gy);
    if (blow) {
      const s = sheet('spark'), i = Math.floor(blow.t / N('battle.sparkMs')); if (i * s.w < img.spark.width) g.drawImage(img.spark, i * s.w, 0, s.w, s.h, ex + N('battle.sparkX') - s.w / 2, gy + N('battle.sparkY') - s.h / 2, s.w, s.h);
      const d = sheet('digits'), str = S('battle.damage'), k = Math.min(1, blow.t / N('battle.numberMs') * 2); [...str].forEach((c, j) => g.drawImage(img.digits, Number(c) * d.w, 0, d.w, d.h, Math.round(ex + (j - str.length / 2) * d.w), Math.round(gy + N('battle.numberY') - k * (2 - k) * N('battle.numberRise')), d.w, d.h));
    }
    g.restore(); const pad = N('battle.barMargin'), bw = N('battle.barW'), edge = Math.max(pad, mid - bg.width / 2 + pad);
    bar(g, edge, N('battle.allyHp'), N('battle.allyHp'), S('battle.barAlly'), T('battle.ally'), false); bar(g, w - edge - bw, foeHp, N('battle.foeHp'), S('battle.barFoe'), T('battle.foe'), true); g.clearRect(0, h, w, 0);
  };

  /* ---------- portrait ---------- */
  const lines = Object.keys(texts).filter(k => /^talk\.\d+$/.test(k)).map(T); let li = 0, typed = 0, fv;
  const say = $('line'); $('say').onclick = () => { if (typed < lines[li].length) typed = lines[li].length; else { li = (li + 1) % lines.length; typed = 0; } };
  const drawFace = (now, dt) => {
    typed = still ? lines[li].length : Math.min(lines[li].length, typed + dt / N('talk.charMs')); const s = lines[li].slice(0, Math.floor(typed)); if (say.textContent !== s) say.textContent = s;
    const talking = typed < lines[li].length, p = sheet('portrait'), blink = !still && now % N('talk.blinkEveryMs') < N('talk.blinkMs'), f = blink ? 1 : talking && Math.floor(now / N('talk.mouthMs')) % 2 ? 2 : 0; fv.clearRect(0, 0, p.w, p.h); fv.drawImage(img.wren_portrait, f * p.w, 0, p.w, p.h, 0, 0, p.w, p.h);
  };

  $('ramps').append(...[...pal.querySelectorAll('ramp')].map(r => { const d = document.createElement('div'); d.append(...r.getAttribute('colors').split(' ').map(c => { const i = document.createElement('i'); i.style.background = `#${c}`; return i; })); return d; }));
  const size = () => {
    const small = $('map').parentElement.clientWidth < N('zoom.breakpoint'); mv = fit($('map'), N(small ? 'map.viewTilesSmall' : 'map.viewTiles') * TILE); bv = fit($('fight'), N('battle.height')); cam = null;
    const c = $('face'), p = sheet('portrait'), dpr = devicePixelRatio || 1, px = Math.max(1, Math.round(dpr * N(small ? 'zoom.small' : 'zoom.large'))) / dpr; c.width = p.w; c.height = p.h; c.style.width = `${p.w * px}px`; c.style.height = `${p.h * px}px`; fv = c.getContext('2d'); fv.imageSmoothingEnabled = false;
  };
  size(); addEventListener('resize', size);
  const hot = window.claude?.hot; hot?.snapshot?.(() => ({ x: wren.x, y: wren.y, mode, li })); const back = hot?.data; if (back && open(back.x, back.y)) { wren.x = back.x; wren.y = back.y; li = back.li; $(`light-${back.mode}`)?.click(); }
  let last = performance.now(); const MAXDT = N('map.stepMs');
  const tick = now => { const dt = Math.min(now - last, MAXDT); last = now; drawMap(now, dt); drawBattle(now, dt); drawFace(now, dt); requestAnimationFrame(tick); }; requestAnimationFrame(tick);
})();
