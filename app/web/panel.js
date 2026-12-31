// Painel da pessoa: vida, família, fontes e notas.
import { link, LEVELS } from './prova.js';
import { db, h, load, person, rich, span, file } from './util.js';

export const cites = ids => ids.length
  ? h('span', { class: 'cits' }, ids.map(c => h('a', { href: `#/d/${c}`, title: db.doc.get(c)?.fonte }, c)))
  : h('span', { class: 'sem' }, 'sem fonte');

export const confidence = n => `${db.build.confianca[n]} (${n} de 4)`;

function section(title, ...body) {
  const id = 's-' + title.toLowerCase();
  return h('section', { 'aria-labelledby': id }, h('h3', { id }, title), body);
}

function life(p) {
  if (!p.vida.length) return h('p', { class: 'empty' }, 'Nenhum evento registrado.');
  return h('ol', { class: 'vida' }, p.vida.map(e => h('li', {},
    h('span', { class: 'data' }, e.d || 'sem data'),
    h('div', {}, h('b', {}, e.t), e.papel ? ` (${e.papel})` : '', e.com ? [' com ', person(e.com, false)] : '', e.l ? `, ${e.l}` : '',
      e.x ? h('p', {}, rich(e.x)) : null, cites(e.c)))));
}

function investigation(p) {
  const f = p.pais[0];
  const parents = f ? [f.pai, f.mae].filter(Boolean) : [];
  const evidence = f?.c || [];
  const related = p.docs.filter(([id]) => !evidence.includes(id));
  const record = id => {
    const d = db.doc.get(id);
    return h('a', { class: 'evidence-record', href: `#/d/${id}` },
      h('strong', {}, d ? [d.tipo, d.data].filter(Boolean).join(' · ') : id),
      h('span', {}, d?.fonte || id), d && h('small', {}, confidence(d.conf), ' · Abrir documento →'));
  };
  return h('section', { class: 'investigation' },
    h('small', {}, 'INVESTIGAR FILIAÇÃO'),
    h('h3', {}, parents.length ? 'O que sustenta este vínculo?' : 'Quem são os pais?'),
    parents.map(id => h('p', {}, person(id), h('span', {}, ' · ', LEVELS[link(p.id, id)]))),
    evidence.length ? evidence.map(record) : h('p', {}, 'Sem citação direta de filiação. Procure os nomes dos pais no registro de nascimento ou batismo.'),
    !evidence.length && f?.cf.length ? h('details', {}, h('summary', {}, 'Indícios da união dos pais'), f.cf.map(record)) : null,
    related.length ? h('details', {}, h('summary', {}, `Outros documentos para conferir (${related.length})`),
      related.map(([id]) => record(id))) : null);
}

function family(p) {
  const row = (label, ids, extra) => ids.length ? h('div', {}, h('dt', {}, label), h('dd', {}, ids.map(i => h('div', {}, person(i))), extra)) : null;
  const proof = f => f === p.pais[0] && h('p', { class: 'nota' }, [['Pai', f.pai], ['Mãe', f.mae]].filter(([, id]) => id)
    .map(([who, id]) => `${who}: ${LEVELS[link(p.id, id)]}.`).join(' '));
  const out = p.pais.map(f => h('dl', {},
    row('Pai', [f.pai].filter(Boolean)), row('Mãe', [f.mae].filter(Boolean)), row('Irmãos', f.irmaos),
    h('div', {}, h('dt', {}, 'Filiação'), h('dd', {}, cites(f.c), proof(f),
      !f.c.length && f.cf.length ? h('p', { class: 'nota' }, 'A união dos pais tem citação: ', cites(f.cf)) : null))));
  if (!p.pais.length) out.push(h('p', { class: 'nota' }, 'Pais não encontrados.'));
  for (const u of p.unioes) out.push(h('dl', {},
    row('União', [u.com].filter(Boolean), cites(u.c)) || h('div', {}, h('dt', {}, 'União'), h('dd', {}, 'Pessoa não identificada')),
    row('Filhos', u.filhos)));
  return out;
}

function sources(p) {
  if (!p.docs.length) return h('p', { class: 'empty' }, 'Nenhum documento ligado a esta pessoa.');
  return h('ul', { class: 'fontes' }, p.docs.map(([id, uses]) => {
    const d = db.doc.get(id), pic = d.img.find(i => db.media[i].ext !== 'txt');
    return h('li', {}, h('a', { href: `#/d/${id}` },
      pic ? h('img', { src: file(pic, 'mini'), alt: '', loading: 'lazy' }) : h('span', { class: 'semimg' }, 'sem imagem'),
      h('span', {}, h('b', {}, d.tipo, d.data ? `, ${d.data}` : ''), h('span', {}, d.fonte),
        h('small', {}, `${uses.join(', ')}. Confiança ${confidence(d.conf)}`))),
      d.original.links.length && !d.original.busca ? h('a', { class: 'original', href: d.original.links[0][1], target: '_blank', rel: 'noopener noreferrer' }, `Fonte original: ${d.original.links[0][0]}`) : '');
  }));
}

