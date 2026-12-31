// Árvore em caixas: uma pessoa no centro, antepassados acima, cônjuges ao lado e filhos abaixo.
import { db, h, s, panzoom, years, span, tone } from './util.js';
import { wrap, hatch } from './fan.js';
import { byId, LEVELS } from './prova.js';

// No celular as caixas são mais estreitas e o nome ocupa até três linhas: cabem três inteiras, em letra legível.
const WIDE = { W: 176, H: 74, GAP: 26, PAIR: 40, LEVEL: 148, chars: 21, rows: 2, k: 0.62 };
const SLIM = { W: 112, H: 92, GAP: 10, PAIR: 14, LEVEL: 150, chars: 14, rows: 3, k: 0.8 };
let { W, H, GAP, PAIR, LEVEL, chars, rows, k: LEGIBLE } = WIDE;
export function compact(on) { ({ W, H, GAP, PAIR, LEVEL, chars, rows, k: LEGIBLE } = on ? SLIM : WIDE); }

// Irmãos dos mesmos pais, na ordem do arquivo. Meios-irmãos aparecem na ficha dos pais.
export function siblings(id) {
  const f = db.tree[id].pais, one = f && (f.pai || f.mae);
  if (!one) return [];
  const other = one === f.pai ? f.mae : null;
  return (db.tree[one].unioes.find(([w, kids]) => (w || null) === (other || null) && kids.includes(id))?.[1] || []).filter(x => x !== id);
}
const kids = id => db.tree[id].unioes.reduce((n, [, k]) => n + k.length, 0);

// Um bloco tem caixas, ligações e, por nível, os limites à esquerda e à direita. x = 0 é a pessoa.
const block = () => ({ boxes: [], links: [], ext: new Map() });
function put(b, box) { b.boxes.push(box); grow(b, box.l, box.x - W / 2, box.x + W / 2); }
function grow(b, l, a, z) { const e = b.ext.get(l); b.ext.set(l, e ? [Math.min(e[0], a), Math.max(e[1], z)] : [a, z]); }
function join(b, c, dx) {
  for (const x of c.boxes) { x.x += dx; b.boxes.push(x); }
  for (const k of c.links) { k.from += dx; k.to = k.to.map(t => ({ ...t, x: t.x + dx })); k.pair = k.pair.map(x => x + dx); b.links.push(k); }
  for (const [l, [a, z]] of c.ext) grow(b, l, a + dx, z + dx);
}
const apart = (a, b) => Math.max(...[...b.ext].map(([l, [x]]) => a.ext.has(l) ? a.ext.get(l)[1] - x + GAP : -Infinity));

export function arrange(root, up, toggled = new Set()) {
  const open = (key, normal) => toggled.has(key) !== normal;
  const above = (id, l, side, role) => {
    const b = block(), p = db.tree[id];
    put(b, { id, l, x: 0, role, side });
    if (!p) return b;
    const row = [{ x: 0, id }];
    const sibs = siblings(id);
    if (sibs.length && open('s:' + id, false)) sibs.forEach((x, i) => {
      const at = side * (i + 1) * (W + GAP);
      put(b, { id: x, l, x: at, role: 'sib' });
      row.push({ x: at, id: x });
    });
    if (p.pais && open('u:' + id, l < up)) {
      const f = above(p.pais.pai, l + 1, -1, 'Pai'), m = above(p.pais.mae, l + 1, 1, 'Mãe');
      f.boxes[0].of = m.boxes[0].of = id;
      const dx = Math.max(apart(f, m), W + PAIR), mid = row.reduce((t, r) => t + r.x, 0) / row.length;
      join(b, f, mid - dx / 2);
      join(b, m, mid + dx / 2);
      b.links.push({ l: l + 1, from: mid, pair: [mid - dx / 2, mid + dx / 2], to: row, k: 0 });
    }
    return b;
  };
  const below = (id, l) => {
    const b = block(), p = db.tree[id];
    put(b, { id, l, x: 0, role: l ? 'child' : 'root' });
    p.unioes.forEach(([w], i) => put(b, { id: w || null, l, x: (i + 1) * (W + PAIR), role: 'spouse', of: id }));
    const show = kids(id) && open('d:' + id, l === 0);
    const line = block(), groups = [];
    let last = null;
    if (show) p.unioes.forEach(([, list], i) => {
      const to = [];
      for (const c of list) {
        const k = below(c, l - 1), dx = last ? apart(line, k) : 0;
        join(line, k, dx);
        last = c;
        to.push({ x: dx, id: c });
      }
      if (to.length) groups.push({ i, to });
    });
    const joint = i => (i + 1) * (W + PAIR) - (W + PAIR) / 2;
    const all = groups.flatMap(g => g.to), mean = a => a.reduce((t, x) => t + x, 0) / a.length;
    const dx = all.length ? mean(groups.map(g => joint(g.i))) - (all[0].x + all.at(-1).x) / 2 : 0;
    join(b, line, dx);
    p.unioes.forEach((_, i) => {
      const to = (groups.find(g => g.i === i)?.to || []).map(t => ({ ...t, x: t.x + dx }));
      b.links.push({ l, from: joint(i), pair: [0, (i + 1) * (W + PAIR)], to, k: i });
    });
    return b;
  };
  const top = above(root, 0, -1, 'root'), down = below(root, 0);
  down.boxes.shift();
  join(top, down, 0);
  return { ...top, open };
}

