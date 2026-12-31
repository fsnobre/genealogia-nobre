// Parentesco entre duas pessoas: antepassados comuns mais próximos ou, sem eles, o caminho por casamento.
import { db, h, person, years } from './util.js';
import { link, LEVELS } from './prova.js';

const female = id => db.tree[id].s === 0;
const parents = id => [db.tree[id].pais?.pai, db.tree[id].pais?.mae].filter(Boolean);

// Todos os caminhos para cima: id do antepassado -> [[pessoa, …, antepassado], …].
const kept = new Map();
export function climbs(id) {
  if (!kept.has(id)) {
    const out = new Map(), todo = [[id]];
    while (todo.length) {
      const way = todo.pop(), top = way.at(-1);
      out.has(top) ? out.get(top).push(way) : out.set(top, [way]);
      for (const p of parents(top)) todo.push([...way, p]);
    }
    kept.set(id, out);
  }
  return kept.get(id);
}

// Cada parentesco é um par de caminhos que só se encontram no antepassado comum. O casal conta uma vez.
export function related(a, b) {
  const A = climbs(a), B = climbs(b), found = new Map();
  for (const [top, ups] of A) for (const x of ups) for (const y of B.get(top) || []) {
    const below = new Set(x.slice(0, -1));
    if (y.slice(0, -1).some(i => below.has(i))) continue;
    const key = [x.slice(0, -1).join(), y.slice(0, -1).join()].join('|'), one = x.length > 1 && y.length > 1;
    if (one && found.has(key)) found.get(key).tops.push(top);
    else found.set(one ? key : key + top, { tops: [top], x, y, a: x.length - 1, b: y.length - 1 });
  }
  return [...found.values()].sort((p, q) => p.a + p.b - q.a - q.b);
}

const ORD = ['', 'avô', 'bisavô', 'trisavô', 'tetravô', 'pentavô', 'hexavô', 'heptavô', 'octavô'];
const NET = ['', 'neto', 'bisneto', 'trineto', 'tetraneto', 'pentaneto', 'hexaneto', 'heptaneto', 'octaneto'];
const fem = (w, f) => !f ? w : w.endsWith('vô') ? w.slice(0, -1) + 'ó' : w.replace(/o$/, 'a');
export function term(id, up, down, half) { // o que `id` é da outra pessoa; up/down: gerações de cada um até o comum
  const f = female(id);
  if (!up && !down) return 'a mesma pessoa';
  if (!up) return down === 1 ? (f ? 'mãe' : 'pai') : fem(ORD[down - 1] || `ascendente de ${down}º grau`, f);
  if (!down) return up === 1 ? (f ? 'filha' : 'filho') : fem(NET[up - 1] || `descendente de ${up}º grau`, f);
  if (up === 1 && down === 1) return half ? (f ? 'meia-irmã' : 'meio-irmão') : f ? 'irmã' : 'irmão';
  if (up === 1) return (f ? 'tia' : 'tio') + (down > 2 ? '-' + fem(ORD[down - 2] || `avô de ${down - 1}º grau`, f) : '');
  if (down === 1) return (f ? 'sobrinha' : 'sobrinho') + (up > 2 ? '-' + fem(NET[up - 2] || `neto de ${up - 1}º grau`, f) : '');
  const n = Math.min(up, down) - 1, gap = Math.abs(up - down);
  return `${f ? 'prima' : 'primo'} em ${n}º grau` + (gap ? `, com ${gap} ${gap === 1 ? 'geração' : 'gerações'} de diferença` : '');
}
export const half = r => r.a === 1 && r.b === 1 && r.tops.length === 1 && parents(r.x[0]).length + parents(r.y[0]).length === 4;

// Menor caminho passando por casamentos.
export function bridge(a, b) {
  const from = new Map([[a, null]]), todo = [a];
  for (const id of todo) {
    if (id === b) break;
    const p = db.tree[id];
    const next = [...parents(id).map(x => [x, female(x) ? 'mãe' : 'pai']), ...p.unioes.flatMap(([w, kids]) => [...kids.map(k => [k, female(k) ? 'filha' : 'filho']), ...(w ? [[w, 'par']] : [])])];
    for (const [x, how] of next) if (!from.has(x)) { from.set(x, [id, how]); todo.push(x); }
  }
  if (!from.has(b)) return null;
  const out = [];
  for (let id = b; id; id = from.get(id)?.[0]) out.unshift([id, from.get(id)?.[1]]);
  return out;
}

const step = (id, note, level) => h('li', { 'data-prova': level }, person(id), note && h('small', {}, note));
export const column = way => h('ol', { class: 'subida' }, way.map((id, i) => {
  const level = i ? link(way[i - 1], id) : null;
  return step(id, level && ` ${female(id) ? 'mãe' : 'pai'} de ${db.tree[way[i - 1]].n}. Filiação: ${LEVELS[level]}`, level);
}));
export const names = ids => ids.map((i, n) => [n ? ' e ' : '', person(i)]);

