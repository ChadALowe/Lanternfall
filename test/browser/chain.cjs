/* wins every chapter in turn and walks through the camp into the next, with one party from start to finish. node chain.cjs [device] [first chapter] [last chapter] */
const { open } = require('./lib.cjs'); const dev = process.argv[2] || 'phone', from = Number(process.argv[3] || 1), to = Number(process.argv[4] || 8);
(async () => { const T = await open(dev, `chain-${dev}-${from}`, "try { localStorage.setItem('lanternfall.prefs', JSON.stringify({ scenes: 'off', sound: false, music: false })); } catch {}"); const { p, press, shot, settle, log } = T;
  await T.run(async () => {
    await p.evaluate(n => { lantern.clock.rate = 4; lantern.jump(n - 1, 'start', lantern.ready(n - 1, 'gentle')); }, from); await p.waitForFunction(() => lantern.G, null, { timeout: 15000 }); await settle();
    for (let n = from; n <= to; n++) {
      const at = await p.evaluate(() => ({ id: lantern.G.ch.id, name: lantern.G.ch.name, heroes: lantern.G.side('ally').map(u => `${u.id}${u.level}${u.tier ? '+' : ''}`).join(' '), coins: lantern.G.s.coins })); log(JSON.stringify(at)); if (Number(at.id) !== n) throw new Error(`expected chapter ${n}`);
      /* put the chapter one real tap away from being won: every boss on its last point beside Wren, or Wren at the bell, or dawn a turn away */
      const stage = () => p.evaluate(() => { const G = lantern.G, w = G.s.units.find(u => u.id === 'wren'), near = o => [[1, 0], [-1, 0], [0, 1], [0, -1]].map(([a, c]) => [o.x + a, o.y + c]).filter(([x, y]) => G.open(x, y) && !G.unitAt(x, y)), boss = G.side('foe').filter(f => G.base(f).boss); G.s.seenBoss = true; G.side('ally').forEach(a => { a.hp = a.max; }); w.skill = 200; w.speed = 60; w.power = 80; if (!G.weapon(w)) w.items.unshift(G.fresh('wick-knife')); G.weapon(w) && (w.items[G.weapon(w).i].uses = 9); w.done = false;
        if (G.ch.win === 'dawn') { G.s.turn = Math.max(G.s.turn, G.ch.dawn - 1); return { win: 'dawn' }; }
        if (G.ch.win === 'boss') { G.side('ally').forEach(a => { if (a !== w && Math.abs(a.x - w.x) + Math.abs(a.y - w.y) < 2) { const s = [...G.field([w]).keys()].map(k => k.split(',').map(Number)).find(([x, y]) => Math.abs(x - w.x) + Math.abs(y - w.y) > 3 && !G.unitAt(x, y)); [a.x, a.y] = s; } }); G.s.units = G.s.units.filter(u => u.side === 'ally' || G.base(u).boss); boss.forEach(b => { const s = G.dist && G.dist(b, w) === 1 ? [b.x, b.y] : near(w)[0]; b.hp = 1; if (G.base(b).id === 'hollow') { const q = near(b)[0]; [w.x, w.y] = q; } else [b.x, b.y] = s; }); }
        else { boss.forEach(b => G.remove(b)); G.s.bossDown = true; const all = G.ch.bell, s = all.find(([x, y]) => { const o = G.unitAt(x, y); if (o && o !== w) G.remove(o); const was = [w.x, w.y]; [w.x, w.y] = [x, y]; if (G.canRing(w)) return true; [w.x, w.y] = was; return false; }); if (!s) return { win: 'none' }; }
        lantern.view.sync(); return { x: w.x, y: w.y, win: G.ch.win }; });
      for (let tries = 0; tries < 6; tries++) { await settle(); if ((await T.st()).mode === 'over' || await T.has('#again')) break; const d = await stage(); if (d.win === 'none') throw new Error('nowhere to ring from');
        if (d.win === 'dawn') { await press('#end'); if (await T.has('#endyes')) await press('#endyes'); await p.waitForTimeout(600); continue; }
        await T.tile(d.x, d.y); await press('#stay'); await T.mode('menu'); if (d.win === 'boss') { await press('#attack'); await p.waitForTimeout(150); await press('#fight'); } else await press('#ring'); await p.waitForTimeout(500); }
      await settle(); await shot(`won${n}`); if (n === to) { if (n === 8) { await p.waitForTimeout(1500); await shot('ending'); } break; }
      await press('#again'); await p.waitForSelector('#say', { timeout: 15000 }); await p.waitForTimeout(500); await press('#say'); await shot(`camp${n}-talk`); await settle(); await shot(`camp${n}`); await press('#tab-march'); await shot(`march${n}`); await press('#marchgo'); await p.waitForSelector('#say', { timeout: 15000 }); await settle();
    }
  }); })();