const Y = l => -l * LEVEL;

export function tree(root, up, act) {
  const proof = byId(root), toggled = new Set(), links = s('g'), boxes = s('g'), g = s('g', {}, links, boxes);
  const stage = h('div', { class: 'palco' }, s('svg', { class: 'arvore', role: 'group', 'aria-label': `Árvore de ${db.tree[root].n}` }, hatch(), g));
  let now, pz, chosen = null;

  function box(b) {
    const p = db.tree[b.id], proven = b.l > 0 && b.role !== 'sib' ? proof.get(b.id) : null, weak = proven === 'fragil';
    const text = p ? [p.n, span(p), b.id === root && 'pessoa central', b.l >= 0 && b.role !== 'spouse' && !p.pais && 'pais não encontrados', proven && `filiação: ${LEVELS[proven]}`].filter(Boolean).join(', ')
      : b.role === 'spouse' ? `Outra pessoa da união de ${db.tree[b.of].n}: não identificada` : `${b.role} de ${db.tree[b.of].n}: não encontrado`;
    const rect = cls => s('rect', { x: -W / 2, y: -H / 2, width: W, height: H, rx: 4, class: cls });
    const lines = p ? wrap(p.n, chars, rows) : ['?'], date = p && years(p), n = lines.length + (date ? 1 : 0);
    const label = s('text', { 'font-size': 14 }, [...lines, ...(date ? [date] : [])].map((t, i) =>
      s('tspan', { x: 0, y: ((i - (n - 1) / 2) * 17 + 5 + (n > 2 ? 2 : 0)).toFixed(1), class: date && i === n - 1 ? 'anos' : null }, t)));
    const el = s('g', { class: ['no', 'caixa', p ? tone(b.id) : 'vazio', weak && 'fragil', b.id === root && 'centro'].filter(Boolean).join(' '),
      role: 'button', tabindex: 0, 'aria-label': text, 'data-id': b.id || '', 'data-prova': proven, transform: `translate(${b.x} ${Y(b.l)})` },
      s('title', {}, text), rect('fatia'), weak && rect('hachura'), label);
    el.addEventListener('click', () => act(b.id || b.of));
    el.addEventListener('keydown', e => key(e, b));
    b.el = el;
    return el;
  }
  function knob(b, kind, x, y, count, label) {
    const id = kind + ':' + b.id, on = now.open(id, kind === 'u' ? b.l < up : kind === 'd' ? b.l === 0 : false);
    const flip = () => {
      toggled.has(id) ? toggled.delete(id) : toggled.add(id);
      const old = b.x;
      draw();
      const same = now.boxes.find(n => n.id === b.id && n.l === b.l && n.role === b.role);
      const v = pz.get();
      if (same) pz.set({ ...v, x: v.x + (old - same.x) * v.k }); // a caixa acionada não sai do lugar
      boxes.querySelector(`[data-abre="${id}"]`)?.focus({ preventScroll: true });
    };
    const el = s('g', { class: 'abre', role: 'button', tabindex: 0, 'aria-expanded': String(on), 'aria-label': `${label} de ${db.tree[b.id].n}`, 'data-abre': id,
      transform: `translate(${b.x + x} ${Y(b.l) + y})` },
      s('title', {}, `${on ? 'Recolher' : 'Mostrar'} ${label}`), s('circle', { r: 20, class: 'alvo' }), s('circle', { r: 11 }), s('text', { y: 4.5 }, on ? '−' : count || '+'));
    el.addEventListener('click', flip);
    el.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); flip(); } });
    return el;
  }
  function draw() {
    now = arrange(root, up, toggled);
    links.replaceChildren(...now.links.flatMap(k => {
      const y = Y(k.l), bus = y + LEVEL / 2 + k.k * 9, end = y + LEVEL - H / 2;
      // Da segunda união em diante, a linha passa por baixo dos cônjuges anteriores e volta à própria pessoa.
      const low = y + H / 2 + 12 + k.k * 6, own = k.pair[0] + W / 2 - 12 - k.k * 6;
      const pair = k.k ? `M${own} ${y + H / 2}V${low}H${k.pair[1]}V${y + H / 2}` : `M${k.pair[0] + W / 2} ${y}H${k.pair[1] - W / 2}`;
      const d = [s('path', { class: 'ligacao', 'data-filhos': k.to.map(t => t.id).join(' '), d: pair + (k.to.length ? `M${k.from} ${k.k ? low : y}V${bus}` : '') + k.to.map(t => `M${k.from} ${bus}H${t.x}`).join('') })];
      for (const t of k.to) d.push(s('path', { class: 'ligacao' + (db.tree[t.id].pais?.fonte ? '' : ' semfonte'), 'data-filhos': t.id, d: `M${t.x} ${bus}V${end}` }));
      return d;
    }));
    const knobs = [];
    boxes.replaceChildren(...now.boxes.map(box));
    for (const b of now.boxes) {
      const p = db.tree[b.id];
      if (!p || b.role === 'sib' || b.role === 'spouse') continue;
      if (b.l >= 0) {
        if (p.pais) knobs.push(knob(b, 'u', 0, -H / 2 - 7, 0, 'pais'));
        const n = siblings(b.id).length;
        if (n) knobs.push(knob(b, 's', b.side * (W / 2 + 4), H / 2 - 8, n, n > 1 ? 'irmãos' : 'irmão ou irmã'));
      }
      if (b.l <= 0 && kids(b.id)) knobs.push(knob(b, 'd', 0, H / 2 + 7, 0, 'filhos'));
    }
    boxes.append(...knobs);
    mark();
    stage.dispatchEvent(new Event('redesenho', { bubbles: true }));
  }
  const mark = () => { for (const b of now.boxes) b.el.classList.toggle('atual', !!b.id && b.id === chosen); };
  function key(e, b) {
    if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); act(b.id || b.of); return; }
    if (e.key === '+' || e.key === '-') { pz.zoom(e.key === '+' ? 1.5 : 1 / 1.5); return; }
    const [dx, dl] = { ArrowUp: [0, 1], ArrowDown: [0, -1], ArrowLeft: [-1, 0], ArrowRight: [1, 0] }[e.key] || [];
    if (dx === undefined) return;
    e.preventDefault();
    const to = now.boxes.filter(n => n !== b && n.l === b.l + dl && (!dx || (n.x - b.x) * dx > 0)).sort((m, n) => Math.abs(m.x - b.x) - Math.abs(n.x - b.x))[0];
    if (to) { to.el.focus({ preventScroll: true }); center(to); }
  }
  const center = (b, k = pz.get().k) => pz.set({ k, x: stage.clientWidth / 2 - b.x * k, y: stage.clientHeight / 2 - Y(b.l) * k });
  const bounds = () => {
    const l = [...now.ext.keys()], a = Math.min(...[...now.ext.values()].map(e => e[0])), z = Math.max(...[...now.ext.values()].map(e => e[1]));
    return { a, z, t: Y(Math.max(...l)) - H / 2 - 14, b: Y(Math.min(...l)) + H / 2 + 14 };
  };
  const home = () => {
    const q = bounds(), w = stage.clientWidth || 800, t = stage.clientHeight || 500;
    const k = Math.min(1.1, (w - 24) / (q.z - q.a), (t - 12) / (q.b - q.t));
    return { k, x: w / 2 - (q.a + q.z) / 2 * k, y: t / 2 - (q.t + q.b) / 2 * k };
  };
  // Ao abrir, letra legível vale mais que caber tudo: a pessoa central fica à vista.
  const first = () => {
    const v = home(), k = LEGIBLE;
    if (v.k >= k) return pz.set(v);
    const q = bounds(), t = stage.clientHeight;
    pz.set({ k, x: stage.clientWidth / 2, y: (q.b - q.t) * k < t ? t / 2 - (q.t + q.b) / 2 * k : t - q.b * k - 6 });
  };
  let touched = false;
  draw();
  return {
    el: stage,
    start() {
      pz = panzoom(stage, v => g.setAttribute('transform', `translate(${v.x} ${v.y}) scale(${v.k})`), { min: 0.04, max: 4, home });
      stage.parentNode.querySelector('.rodape').append(pz.buttons());
      first();
      new ResizeObserver(() => { if (!touched) first(); }).observe(stage);
      for (const t of ['wheel', 'pointerdown', 'keydown']) stage.addEventListener(t, () => { touched = true; }, { passive: true });
    },
    zoomer: () => pz,
    show(id) { chosen = id; mark(); },
    find(id) { const b = now.boxes.find(n => n.id === id); if (b) { touched = true; b.el.focus({ preventScroll: true }); center(b, Math.max(pz.get().k, LEGIBLE)); } },
    places() {
      const v = pz.get(), o = stage.getBoundingClientRect(), out = new Map();
      for (const b of now.boxes) if (b.id && !out.has(b.id)) out.set(b.id, [o.left + v.x + b.x * v.k, o.top + v.y + Y(b.l) * v.k, W * v.k, H * v.k]);
      return out;
    },
  };
}
