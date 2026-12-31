// Dados compartilhados e pequenos utilitários. Todo texto entra como nó de texto, nunca como HTML.
export const db = { tree: {}, docs: [], doc: new Map(), media: {}, build: {}, centro: null };

export async function load(name) {
  const version = db.build.entrada;
  const r = await fetch(version ? name + '?v=' + encodeURIComponent(version) : name,
    { cache: version ? 'default' : 'no-cache' });
  if (!r.ok) throw new Error(`${name}: ${r.status}`);
  return r.json();
}

function make(el, attrs, kids) {
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v == null || v === false) continue;
    if (k.startsWith('on')) el.addEventListener(k.slice(2), v);
    else el.setAttribute(k, v === true ? '' : v);
  }
  el.append(...kids.flat(9).filter(x => x != null && x !== false && x !== ''));
  return el;
}
export const h = (tag, attrs, ...kids) => make(document.createElement(tag), attrs, kids);
export const s = (tag, attrs, ...kids) => make(document.createElementNS('http://www.w3.org/2000/svg', tag), attrs, kids);

export const fold = t => (t || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
// Campo de procura dentro de uma página, e o teste que ele usa.
export const search = (label, draw) => h('input', { type: 'search', class: 'busca', placeholder: label, 'aria-label': label, oninput: e => draw(fold(e.target.value).split(/\s+/).filter(Boolean)) });
export const has = (words, text) => { const t = fold(text); return words.every(w => t.includes(w)); };
export const span = p => {
  const a = p.nasc || '', b = p.obito || '';
  return a && b ? `${a} – ${b}` : a ? `n. ${a}` : b ? `f. ${b}` : '';
};
const limit = (y, d) => y && (/^antes/.test(d) ? 'ant. ' : /^depois/.test(d) ? 'dep. ' : '') + y;   // 1898 e «depois de 1898» são coisas diferentes
export const years = p => { const n = limit(p.an, p.nasc), o = limit(p.ao, p.obito); return n && o ? `${n}–${o}` : n ? `n. ${n}` : o ? `f. ${o}` : ''; };
// Ascendência de alguém: id -> { g: gerações acima, r: ramo (0–3, um por avô ou avó) ou null }.
const lines = new Map();
export function ascend(root) {
  if (!lines.has(root)) {
    const out = new Map(), next = [[root, 0, 0]];
    for (const [id, g, slot] of next) {            // por gerações: fica o caminho mais curto
      if (out.has(id)) continue;
      out.set(id, { g, r: g > 1 ? slot : null });
      const p = db.tree[id].pais;
      [p?.pai, p?.mae].forEach((x, i) => { if (x) next.push([x, g + 1, g < 2 ? slot * 2 + i : slot]); });
    }
    lines.set(root, out);
  }
  return lines.get(root);
}
// Cor de uma pessoa em todas as telas: o ramo dos avós de quem está no centro. Irmãos seguem o antepassado.
const colours = new Map();
export function tone(id) {
  if (!colours.has(db.centro)) {
    const line = ascend(db.centro), out = new Map(), name = x => x.r == null ? 'tronco' : `r${x.r}`;
    for (const [i, x] of line) out.set(i, name(x));
    for (const [i, x] of line) for (const p of [db.tree[i].pais?.pai, db.tree[i].pais?.mae]) if (p)
      for (const [, kids] of db.tree[p].unioes) for (const k of kids) if (!out.has(k)) out.set(k, name(x));
    colours.set(db.centro, out);
  }
  return colours.get(db.centro).get(id) || 'fora';
}
export const file = (id, kind) => {
  const m = db.media[id];
  return `media/${m.cs}.${kind === 'original' ? m.ext : kind + '.webp'}`;
};

export function person(id, extra) {
  const p = db.tree[id];
  if (!p) return h('span', {}, id || 'desconhecido');
  return h('a', { href: `#/p/${id}`, class: 'pessoa' }, p.n, extra !== false && years(p) ? h('small', {}, ' ', years(p)) : null);
}

// Realça citação literal («…») e marcas de quem transcreveu ([…]); liga os IDs que existem no site.
export function rich(text) {
  const out = [];
  let quote = null;
  const put = x => (quote || out).push(x);
  for (const part of text.replace(/`/g, '').split(/(\*\*|«|»|\[[^\]\n]*\]|\b[IC]\d{4,6}\b)/)) {
    if (!part || part === '**') continue;
    if (part === '«' && !quote) { quote = ['«']; continue; }
    if (part === '»' && quote) { out.push(h('q', {}, quote, '»')); quote = null; continue; }
    if (part[0] === '[') put(h('span', { class: 'duvida' }, part));
    else if (/^I\d+$/.test(part) && db.tree[part]) put(h('a', { href: `#/p/${part}`, title: db.tree[part].n }, part));
    else if (/^C\d+$/.test(part) && (!db.documentsLoaded || db.doc.has(part))) put(h('a', { href: `#/d/${part}` }, part));
    else put(part);
  }
  if (quote) out.push(...quote);
  return out;
}

// Arrastar, roda, pinça e botões. `apply` recebe {x, y, k}. Devolve os controles.
export function panzoom(stage, apply, { min = 0.2, max = 12, home }) {
  let v = home();
  const pts = new Map();
  let moved = 0;
  const set = n => { v = n; apply(v); };
  const at = (cx, cy, f) => {
    const r = stage.getBoundingClientRect(), x = cx - r.left, y = cy - r.top;
    const k = Math.min(max, Math.max(min, v.k * f)), q = k / v.k;
    set({ k, x: x - (x - v.x) * q, y: y - (y - v.y) * q });
  };
  const mid = () => { const r = stage.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; };
  stage.addEventListener('wheel', e => { e.preventDefault(); at(e.clientX, e.clientY, Math.exp(-e.deltaY * (e.ctrlKey ? 0.01 : 0.0016))); }, { passive: false });
  stage.addEventListener('pointerdown', e => {
    if (e.button) return;
    if (!pts.size) moved = 0;
    pts.set(e.pointerId, [e.clientX, e.clientY]);
  });
  stage.addEventListener('pointermove', e => {
    const p = pts.get(e.pointerId);
    if (!p) return;
    const q = [e.clientX, e.clientY], other = [...pts].find(([i]) => i !== e.pointerId)?.[1];
    if (other) {
      const d = a => Math.hypot(a[0] - other[0], a[1] - other[1]);
      at((q[0] + other[0]) / 2, (q[1] + other[1]) / 2, d(q) / Math.max(1, d(p)));
      moved = 99;
    } else {
      moved += Math.hypot(q[0] - p[0], q[1] - p[1]);
      if (moved > 5 && !stage.hasPointerCapture(e.pointerId)) stage.setPointerCapture(e.pointerId);
      set({ k: v.k, x: v.x + q[0] - p[0], y: v.y + q[1] - p[1] });
    }
    pts.set(e.pointerId, q);
  });
  for (const t of ['pointerup', 'pointercancel', 'pointerleave'])
    stage.addEventListener(t, e => pts.delete(e.pointerId));
  stage.addEventListener('click', e => { if (moved > 5) { e.stopPropagation(); e.preventDefault(); } moved = 0; }, true);
  const api = {
    zoom: f => at(...mid(), f), reset: () => set(home()), set, get: () => v,
    buttons: () => h('div', { class: 'zoom', role: 'group', 'aria-label': 'Zoom' },
      h('button', { type: 'button', 'aria-label': 'Diminuir', onclick: () => api.zoom(1 / 1.5) }, '−'),
      h('button', { type: 'button', onclick: () => api.reset() }, 'Ajustar'),
      h('button', { type: 'button', 'aria-label': 'Aumentar', onclick: () => api.zoom(1.5) }, '+')),
  };
  apply(v);
  return api;
}
