// Leque de ascendência simétrico: pai e mãe dividem ao meio a fatia do filho. O lugar
// de quem não foi encontrado fica em branco.
import { db, h, s, panzoom, years, span } from './util.js';
import { strength, LEVELS } from './prova.js';

const R0 = 74, RING = 132;
const inner = d => d ? R0 + (d - 1) * RING : 0;
const outer = d => R0 + d * RING;
const middle = d => (inner(d) + outer(d)) / 2;
export const DEPTHS = [2, 3, 4, 5, 6, 8, 10, 99]; // gerações acima do centro, em todas as vistas de ascendência

// Árvore de posições. Um antepassado repetido ocupa uma posição em cada ramo.
export function layout(root, limit, turn = 360) {
  const nodes = [];
  const walk = (id, d, slot, child, role) => {
    const n = { id, d, slot, child, role, kids: [] };
    nodes.push(n);
    const p = db.tree[id];
    if (id && d < limit) {
      const add = (pid, r, i) => {
        const k = walk(pid, d + 1, d < 2 ? slot * 2 + i : slot, n, r);
        n.kids.push(k);
      };
      add(p.pais?.pai || null, 'Pai', 0);
      add(p.pais?.mae || null, 'Mãe', 1);
    } else if (id) n.more = !!p.pais;
    return n;
  };
  const top = walk(root, 0, 0, null, '');
  const place = (n, a, b) => {
    n.a = a; n.b = b;
    const half = (a + b) / 2;
    n.kids.forEach((k, i) => i ? place(k, half, b) : place(k, a, half));
  };
  place(top, -turn / 360 * Math.PI, turn / 360 * Math.PI); // pai à esquerda, mãe à direita
  return nodes;
}

const pt = (r, a) => `${(r * Math.sin(a)).toFixed(2)} ${(-r * Math.cos(a)).toFixed(2)}`;
const arc = (r, a, b, sweep = 1) => `A${r} ${r} 0 ${Math.abs(b - a) > Math.PI ? 1 : 0} ${sweep} ${pt(r, b)}`;
function sector(n) {
  const i = inner(n.d), o = outer(n.d);
  if (!n.d && n.b - n.a > 6) return `M0 ${-o}A${o} ${o} 0 0 1 0 ${o}A${o} ${o} 0 0 1 0 ${-o}Z`;
  if (!n.d) return `M${pt(o, n.a)}${arc(o, n.a, n.b)}Z`;
  return `M${pt(i, n.a)}L${pt(o, n.a)}${arc(o, n.a, n.b)}L${pt(i, n.b)}${arc(i, n.b, n.a, 0)}Z`;
}

export function wrap(text, max, lines) {
  const out = [''];
  for (const w of text.split(' ')) {
    const last = out.length - 1;
    if (!out[last] || (out[last] + ' ' + w).length <= max) out[last] = (out[last] + ' ' + w).trim();
    else out.push(w);
  }
  if (out.length > lines) { out.length = lines; out[lines - 1] = out[lines - 1].slice(0, max - 1) + '…'; }
  return out.map(l => l.length > max + 3 ? l.slice(0, max) + '…' : l);
}

