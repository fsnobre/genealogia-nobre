// Curiosidades: notas escritas à mão em notas/curiosidades/ e números calculados da árvore no navegador.
import { db, ascend, h, load, person } from './util.js';
import { md } from './texto.js';
import { ready } from './eventos.js';

const TONES = { boa: 'bom', ruim: 'ruim', triste: 'triste' };
const ids = n => n.pessoas?.match(/I\d+/g) || [];
const badge = n => [n.tom && h('span', { class: `selo ${TONES[n.tom] || ''}` }, n.tom), n.estado !== 'revisado' && h('span', { class: 'selo' }, 'rascunho')];
const exact = t => { const m = t?.match(/^(\d\d)\/(\d\d)\/(\d{4})$/); return m && [+m[3], +m[2], +m[1]]; };
const age = p => { // anos completos, só com as duas datas exatas
  const a = exact(p.nasc), b = exact(p.obito);
  return a && b ? b[0] - a[0] - (b[1] < a[1] || (b[1] === a[1] && b[2] < a[2]) ? 1 : 0) : null;
};

// O período mais longo sem um salto maior que GAP anos: um registro isolado não prova permanência.
const GAP = 60;
const stay = all => {
  const runs = [];
  for (const a of all.sort((x, y) => x - y)) {
    const last = runs.at(-1);
    if (last && a - last.ate <= GAP) { last.ate = a; last.n++; } else runs.push({ de: a, ate: a, n: 1 });
  }
  return runs.sort((x, y) => y.ate - y.de - x.ate + x.de)[0];
};

export function numbers(root) {
  const line = [...ascend(root)].filter(([, x]) => x.g > 0), direct = new Set(line.map(([i]) => i));
  const names = new Map(), places = new Map(), gens = new Map();
  for (const [i, x] of line) {
    const first = db.tree[i].n.split(' ')[0];
    names.set(first, (names.get(first) || 0) + 1);
    gens.set(x.g, (gens.get(x.g) || 0) + 1);
  }
  for (const e of db.events) if (e.a && e.l && /^\d/.test(e.d) && /^(Nascimento|Batismo|Casamento|Óbito)/.test(e.t) && e.p.some(([i]) => direct.has(i))) {
    const n = e.l.split(',')[0];
    places.set(n, [...places.get(n) || [], e.a]);
  }
  for (const [n, all] of places) places.set(n, stay(all));
  const top = (map, by, n) => [...map].sort((a, b) => by(b[1]) - by(a[1])).slice(0, n);
  return {
    total: line.length, gens: [...gens].sort((a, b) => a[0] - b[0]), names: top(names, x => x, 6),
    places: top(places, x => x.ate - x.de, 8).filter(([, x]) => x.ate > x.de),
    lives: line.map(([i]) => [i, age(db.tree[i])]).filter(x => x[1] != null).sort((a, b) => b[1] - a[1]).slice(0, 5),
  };
}

function figures(root) {
  const x = numbers(root);
  if (!x.total) return null;
  const block = (title, note, items) => items.length > 0 && h('div', {}, h('h3', {}, title), h('ul', { class: 'linhas' }, items.map(i => h('li', {}, i))), note && h('p', { class: 'nota' }, note));
  return h('section', {}, h('h2', {}, 'Em números'),
    h('p', { class: 'nota' }, 'Calculado da árvore, só com os antepassados diretos de ', person(root, false), '. Muda quando entram documentos novos.'),
    h('p', {}, h('b', {}, x.total), ` antepassados diretos identificados, em ${x.gens.length} gerações.`),
    h('div', { class: 'lados' },
      block('Mais tempo no mesmo lugar', 'Do primeiro ao último nascimento, batismo, casamento ou óbito com data firme e lugar anotado, sem salto maior que 60 anos. A família pode ter chegado antes e saído depois.',
        x.places.map(([n, p]) => [h('b', {}, n), `: ${p.ate - p.de} anos, ${p.de}–${p.ate}`, h('small', {}, ` · ${p.n} registros`)])),
      block('Nomes mais comuns', null, x.names.map(([n, k]) => [h('b', {}, n), `: ${k}`])),
      block('Vidas mais longas', 'Só pessoas com as datas exatas de nascimento e óbito.', x.lives.map(([i, a]) => [person(i), `: ${a} anos`])),
      block('Quantos conhecemos por geração', 'O total possível dobra a cada geração.', x.gens.map(([g, n]) => `${g}ª: ${n} de ${2 ** g}`))));
}

export async function curiosities(main, [id], query, { current }) {
  const [{ curiosidades: all }] = await Promise.all([load('notas.json'), ready()]);
  if (!current()) return;
  const one = all?.find(n => n.id === decodeURIComponent(id || ''));
  if (one) {
    main.replaceChildren(h('div', { class: 'pagina historia' }, h('p', {}, h('a', { href: '#/curiosidades' }, 'Todas as curiosidades')), h('h1', {}, one.titulo),
      h('p', { class: 'nota' }, badge(one), one.tema && ` ${one.tema}`), md(one.texto),
      ids(one).length > 0 && h('section', {}, h('h2', {}, 'Pessoas'), h('ul', { class: 'colunas' }, ids(one).map(i => h('li', {}, person(i)))))));
    return;
  }
  const tone = query.get('tom'), theme = query.get('tema');
  const link = (key, value, label) => {
    const q = new URLSearchParams([['tom', tone], ['tema', theme]].filter(([k, v]) => v && k !== key));
    if (value) q.set(key, value);
    return h('a', { href: `#/curiosidades${q.size ? `?${q}` : ''}`, 'aria-current': (query.get(key) || '') === value && 'true' }, label);
  };
  const row = (key, label, every, values) => h('div', { class: 'abas', role: 'group', 'aria-label': label }, link(key, '', every), values.map(v => link(key, v, key === 'tom' ? { boa: 'Boas', ruim: 'Ruins', triste: 'Tristes' }[v] || v : v)));
  const values = key => [...new Set((all || []).map(n => n[key]).filter(Boolean))].sort((a, b) => a.localeCompare(b, 'pt'));
  const shown = (all || []).filter(n => (!tone || n.tom === tone) && (!theme || n.tema === theme));
  main.replaceChildren(h('div', { class: 'pagina' }, h('h1', {}, 'Curiosidades'),
    !all ? h('p', { class: 'empty' }, 'A pasta de notas não foi encontrada.')
      : !all.length ? h('p', { class: 'empty' }, 'Nenhuma curiosidade escrita ainda.')
        : [row('tom', 'Tom', 'Todas', values('tom')), row('tema', 'Tema', 'Todos os temas', values('tema')),
          shown.length ? h('ul', { class: 'cartoes' }, shown.map(n => h('li', {}, h('a', { href: `#/curiosidades/${encodeURIComponent(n.id)}` }, h('b', {}, n.titulo), n.resumo && h('span', {}, n.resumo), h('small', {}, badge(n))))))
            : h('p', { class: 'empty' }, 'Nenhuma curiosidade com esses filtros.')],
    figures(db.centro)));
}
