// Página do pomar: pessoas como frutos, uma cor por ramo. Antepassados de uma pessoa ou descendentes de um casal.
import { db, h } from './util.js';
import { board, picker } from './quadro.js';

const LEVELS = [3, 4, 5, 6, 8]; // oito é o teto deste formato
const kids = id => [...new Set(db.tree[id].unioes.flatMap(([, k]) => k))].filter(x => db.tree[x]);
function below(ids, depth) { const seen = new Set(); let now = ids; for (let d = 1; d <= depth && now.length; d++) { now = [...new Set(now)].filter(x => !seen.has(x)); now.forEach(x => seen.add(x)); now = now.flatMap(kids); } return seen.size; }
function above(id, depth) { const seen = new Set(); let now = [id]; for (let d = 0; d <= depth && now.length; d++) { now.forEach(x => seen.add(x)); now = now.flatMap(x => [db.tree[x].pais?.pai, db.tree[x].pais?.mae]).filter(x => x && db.tree[x]); } return seen; }
const born = (a, b) => (db.tree[a || b].unioes.find(([w]) => (w || null) === (a ? b : null))?.[1] || []).filter(x => db.tree[x]);
let list; // casais com descendência que renda um desenho
const couples = () => list ||= [...new Set(Object.values(db.tree).filter(p => p.pais?.pai || p.pais?.mae).map(p => `${p.pais.pai || '-'}/${p.pais.mae || '-'}`))].map(key => { const [a, b] = key.split('/').map(x => db.tree[x] ? x : null); return a || b ? { key, a, b, kids: born(a, b).length, n: below(born(a, b), 8) } : null; }).filter(c => c && c.n >= 5).sort((x, y) => y.n - x.n || y.kids - x.kids);

export async function orchardPage(main, [first, second], query, { current }) {
  const pair = second ? couples().find(c => c.key === `${first}/${second}`) : null, id = !pair && db.tree[first] ? first : db.tree[db.centro] ? db.centro : db.build.raizes[0];
  const depth = LEVELS.includes(+query.get('g')) ? +query.get('g') : 8, live = query.get('vivos') === '1', here = pair ? pair.key : id, tail = String(query) ? '?' + query : '';
  const go = (k, v) => { const q = new URLSearchParams(query); v ? q.set(k, v) : q.delete(k); location.replace(`#/pomar/${here}${String(q) ? '?' + q : ''}`); };
  const names = c => [c.a, c.b].filter(Boolean).map(x => db.tree[x].n).join(' e '), move = to => { location.hash = `#/pomar/${to}${tail}`; };
  const start = () => { const line = above(id, 99); return couples().filter(c => line.has(c.a) || line.has(c.b)).sort((x, y) => Math.min(y.kids, 7) * y.n - Math.min(x.kids, 7) * x.n)[0] || couples()[0]; }; // muitos filhos e muita descendência
  const count = d => pair ? below(born(pair.a, pair.b), d) + [pair.a, pair.b].filter(Boolean).length : above(id, d).size;
  await board(main, { kind: 'pomar', title: pair ? `Pomar de ${names(pair)}` : `Pomar de ${db.tree[id].n}`, query, go, current, live, root: pair ? [pair.a, pair.b] : [id], options: { depth, hideLiving: !live }, name: `pomar-${here.replace('/', '-')}`,
    wait: count(depth) > 60 ? 'uns 15 segundos' : 'alguns segundos',
    controls: [h('label', {}, 'Mostrar', h('select', { onchange: e => move(e.target.value === 'casal' ? start().key : db.tree[db.centro] ? db.centro : db.build.raizes[0]) }, h('option', { value: 'pessoa', selected: !pair }, 'antepassados'), couples().length > 0 && h('option', { value: 'casal', selected: !!pair }, 'descendentes'))),
      pair ? h('label', {}, 'Casal', h('select', { onchange: e => move(e.target.value) }, couples().map(c => h('option', { value: c.key, selected: c === pair }, `${names(c)} (${c.n})`))))
        : h('label', {}, 'Pessoa', h('select', { onchange: e => move(e.target.value) }, [...new Set([id, ...db.build.raizes])].map(x => h('option', { value: x, selected: x === id }, db.tree[x].n)))),
      picker(go, pair ? 'Gerações abaixo' : 'Gerações acima', 'g', LEVELS.map(d => [d, `${d} (${count(d)} pessoas)`]), depth), picker(go, 'Pessoas vivas', 'vivos', [['', 'só o primeiro nome'], ['1', 'nome e datas']], live ? '1' : '')],
    describe: s => `${s.distintas} pessoas.${s.continuam ? ` Ponto amarelo: a linha continua ${pair ? 'abaixo' : 'acima'}.` : ''}${s.repetidas ? ' Borda tracejada: a pessoa já aparece em outro galho.' : ''}` });
}