let couples = null;
function marriages() { // casais em que os dois têm antepassado comum conhecido
  if (couples) return couples;
  const seen = new Set();
  couples = [];
  for (const [id, p] of Object.entries(db.tree)) for (const [w] of p.unioes) {
    const key = [id, w].sort().join();
    if (!w || seen.has(key)) continue;
    seen.add(key);
    const all = related(id, w);
    if (all.length) couples.push([id, w, all]);
  }
  return couples.sort((x, y) => x[2][0].a + x[2][0].b - y[2][0].a - y[2][0].b);
}

export function kinship(main, [a, b], query, { finder }) {
  if (!db.tree[a]) a = db.build.raizes[0];
  if (!db.tree[b]) b = null;
  const go = (x, y) => { location.hash = `#/parentesco/${x || ''}/${y || ''}`; };
  const field = (label, id, choose) => {
    const input = h('input', { type: 'search', placeholder: 'digite um nome', autocomplete: 'off', 'aria-label': label, value: id ? db.tree[id].n : '' }), hits = h('ul', { class: 'achados', 'aria-label': label, hidden: true });
    finder(input, hits, choose);
    input.addEventListener('focus', () => { input.value = ''; });
    input.addEventListener('blur', () => { input.value = id ? db.tree[id].n : ''; });
    return h('div', { class: 'escolha' }, h('span', {}, label), input, hits);
  };
  const out = [h('h1', {}, 'Parentesco'), h('div', { class: 'dupla' }, field('Primeira pessoa', a, x => go(x, b)), field('Segunda pessoa', b, x => go(a, x)),
    b && h('button', { type: 'button', onclick: () => go(b, a) }, 'Trocar'))];
  if (b) {
    const all = related(a, b);
    if (a === b) out.push(h('p', { class: 'empty' }, 'Escolha duas pessoas diferentes.'));
    else if (all.length) {
      const [r] = all;
      out.push(h('p', { class: 'resposta' }, person(a, false), ` é ${term(a, r.a, r.b, half(r))} de `, person(b, false), '.'));
      if (r.a && r.b) out.push(h('p', { class: 'nota' }, `${r.a} ${r.a === 1 ? 'geração' : 'gerações'} de um lado e ${r.b} do outro até o antepassado comum mais próximo.`));
      if (all.length > 1) out.push(h('p', {}, `São parentes por ${all.length} caminhos.`));
      out.push(...all.slice(0, 12).map((r, i) => h('details', { class: 'caminho', open: !i }, h('summary', {}, r.a && r.b ? ['Por ', names(r.tops)] : 'Linha direta', h('small', {}, ` ${term(a, r.a, r.b, half(r))}`)),
        h('div', { class: 'lados' }, r.a ? column(r.x) : '', r.b ? column(r.y) : ''))));
      if (all.length > 12) out.push(h('p', { class: 'nota' }, `Mais ${all.length - 12} caminhos, mais distantes, não aparecem.`));
      out.push(h('p', { class: 'nota' }, 'O parentesco vale tanto quanto o elo mais fraco dos caminhos. Só conta o que está na árvore: outros laços podem existir.'));
    } else {
      const way = bridge(a, b);
      out.push(h('p', { class: 'resposta' }, 'Nenhum antepassado comum conhecido.'));
      if (way) out.push(h('p', {}, 'Ligação mais curta, passando por casamento:'), h('ol', { class: 'subida' }, way.map(([id, how], i) => {
        const prev = way[i - 1]?.[0], up = how === 'pai' || how === 'mãe', level = !i || how === 'par' ? null : up ? link(prev, id) : link(id, prev);
        return step(id, i ? how === 'par' ? ` forma casal com ${db.tree[prev].n}` : ` ${how} de ${db.tree[prev].n}. Filiação: ${LEVELS[level]}` : '', level);
      })));
    }
  }
  const list = marriages();
  out.push(h('section', {}, h('h2', {}, 'Casais aparentados'), h('p', { class: 'nota' }, 'Casais com antepassado comum conhecido na árvore.'),
    list.length ? h('ul', { class: 'linhas' }, list.map(([x, y, all]) => h('li', {}, h('a', { href: `#/parentesco/${x}/${y}` }, `${db.tree[x].n} e ${db.tree[y].n}`),
      h('small', {}, ` ${term(x, all[0].a, all[0].b, half(all[0]))}` + (all.length > 1 ? `, por ${all.length} caminhos` : '')))))
      : h('p', { class: 'empty' }, 'Nenhum, com o que se conhece hoje.')));
  main.replaceChildren(h('div', { class: 'pagina' }, out));
}
