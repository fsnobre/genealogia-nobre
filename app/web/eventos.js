// O que a linha do tempo e o mapa têm em comum: carga, filtros e a lista de acontecimentos.
import { db, h, load, person, rich, tone } from './util.js';
import { cites } from './panel.js';
import { layout } from './fan.js';

export async function ready() {
  if (!db.events) { const x = await load('eventos.json'); db.events = x.eventos; db.places = x.lugares; }
}

const near = id => { // pais, cônjuges, irmãos e filhos
  const p = db.tree[id], out = new Set([id]);
  for (const x of [p.pais?.pai, p.pais?.mae]) if (x) { out.add(x); for (const [, k] of db.tree[x].unioes) k.forEach(c => out.add(c)); }
  for (const [w, k] of p.unioes) { if (w) out.add(w); k.forEach(c => out.add(c)); }
  return out;
};

export function pick(q) {
  const who = q.get('pessoa')?.match(/I\d+/)?.[0], from = +q.get('de') || null, to = +q.get('ate') || null;
  const [root, slot] = (q.get('ramo') || '').split('.');
  const set = who && db.tree[who] && (q.get('familia') ? near(who) : new Set([who]));
  const own = i => {
    const k = db.tree[i].kin, of = root ? [k[root]].filter(Boolean) : Object.values(k);
    return (!set || set.has(i)) && (!root || (of.length && (!slot || of[0].r.includes(+slot)))) && (!q.get('direta') || of.some(x => x.g != null));
  };
  // Da família próxima, só o que aconteceu durante a vida da pessoa.
  const life = who && q.get('familia') ? [db.tree[who].an ?? -Infinity, db.tree[who].ao ?? Infinity] : null;
  return db.events.filter(e => e.p.some(([i]) => own(i)) && (!q.get('tipo') || e.t === q.get('tipo'))
    && (!(from || to) || (e.a && (!from || e.a >= from) && (!to || e.a <= to)))
    && (!life || e.p.some(([i]) => i === who) || (e.a && e.a >= life[0] && e.a <= life[1])));
}

export function form(q, { kinds }, draw) {
  const branches = db.build.raizes.flatMap(r => [[r, `Ascendência de ${db.tree[r].n}`],
    ...layout(r, 2).filter(n => n.d === 2 && n.id).map(n => [`${r}.${n.slot}`, `– ramo de ${db.tree[n.id].n}`])]);
  const who = q.get('pessoa')?.match(/I\d+/)?.[0];
  const select = (name, label, all, options) => h('label', {}, label, h('select', { name }, h('option', { value: '' }, all),
    options.map(([v, t]) => h('option', { value: v, selected: q.get(name) === v }, t))));
  const tick = (name, label) => h('label', { class: 'marca' }, h('input', { type: 'checkbox', name, value: '1', checked: !!q.get(name) }), label);
  const span = (name, label) => h('label', {}, label, h('input', { name, type: 'number', min: 1500, max: 2100, placeholder: 'ano', value: q.get(name) || '' }));
  const el = h('form', { class: 'filtros', onsubmit: e => e.preventDefault() },
    select('ramo', 'Ramo', 'Todos', branches),
    h('label', {}, 'Pessoa', h('input', { name: 'pessoa', type: 'search', list: 'pessoas', placeholder: 'escolha na lista', value: db.tree[who] ? `${db.tree[who].n} (${who})` : '' })),
    kinds && select('tipo', 'Acontecimento', 'Todos', [...new Set(db.events.map(e => e.t))].sort((a, b) => a.localeCompare(b, 'pt')).map(t => [t, t])),
    span('de', 'De'), span('ate', 'Até'), tick('direta', 'Só antepassados diretos'), kinds && tick('familia', 'Com a família próxima'),
    h('button', { type: 'reset' }, 'Limpar'));
  const read = () => {
    const now = new URLSearchParams([...new FormData(el)].filter(([, v]) => v)), id = now.get('pessoa')?.match(/\((I\d+)\)/)?.[1];
    id ? now.set('pessoa', id) : now.delete('pessoa');       // nome digitado pela metade ainda não filtra
    if (el.elements.familia) el.elements.familia.disabled = !id;
    if (!id) now.delete('familia');
    draw(now);
  };
  el.addEventListener('input', read);
  el.addEventListener('reset', e => { e.preventDefault(); for (const f of el.elements) f.type === 'checkbox' ? f.checked = false : f.value = ''; read(); });
  return { el, read };
}

export const branch = e => { const all = e.p.map(([i]) => tone(i)); return all.find(t => t[0] === 'r') || (all.includes('tronco') ? 'tronco' : 'fora'); };
export const list = (events, place = true) => h('ol', { class: 'eventos' }, events.map(e => h('li', { class: branch(e) },
  h('span', { class: 'data' }, e.d || 'sem data'),
  h('div', {}, h('b', {}, e.t), ' · ', e.p.map(([i, role], n) => [n ? ' e ' : '', person(i, false), role ? ` (${role})` : '']),
    place && e.l ? h('small', {}, ` · ${e.l}`) : null, e.x ? h('p', {}, rich(e.x)) : null, cites(e.c)))));
export const plural = n => `${n} acontecimento${n === 1 ? '' : 's'}`;
