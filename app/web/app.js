import { db, h, load, fold, years, span, ascend } from './util.js';
import { fan, layout, DEPTHS } from './fan.js';
import { panel } from './panel.js';
import { gallery, viewer } from './docs.js';
import { tree, compact } from './arvore.js';
import { timeline } from './tempo.js';
import { map } from './mapa.js';
import { lives } from './vidas.js';
import { pick as events, ready } from './eventos.js';
import { ruler, middle, SPAN } from './regua.js';
import { strength, LEVELS } from './prova.js';
import { shot, fly } from './voo.js';
import { research } from './pesquisa.js';
import { place, places, short } from './lugares.js';
import { kinship } from './parentesco.js';
import { stories } from './historias.js';
import { curiosities } from './curiosidades.js';
import { today, news } from './hoje.js';
import { print } from './imprimir.js';
import { tapestryPage } from './tapecaria.js';
import { orchardPage } from './pomar.js';
import { trail } from './trilha.js';

const $ = id => document.getElementById(id);
const main = $('main'), side = $('panel'), dlg = $('viewer'), q = $('q'), hits = $('hits');
const phone = matchMedia('(max-width: 700px)'), narrow = matchMedia('(max-width: 1180px)'); // narrow: menu lateral
const state = { base: null, drawn: null, root: null, depth: 99, chosen: false, fan: null, turnNo: 0, list: [], person: null, year: null, proof: false, ruler: null };
const menu = $('menu'), nav = $('secoes'), drawerBox = $('lateral'), opts = $('opcoes');
const QUERY = { documentos: gallery, tempo: timeline, mapa: map };
const PAGES = { pesquisa: research, lugares: place, parentesco: kinship, historias: stories, curiosidades: curiosities, hoje: today, imprimir: print, tapecaria: tapestryPage, pomar: orchardPage }; // páginas de texto, sem desenho nem centro

// -- menu lateral (telas estreitas) e opções da tela ----------------------------------
function drawer(open) {
  if (open === (menu.getAttribute('aria-expanded') === 'true')) return;
  menu.setAttribute('aria-expanded', open);
  document.body.classList.toggle('menu-aberto', open);
  drawerBox.style.top = open ? `${document.querySelector('header').offsetHeight}px` : '';
  for (const e of [$('layout'), q.parentNode, opts]) e.inert = open;
  (open ? nav.querySelector('[aria-current]') || nav.querySelector('a') : menu).focus();
}
// As páginas de texto ficam em «Mais» nas telas largas; no menu lateral aparecem todas.
const more = $('mais'), others = $('outras');
function extra(open) { more.setAttribute('aria-expanded', open); others.classList.toggle('aberto', open); }
more.addEventListener('click', () => extra(more.getAttribute('aria-expanded') !== 'true'));
others.addEventListener('click', () => extra(false));
document.addEventListener('pointerdown', e => { if (!others.contains(e.target) && !more.contains(e.target)) extra(false); });
others.addEventListener('keydown', e => { if (e.key === 'Escape') { e.stopPropagation(); extra(false); more.focus(); } });
const badge = n => { nav.querySelector('[data-view=hoje]').dataset.n = more.dataset.n = n || ''; };
menu.addEventListener('click', () => drawer(menu.getAttribute('aria-expanded') !== 'true'));
nav.addEventListener('click', e => { if (e.target !== more) drawer(false); });
document.addEventListener('pointerdown', e => { if (!drawerBox.contains(e.target) && !menu.contains(e.target)) drawer(false); });
narrow.addEventListener('change', () => drawer(false));
function options(open) {
  opts.setAttribute('aria-expanded', open);
  document.body.classList.toggle('sem-opcoes', !open);
}
opts.addEventListener('click', () => options(opts.getAttribute('aria-expanded') !== 'true'));
options(false);
// Com as opções escondidas, o botão ainda diz quantos filtros estão valendo.
const active = n => { opts.textContent = n ? `Opções (${n})` : 'Opções'; opts.classList.toggle('forte', n > 0); };

// -- vistas de fundo --------------------------------------------------------
const branches = root => { // rótulo de cada cor: o avô ou a avó que abre o ramo
  const out = [];
  for (const n of layout(root, 2)) if (n.d === 2 && n.id) out.push([n.slot, db.tree[n.id].n]);
  return out.sort((a, b) => a[0] - b[0]);
};