// O maior tamanho em que o nome cabe inteiro na fatia, ao longo do arco ou no sentido do raio.
// As datas entram se custarem pouco no tamanho do nome.
// `bow` é o raio da borda externa: num nome escrito no sentido do raio, as linhas de cima e de baixo têm menos espaço.
function fit(name, date, along, across, flat, bow = 0) {
  const plain = biggest(name, '', along, across, flat, bow), full = date && biggest(name, date, along, across, flat, bow);
  return full && full.size >= plain.size * 0.7 ? full : plain;
}
function biggest(name, date, along, across, flat, bow) {
  const extra = date ? 1 : 0;
  for (let size = 34; size >= 7; size--) {
    const max = Math.floor(along / (size * 0.52)), lines = wrap(name, max, 9), room = Math.floor(across / (size * 1.18));
    if (max < 4 || lines.some(l => l.length > max) || lines.length + extra > room) continue;
    const half = (lines.length + extra) * size * 0.59, free = along - (bow ? 2 * (bow - Math.sqrt(Math.max(0, bow * bow - half * half))) : 0);
    if (Math.max(...lines.map(l => l.length * 0.52), date.length * 0.56) * size > free) continue;
    return { flat, size, lines, both: !!extra };
  }
  return null;
}
function label(n) {
  const p = db.tree[n.id], a = (n.a + n.b) / 2, r = n.d ? middle(n.d) : n.b - n.a > 6 ? 0 : R0 * 0.45;
  const width = (n.b - n.a) * r, deg = a * 180 / Math.PI, chord = Math.min(width - 12, r * 1.1), date = years(p), name = p.n;
  const ways = n.d ? [fit(name, date, chord, RING - 14 - chord * chord / (8 * r), true), fit(name, date, RING - 14, width * inner(n.d) / r - 4, false, outer(n.d))]
    : [fit(name, date, R0 * 1.55, r ? R0 * 0.8 : R0 * 1.2, true)];
  if (n.d === 1 && n.b - n.a > 3) ways.shift(); // no círculo inteiro, pai e mãe sempre na horizontal
  const { flat, size, lines, both } = ways.filter(Boolean).sort((x, y) => y.size - x.size)[0]
    || { flat: false, size: Math.min(12, width * 0.62), lines: wrap(name, Math.floor((RING - 12) / (Math.min(12, width * 0.62) * 0.5)), 1), both: false };
  n.size = size;
  const total = lines.length + (both ? 1 : 0);
  const turn = flat ? (Math.abs(deg) > 90 ? deg + 180 : deg) : deg > 0 ? deg - 90 : deg + 90;
  const t = s('text', { transform: `translate(${pt(r, a)}) rotate(${turn.toFixed(2)})`, 'font-size': size.toFixed(3) });
  [...lines, ...(both ? [date] : [])].forEach((l, i) => t.append(
    s('tspan', { x: 0, y: ((i - (total - 1) / 2) * size * 1.18 + size * 0.34).toFixed(2), class: both && i === total - 1 ? 'anos' : null }, l)));
  return t;
}

function describe(n) {
  const p = db.tree[n.id], notes = [];
  if (p.pais && !p.pais.fonte) notes.push('filiação sem citação');
  if (n.d) notes.push(`filiação: ${LEVELS[strength(n)]}`);
  if (n.repeat) notes.push('aparece em mais de um ramo');
  return [p.n, span(p), ...notes].filter(Boolean).join(', ');
}

export const hatch = () => s('defs', {}, s('pattern', { id: 'hachura', width: 7, height: 7, patternUnits: 'userSpaceOnUse', patternTransform: 'rotate(45)' },
  s('line', { x1: 0, y1: 0, x2: 0, y2: 7, class: 'risco' })));

