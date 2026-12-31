// Folhas para papel ou PDF: o leque como pôster, a ficha de uma pessoa e a ascendência numerada.
import { db, h, load, person, rich, span } from './util.js';
import { fan, layout, DEPTHS } from './fan.js';
import { LEVELS, link, strength } from './prova.js';

// O tamanho da folha muda aqui, e não com páginas nomeadas no CSS: com elas o Chromium separa o título do desenho.
const SIZES = { a4: [210, 297], a3: [297, 420], a2: [420, 594], a1: [594, 841] }, size = new CSSStyleSheet();
document.adoptedStyleSheets = [...document.adoptedStyleSheets, size];
addEventListener('hashchange', () => { if (!location.hash.startsWith('#/imprimir')) size.replaceSync(''); });

const KINDS = { leque: 'Leque', ficha: 'Ficha', ramo: 'Ascendência' };
const KEEP = ['fill', 'fill-opacity', 'stroke', 'stroke-width', 'stroke-dasharray', 'font-family', 'font-size', 'font-weight', 'text-anchor', 'opacity', 'paint-order'];

function poster(id, depth, turn) {
  const f = fan(id, depth, () => {}, turn), svg = f.el.querySelector('svg'), [a, b, c, d] = f.box, m = 24;
  svg.setAttribute('viewBox', `${a - m} ${b - m} ${c - a + 2 * m} ${d - b + 2 * m}`);
  svg.querySelectorAll('[tabindex]').forEach(e => { e.removeAttribute('tabindex'); e.removeAttribute('role'); });
  return svg;
}
function download(svg, name) { // o arquivo solto não tem a folha de estilos: leva as cores consigo
  const copy = svg.cloneNode(true), from = [svg, ...svg.querySelectorAll('*')], to = [copy, ...copy.querySelectorAll('*')];
  from.forEach((e, i) => { const c = getComputedStyle(e); for (const k of KEEP) { const v = c.getPropertyValue(k); if (v) to[i].setAttribute(k, v.replace(/url\(.*#hachura.*\)/, 'url(#hachura)')); } });
  copy.setAttribute('xmlns', 'http://www.w3.org/2000/svg');
  const url = URL.createObjectURL(new Blob([new XMLSerializer().serializeToString(copy)], { type: 'image/svg+xml' }));
  h('a', { href: url, download: `${name}.svg` }).click();
  setTimeout(() => URL.revokeObjectURL(url), 5000);
}
const source = c => { const d = db.doc.get(c); return d ? `${d.id}. ${d.fonte}${d.ref ? `. ${d.ref}` : ''}` : c; };

async function sheet(id) {
  const p = await load(`people/${id}.json`), t = db.tree[id], used = [...new Set([...p.vida.flatMap(e => e.c), ...p.pais.flatMap(f => f.c), ...p.unioes.flatMap(u => u.c), ...p.docs.map(([c]) => c)])];
  const row = (k, v) => v && h('div', {}, h('dt', {}, k), h('dd', {}, v)), many = ids => ids.map(i => h('div', {}, person(i))), refs = c => c.length ? h('small', {}, ` [${c.join(', ')}]`) : h('small', {}, ' sem fonte');
  return [h('h1', {}, t.n), h('p', { class: 'nota' }, [id, span(t), t.alt.length ? `também ${t.alt.join('; ')}` : ''].filter(Boolean).join(' · ')),
    h('h2', {}, 'Família'), h('dl', {}, p.pais.map(f => [row('Pai', f.pai && [person(f.pai), h('small', {}, ` ${LEVELS[link(id, f.pai)]}`)]), row('Mãe', f.mae && [person(f.mae), h('small', {}, ` ${LEVELS[link(id, f.mae)]}`)]), row('Irmãos', f.irmaos.length > 0 && many(f.irmaos))]),
      !p.pais.length && row('Pais', 'não encontrados'), p.unioes.map(u => [row('União', [u.com ? person(u.com) : 'pessoa não identificada', refs(u.c)]), row('Filhos', u.filhos.length > 0 && many(u.filhos))])),
    p.vida.length > 0 && [h('h2', {}, 'Vida'), h('ol', { class: 'vida' }, p.vida.map(e => h('li', {}, h('span', { class: 'data' }, e.d || 'sem data'), h('div', {}, h('b', {}, e.t), e.papel ? ` (${e.papel})` : '', e.com ? [' com ', person(e.com, false)] : '', e.l ? `, ${e.l}` : '', refs(e.c), e.x && h('p', {}, rich(e.x))))))],
    p.pontas.length + p.elos.length > 0 && [h('h2', {}, 'Em aberto'), p.pontas.map(e => h('p', {}, h('b', {}, `${e.rotulo}. `), rich(e.sabe))), p.elos.map(e => h('p', {}, h('b', {}, 'Elo frágil. '), rich(e.elo), '. ', rich(e.problema)))],
    used.length > 0 && [h('h2', {}, 'Fontes'), h('ul', { class: 'fontes-papel' }, used.map(c => h('li', {}, source(c))))]];
}

function lineage(id, depth) { // numeração de Sosa: o pai de n é 2n e a mãe, 2n + 1
  const rings = [], number = new Map();
  for (const n of layout(id, depth)) {
    number.set(n, n.child ? number.get(n.child) * 2n + (n.role === 'Mãe' ? 1n : 0n) : 1n);
    if (n.id) (rings[n.d] ||= []).push(n);
  }
  const less = (a, b) => number.get(a) < number.get(b) ? -1 : 1;
  return [h('h1', {}, 'Ascendência de ', db.tree[id].n), h('p', { class: 'nota' }, 'Numeração de Sosa: o pai de cada pessoa tem o dobro do número dela; a mãe, o dobro mais um.'),
    rings.map((r, d) => h('section', {}, h('h2', {}, d ? `${d}ª geração acima` : 'Ponto de partida'), h('ul', { class: 'sosa' }, r.sort(less).map(n => h('li', {}, h('b', {}, `${number.get(n)}`), h('div', {}, person(n.id, false), h('span', {}, ` ${span(db.tree[n.id]) || 'sem datas'}`), n.d > 0 && h('small', {}, ` Filiação: ${LEVELS[strength(n)]}`)))))))];
}

export async function print(main, [kind, id], query, { current }) {
  if (!KINDS[kind]) kind = 'leque';
  if (!db.tree[id]) id = db.build.raizes[0];
  const depth = DEPTHS.includes(+query.get('g')) ? +query.get('g') : 6, turn = query.get('meio') ? 180 : 360, paper = /^a[1-4]$/.test(query.get('papel')) ? query.get('papel') : kind === 'leque' ? 'a3' : 'a4';
  const go = (k, v) => { const q = new URLSearchParams(query); v ? q.set(k, v) : q.delete(k); location.replace(`#/imprimir/${kind}/${id}${String(q) ? '?' + q : ''}`); };
  const pick = (label, name, options, value) => h('label', {}, label, h('select', { onchange: e => go(name, e.target.value) }, options.map(([v, t]) => h('option', { value: v, selected: String(v) === String(value) }, t))));
  const art = kind === 'leque' && poster(id, depth, turn), body = art ? [h('h1', {}, 'Ascendência de ', db.tree[id].n), art] : kind === 'ficha' ? await sheet(id) : lineage(id, depth);
  if (!current()) return;
  const [short, long] = SIZES[paper];
  size.replaceSync(`@page { size: ${art ? `${long}mm ${short}mm` : `${short}mm ${long}mm`}; margin: 12mm; }`);
  main.replaceChildren(h('div', { class: 'preparo' }, h('div', { class: 'abas' }, Object.entries(KINDS).map(([k, t]) => h('a', { href: `#/imprimir/${k}/${id}`, 'aria-current': k === kind ? 'page' : null }, t))),
    h('div', { class: 'filtros' }, kind !== 'ficha' && pick('Gerações', 'g', DEPTHS.map(d => [d, d === 99 ? 'todas' : d]), depth), art && pick('Forma', 'meio', [['', 'Círculo'], ['1', 'Meio círculo']], turn === 180 ? '1' : ''),
      pick('Papel', 'papel', ['a4', 'a3', 'a2', 'a1'].map(p => [p, p.toUpperCase()]), paper), h('button', { type: 'button', class: 'forte', onclick: () => window.print() }, 'Imprimir ou salvar PDF'),
      art && h('button', { type: 'button', onclick: () => download(art, `leque-${id}`) }, 'Baixar SVG')),
    h('p', { class: 'nota' }, 'A folha pode ter dados de pessoas vivas: confira antes de entregar a alguém de fora da família.')),
  h('div', { class: `papel ${paper} ${art ? 'deitado' : ''}` }, body, h('p', { class: 'pe' }, `Versão de ${new Date(db.build.gerado).toLocaleDateString('pt-BR')}`)));
}
