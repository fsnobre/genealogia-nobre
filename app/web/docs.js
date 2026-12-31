// Galeria, índice e visualizador de documentos.
import { db, h, s, fold, file, person, rich, panzoom } from './util.js';
import { confidence } from './panel.js';

const text = new Map();
const haystack = d => {
  if (!text.has(d.id)) text.set(d.id, fold([d.id, d.fonte, d.autor, d.pub, d.ref, d.busca ?? d.texto.join(" "), ...d.pessoas.map(([p]) => db.tree[p].n)].join(' ')));
  return text.get(d.id);
};
export function filter(q) {
  const words = fold(q.get('q')).split(/\s+/).filter(Boolean);
  const who = q.get('pessoa')?.match(/I\d+/)?.[0], from = +q.get('de') || null, to = +q.get('ate') || null;
  return db.docs.filter(d => words.every(w => haystack(d).includes(w))
    && (!q.get('tipo') || d.tipo === q.get('tipo')) && (!q.get('lugar') || d.lugares.includes(q.get('lugar')))
    && (!q.get('pessoa') || (who ? d.pessoas.some(([p]) => p === who) : d.pessoas.some(([p]) => fold(db.tree[p].n).includes(fold(q.get('pessoa'))))))
    && (!from || d.ano >= from) && (!to || (d.ano && d.ano <= to)) && (!q.get('imagem') || d.img.length));
}

const pic = d => d.img.find(i => db.media[i].ext !== 'txt');
const who = d => { const n = d.pessoas.map(([p]) => db.tree[p].n); return n.slice(0, 3).join(', ') + (n.length > 3 ? ` e mais ${n.length - 3}` : ''); };
const card = d => h('li', {}, h('a', { href: `#/d/${d.id}` },
  pic(d) ? h('img', { src: file(pic(d), 'mini'), alt: '', loading: 'lazy' }) : h('span', { class: 'semimg' }, d.img.length ? 'texto' : 'sem imagem'),
  h('b', {}, d.tipo, d.data ? `, ${d.data}` : ''), h('span', {}, d.lugares[0] || d.fonte), h('small', {}, who(d))));
const table = list => h('div', { class: 'rolagem' }, h('table', {}, h('thead', {}, h('tr', {}, ['Data', 'Tipo', 'Fonte', 'Pessoas', 'Imagem', 'Citação'].map(x => h('th', { scope: 'col' }, x)))),
  h('tbody', {}, list.map(d => h('tr', {}, h('td', {}, d.data || 'sem data'), h('td', {}, d.tipo), h('td', {}, d.fonte), h('td', {}, who(d)),
    h('td', {}, d.img.length || 'sem imagem'), h('td', {}, h('a', { href: `#/d/${d.id}` }, d.id)))))));

export function gallery(main, q, onquery) {
  const count = (key) => [...db.docs.reduce((m, d) => { for (const v of [d[key]].flat()) m.set(v, (m.get(v) || 0) + 1); return m; }, new Map())]
    .sort((a, b) => a[0].localeCompare(b[0], 'pt'));
  const results = h('div', { class: 'resultados' }), status = h('p', { class: 'contagem', role: 'status' });
  const select = (name, label, key) => h('label', {}, label, h('select', { name }, h('option', { value: '' }, 'Todos'),
    count(key).map(([v, n]) => h('option', { value: v, selected: q.get(name) === v }, `${v} (${n})`))));
  const field = (name, label, attrs) => h('label', {}, label, h('input', { name, value: q.get(name) || '', ...attrs }));
  const form = h('form', { class: 'filtros', onsubmit: e => e.preventDefault() },
    field('q', 'Texto', { type: 'search', placeholder: 'transcrição, cota, fonte' }),
    field('pessoa', 'Pessoa', { type: 'search', list: 'pessoas', placeholder: 'nome ou ID' }),
    select('tipo', 'Tipo', 'tipo'), select('lugar', 'Lugar', 'lugares'),
    field('de', 'De', { type: 'number', min: 1500, max: 2100, placeholder: 'ano' }), field('ate', 'Até', { type: 'number', min: 1500, max: 2100, placeholder: 'ano' }),
    h('label', { class: 'marca' }, h('input', { type: 'checkbox', name: 'imagem', value: '1', checked: !!q.get('imagem') }), 'Só com imagem'),
    h('label', { class: 'marca' }, h('input', { type: 'checkbox', name: 'indice', value: '1', checked: !!q.get('indice') }), 'Ver como índice'),
    h('button', { type: 'reset' }, 'Limpar'));
  const draw = () => {
    const now = new URLSearchParams([...new FormData(form)].filter(([, v]) => v));
    const list = filter(now);
    onquery(now, list);
    status.textContent = `${list.length} de ${db.docs.length} documentos, ${list.filter(d => d.img.length).length} com imagem`;
    results.replaceChildren(!list.length ? h('p', { class: 'empty' }, 'Nenhum documento com esses filtros.')
      : now.get('indice') ? table(list) : h('ul', { class: 'galeria' }, list.map(card)));
  };
  form.addEventListener('input', draw);
  form.addEventListener('reset', e => { e.preventDefault(); for (const f of form.elements) f.type === 'checkbox' ? f.checked = false : f.value = ''; draw(); });
  main.replaceChildren(h('h1', { class: 'oculto' }, 'Documentos'), form, status, results);
  draw();
}