// Quem está no centro (qualquer pessoa) vale para todas as telas e define as cores. O número de gerações
// é um só para leque, árvore, gerações e vidas. As duas escolhas ficam no cabeçalho; no celular, no menu.
const centre = $('centro'), depth = document.querySelector('[name=geracoes]');
// No celular a árvore abre só até os avós, para as caixas caberem inteiras, até alguém escolher as gerações.
const tall = () => phone.matches && state.view === 'arvore' && !state.chosen ? 2 : state.depth;
function sync() {
  if (document.activeElement !== centre) centre.value = db.tree[state.root].n;
  centre.title = db.tree[state.root].n;
  depth.value = tall();
  centre.parentNode.hidden = state.view === 'documentos' || !!PAGES[state.view];
  depth.parentNode.hidden = !!QUERY[state.view] || !!PAGES[state.view];
  opts.hidden = !QUERY[state.view];
  ages.hidden = !DRAW[state.view] && state.view !== 'mapa';
}
function recentre(id) {
  drawer(false);
  if (!QUERY[state.view]) { location.hash = `#/${state.view}/${id}`; return; }
  state.root = db.centro = id;
  state.drawn = null;
  if (location.hash === state.base) route(); else location.hash = state.base;
}
const key = (cls, text) => h('li', {}, h('i', { class: `cor ${cls}` }), text);
const colours = root => [...branches(root).map(([i, n]) => key(`r${i}`, `ramo de ${n}`)), QUERY[state.view] && key('fora', 'fora desta ascendência')];

// -- régua de anos e força da prova --------------------------------------------------
// As duas só acendem, apagam ou recolorem o que já está desenhado, e valem para todas as vistas de ascendência.
const track = trail(main, () => state.root);
function paint() {
  if (!DRAW[state.view] || !state.ruler) return;
  track.paint();
  state.ruler.show(state.year);
  state.ruler.mark(main, state.year);
  state.fan?.year?.(state.year);
  main.classList.toggle('provas', state.proof);
  main.querySelector('.forca')?.setAttribute('aria-pressed', state.proof);
  for (const li of main.querySelectorAll('.chave-prova li')) li.lastChild.textContent = ` ${main.querySelectorAll(`[data-prova=${li.dataset.nivel}]`).length}`;
}
main.addEventListener('redesenho', paint);
function setYear(y) {
  state.year = y;
  paint();
  for (const v of ['tempo', 'mapa']) { // Tempo e Mapa abrem no mesmo período, se não houver outro escolhido à mão
    const link = nav.querySelector(`[data-view=${v}]`), p = new URLSearchParams(link.hash.split('?')[1]);
    if (!middle(p) && (p.has('de') || p.has('ate'))) continue;
    if (y == null) { p.delete('de'); p.delete('ate'); } else { p.set('de', y - SPAN); p.set('ate', y + SPAN); }
    link.href = `#/${v}` + (String(p) ? '?' + p : '');
  }
}
// A linha do tempo só aparece a pedido, e a escolha fica guardada no navegador. Ao ocultar, volta a mostrar todos os anos.
const ages = $('linha-do-tempo');
function showAges(on) {
  ages.setAttribute('aria-pressed', on);
  document.body.classList.toggle('sem-regua', !on);
  if (!on && state.year != null) state.ruler?.clear();
}
ages.addEventListener('click', () => {
  const on = ages.getAttribute('aria-pressed') !== 'true';
  localStorage.setItem('linha-do-tempo', on ? '1' : '');
  showAges(on);
  drawer(false);
});
showAges(!!localStorage.getItem('linha-do-tempo'));
const newRuler = root => (state.ruler = ruler(root, tall(), setYear)).el;
const proofButton = () => h('button', { type: 'button', class: 'forca', 'aria-pressed': 'false', onclick: () => { state.proof = !state.proof; paint(); } }, h('span', {}, 'Força da '), h('span', {}, 'prova'));
const proofKey = () => h('ul', { class: 'chave-prova' }, Object.entries(LEVELS).map(([k, t]) =>
  h('li', { 'data-nivel': k }, h('i', { class: 'cor', 'data-nivel': k }), t[0].toUpperCase() + t.slice(1), h('b', {}, ''))));

