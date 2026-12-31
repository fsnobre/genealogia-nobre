// Mapa dos acontecimentos. O fundo é um arquivo do próprio site; nada é pedido à internet.
import { db, h, s, load, panzoom } from './util.js';
import { ready, pick, form, list, plural, branch } from './eventos.js';

const DEG = 180 / Math.PI;
const my = lat => -Math.log(Math.tan(Math.PI / 4 + lat / DEG / 2)) * DEG; // Mercator, em «graus»
const lat = y => (2 * Math.atan(Math.exp(-y / DEG)) - Math.PI / 2) * DEG;
const path = (pts, close) => { let d = ''; for (let i = 0; i < pts.length; i += 2) d += `${i ? 'L' : 'M'}${pts[i]} ${my(pts[i + 1]).toFixed(3)}`; return close ? d + 'Z' : d; };
const short = n => n.split(',')[0];

export async function map(main, q, onquery, top) {
  [db.base] = await Promise.all([db.base || load('mapa.json'), ready()]);
  const land = s('g', {}, db.base.paises.map(c => s('path', { class: 'terra', d: c.p.map(r => path(r, true)).join('') })),
    db.base.rios.map(r => s('path', { class: 'rio', d: path(r) })), db.base.divisoes.map(c => s('path', { class: 'divisa', d: c.p.map(r => path(r, true)).join('') })));
  const regions = s('g'), ways = s('g'), dots = s('g'), scale = h('div', { class: 'escala' });
  const stage = h('div', { class: 'palco' }, s('svg', { role: 'group', 'aria-label': 'Mapa dos acontecimentos' }, land, regions, ways, dots), scale);
  const side = h('section', { class: 'lugar', 'aria-label': 'Acontecimentos do lugar', hidden: true });
  const status = h('p', { class: 'contagem', role: 'status' });
  let spots = [], routes = [], chosen = null, pz = null, sliding = false, quiet = false;

  const show = (title, events) => {
    side.replaceChildren(h('div', { class: 'topo' }, h('span', { class: 'id' }, `${plural(events.length)}`), h('button', { type: 'button', onclick: () => { chosen = null; side.hidden = true; render(pz.get()); } }, 'Fechar')),
      h('h2', { tabindex: -1 }, title), list(events, !chosen));
    side.hidden = false;
    side.scrollTop = 0;
    side.querySelector('h2').focus({ preventScroll: true });
  };
  const fit = (points, most = 900) => {
    const w = stage.clientWidth || 800, t = stage.clientHeight || 500;
    if (!points.length) points = [{ x: -60, y: my(-25) }, { x: 0, y: my(45) }];
    const xs = points.map(p => p.x), ys = points.map(p => p.y), a = Math.min(...xs), b = Math.max(...xs), c = Math.min(...ys), d = Math.max(...ys);
    const k = Math.min(most, (w - 180) / Math.max(b - a, 0.02), (t - 150) / Math.max(d - c, 0.02));
    return { k: Math.max(k, 1), x: w / 2 - (a + b) / 2 * k, y: (t - 44) / 2 - (c + d) / 2 * k }; // folga para os botões
  };

  // Anel com a parte de cada ramo nos acontecimentos do lugar.
  const ring = g => {
    const seen = new Map(g.of.flatMap(p => p.events).map(e => [e.id, branch(e)])), n = new Map();
    for (const t of seen.values()) n.set(t, (n.get(t) || 0) + 1);
    let from = 0;
    return [...n].sort().map(([t, c]) => { const part = c / seen.size * 100, el = s('circle', { r: g.r + 2.5, class: `anel ${t}`, pathLength: 100, 'stroke-dasharray': `${part} ${100 - part}`, 'stroke-dashoffset': -from }); from += part; return el; });
  };

  function render(v) {
    if (!v) return;
    land.setAttribute('transform', `translate(${v.x} ${v.y}) scale(${v.k})`);
    const at = p => [p.x * v.k + v.x, p.y * v.k + v.y], w = stage.clientWidth, t = stage.clientHeight;
    // Pontos que se encostariam na tela viram um grupo; aproximar separa.
    const groups = [];
    for (const p of spots) {
      const [x, y] = at(p), g = groups.find(o => Math.hypot(o.sx - x, o.sy - y) < 30);
      g ? g.of.push(p) : groups.push({ sx: x, sy: y, of: [p] });
    }
    const taken = [], clash = r => taken.some(o => r[0] < o[2] && r[2] > o[0] && r[1] < o[3] && r[3] > o[1]);
    for (const g of groups) { g.n = new Set(g.of.flatMap(p => p.events.map(e => e.id))).size; g.r = Math.min(24, 9 + Math.sqrt(g.n) * 1.6); taken.push([g.sx - g.r, g.sy - g.r, g.sx + g.r, g.sy + g.r]); }
    dots.replaceChildren(...groups.map(g => {
      const one = g.of.length === 1, name = short(g.of[0].name) + (one ? '' : ` e mais ${g.of.length - 1}`);
      const wide = name.length * 7.2 + 8, box = [1, -1].map(d => d > 0 ? [g.sx + g.r + 4, g.sy - 9, g.sx + g.r + wide, g.sy + 9] : [g.sx - g.r - wide, g.sy - 9, g.sx - g.r - 4, g.sy + 9])
        .find(b => !clash(b) && b[0] > 0 && b[2] < w), left = box && box[2] < g.sx;
      if (box) taken.push(box);
      const act = () => {
        if (one) { chosen = g.of[0].key; show(g.of[0].name, g.of[0].events); render(pz.get()); }
        else { const n = fit(g.of, 4000); pz.set({ ...n, k: n.k }); }
      };
      const el = s('g', { class: ['ponto', !one && 'grupo', g.of.some(p => p.key === chosen) && 'aberto'].filter(Boolean).join(' '), role: 'button', tabindex: 0, 'data-n': g.n,
        'aria-label': one ? `${g.of[0].name}: ${plural(g.n)}` : `${g.of.length} lugares próximos, ${plural(g.n)}: aproximar`, transform: `translate(${g.sx.toFixed(1)} ${g.sy.toFixed(1)})` },
        s('title', {}, g.of.map(p => p.name).join('\n')), s('circle', { r: g.r, class: 'miolo' }), ring(g), s('text', { y: 4.5 }, g.n), box && s('text', { class: left ? 'nome antes' : 'nome', x: left ? -g.r - 4 : g.r + 4, y: 4.5 }, name));
      el.addEventListener('click', act);
      el.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); act(); } });
      return el;
    }));
    const home = new Map(groups.flatMap(g => g.of.map(p => [p.key, g])));
    const lines = new Map();
    for (const r of routes) {
      const a = home.get(r.a), b = home.get(r.b);
      if (a !== b) { const key = [a.sx, a.sy, b.sx, b.sy].join(); lines.set(key, { a, b, who: new Set([...(lines.get(key)?.who || []), r.who]) }); }
    }
    ways.replaceChildren(...[...lines.values()].map(({ a, b, who }) => {
      const dx = b.sx - a.sx, dy = b.sy - a.sy;
      return s('path', { class: 'percurso', d: `M${a.sx} ${a.sy}Q${(a.sx + b.sx) / 2 + dy * 0.16} ${(a.sy + b.sy) / 2 - dx * 0.16} ${b.sx} ${b.sy}`, 'stroke-width': Math.min(6, 1.2 + who.size * 0.5) },
        s('title', {}, [...who].map(i => db.tree[i].n).join('\n')));
    }));
    const names = v.k < 28 ? db.base.paises.filter(c => c.r <= 2 || v.k > 14) : v.k < 1500 ? db.base.divisoes : [];
    regions.replaceChildren(...names.map(c => {
      const [x, y] = at({ x: c.x, y: my(c.y) }), box = [x - c.n.length * 3.8, y - 9, x + c.n.length * 3.8, y + 9];
      if (x < 0 || y < 0 || x > w || y > t || clash(box)) return null;
      taken.push(box);
      return s('text', { class: 'regiao', x, y: y + 4 }, c.n);
    }).filter(Boolean));
    const px = v.k / (111.32 * Math.cos(lat((t / 2 - v.y) / v.k) / DEG)), km = [1, 2, 5, 10, 20, 50, 100, 200, 500, 1000, 2000].findLast(n => n * px <= 130) || 1;
    scale.textContent = `${km} km`;
    scale.style.width = `${km * px}px`;
  }

  const f = form(q, {}, now => {
    if (!quiet) onquery(now);
    const found = pick(now), on = found.filter(e => db.places[e.g]?.pos), off = found.filter(e => !db.places[e.g]?.pos), by = new Map();
    const spot = e => String(db.places[e.g].pos);          // fichas repetidas do mesmo lugar têm as mesmas coordenadas
    for (const e of on) {
      const key = spot(e), [la, lo] = db.places[e.g].pos;
      if (!by.has(key)) by.set(key, { key, name: db.places[e.g].n, x: lo, y: my(la), events: [] });
      by.get(key).events.push(e);
    }
    spots = [...by.values()].sort((a, b) => b.events.length - a.events.length);
    const lives = new Map();
    for (const e of on) if (e.a) for (const [i, role] of e.p) if (!role) lives.has(i) ? lives.get(i).push(e) : lives.set(i, [e]);
    routes = [...lives].flatMap(([who, es]) => es.slice(1).map((e, i) => ({ who, a: spot(es[i]), b: spot(e) })).filter(r => r.a !== r.b));
    if (!by.has(chosen)) chosen = null;
    side.hidden = true;
    status.replaceChildren(`${on.length} de ${found.length} acontecimentos no mapa. `,
      routes.length ? h('span', { class: 'explica' }, 'As linhas ligam acontecimentos seguidos da mesma pessoa. ') : '',
      ...(off.length ? [h('button', { type: 'button', onclick: () => { chosen = null; show('Fora do mapa', off); } }, off.length > 1 ? `Ver os ${off.length} sem lugar localizado` : 'Ver o que está sem lugar localizado')] : []));
    if (pz) sliding ? render(pz.get()) : pz.set(fit(spots)); // com a régua, o mapa não se mexe
  });
  const jump = (label, test) => h('button', { type: 'button', onclick: () => { const p = spots.filter(test); if (p.length) pz.set(fit(p)); } }, label);
  main.replaceChildren(h('h1', { class: 'oculto' }, 'Mapa'), top, f.el, status, h('div', { class: 'cartografia' }, stage, side));
  f.read();
  pz = panzoom(stage, render, { min: 1, max: 6000, home: () => fit(spots) });
  const controls = h('div', { class: 'controles' }, jump('Portugal', p => p.x > -30), jump('Brasil', p => p.x < -30), pz.buttons());
  controls.addEventListener('pointerdown', e => e.stopPropagation());
  stage.append(controls);
  const view = {
    show() {},
    period(from, to, done) { // régua de anos; o endereço da página só muda ao soltar
      const e = f.el.elements;
      e.de.value = from ?? ''; e.ate.value = to ?? '';
      sliding = touched = true; quiet = !done;
      f.read();
      sliding = quiet = false;
    },
    places() { // cada pessoa no lugar do seu primeiro acontecimento localizado
      const v = pz.get(), o = stage.getBoundingClientRect(), first = new Map(), n = new Map();
      for (const p of spots) for (const e of p.events) for (const [i, role] of e.p) if (!role && !(first.get(i)?.s <= e.s)) first.set(i, { s: e.s, p });
      return new Map([...first].map(([i, { p }]) => {
        const c = n.get(p) || 0, r = 3.2 * Math.sqrt(c);
        n.set(p, c + 1);
        return [i, [o.left + v.x + p.x * v.k + r * Math.cos(c * 2.4), o.top + v.y + p.y * v.k + r * Math.sin(c * 2.4), 6, 6]];
      }));
    },
  };
  let touched = false;
  new ResizeObserver(() => touched ? render(pz.get()) : pz.reset()).observe(stage);
  for (const t of ['wheel', 'pointerdown', 'keydown']) stage.addEventListener(t, () => { touched = true; }, { passive: true });
  return view;
}
