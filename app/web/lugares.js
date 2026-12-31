// Um lugar por página: quem viveu ali, o que aconteceu, documentos e livros lidos.
import { db, h, load, fold, person, years } from './util.js';
import { ready, list, plural } from './eventos.js';
import { md } from './texto.js';
import { strips } from './pesquisa.js';

export const short = n => n.split(',')[0].trim();
const same = t => fold(t).replace(/^(sao|santa|santo) (?=\w+ de )/, '').replace(/rr/g, 'r');

export function places() { // fichas com as mesmas coordenadas ou o mesmo nome contam como um lugar só
  const by = new Map();
  for (const [id, p] of Object.entries(db.places)) {
    const key = p.pos ? String(p.pos) : fold(p.n);
    if (!by.has(key)) by.set(key, { id, n: p.n, ids: [], pos: p.pos, events: [] });
    by.get(key).ids.push(id);
  }
  const at = new Map([...by.values()].flatMap(p => p.ids.map(i => [i, p])));
  for (const e of db.events) at.get(e.g)?.events.push(e);
  return [...by.values()].filter(p => p.events.length).sort((a, b) => b.events.length - a.events.length);
}
const people = p => [...new Set(p.events.flatMap(e => e.p.map(([i]) => i)))];
const era = p => { const y = p.events.map(e => e.a).filter(Boolean); return y.length ? [Math.min(...y), Math.max(...y)] : null; };
const surnames = ids => {
  const n = new Map();
  for (const i of ids) { const w = db.tree[i].n.replace(/\(.*?\)/g, '').trim().split(/\s+/); if (w.length > 1) n.set(w.at(-1), (n.get(w.at(-1)) || 0) + 1); }
  return [...n].filter(([, c]) => c > 1).sort((a, b) => b[1] - a[1]).slice(0, 12);
};

export async function place(main, [id], query, { current }) {
  await ready();
  const [notes, search] = await Promise.all([load('notas.json'), load('pesquisa.json')]);
  if (!current()) return;
  const all = places(), p = id && all.find(x => x.ids.includes(id));
  if (!p) {
    main.replaceChildren(h('div', { class: 'pagina' }, h('h1', {}, 'Lugares'), id && h('p', { class: 'empty' }, 'Esse lugar não tem acontecimentos registrados.'),
      h('p', { class: 'nota' }, `${all.length} lugares com acontecimentos na árvore.`),
      h('ul', { class: 'cartoes' }, all.map(x => { const y = era(x); return h('li', {}, h('a', { href: `#/lugares/${x.id}` }, h('b', {}, short(x.n)), h('span', {}, x.n.split(',').slice(1).join(',').trim()),
        h('small', {}, `${plural(x.events.length)}, ${people(x).length} pessoas` + (y ? `, ${y[0] === y[1] ? y[0] : y.join('–')}` : '')))); }))));
    return;
  }
  const who = people(p).sort((a, b) => (db.tree[a].an ?? 9999) - (db.tree[b].an ?? 9999)), y = era(p), names = surnames(who);
  const note = (notes.lugares || []).filter(n => n.lugar?.split(/[,\s]+/).some(i => p.ids.includes(i)));
  const cover = search.cobertura, codes = cover ? Object.entries(cover.paroquias).filter(([, n]) => same(n) === same(short(p.n))).map(([c]) => c) : [];
  const docs = [...new Set(p.events.flatMap(e => e.c))].map(c => db.doc.get(c)).filter(Boolean).sort((a, b) => (a.ano || 9999) - (b.ano || 9999));
  const kinds = new Map();
  for (const e of p.events) kinds.set(e.t, (kinds.get(e.t) || 0) + 1);
  const ages = new Map();
  for (const e of [...p.events].sort((a, b) => (a.s || 9e9) - (b.s || 9e9))) { const c = e.a ? `${Math.floor(e.a / 50) * 50}–${Math.floor(e.a / 50) * 50 + 49}` : 'Sem data'; ages.has(c) ? ages.get(c).push(e) : ages.set(c, [e]); }
  main.replaceChildren(h('div', { class: 'pagina' }, h('p', {}, h('a', { href: '#/lugares' }, 'Todos os lugares')), h('h1', {}, short(p.n)), h('p', { class: 'nota' }, p.n),
    h('p', {}, `${plural(p.events.length)}` + (y ? ` entre ${y[0]} e ${y[1]}` : '') + `, ${who.length} pessoas: `, [...kinds].sort((a, b) => b[1] - a[1]).map(([t, n]) => `${t.toLowerCase()} (${n})`).join(', '), '.'),
    names.length > 0 && h('p', {}, h('b', {}, 'Sobrenomes mais frequentes. '), names.map(([n, c]) => `${n} (${c})`).join(', '), '.'),
    note.map(n => h('section', {}, h('h2', {}, n.titulo || 'Sobre o lugar'), md(n.texto))),
    h('section', {}, h('h2', {}, 'Acontecimentos'), [...ages].map(([t, es], i) => h('details', { open: i < 2 }, h('summary', {}, t, h('small', {}, ` ${es.length}`)), list(es, false)))),
    h('section', {}, h('h2', {}, 'Pessoas'), h('ul', { class: 'colunas' }, who.map(i => h('li', {}, person(i))))),
    codes.length > 0 && h('section', {}, h('h2', {}, 'Livros procurados'), strips(cover, codes), h('p', {}, h('a', { href: '#/pesquisa/cobertura' }, 'Cobertura de todos os livros'))),
    docs.length > 0 && h('section', {}, h('h2', {}, 'Documentos'), h('ul', { class: 'linhas' }, docs.map(d => h('li', {}, h('a', { href: `#/d/${d.id}` }, d.tipo, d.data ? `, ${d.data}` : ''), h('small', {}, ` ${d.fonte}`)))))));
}