export function fan(root, limit, open, turn = 360) {
  const nodes = layout(root, limit, turn).filter(n => n.id), depth = Math.max(...nodes.map(n => n.d));
  const seen = new Map();
  for (const n of nodes) seen.set(n.id, (seen.get(n.id) || 0) + 1);
  const g = s('g');
  const act = n => open(n.id);
  for (const n of nodes) {
    n.repeat = seen.get(n.id) > 1;
    const p = db.tree[n.id], proof = strength(n), weak = proof === 'fragil';
    const cls = ['no', n.d < 2 ? 'tronco' : `r${n.slot}`, weak && 'fragil'].filter(Boolean).join(' ');
    n.el = s('g', { class: cls, role: 'button', tabindex: n.d ? -1 : 0, 'aria-label': describe(n), 'data-id': n.id, 'data-prova': proof },
      s('title', {}, describe(n)), s('path', { d: sector(n), class: 'fatia' }),
      weak && s('path', { d: sector(n), class: 'hachura' }));
    // A borda interna representa a ligação com o filho ou a filha.
    if (n.d && !db.tree[n.child.id].pais.fonte)
      n.el.append(s('path', { d: `M${pt(inner(n.d) + 3, n.a)}${arc(inner(n.d) + 3, n.a, n.b)}`, class: 'semfonte' }));
    if (n.more) { const m = (n.a + n.b) / 2; n.el.append(s('circle', { cx: outer(n.d) * Math.sin(m), cy: -outer(n.d) * Math.cos(m), r: Math.min(4, (n.b - n.a) * outer(n.d) / 3), class: 'mais' })); }
    n.el.append(label(n));
    n.el.addEventListener('click', () => { focus(n, false); act(n); });
    n.el.addEventListener('keydown', e => key(e, n));
    g.append(n.el);
  }
  const svg = s('svg', { class: 'leque', role: 'group', 'aria-label': `Ascendência de ${db.tree[root].n}` },
    hatch(), g);
  const stage = h('div', { class: 'palco' }, svg);
  let pz, current = nodes[0];

  function focus(n, move = true) {
    current.el.setAttribute('tabindex', -1);
    current = n;
    n.el.setAttribute('tabindex', 0);
    if (move) { n.el.focus({ preventScroll: true }); center(n, pz.get().k); }
  }
  function center(n, k) {
    const a = (n.a + n.b) / 2, r = n.d ? middle(n.d) : 0;
    pz.set({ k, x: stage.clientWidth / 2 - r * Math.sin(a) * k, y: stage.clientHeight / 2 + r * Math.cos(a) * k });
  }
  function key(e, n) {
    const ring = nodes.filter(x => x.d === n.d).sort((x, y) => x.a - y.a), i = ring.indexOf(n);
    const to = { ArrowUp: n.kids.find(k => k.id), ArrowDown: n.child, ArrowLeft: ring[i - 1], ArrowRight: ring[i + 1] }[e.key];
    if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); act(n); }
    else if (e.key.startsWith('Arrow')) { e.preventDefault(); if (to) focus(to); }
    else if (e.key === '+' || e.key === '-') pz.zoom(e.key === '+' ? 1.5 : 1 / 1.5);
  }
  const edge = nodes.flatMap(n => [0, 1, 2, 3, 4].map(i => { const a = n.a + (n.b - n.a) * i / 4; return [outer(n.d) * Math.sin(a), -outer(n.d) * Math.cos(a)]; }));
  const [xs, ys] = [0, 1].map(j => edge.map(q => q[j])), box = [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)];
  const home = () => {
    const R = outer(depth), W = stage.clientWidth || 800, H = stage.clientHeight || 500;
    const full = turn > 180, k = Math.min((W - 24) / (2 * R), (H - 16) / (full ? 2 * R : R));
    // Poucos ramos muito longos deixariam o círculo miúdo: nesse caso enquadra só o que foi desenhado.
    const near = Math.min((W - 24) / (box[2] - box[0]), (H - 16) / (box[3] - box[1]));
    if (near > k * 1.25) return { k: near, x: (W - (box[0] + box[2]) * near) / 2, y: (H - (box[1] + box[3]) * near) / 2 };
    return { k, x: W / 2, y: full ? H / 2 : (H + R * k) / 2 };
  };
  return {
    el: stage,
    box, // limites do desenho, para a folha impressa
    start() { // só depois de entrar na página, quando há medidas
      // Mudar --k recalcula o estilo de todas as fatias: durante o zoom, no máximo a cada 120 ms.
      let timer = 0;
      const thin = () => { timer = 0; svg.style.setProperty('--k', pz.get().k); };
      pz = panzoom(stage, v => {
        g.setAttribute('transform', `translate(${v.x} ${v.y}) scale(${v.k})`);
        if (!pz) svg.style.setProperty('--k', v.k);
        else timer ||= setTimeout(thin, 120);
      }, { min: 0.05, max: 60, home });
      stage.parentNode.querySelector('.rodape').append(pz.buttons());
      new ResizeObserver(() => { if (!pz.touched) pz.reset(); }).observe(stage);
      for (const t of ['wheel', 'pointerdown']) stage.addEventListener(t, () => { pz.touched = true; }, { passive: true });
    },
    zoomer: () => pz,
    show(id) {
      for (const n of nodes) n.el.classList.toggle('atual', n.id === id);
    },
    places() {
      const v = pz.get(), o = stage.getBoundingClientRect(), out = new Map();
      for (const n of nodes) if (!out.has(n.id)) {
        const a = (n.a + n.b) / 2, r = n.d ? middle(n.d) : 0, w = Math.max(4, Math.min(24, Math.min((n.b - n.a) * r || RING, RING) * v.k * 0.5));
        out.set(n.id, [o.left + v.x + r * Math.sin(a) * v.k, o.top + v.y - r * Math.cos(a) * v.k, w, w]);
      }
      return out;
    },
    find(id) {
      const n = nodes.find(x => x.id === id);
      if (n) { pz.touched = true; focus(n); center(n, Math.max(pz.get().k, Math.min(60, 12 / n.size), 0.9)); }
      return !!n;
    },
  };
}