function frame(view, root, title, body, ...legend) {
  state.fan = body;
  main.replaceChildren(h('h1', { class: 'oculto' }, title), h('div', { class: 'moldura' }, body.el, h('div', { class: 'rodape' },
    h('details', { class: 'legenda', open: !phone.matches }, h('summary', {}, 'Legenda'), h('ul', { class: 'chave' }, colours(root), legend), proofKey()), proofButton()), newRuler(root)));
  body.start();
  paint();
  if (state.person) body.show(state.person);
}
async function deepen(n) {
  const turn = ++state.turnNo;
  state.depth = n;
  state.chosen = true;
  sync();
  await DRAW[state.view](state.root, () => turn === state.turnNo);
}
const beyond = root => layout(root, 99).filter(n => n.id && n.d > state.depth).length;
const open = id => { location.hash = `#/p/${id}`; };
const HINT = () => h('li', {}, 'Botão direito: caminho até o centro; em duas pessoas, o parentesco');
const drawTree = root => frame('arvore', root, `Árvore de ${db.tree[root].n}`, (compact(phone.matches), tree(root, tall(), open)),
  key('vazio', 'não encontrado'), key('fragil', 'elo frágil'), key('semfonte', 'filiação sem citação'), h('li', {}, 'Botões: + e − abrem pais e filhos; o número abre os irmãos'), HINT());
const drawFan = root => frame('leque', root, 'Leque de ascendência', fan(root, state.depth, open),
  key('fragil', 'elo frágil'), key('semfonte', 'filiação sem citação'), key('mais', 'há mais gerações acima'), HINT());
async function drawLives(root, current) {
  const v = await lives(root, open, state.depth), above = beyond(root);
  if (!current()) return;
  frame('vidas', root, `Linhas de vida da ascendência de ${db.tree[root].n}`, v, key('certo', 'anos documentados'), key('estima', 'estimativa'), key('semfonte', 'filiação sem citação'),
    above > 0 && h('li', {}, `mais ${above} nas gerações acima`), v.lost > 0 && h('li', {}, `${v.lost} sem data possível, fora do desenho`));
}

const TITLES = ['', 'Pais', 'Avós', 'Bisavós', 'Trisavós', 'Tetravós', 'Pentavós', 'Hexavós', 'Heptavós', 'Octavós'];
function drawList(root) {
  const rings = [], above = beyond(root);
  for (const n of layout(root, state.depth)) if (n.d) (rings[n.d] ||= []).push(n);
  const rows = id => [...main.querySelectorAll('.lista li')].filter(li => li.firstChild.dataset.id === id);
  state.fan = { show(id) { main.querySelectorAll('.lista li.atual').forEach(li => li.classList.remove('atual')); rows(id).forEach(li => li.classList.add('atual')); },
    find(id) { const [li] = rows(id); li?.scrollIntoView({ block: 'center' }); li?.firstChild.focus({ preventScroll: true }); }, places: () => new Map([...main.querySelectorAll('li [data-id]')].reverse().map(e => {
    const b = e.parentNode.getBoundingClientRect();
    return [e.dataset.id, [b.left + 3, b.top + b.height / 2, 6, b.height]];
  })) };
  main.replaceChildren(h('div', { class: 'lista' }, h('h1', {}, 'Ascendência de ', db.tree[root].n), h('div', { class: 'provas-lista' }, proofButton(), proofKey()),
    rings.map((ring, d) => {
      const people = ring.filter(n => n.id).sort((a, b) => a.a - b.a), missing = ring.length - people.length;
      if (!people.length) return '';
      return h('section', {}, h('h2', {}, TITLES[d] || `${d}º grau`, h('small', {}, ` ${people.length} conhecidos` + (missing ? `, ${missing} em aberto` : ''))),
        h('ul', {}, people.map(n => {
          const p = db.tree[n.id], proof = strength(n);
          return h('li', { class: d > 1 ? `r${n.slot}` : 'tronco', 'data-prova': proof, title: `Filiação: ${LEVELS[proof]}` }, h('a', { href: `#/p/${n.id}`, 'data-id': n.id }, h('b', {}, p.n), h('span', {}, span(p) || 'sem datas'),
            h('small', {}, `${n.role} de ${db.tree[n.child.id].n}`)),
            h('span', { class: 'marcas' }, p.ponta.length ? h('em', {}, 'ponta aberta') : '', proof === 'fragil' ? h('em', {}, 'elo frágil') : '',
              db.tree[n.child.id].pais.fonte ? '' : h('em', {}, 'ligação sem citação')));
        })));
    }),
    above > 0 && h('p', { class: 'acima' }, `Mais ${above} ${above === 1 ? 'conhecido' : 'conhecidos'} acima da ${state.depth}ª geração. `,
      h('button', { type: 'button', onclick: () => { deepen(99); main.focus(); } }, 'Mostrar todas'))), newRuler(root));
  paint();
}
const DRAW = { leque: drawFan, arvore: drawTree, geracoes: drawList, vidas: drawLives };

