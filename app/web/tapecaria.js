// Página da tapeçaria: ascendência de uma pessoa, com as gerações, o papel e os vivos à escolha.
import { db, h } from './util.js';
import { layout } from './fan.js';
import { board, picker } from './quadro.js';

const LEVELS = [3, 4, 5, 6, 8, 10, 99]; // gerações acima da pessoa
export async function tapestryPage(main, [id], query, { current }) {
  if (!db.tree[id]) id = db.tree[db.centro] ? db.centro : db.build.raizes[0];
  const depth = LEVELS.includes(+query.get('g')) ? +query.get('g') : 8, live = query.get('vivos') === '1', count = d => layout(id, d).filter(n => n.id).length;
  const go = (k, v) => { const q = new URLSearchParams(query); v ? q.set(k, v) : q.delete(k); location.replace(`#/tapecaria/${id}${String(q) ? '?' + q : ''}`); };
  await board(main, { kind: 'tapecaria', title: `Tapeçaria de ${db.tree[id].n}`, query, go, current, live, root: id, options: { depth, hideLiving: !live }, name: `tapecaria-${id}`,
    wait: count(depth) > 150 ? 'cerca de um minuto' : count(depth) > 60 ? 'uns 15 segundos' : 'alguns segundos',
    controls: [db.build.raizes.length > 1 && h('label', {}, 'Pessoa', h('select', { onchange: e => { location.hash = `#/tapecaria/${e.target.value}${String(query) ? '?' + query : ''}`; } }, [...new Set([id, ...db.build.raizes])].map(x => h('option', { value: x, selected: x === id }, db.tree[x].n)))),
      picker(go, 'Gerações acima', 'g', LEVELS.map(d => [d, `${d === 99 ? 'todas' : d} (${count(d)} pessoas)`]), depth), picker(go, 'Pessoas vivas', 'vivos', [['', 'só o primeiro nome'], ['1', 'nome e datas']], live ? '1' : '')],
    describe: s => `${s.pessoas} posições, ${s.distintas} pessoas. Fruto dourado: a linha continua acima.` });
}