export async function panel(el, id, { prepareDocuments, close, locate, way }) {
  const t = db.tree[id];
  if (!t) { el.replaceChildren(h('p', { class: 'empty' }, `${id} não existe nesta versão do site.`), h('button', { type: 'button', onclick: close }, 'Fechar')); el.hidden = false; return; }
  const p = await load(`people/${id}.json`);
  if (location.hash.split('?')[0] !== '#/p/' + id) return;
  const kin = Object.entries(t.kin).filter(([r]) => r !== id)
    .map(([r, k]) => k.g != null ? `${k.k} de ${db.tree[r].n}` : k.k);
  const title = h('h2', { tabindex: -1 }, t.n);
  const proof = h('div', {});
  const refs = h('div', {});
  async function fill() {
    proof.replaceChildren(h('p', { role: 'status' }, 'Consultando documentos de filiação…'));
    try {
      if (!db.documentsLoaded) await prepareDocuments();
      proof.replaceChildren(investigation(p));
      refs.replaceChildren(sources(p));
    } catch {
      proof.replaceChildren('Fontes indisponíveis. ', h('button', { type: 'button', onclick: fill }, 'Tentar de novo'));
    }
  }
  fill();
  el.replaceChildren(...[
    h('div', { class: 'topo' }, h('span', { class: 'id' }, id), h('button', { type: 'button', class: 'fechar', onclick: close }, 'Fechar')),
    title,
    t.alt.length ? h('p', { class: 'alt' }, 'Também: ', t.alt.join('; ')) : null,
    kin.length ? h('p', { class: 'parentesco' }, kin.join('; ')) : null,
    span(t) ? h('p', { class: 'datas' }, span(t)) : null,
    proof,
    h('div', { class: 'acoes' },
      h('a', { class: 'botao forte', href: `#/leque/${id}` }, 'Pôr no centro'),
      h('button', { type: 'button', onclick: () => locate(id) }, 'Mostrar no leque'),
      id !== db.centro && h('button', { type: 'button', onclick: () => way(id) }, 'Caminho até o centro'),
      h('a', { class: 'botao', href: `#/arvore/${id}` }, 'Árvore'),
      h('a', { class: 'botao', href: `#/vidas/${id}` }, 'Linhas de vida'),
      h('a', { class: 'botao', href: `#/tempo?pessoa=${id}&familia=1` }, 'Linha do tempo'),
      h('a', { class: 'botao', href: `#/mapa?pessoa=${id}` }, 'Mapa'),
      h('a', { class: 'botao', href: id === db.centro ? `#/parentesco/${id}` : `#/parentesco/${db.centro}/${id}` }, 'Parentesco'),
      h('a', { class: 'botao', href: `#/imprimir/ficha/${id}` }, 'Imprimir')),
    (db.stories || []).filter(n => n.pessoas?.match(/I\d+/g)?.includes(id)).map(n => h('p', { class: 'aviso' }, 'História: ', h('a', { href: `#/historias/${encodeURIComponent(n.id)}` }, n.titulo))),
    (db.curiosities || []).filter(n => n.pessoas?.match(/I\d+/g)?.includes(id)).map(n => h('p', { class: 'aviso' }, 'Curiosidade: ', h('a', { href: `#/curiosidades/${encodeURIComponent(n.id)}` }, n.titulo))),
    p.pontas.map(e => h('details', { class: 'aviso ponta' }, h('summary', {}, 'Ponta aberta: faltam os pais de ', e.rotulo.replace(/^(Pai|Mãe|Pais) de /, '')),
      h('p', {}, rich(e.sabe)), h('p', {}, h('b', {}, 'Próximo passo. '), rich(e.proximo)),
      h('p', { class: 'nota' }, rich(e.validacao), ` Revisto em ${e.revisto}.`))),
    p.elos.map(e => h('details', { class: 'aviso elo' }, h('summary', {}, 'Elo frágil: ', rich(e.elo)),
      h('p', {}, rich(e.problema)), h('p', {}, h('b', {}, 'O que resolveria. '), rich(e.resolve)))),
    section('Vida', life(p)), section('Família', family(p)), section('Fontes', refs),
    p.notas.length ? section('Notas', p.notas.map(n => h('div', { class: 'texto' }, rich(n)))) : null,
  ].flat().filter(Boolean));
  el.hidden = false;
  el.scrollTop = 0;
  title.focus({ preventScroll: true });
}
