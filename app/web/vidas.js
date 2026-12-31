// Linhas de vida: um traço por antepassado, do nascimento à morte. O pai fica acima e a mãe abaixo.
// Traço cheio = entre o primeiro e o último ano documentado. Tracejado = estimativa.
import { db, h, s, panzoom, span, tone } from './util.js';
import { layout } from './fan.js';
import { ready } from './eventos.js';
import { strength, LEVELS } from './prova.js';

const ROW = 20, AGE = 28, LIFE = 60;
const rough = t => /antes|depois|c\. |estimada|calculada/.test(t || '');

// Anos de uma pessoa: a–b documentados; de–ate com as estimativas nas pontas.
export function interval(p, years, childBirth, now) {
  const born = p.an && !rough(p.nasc) ? p.an : null, died = p.ao && !rough(p.obito) ? p.ao : null;
  const doc = [born, died, ...years].filter(y => y && (!born || y >= born) && (!died || y <= died));
  const a = doc.length ? Math.min(...doc) : null, b = doc.length ? Math.max(...doc) : null;
  let de = born ?? (p.an ? Math.min(p.an, a ?? Infinity) : Math.min(childBirth ? childBirth - AGE : Infinity, a ? a - 22 : Infinity));
  if (!Number.isFinite(de)) return null;
  const ate = died ?? Math.min(now, Math.max(p.ao || (de > now - 95 ? now : de + LIFE), b || 0, childBirth || 0));
  return { a, b, de, ate };
}

// Uma linha por posição na ascendência, com os anos de cada pessoa. Pede `ready()` antes.
export function spans(root, limit = 99) {
  const now = new Date().getFullYear(), years = new Map();
  for (const e of db.events) if (e.a) for (const [i, role] of e.p) if (!role) years.has(i) ? years.get(i).push(e.a) : years.set(i, [e.a]);
  const rows = [], lost = [];
  const walk = (n, childBirth) => {
    const v = interval(db.tree[n.id], years.get(n.id) || [], childBirth, now);
    const [f, m] = n.kids, next = v?.de ?? (childBirth ? childBirth - AGE : null);
    if (f?.id) walk(f, next);
    if (v) { n.v = v; n.y = rows.length * ROW; rows.push(n); } else lost.push(n);
    if (m?.id) walk(m, next);
  };
  walk(layout(root, limit)[0], null);
  return { rows, lost, years, now };
}

