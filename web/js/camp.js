/* The camp between chapters: look after heroes, move things to and from the wagon, buy and sell. */
import { N, T, rules } from './data.js';
import { Party } from './rules.js';
import { $, el, button, tool, icon, bust, applySkin } from './ui.js';
import { play } from './sound.js';

export class Camp {
  constructor(ui, view, battle, menu) { Object.assign(this, { ui, view, battle, menu, on: false }); }
  /* resolves when the player marches on */
  open(party, chapter, theme, save) {
    this.party = party; this.ch = chapter; this.theme = theme; this.save = save; this.P = new Party(rules); this.P.s = party; this.tab = 'heroes'; this.hero = null; this.pick = null; this.sell = false; this.on = true; $('camp').hidden = false; applySkin(); this.draw(); return new Promise(done => { this.done = done; });
  }
  close() { this.P.lend(this.party); this.save(); this.on = false; $('camp').hidden = true; this.done(); }
  /* back to the title without marching on */
  quit() { this.save(); this.on = false; $('camp').hidden = true; }
  looks() { return this.party.roster.map(u => this.P.look(u)); }
  room(u) { return `${u.items.length}/${this.P.n('bag.size')}`; }
  go(tab) { Object.assign(this, { tab, hero: null, pick: null, sure: false }); this.draw(true); }
  changed() { this.pick = null; this.save(); this.draw(); }
  /* a row of heroes to hand something to */
  hands(id, prefix, on, wagon) {
    const d = this.P.def(id); return el('div', { class: 'hands' }, this.party.roster.map((u, i) => { const full = this.P.full(u), can = d.kind !== 'weapon' || this.P.can(u, d), b = button([bust(u.id), el('span', {}, this.P.base(u).name), el('small', {}, full ? T('bag.full') : can ? this.room(u) : T('tag.cannot'))], () => on(u), `hand${can ? '' : ' dim'}`, `${prefix}-${i}`); b.disabled = full; return b; }), wagon ? button([icon('satchel'), el('span', {}, T('camp.wagon'))], () => on(null), 'hand', `${prefix}-wagon`) : null);
  }
  draw(top = false) {
    const box = $('camp'), old = box.querySelector('.body'), at = old && !top ? old.scrollTop : 0, body = el('div', { class: 'body paper' }, this[this.tab]());
    const tabs = [['heroes', 'lantern'], ['wagon', 'satchel'], ['shop', 'coins'], ['march', 'arrow']].map(([t, i]) => { const b = tool(i, T(`camp.${t}`), () => this.go(t), this.tab === t ? 'on' : t === 'march' ? 'go' : '', `tab-${t}`); b.setAttribute('aria-pressed', this.tab === t); return b; });
    box.replaceChildren(el('div', { class: 'head plate' }, el('b', {}, T('camp.title')), el('span', { class: 'price' }, icon('coins'), String(this.party.coins)), button(icon('book'), this.menu, 'mini-menu', 'campmenu')), body, el('div', { class: 'tabs' }, tabs)); body.scrollTop = at; this.ui.measure(body);
  }
  heroes() {
    const P = this.P, u = this.hero;
    if (!u) return [this.fireside(), el('div', { class: 'list' }, this.party.roster.map((h, i) => { const ready = h.items.some((_, j) => P.usable(h, j) === 'ok' && P.def(h.items[j].id).kind === 'promote'), w = P.weapon(h) || P.staves(h)[0]; return button([bust(h.id), el('span', { class: 'what' }, el('b', {}, P.base(h).name), el('small', {}, `${P.role(h)} · ${T('level', { level: h.level })}`), ready ? el('em', {}, T('camp.ready')) : null), el('span', { class: 'mini' }, w ? [icon(w.icon), this.ui.uses(h.items[w.i], w)] : T('unarmed'))], () => { this.hero = h; this.pick = null; this.draw(true); }, 'item hero', `hero-${i}`); }))];
    const it = this.pick === null ? null : u.items[this.pick], d = it && P.def(it.id), use = it && P.usable(u, this.pick), w = P.weapon(u);
    return [this.ui.unit(P, u), this.ui.stats(P, u), this.ui.bag(P, u, this.pick, i => { this.pick = this.pick === i ? null : i; this.draw(); }), it ? null : this.ui.friends(P, u), el('div', { class: 'deal' }, it ? el('p', { class: 'note' }, this.ui.facts(P, d)) : el('p', { class: 'note' }, u.tier ? T('perk.has', rules.perks[P.promo(u).perk]) : T('perk.will', { role: P.promo(u).role, level: P.n('promote.level'), text: rules.perks[P.promo(u).perk].text })),
      use && use !== 'ok' && d.kind === 'promote' ? el('p', { class: 'note bad' }, T(use, { level: P.n('promote.level') })) : null,
      el('div', { class: 'row' }, button(T('act.back'), () => { this.hero = null; this.pick = null; this.draw(true); }, 'low', 'heroback'), it && P.can(u, d) && !d.heals && w.i !== this.pick ? button(T('act.equip'), () => { P.equip(u, this.pick); this.changed(); }, '', 'equip') : null, it ? button(T('camp.store'), () => { this.party.stock.push(...u.items.splice(this.pick, 1)); this.changed(); }, '', 'store') : null, use === 'ok' && ['promote', 'boost'].includes(d.kind) ? button(T(d.kind === 'promote' ? 'act.promote' : 'act.use'), () => this.use(u), 'go', 'use') : null))];
  }
  /* pairs who have marched side by side long enough to have something to say */
  fireside() {
    const P = this.P, ready = P.talks(this.party); if (!ready.length) return null; const name = id => rules.units[id].name;
    return el('div', { class: 'list fire' }, el('p', { class: 'note' }, T('bond.fire')), ready.slice(0, P.n('bond.show')).map(p => button([bust(p.a), bust(p.b), el('span', { class: 'what' }, el('b', {}, T('bond.pair', { a: name(p.a), b: name(p.b) })), el('small', {}, T('bond.talk'))), icon('heart')], () => this.chat(p), 'item', `talk-${p.id}`)), ready.length > P.n('bond.show') ? el('p', { class: 'note' }, T('bond.more', { n: ready.length - P.n('bond.show') })) : null);
  }
  async chat(p) {
    const P = this.P, r = P.bondOf(p).r, name = id => rules.units[id].name; await this.ui.talk({ rules }, p.talks[r]); if (!this.on) return;
    const rank = P.befriend(p); play('level'); this.ui.toast(T(rank.damage ? 'bond.up.more' : 'bond.up', { a: name(p.a), b: name(p.b), rank: rank.name.toLowerCase(), hit: rank.hit, damage: rank.damage }), 'heart'); this.changed();
  }
  async use(u) {
    const r = this.P.useItem ? this.P.useItem(u, this.pick) : this.P.use(u, this.pick); this.pick = null;
    if (r.kind === 'promote') { $('camp').hidden = true; await this.promotion(u, r); if (this.on) $('camp').hidden = false; } else { play('level'); this.ui.toast(T('stat.raised', { name: this.P.base(u).name, stat: T(`stat.${r.stat}`), n: r.amount })); } this.changed();
  }
  async promotion(u, r) { this.view.theme = this.view.theme || this.theme; await this.battle.promote(r.from, r.to); await this.ui.grow(this.P, u, r.up, T('promoted', { role: this.P.role(u) }), T('perk.has', rules.perks[this.P.promo(u).perk])); }
  wagon() {
    const P = this.P, stock = this.party.stock, it = this.pick === null ? null : stock[this.pick]; if (!stock.length) return [el('p', { class: 'note' }, T('wagon.empty'))];
    return [el('div', { class: 'list' }, stock.map((s, i) => this.ui.row(P, s, { on: () => { this.pick = this.pick === i ? null : i; this.draw(); }, picked: this.pick === i, id: `stock-${i}` }))), el('div', { class: 'deal' }, el('p', { class: 'note' }, it ? this.ui.facts(P, P.def(it.id)) : T('wagon.help')), it ? this.hands(it.id, 'give', u => { u.items.push(...stock.splice(this.pick, 1)); this.changed(); }) : null)];
  }
  shop() {
    const P = this.P, seg = el('div', { class: 'seg' }, [false, true].map(v => { const b = button(T(v ? 'shop.sell' : 'shop.buy'), () => { this.sell = v; this.pick = null; this.draw(true); }, this.sell === v ? 'on' : 'low', v ? 'sell' : 'buy'); b.setAttribute('aria-pressed', this.sell === v); return b; })), nib = el('div', { class: 'keeper' }, bust('nib'), el('p', {}, T(this.sell ? 'shop.sellhint' : 'shop.hint')));
    if (this.sell) {
      const all = [...this.party.roster.flatMap(u => u.items.map((it, i) => ({ it, i, from: u.items, tag: P.base(u).name }))), ...this.party.stock.map((it, i) => ({ it, i, from: this.party.stock, tag: T('camp.wagon') }))].filter(o => P.price(o.it) > 0), o = this.pick === null ? null : all[this.pick];
      return [nib, seg, el('div', { class: 'list' }, all.map((a, i) => this.ui.row(P, a.it, { on: () => { this.pick = this.pick === i ? null : i; this.draw(); }, picked: this.pick === i, tag: a.tag, price: P.price(a.it), id: `sell-${i}` }))), o ? el('div', { class: 'deal' }, button(T('shop.sellfor', { n: P.price(o.it) }), () => { this.party.coins += P.price(o.it); o.from.splice(o.i, 1); play('coin'); this.changed(); }, 'go', 'sellgo')) : null];
    }
    const id = this.pick === null ? null : this.ch.shop[this.pick], d = id && P.def(id), short = d && d.price > this.party.coins;
    return [nib, seg, el('div', { class: 'list' }, this.ch.shop.map((s, i) => { const b = this.ui.row(P, P.fresh(s), { on: () => { this.pick = this.pick === i ? null : i; this.draw(); }, picked: this.pick === i, price: P.def(s).price, id: `buy-${i}` }); if (P.def(s).price > this.party.coins) b.classList.add('dear'); return b; })), d ? el('div', { class: 'deal' }, el('p', { class: 'note' }, this.ui.facts(P, d)), short ? el('p', { class: 'note bad' }, T('shop.short', { n: d.price - this.party.coins })) : this.hands(id, 'to', u => { this.party.coins -= d.price; (u ? u.items : this.party.stock).push(P.fresh(id)); play('coin'); this.ui.toast(T('shop.bought', { item: d.name, name: u ? P.base(u).name : T('camp.wagon') }), d.icon); this.changed(); }, true)) : null];
  }
  march() { const bare = this.party.roster.filter(u => !this.P.weapon(u) && !this.P.staves(u).length); return [el('h2', {}, T('chapter.title', { n: this.next.id, name: this.next.name })), el('p', {}, this.next.goal), bare.length ? el('p', { class: 'note bad' }, T('camp.bare', { names: bare.map(u => this.P.base(u).name).join(', ') })) : null, bare.length ? el('p', { class: 'note' }, T('camp.lend')) : null, el('p', { class: 'note' }, T('camp.healed')), button(T('camp.go'), () => this.close(), 'go', 'marchgo')]; }
  tick(now) { this.battle.camp(now, this.looks(), this.theme); }
  static height() { return N('camp.height'); }
}