// Tempo e Mapa dividem os filtros; o tipo de acontecimento e a família próxima só existem em Tempo.
function keep(view, now) {
  const link = v => nav.querySelector(`[data-view=${v}]`), put = (v, p) => { link(v).href = `#/${v}` + (String(p) ? '?' + p : ''); };
  put(view, now);
  if (view === 'mapa') {
    const old = new URLSearchParams(link('tempo').hash.split('?')[1]), next = new URLSearchParams(now);
    for (const k of ['tipo', 'familia']) if (old.get(k) && (k === 'tipo' || now.get('pessoa'))) next.set(k, old.get(k));
    put('tempo', next);
  } else if (view === 'tempo') {
    const next = new URLSearchParams(now);
    next.delete('tipo'); next.delete('familia');
    put('mapa', next);
  }
}

async function drawBase(view, arg, query, rest = []) {
  const id = PAGES[view] ? location.hash : QUERY[view] ? `${view}?${query}` : `${view}/${arg || ''}`;
  if (state.drawn === id) return;
  const before = shot(state.fan), turn = ++state.turnNo, current = () => turn === state.turnNo;
  state.drawn = id;
  state.view = view;
  state.fan = state.ruler = null;
  if (DRAW[view] && db.tree[arg]) state.root = arg;
  const root = db.centro = state.root;
  document.querySelectorAll('nav a').forEach(a => a.dataset.view === view ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current'));
  $('onde').textContent = nav.querySelector(`[data-view=${view}]`).textContent;
  extra(false);
  more.classList.toggle('dentro', !!PAGES[view]);
  sync();
  active(0);
  main.className = PAGES[view] ? `texto-corrido v-${view}` : view;
  main.scrollTop = 0;
  if (PAGES[view]) {
    await PAGES[view](main, rest, query, { finder, current, badge });
    return;
  }
  if (QUERY[view]) {
    const made = await QUERY[view](main, query, (now, list) => {
      if (!current()) return;
      active([...now.keys()].length);
      keep(view, now);
      if (view !== 'documentos') { state.year = middle(now); state.ruler?.show(state.year); }
      if (view === 'documentos') state.list = list;
      state.drawn = `${view}?${now}`;
      state.base = `#/${view}` + (String(now) ? '?' + now : '');
      if (location.hash.startsWith(`#/${view}`)) history.replaceState(null, '', state.base);
    }, view === 'documentos' ? null : h('ul', { class: 'cores' }, colours(root)), current);
    if (!current()) return;
    state.fan = made || null;
    if (view === 'mapa') {
      state.ruler = ruler(root, 99, (y, done) => { state.ruler.show(y); made.period(y && y - SPAN, y && y + SPAN, done); },
        y => y == null ? ['Arraste para ver cada época'] : [h('b', {}, y), ` · acontecimentos de ${y - SPAN} a ${y + SPAN}`]);
      main.append(state.ruler.el);
      state.ruler.show(state.year);
    }
  } else {
    await ready();
    if (!current()) return;
    await DRAW[view](root, current);
  }
  if (current()) fly(main, before, shot(state.fan));
}

// -- rotas ------------------------------------------------------------------
function closePanel() { side.hidden = true; state.person = null; state.fan?.show(null); entitle(); }
const back = () => { location.hash = state.person ? `#/p/${state.person}` : state.base; };

let documentsReady;
function prepareDocuments() {
  return documentsReady ||= Promise.all(['docs-index.json', 'media.json'].map(load)).then(([docs, media]) => {
    db.documentsLoaded = true;
    db.docs = docs;
    db.media = media;
    db.doc = new Map(docs.map(d => [d.id, d]));
    badge(news().total);
  }).catch(error => { documentsReady = null; throw error; });
}

// Cada tela, pessoa e documento tem o seu título na aba e no histórico do navegador.
let SITE = document.title;
function entitle() {
  const d = dlg.open && db.doc?.get(location.hash.split('/')[2]), h1 = main.querySelector('h1')?.textContent, tab = main.querySelector('.abas [aria-current]')?.firstChild.textContent;
  const name = d ? [d.tipo, d.data].filter(Boolean).join(', ') : state.person && !side.hidden ? db.tree[state.person]?.n
    : DRAW[state.view] ? `${$('onde').textContent}: ${db.tree[state.root].n}` : [tab, h1 || $('onde').textContent].filter(Boolean).join(' · ');
  document.title = name ? `${name} · ${SITE}` : SITE;
}
async function route() {
  await go();
  entitle();
}
async function go() {
  const [path, query] = location.hash.slice(2).split('?');
  const [view, ...rest] = path.split('/'), [arg] = rest;
  if (view && view !== "p" && !Object.hasOwn(DRAW, view)) {
    const requested = location.hash;
    const notice = h('div', { class: 'proof-loading', role: 'status' }, 'Consultando documentos…');
    document.body.append(notice);
    try {
      await prepareDocuments();
      // Preserve object identity for next/previous navigation within a filtered gallery.
      if (view === 'd' && db.doc.has(arg) && !Object.hasOwn(db.doc.get(arg), 'texto')) {
        const detail = await load('docs/' + encodeURIComponent(arg) + '.json');
        Object.assign(db.doc.get(arg), detail);
      }
      if (view === 'documentos' && !db.searchReady && !db.fullText) {
        const rows = await load('docs-search.json');
        for (const row of rows) Object.assign(db.doc.get(row.id), row);
        db.searchReady = true;
      }
      if (!['d', 'hoje', 'documentos'].includes(view) && !db.fullText) {
        const all = await load('docs.json');
        for (const doc of all) if (db.doc.has(doc.id)) Object.assign(db.doc.get(doc.id), doc);
        db.fullText = true;
      }
    }
    catch {
      if (location.hash === requested) {
        notice.replaceChildren('Fontes indisponíveis. ', h('button', { onclick: route }, 'Tentar de novo'));
        addEventListener('hashchange', () => notice.remove(), { once: true });
        notice.querySelector('button').addEventListener('click', () => notice.remove());
        return;
      }
    }
    notice.remove();
    if (requested !== location.hash) return;
  }
  const overlay = view === 'p' || view === 'd';
  if (!overlay && [DRAW, QUERY, PAGES].some(v => Object.hasOwn(v, view))) {
    state.base = location.hash;
    if (dlg.open) dlg.close();
    closePanel();
    await drawBase(view, arg, new URLSearchParams(query), rest);
    return;
  }
  if (!state.base) { // entrada direta por #/p/… ou #/d/…
    state.base = phone.matches ? '#/geracoes' : '#/leque';
    if (!overlay) { location.replace(state.base); return; }
    await drawBase(state.base.slice(2), null, new URLSearchParams());
  }
  if (!overlay) { location.replace(state.base); return; }
  if (view === 'd' && db.doc.has(arg)) {
    viewer(dlg, arg, state.list.length ? state.list : db.docs, { close: back, go: id => location.replace(`#/d/${id}`) });
    return;
  }
  if (dlg.open) dlg.close();
  if (view === 'd') { location.replace(state.base); return; }
  if (state.person === arg && !side.hidden) return;
  state.person = arg;
  state.fan?.show(arg);
  await panel(side, arg, { prepareDocuments, close: () => { location.hash = state.base; }, locate, way: id => { locate(id, true); track.only(id); } });
}

function locate(id, keep = false) {
  if (keep && ['leque', 'arvore'].includes(state.view) && ascend(state.root).has(id) && ascend(state.root).get(id).g <= tall()) {
    if (phone.matches) side.hidden = true;
    entitle();
    return;
  }
  const root = [state.root, ...db.build.raizes].find(r => ascend(r).has(id)) || id, need = ascend(root).get(id).g;
  if (need > state.depth) state.depth = DEPTHS.find(d => d >= need);
  state.drawn = null;
  state.base = `#/leque/${root}`;
  drawBase('leque', root);
  state.fan.show(id);
  if (phone.matches) side.hidden = true;
  entitle();
  state.fan.find(id);
}

// -- busca ------------------------------------------------------------------
let index = [], lists = 0;
function finder(input, hits, choose, { here = null, beyond = null, peek = () => {}, cancel = () => {} } = {}) {
  let pick = -1;
  hits.id ||= `achados${++lists}`;
  hits.setAttribute('role', 'listbox');
  for (const [k, v] of [['role', 'combobox'], ['aria-autocomplete', 'list'], ['aria-controls', hits.id], ['aria-expanded', 'false']]) input.setAttribute(k, v);
  const mark = () => {
    [...hits.children].forEach((li, i) => li.setAttribute('aria-selected', i === pick));
    input.setAttribute('aria-expanded', !hits.hidden);
    pick >= 0 && !hits.hidden ? input.setAttribute('aria-activedescendant', `${hits.id}-${pick}`) : input.removeAttribute('aria-activedescendant');
    hits.children[pick]?.scrollIntoView({ block: 'nearest' });
    if (!hits.hidden) peek(hits.children[pick]?.dataset.id);
  };
  const close = () => { hits.hidden = true; mark(); };
  const take = li => { const { id, href } = li.dataset; input.value = ''; close(); input.blur(); href ? location.hash = href : choose(id); };
  input.addEventListener('input', () => {
    const words = fold(input.value).split(/\s+/).filter(Boolean);
    const on = here && words.length ? here() : null;
    // Primeiro quem está nesta tela; depois, quem tem o nome começado pelo que foi digitado. Uma letra só vale como início de nome.
    const rank = t => t.startsWith(words[0]) ? 0 : t.includes(' ' + words[0]) ? 1 : 2;
    const match = (w, t, id) => /^i?\d+$/.test(w) ? id.includes(w) : w.length < 2 ? (' ' + t).includes(' ' + w) : t.includes(w);
    const found = words.length ? index.filter(([id, t]) => words.every(w => match(w, t, id.toLowerCase())))
      .map(([id, t]) => [id, (on && !on.has(id) ? 10 : 0) + rank(t)]).sort((a, b) => a[1] - b[1]) : [];
    const rest = beyond?.(words, input.value.trim()) || [], shown = found.slice(0, rest.length > 1 ? 12 : 40), more = found.length - shown.length;
    pick = shown.length || rest.length ? 0 : -1;
    const option = (i, data, ...kids) => h('li', { role: 'option', id: `${hits.id}-${i}`, onmousedown: e => { e.preventDefault(); take(e.currentTarget); }, ...data }, kids);
    hits.replaceChildren(...(words.length && pick < 0 ? [h('li', { class: 'empty' }, 'Ninguém com esse nome.')] : [...shown.map(([id], i) =>
      option(i, { 'data-id': id },
        db.tree[id].n, h('small', {}, ' ', years(db.tree[id]), ' ', id), on && !on.has(id) && h('small', { class: 'longe' }, 'fora desta tela'))), ...rest.map((x, i) =>
      option(shown.length + i, { 'data-href': x.href }, x.kind && h('small', { class: 'tipo' }, x.kind, ' '), x.text, x.sub && h('small', {}, ' ', x.sub))),
      more > 0 && h('li', { class: 'empty', role: 'presentation' }, `Mais ${more} ${more === 1 ? 'pessoa' : 'pessoas'}. Escreva mais letras para achar.`)].filter(Boolean)));
    hits.hidden = !words.length;
    mark();
  });
  input.addEventListener('blur', () => { input.value = ''; close(); });
  input.addEventListener('keydown', e => {
    const n = hits.querySelectorAll('[role=option]').length;
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); if (n) { pick = (pick + (e.key === 'ArrowDown' ? 1 : n - 1)) % n; mark(); } }
    else if (e.key === 'Enter' && pick >= 0) { e.preventDefault(); take(hits.children[pick]); }
    else if (e.key === 'Escape') { input.value = ''; close(); input.blur(); cancel(); }
  });
}
// A busca acha a pessoa na tela atual: leva o desenho até ela, ou filtra Tempo, Mapa e Documentos por ela.
function present() {
  if (PAGES[state.view]) return new Set();
  if (!QUERY[state.view]) return new Set([...main.querySelectorAll('[data-id]')].map(e => e.dataset.id));
  const now = new URLSearchParams(state.base.split('?')[1]);
  now.delete('pessoa'); now.delete('familia');
  if (state.view === 'documentos') return new Set(db.docs.flatMap(d => d.pessoas.map(([i]) => i)));
  return new Set(events(now).filter(e => state.view === 'tempo' || db.places[e.g]?.pos).flatMap(e => e.p.map(([i]) => i)));
}
function seek(id) {
  if (!present().has(id)) { open(id); return; }
  if (QUERY[state.view]) {
    const now = new URLSearchParams(state.base.split('?')[1]);
    now.set('pessoa', id);
    location.hash = `#/${state.view}?${now}`;
    return;
  }
  if (!side.hidden) { history.pushState(null, '', state.base); closePanel(); }
  cancelAnimationFrame(motion);
  state.fan.show(id);
  state.fan.find(id);
}
// Ao percorrer a lista, a pessoa é destacada e o desenho corre até ela se não estiver à vista. O zoom e o centro
// não mudam. Esc volta para onde se estava; clicar no desenho fica onde se chegou.
let origin = null, motion = 0;
const spot = () => state.fan.zoomer ? state.fan.zoomer().get() : { y: main.scrollTop };
const put = v => { state.fan.zoomer ? state.fan.zoomer().set(v) : main.scrollTop = v.y; };
function glide(to) {
  cancelAnimationFrame(motion);
  if (matchMedia('(prefers-reduced-motion: reduce)').matches) { put(to); return; }
  const from = spot(), body = state.fan, t0 = performance.now();
  const step = () => {
    if (state.fan !== body) return;
    const t = Math.min(1, (performance.now() - t0) / 220), e = 1 - (1 - t) ** 3;
    put(Object.fromEntries(Object.keys(to).map(k => [k, from[k] + (to[k] - from[k]) * e])));
    if (t < 1) motion = requestAnimationFrame(step);
  };
  motion = requestAnimationFrame(step);
}
function preview(id) {
  if (QUERY[state.view] || !state.fan) return;
  state.fan.show(id || state.person);
  cancelAnimationFrame(motion);
  const at = id && state.fan.places().get(id);
  if (!at) return;
  origin ||= { body: state.fan, v: spot() };
  // A parte livre do desenho: fora da lista de nomes e do teclado do celular.
  const o = (main.querySelector('.palco') || main).getBoundingClientRect(), l = hits.getBoundingClientRect(), eye = window.visualViewport, wide = l.width > o.width * 0.6;
  const box = [o.left, wide ? l.bottom : o.top, wide ? o.right : Math.min(o.right, l.left), Math.min(o.bottom, eye ? eye.offsetTop + eye.height : innerHeight)];
  const [w, t] = [Math.min(at[2], box[2] - box[0]) / 2, Math.min(at[3], box[3] - box[1]) / 2];
  const free = state.fan.zoomer ? at[0] - w >= box[0] && at[0] + w <= box[2] : true;
  if (free && at[1] - t >= box[1] && at[1] + t <= box[3]) return;
  const v = spot(), dx = (box[0] + box[2]) / 2 - at[0], dy = (box[1] + box[3]) / 2 - at[1];
  glide(state.fan.zoomer ? { k: v.k, x: v.x + dx, y: v.y + dy } : { y: v.y - dy });
}
function unpreview() {
  if (QUERY[state.view] || !state.fan) return;
  state.fan.show(state.person);
  if (origin?.body === state.fan) glide(origin.v);
}
// Depois das pessoas, a busca do cabeçalho traz lugares, notas e documentos, e oferece a procura dentro dos textos.
let sites = null, papers = null;
const LIMIT = 4;
function elsewhere(words, typed) {
  if (!words.length || words.join('').length < 2) return [];
  if (!sites && db.places) sites = places().map(p => ({ kind: 'lugar', text: short(p.n), sub: `${p.events.length} acontecimentos`, href: `#/lugares/${p.id}`, find: fold(`${p.n} ${p.ids.join(' ')}`) }));
  if (!papers && db.documentsLoaded) papers = db.docs.map(d => ({ kind: 'documento', text: [d.tipo, d.data].filter(Boolean).join(', '), sub: `${d.fonte} ${d.id}`, href: `#/d/${d.id}`, find: fold([d.id, d.tipo, d.data, d.fonte, d.ref, ...d.lugares].join(' ')) }));
  const note = (list, kind, path) => (list || []).map(n => ({ kind, text: n.titulo, href: `#/${path}/${encodeURIComponent(n.id)}`, find: fold(`${n.titulo} ${n.resumo || ''}`) }));
  const hit = list => (list || []).filter(x => words.every(w => x.find.includes(w))).slice(0, LIMIT);
  return [...hit(sites), ...hit([...note(db.stories, 'história', 'historias'), ...note(db.curiosities, 'curiosidade', 'curiosidades')]), ...hit(papers),
    { kind: '', text: `Procurar «${typed}» dentro dos documentos`, href: `#/documentos?${new URLSearchParams({ q: typed })}` }];
}
q.addEventListener('focus', () => {
  origin = null;
  ready().then(() => { if (q.value && !sites) q.dispatchEvent(new Event('input')); }, () => {});
});
finder(q, hits, seek, { here: present, beyond: elsewhere, peek: preview, cancel: unpreview });
finder(centre, centre.parentNode.querySelector('.achados'), recentre);
centre.addEventListener('focus', () => { centre.value = ''; });
centre.addEventListener('blur', () => { centre.value = db.tree[state.root].n; });
depth.append(...DEPTHS.map(d => h('option', { value: d }, d === 99 ? 'todas' : d)));
depth.addEventListener('change', () => { drawer(false); deepen(+depth.value); });
addEventListener('keydown', e => {
  const at = document.activeElement, typing = /^(INPUT|SELECT|TEXTAREA)$/.test(at?.tagName) && at.type !== 'checkbox' && at !== depth;
  if (dlg.open) return;
  if (e.key === 'Escape' && document.body.classList.contains('menu-aberto')) { drawer(false); return; }
  if ((e.key === 'k' && (e.ctrlKey || e.metaKey)) || (e.key === '/' && !typing)) { e.preventDefault(); q.focus(); }
  // Começar a digitar um nome, em qualquer lugar da página, já abre a busca com a letra.
  else if (!typing && !e.ctrlKey && !e.metaKey && !e.altKey && !e.isComposing && /^\p{L}$/u.test(e.key) && !document.body.classList.contains('menu-aberto')) q.focus();
  else if (e.key === 'Escape' && !typing && !side.hidden) location.hash = state.base;
});
dlg.addEventListener('cancel', e => { e.preventDefault(); back(); });

try {
  [db.tree, db.build] = await Promise.all(['tree.json', 'build.json'].map(load));
  load('notas.json').then(n => { db.stories = n.historias; db.curiosities = n.curiosidades; }, () => {}); // só para o aviso no painel

  index = Object.entries(db.tree).map(([id, p]) => [id, fold([p.n, ...p.alt].join(' '))]).sort((a, b) => a[1].localeCompare(b[1]));
  SITE = db.build.titulo || SITE;
  state.root = db.centro = db.build.raizes[0];
  $('pessoas').append(...Object.entries(db.tree).sort((a, b) => a[1].n.localeCompare(b[1].n, 'pt')).map(([i, p]) => h('option', { value: `${p.n} (${i})` })));
  addEventListener('hashchange', route);
  await route();
  prepareDocuments().catch(() => {});
} catch (e) {
  main.replaceChildren(h('p', { class: 'empty' }, 'Não foi possível carregar os dados do site. ', String(e.message)));
  throw e;
}