export async function lives(root, act, limit = 99) {
  await ready();
  const { rows, lost, now } = spans(root, limit);
  let U = 0, year = null;
  const y0 = Math.min(...rows.map(n => n.v.de), now), y1 = Math.max(y0 + 1, ...rows.map(n => n.v.ate)), x = y => (y - y0) * U, g = s('g'), axis = s('g', { 'aria-hidden': 'true' });
  const svg = s('svg', { class: 'vidas', role: 'group', 'aria-label': `Linhas de vida da ascendência de ${db.tree[root].n}` }, axis, g);
  const stage = h('div', { class: 'palco' }, svg);
  for (const n of rows) {
    const up = n.child;
    if (up?.v) g.append(n.link = s('path', { class: `elo ${tone(n.id)}${db.tree[up.id].pais?.fonte ? '' : ' semfonte'}` }));
  }
  for (const n of rows) {
    const p = db.tree[n.id], v = n.v, text = [p.n, span(p) || 'sem datas', `traço de ${v.de} a ${v.ate}` + (v.a === v.de && v.b === v.ate ? '' : ', com parte estimada'), n.d && `filiação: ${LEVELS[strength(n)]}`].filter(Boolean).join(', ');
    n.label = s('text', {}, p.n);
    n.hit = s('rect', { class: 'alvo', y: -ROW / 2, height: ROW });
    n.lines = [(v.a == null || v.de < v.a) && ['estima', v.de, v.a ?? v.ate], v.a != null && ['certo', v.a, v.b], v.b != null && v.ate > v.b && ['estima', v.b, v.ate]]
      .filter(Boolean).map(([c, from, to]) => ({ el: s('path', { class: c }), from, to }));
    n.el = s('g', { class: `vida-l ${n.d ? tone(n.id) : 'centro'}`, role: 'button', tabindex: 0, 'aria-label': text, 'data-id': n.id, 'data-prova': strength(n), transform: `translate(0 ${n.y})` },
      s('title', {}, text), n.hit, n.lines.map(l => l.el), n.label);
    n.el.addEventListener('click', () => act(n.id));
    n.el.addEventListener('keydown', e => {
      const to = { ArrowUp: -1, ArrowDown: 1 }[e.key];
      if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); act(n.id); }
      else if (e.key === '+' || e.key === '-') pz.zoom(e.key === '+' ? 1.5 : 1 / 1.5);
      else if (to) { e.preventDefault(); const o = rows[rows.indexOf(n) + to]; if (o) { o.el.focus({ preventScroll: true }); const c = pz.get(); pz.set({ ...c, y: stage.clientHeight / 2 - o.y * c.k }); } }
    });
    g.append(n.el);
  }
  // A escala dos anos é independente da altura das linhas, para o desenho ocupar a largura da tela.
  function stretch(u) {
    if (u === U) return;
    U = u;
    for (const n of rows) {
      n.link?.setAttribute('d', `M${x(n.child.v.de)} ${n.child.y}V${n.y}`);
      n.hit.setAttribute('x', x(n.v.de));
      n.hit.setAttribute('width', Math.max(8, x(n.v.ate) - x(n.v.de)));
      for (const l of n.lines) l.el.setAttribute('d', `M${x(l.from)} 0H${Math.max(x(l.to), x(l.from) + 3)}`);
    }
  }
  let pz = null;
  const byDepth = [...rows].sort((a, b) => a.d - b.d);
  function render(v) {
    g.setAttribute('transform', `translate(${v.x} ${v.y}) scale(${v.k})`);
    svg.style.setProperty('--k', v.k);
    const W = stage.clientWidth, H = stage.clientHeight, step = [10, 20, 50, 100, 200].find(n => n * U * v.k >= 58) || 500, marks = [];
    for (let y = Math.ceil(y0 / step) * step; y <= y1; y += step) {
      const at = x(y) * v.k + v.x;
      if (at > 0 && at < W) marks.push(s('path', { class: 'grade', d: `M${at} 0V${H - 22}` }), s('text', { class: 'ano', x: at, y: H - 7 }, y));
    }
    if (year != null) { const at = x(year) * v.k + v.x; marks.push(s('path', { class: 'agora', d: `M${at} 0V${H - 22}` })); }
    axis.replaceChildren(...marks);
    // Os nomes mais próximos do centro têm preferência; os outros aparecem quando há espaço.
    const taken = [];
    for (const n of byDepth) {
      const y = n.y * v.k + v.y, a = x(n.v.ate) * v.k + v.x, size = n.d < 3 ? 14 : 12, w = db.tree[n.id].n.length * size * 0.56 + 10;
      const left = a + w > W && x(n.v.de) * v.k + v.x > w, from = left ? x(n.v.de) * v.k + v.x - w : a;
      const free = y > -20 && y < H && !taken.some(t => Math.abs(t.y - y) < (t.s + size) / 2 + 1 && from < t.b && from + w > t.a);
      n.label.classList.toggle('some', !free);
      if (!free) continue;
      taken.push({ y, s: size, a: from, b: from + w });
      n.label.setAttribute('x', x(left ? n.v.de : n.v.ate));
      n.label.setAttribute('dx', (left ? -6 : 6) / v.k);
      n.label.classList.toggle('antes', left);
      n.label.classList.toggle('perto', n.d < 3);
    }
  }
  const home = () => {
    const w = stage.clientWidth || 800, t = stage.clientHeight || 500, side = w < 700 ? 60 : 190;
    const k = Math.min(1.6, (t - 50) / (rows.length * ROW));
    stretch((w - side - 20) / k / (y1 - y0));
    return { k, x: 12, y: (t - 22 - (rows.length - 1) * ROW * k) / 2 };
  };
  let touched = false;
  return {
    el: stage, lost: lost.length,
    start() {
      pz = panzoom(stage, render, { min: 0.05, max: 8, home });
      stage.parentNode.querySelector('.rodape').append(pz.buttons());
      new ResizeObserver(() => touched ? render(pz.get()) : pz.reset()).observe(stage);
      for (const t of ['wheel', 'pointerdown', 'keydown']) stage.addEventListener(t, () => { touched = true; }, { passive: true });
    },
    zoomer: () => pz,
    year(y) { year = y; render(pz.get()); },
    find(id) {
      const n = rows.find(r => r.id === id), k = Math.max(pz.get().k, 0.9);
      if (!n) return;
      touched = true;
      n.el.focus({ preventScroll: true });
      pz.set({ k, x: stage.clientWidth / 2 - (x(n.v.de) + x(n.v.ate)) / 2 * k, y: stage.clientHeight / 2 - n.y * k });
    },
    show(id) { for (const n of rows) n.el.classList.toggle('atual', n.id === id); },
    places() {
      const v = pz.get(), o = stage.getBoundingClientRect(), out = new Map();
      for (const n of byDepth) if (!out.has(n.id)) {
        const a = x(n.v.de) * v.k, b = x(n.v.ate) * v.k;
        out.set(n.id, [o.left + v.x + (a + b) / 2, o.top + v.y + n.y * v.k, Math.max(4, b - a), Math.max(2.5, 5 * v.k)]);
      }
      return out;
    },
  };
}
