// Botão direito no Leque e na Árvore: numa pessoa, o caminho até o centro; em duas, o parentesco entre elas.
import { db, h, person } from './util.js';
import { related, term, half, climbs, bridge, column, names } from './parentesco.js';

const plural = (n, one, many) => `${n} ${n === 1 ? one : many}`;
const long = ways => [...ways].sort((a, b) => a.length - b.length);

// Dois antepassados do centro sem antepassado comum: as linhas se encontram no descendente mais próximo dos dois.
function meet(root, a, b) {
  const up = climbs(root);
  let best = null;
  for (const x of up.get(a) || []) for (const y of up.get(b) || []) {
    let i = 0;
    while (x[i + 1] && x[i + 1] === y[i + 1]) i++;
    const size = x.length + y.length - 2 * i;
    if (!best || size < best.size) best = { size, at: x[i], x: x.slice(i), y: y.slice(i) };
  }
  return best;
}
const isOf = (a, b, r) => h('p', { class: 'resposta' }, person(a, false), ` é ${term(a, r.a, r.b, half(r))} de `, person(b, false), r.a && r.b ? [', por ', names(r.tops)] : '', '.');

// O que acender e o que dizer. `one`: só uma pessoa foi marcada, e a outra ponta é o centro.
export function trace(a, b, root, one) {
  const all = related(a, b), pair = db.tree[a].unioes.some(([w]) => w === b), wed = pair && h('p', {}, 'Os dois formam casal na árvore.');
  if (all.length) {
    const [r] = all, direct = !r.a || !r.b, ways = direct ? long(all.map(r => r.a ? r.x : r.y)) : [r.x, r.y];
    return { ids: new Set(direct ? ways.flat() : [...ways.flat(), ...r.tops]), text: [isOf(a, b, r), wed,
      direct && h('p', { class: 'nota' }, plural(ways[0].length - 1, 'geração', 'gerações') + (ways.length > 1 ? ` pelo caminho mais curto; há ${ways.length} caminhos, todos acesos.` : ' de distância.')),
      !direct && all.length > 1 && h('p', { class: 'nota' }, `São parentes por ${all.length} caminhos; o mais próximo está aceso.`)],
      ways: direct ? ways.slice(0, 1) : ways };
  }
  const m = !one && meet(root, a, b);
  if (m) return { ids: new Set([...m.x, ...m.y]), text: [h('p', { class: 'resposta' }, person(a, false), ' e ', person(b, false), ' não têm antepassado comum conhecido.'), wed,
    h('p', {}, 'As duas linhas se encontram em ', person(m.at, false), `: ${db.tree[a].n} é ${term(a, 0, m.x.length - 1)} e ${db.tree[b].n} é ${term(b, 0, m.y.length - 1)}.`)], ways: [m.x, m.y] };
  const way = bridge(a, b);
  return { ids: new Set(way ? way.map(([id]) => id) : [a, b]), text: [h('p', { class: 'resposta' }, person(a, false), ' e ', person(b, false), ' não têm antepassado comum conhecido.'), wed,
    way && !pair && h('p', {}, 'Ligação mais curta, passando por casamento: ', way.map(([id], i) => [i ? ' → ' : '', person(id, false)]), '.')], ways: [] };
}

export function trail(main, centre) {
  let chosen = [], folded = matchMedia('(max-width: 700px)').matches;
  const clear = () => { chosen = []; paint(); };
  function paint() {
    main.querySelector('.trilha')?.remove();
    const frame = main.querySelector('.moldura'), stage = frame?.querySelector('.leque, .arvore');
    if (!stage) return;
    const root = centre(), [a, b = root] = chosen, on = chosen.length > 0;
    const t = on && a !== b ? trace(a, b, root, chosen.length === 1) : null;
    stage.classList.toggle('com-trilha', on);
    const seen = new Set();
    for (const e of stage.querySelectorAll('.no')) {
      const id = e.dataset.id, lit = on && !!id && (t ? t.ids.has(id) : id === a);
      e.classList.toggle('na-trilha', lit);
      e.classList.toggle('marcada', lit && chosen.includes(id));
      if (lit) seen.add(id);
    }
    for (const e of stage.querySelectorAll('.ligacao')) {
      e.classList.toggle('na-trilha', !!t && (e.dataset.filhos || '').split(' ').some(id => t.ids.has(id) && [db.tree[id]?.pais?.pai, db.tree[id]?.pais?.mae].some(p => t.ids.has(p))));
    }
    if (!on) return;
    const out = t ? [...t.ids].filter(id => !seen.has(id)).length : 0;
    frame.append(h('aside', { class: 'trilha', 'aria-label': 'Caminho e parentesco' },
      h('button', { type: 'button', class: 'fechar', 'aria-label': 'Fechar', onclick: clear }, '×'),
      h('div', { role: 'status' }, t ? t.text : h('p', { class: 'resposta' }, person(a, false), ' está no centro.')),
      out > 0 && h('p', { class: 'nota' }, plural(out, 'pessoa do caminho não aparece', 'pessoas do caminho não aparecem') + ' nesta tela.'),
      t?.ways.length > 0 && h('details', { open: !folded, ontoggle: e => { folded = !e.target.open; } }, h('summary', {}, 'Passo a passo'), h('div', { class: 'lados' }, t.ways.filter(w => w.length > 1).map(column))),
      h('p', { class: 'nota' }, chosen.length === 1 ? 'Clique com o botão direito em outra pessoa para ver o parentesco entre as duas.' : 'Um novo clique com o botão direito começa outra vez.'),
      t && h('a', { href: `#/parentesco/${a}/${b}` }, 'Abrir em Parentesco')));
  }
  const choose = id => { chosen = chosen.length === 1 && chosen[0] !== id ? [chosen[0], id] : chosen.length === 1 ? [] : [id]; paint(); };
  main.addEventListener('contextmenu', e => {
    const id = e.target.closest?.('.leque .no, .arvore .no')?.dataset.id;
    if (!id) return;
    e.preventDefault();
    choose(id);
  });
  document.addEventListener('keydown', e => { if (e.key === 'Escape' && chosen.length && main.querySelector('.trilha')) clear(); });
  return { paint, only(id) { chosen = [id]; paint(); } };
}