const state = { marks: true };
export function viewer(dlg, id, list, { close, go }) {
  const d = db.doc.get(id);
  if (!list.includes(d)) list = db.docs;
  const at = list.indexOf(d), stage = h('div', { class: 'imagem' }), strip = h('div', { class: 'tiras' });
  const step = n => { const x = list[at + n]; if (x) go(x.id); };
  let pz = null;
  const show = i => {
    pz = null;
    const m = db.media[i];
    [...strip.children].forEach(b => b.setAttribute('aria-pressed', b.dataset.id === i));
    const original = h('a', { class: 'botao', href: file(i, 'original'), target: '_blank', rel: 'noopener' },
      m.ext === 'pdf' ? `Abrir PDF (${m.paginas} ${m.paginas === 1 ? 'página' : 'páginas'})` : m.ext === 'txt' ? 'Abrir o texto' : 'Original');
    const inner = h('div', { class: 'palco' }), bar = h('div', { class: 'barra' }, h('span', {}, m.desc), original);
    stage.replaceChildren(inner, bar);
    if (m.ext === 'txt') { inner.append(h('p', { class: 'empty' }, 'Documento em texto.')); return; }
    const img = h('img', { src: file(i, 'leitura'), alt: m.desc || d.fonte, width: m.w, height: m.h, draggable: 'false' });
    const marks = d.trechos?.[i], sheet = h('div', { class: 'folha' }, img);
    inner.append(sheet);
    const home = () => {
      const W = inner.clientWidth, H = inner.clientHeight, k = Math.min(W / m.w, H / m.h);
      return { k, x: (W - m.w * k) / 2, y: (H - m.h * k) / 2 };
    };
    pz = panzoom(inner, v => { sheet.style.transform = `translate(${v.x}px,${v.y}px) scale(${v.k})`; }, { min: 0.05, max: 6, home });
    if (marks) {
      const line = marks.map(p => `M${p.map(q => q.join(' ')).join('L')}Z`).join('');
      const veil = s('svg', { class: 'trecho', viewBox: `0 0 ${m.w} ${m.h}`, width: m.w, height: m.h, 'aria-hidden': 'true' },
        s('path', { class: 'sombra', d: `M0 0H${m.w}V${m.h}H0Z${line}`, 'fill-rule': 'evenodd' }), s('path', { class: 'contorno', d: line }));
      sheet.append(veil);
      const all = marks.flat(), [x0, x1] = [0, 1].map(j => Math[j ? 'max' : 'min'](...all.map(q => q[0]))), [y0, y1] = [0, 1].map(j => Math[j ? 'max' : 'min'](...all.map(q => q[1])));
      const near = () => {
        const W = inner.clientWidth, H = inner.clientHeight, k = Math.min(3, (W - 24) / (x1 - x0), (H - 24) / (y1 - y0));
        pz.set({ k, x: (W - (x0 + x1) * k) / 2, y: (H - (y0 + y1) * k) / 2 });
      };
      bar.append(h('button', { type: 'button', 'aria-pressed': String(state.marks), onclick: e => {
        state.marks = !state.marks; e.currentTarget.setAttribute('aria-pressed', String(state.marks)); veil.classList.toggle('oculta', !state.marks);
      } }, 'Destacar o trecho'), h('button', { type: 'button', onclick: near }, 'Aproximar do trecho'));
      veil.classList.toggle('oculta', !state.marks);
    } else if (d.texto.length) bar.append(h('small', {}, 'Trecho ainda não marcado nesta imagem.'));
    bar.append(pz.buttons());
  };
  const fact = (k, v) => v ? h('div', {}, h('dt', {}, k), h('dd', {}, v)) : '';
  if (d.img.length > 1) strip.append(...d.img.map((i, n) => h('button', { type: 'button', 'data-id': i, onclick: () => show(i) }, `Imagem ${n + 1}`)));
  const { links, busca } = d.original;
  const source = links.length ? [h('ul', { class: 'originais' }, links.map(([label, url]) => h('li', {}, h('a', { href: url, target: '_blank', rel: 'noopener noreferrer' }, label)))),
    busca ? h('p', { class: 'nota' }, 'Este é o site da fonte, sem endereço direto para o registro. Procure pela referência abaixo.') : '']
    : h('p', { class: 'nota' }, 'Sem endereço na internet registrado para esta fonte.');
  const title = h('h2', { tabindex: -1 }, d.tipo, d.data ? `, ${d.data}` : '');
  dlg.replaceChildren(
    h('div', { class: 'nav' },
      h('button', { type: 'button', onclick: () => step(-1), disabled: at <= 0 }, 'Anterior'), h('span', {}, `${at + 1} / ${list.length}`),
      h('button', { type: 'button', onclick: () => step(1), disabled: at >= list.length - 1 }, 'Próximo'),
      h('button', { type: 'button', onclick: () => { pin(d); close(); } }, 'Fixar prova'),
      h('button', { type: 'button', class: 'fechar', onclick: close }, 'Fechar')),
    h('div', { class: 'corpo' + (d.img.length ? '' : ' so-texto') },
      d.img.length ? h('div', { class: 'lado-imagem' }, strip, stage) : '',
      h('article', {}, title, h('p', { class: 'fonte' }, d.fonte),
        d.img.length ? '' : h('p', { class: 'sem' }, 'sem imagem'),
        h('h3', {}, 'Fonte original'), source,
        h('h3', {}, 'Transcrição e notas da citação'),
        d.texto.length ? [d.texto.map(t => h('div', { class: 'texto' }, rich(t))),
          d.texto.some(t => t.includes('[')) ? h('p', { class: 'nota' }, 'Entre colchetes: leitura incerta, lacuna ou observação de quem transcreveu.') : '']
          : h('p', { class: 'empty' }, 'Sem transcrição.'),
        h('h3', {}, 'Pessoas'),
        d.pessoas.length ? h('ul', { class: 'ligadas' }, d.pessoas.map(([p, w]) => h('li', {}, person(p), h('small', {}, w.join(', '))))) : h('p', { class: 'empty' }, 'Nenhuma pessoa ligada.'),
        h('h3', {}, 'Referência'),
        h('dl', {}, fact('Cota', d.cota), fact('Imagem', d.imagem), fact('fileId', d.fileId), fact('Referência completa', d.ref), fact('Autor', d.autor),
          fact('Publicação', d.pub), fact('Lugar', d.lugares.join('; ')), fact('Confiança', confidence(d.conf)), fact('Código', d.id)))));
  if (!dlg.open) dlg.showModal();
  if (d.img.length) show(d.img[0]);
  title.focus({ preventScroll: true });
  dlg.onkeydown = e => {
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    if (e.key === 'ArrowLeft') step(-1);
    else if (e.key === 'ArrowRight') step(1);
    else if (pz && (e.key === '+' || e.key === '=')) pz.zoom(1.5);
    else if (pz && e.key === '-') pz.zoom(1 / 1.5);
  };
}

// Keep the two most recently pinned citations available across tree navigation.
const bench = h('section', {class: 'proof-bench', 'aria-label': 'Comparar provas'});
function pin(doc) {
  bench.querySelector('[data-proof="' + doc.id + '"]')?.remove();
  if (bench.children.length === 2) bench.firstElementChild.remove();
  const image = pic(doc);
  const item = h('article', {'data-proof': doc.id},
    h('header', {}, h('a', {href: '#/d/' + doc.id}, doc.id + ' · ' + doc.tipo + ' ' + (doc.data || '')),
      h('button', {onclick: () => {
        item.remove();
        if (!bench.children.length) bench.remove();
      }, 'aria-label': 'Soltar ' + doc.id}, '×')),
    h('details', {open: true}, h('summary', {}, doc.fonte),
      image && h('a', {href: file(image, 'leitura'), target: '_blank', rel: 'noopener'},
        h('img', {src: file(image, 'leitura'), alt: doc.fonte})),
      h('p', {}, doc.ref), doc.texto.length ? doc.texto.map(t => h('p', {}, rich(t))) : 'Sem transcrição.',
      doc.pessoas.map(([p]) => h('div', {}, person(p)))));
  bench.append(item);
  document.body.append(bench);
}
