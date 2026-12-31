// Histórias escritas à mão em notas/historias/. O site só mostra; nunca compõe texto.
import { h, load, person } from './util.js';
import { md } from './texto.js';

const ids = n => n.pessoas?.match(/I\d+/g) || [];
const state = n => h('span', { class: `selo ${n.estado === 'revisado' ? 'bom' : ''}` }, n.estado === 'revisado' ? 'revisada' : 'rascunho');

export async function stories(main, [id], query, { current }) {
  const { historias: all } = await load('notas.json');
  if (!current()) return;
  const one = all?.find(n => n.id === decodeURIComponent(id || ''));
  if (one) {
    main.replaceChildren(h('div', { class: 'pagina historia' }, h('p', {}, h('a', { href: '#/historias' }, 'Todas as histórias')), h('h1', {}, one.titulo), h('p', { class: 'nota' }, state(one), one.data ? ` ${one.data}` : '', one.autor ? `, ${one.autor}` : ''),
      md(one.texto), ids(one).length > 0 && h('section', {}, h('h2', {}, 'Pessoas desta história'), h('ul', { class: 'colunas' }, ids(one).map(i => h('li', {}, person(i)))))));
    return;
  }
  main.replaceChildren(h('div', { class: 'pagina' }, h('h1', {}, 'Histórias'),
    !all ? h('p', { class: 'empty' }, 'A pasta de notas não foi encontrada.')
      : all.length ? h('ul', { class: 'cartoes' }, all.map(n => h('li', {}, h('a', { href: `#/historias/${encodeURIComponent(n.id)}` }, h('b', {}, n.titulo), n.resumo && h('span', {}, n.resumo), h('small', {}, state(n))))))
        : [h('p', { class: 'empty' }, 'Nenhuma história escrita ainda. Peça ao Claude: «escreva a história de…».'),
          h('p', {}, 'Cada história é uma nota em ', h('code', {}, 'minha-familia/notas/historias/'), ', com ', h('code', {}, 'titulo'), ', ', h('code', {}, 'estado'), ' (rascunho ou revisado) e ', h('code', {}, 'pessoas'), ' no cabeçalho. Os IDs de pessoas (I…) e citações (C…) escritos no texto viram links.')]));
}
