/* Where games are kept: one storage entry per slot. Nothing here replaces or erases a game by itself.
   store is a function, because merely touching localStorage throws in some locked-down browsers. */
export class Saves {
  constructor(store, prefix, count, open) { Object.assign(this, { store, prefix, count, open, now: 0 }); }
  key(n) { return `${this.prefix}${n}`; }
  /* a slot is empty, used, or odd: something is there, but this version can't read it */
  look(n) {
    let raw = null; try { raw = this.store().getItem(this.key(n)); } catch { /* no storage, so nothing kept */ } if (raw === null || raw === undefined) return { n, state: 'empty', at: 0 };
    let save = null; try { save = this.open(JSON.parse(raw)); } catch { /* damaged */ } return save ? { n, state: 'used', at: save.at || 0, save } : { n, state: 'odd', at: 0 };
  }
  all() { return Array.from({ length: this.count }, (_, i) => this.look(i + 1)); }
  kept() { return this.all().filter(s => s.state !== 'empty'); }
  free() { return this.all().find(s => s.state === 'empty') || null; }
  latest() { return this.all().filter(s => s.state === 'used').sort((a, b) => b.at - a.at || a.n - b.n)[0] || null; }
  use(n) { this.now = n; }
  /* false when the device refused to keep it */
  write(data, at = Date.now()) { if (!this.now) return true; try { this.store().setItem(this.key(this.now), JSON.stringify({ ...data, at })); return true; } catch { return false; } }
  erase(n) { try { this.store().removeItem(this.key(n)); } catch { /* nothing was kept anyway */ } if (this.now === n) this.now = 0; }
}
