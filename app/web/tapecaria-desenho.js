// Árvore de ascendência em estilo de tapeçaria. Tudo em vetor, em milímetros: o desenho serve a qualquer tamanho.
// Os galhos seguem os dados; ramos finos, folhas e flores só ocupam o espaço que sobra.
import { living } from './vivos.js';

const FRAME = 66, BAND = 34;
const FONT = "'TeX Gyre Pagella','Palatino Linotype',Palatino,serif", CHANCERY = "'TeX Gyre Chorus','URW Chancery L',cursive";
const C = { bg: '#1d3a30', deep: '#132a22', lite: '#2b4d40', cream: '#eadfbd', bark: '#d8c69a', shade: '#8d7a50', dark: '#4c4129', gold: '#c9993a', wine: '#7a2626', blue: '#2f5873', ochre: '#a8622a', moss: '#6b7434', ink: '#2a2318', leaf: ['#d5cfa0', '#b9bd86', '#93a56c', '#e2d9b0'] };
const QUARTER = [C.wine, C.blue, C.ochre, C.moss]; // os quatro avós

export function tapestry(tree, root, { depth = 8, hideLiving = true, seed = 2, tries = 2, year = new Date().getFullYear() } = {}) {
  // Com mais gente a tela cresce, em vez de a letra encolher; com menos gente, crescem os cartões.
  const levels = (id, d) => Math.max(d, ...(d < depth ? [tree[id].pais?.pai, tree[id].pais?.mae].filter(x => x && tree[x]).map(x => levels(x, d + 1)) : []));
  depth = Math.max(1, levels(root, 0)); // «todas» vale só até onde a árvore chega
  const amount = ((n, d) => { const go = (id, d) => 1 + (d < depth ? [tree[id].pais?.pai, tree[id].pais?.mae].reduce((s, x) => s + (x && tree[x] ? go(x, d + 1) : 0), 0) : 0); return go(n, d); })(root, 0);
  const big = Math.max(1, (amount / 110) ** .65), W = Math.round(1500 * big / 30) * 30, H = W / 3 * 2, scale = 1.22 * Math.min(1.7, Math.max(1, (110 / amount) ** .3)), steps = Math.round(260000 * Math.min(2, Math.max(.3, amount / 110)));
  let st = seed; const rnd = () => { st = (st + 0x6D2B79F5) | 0; let t = Math.imul(st ^ st >>> 15, 1 | st); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
  const f = v => (Math.round(v * 100) / 100).toString(), esc = t => t.replace(/[&<>]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;' }[c]));
  const ctx = new OffscreenCanvas(10, 10).getContext('2d');
  const measure = (t, px) => { ctx.font = `100px ${FONT}`; ctx.fontVariantCaps = 'small-caps'; return (ctx.measureText(t).width / 100 + t.length * .02) * px; };

  // ---------- pessoas
  const nodes = [], alive = living(tree, year);
  const walk = (id, d, child, q) => {
    const p = tree[id], n = { id, d, child, q, p, kids: [] }; nodes.push(n);
    n.living = alive(id);
    const up = [p.pais?.pai, p.pais?.mae];
    if (d < depth) up.forEach((x, i) => x && tree[x] && n.kids.push(walk(x, d + 1, n, d === 0 ? i * 2 : d === 1 ? q + i : q)));
    else n.more = up.some(Boolean);
    n.size = 1 + n.kids.reduce((s, k) => s + k.size, 0);
    n.h = n.kids.length ? 1 + Math.max(...n.kids.map(k => k.h)) : 0;
    n.w = n.kids.length ? n.kids.reduce((s, k) => s + k.w, 0) : 1 + .42 * (depth - d);
    return n;
  };
  const top = walk(root, 0, null, 0);
  const when = (s, y) => /^antes/.test(s) ? `antes de ${y}` : /^depois/.test(s) ? `depois de ${y}` : /^(c\.|cerca)/.test(s) ? `c. ${y}` : `${y}`;
  for (const n of nodes) {
    const { p } = n, b = p.nasc && p.an ? when(p.nasc, p.an) : '', o = p.obito && p.ao ? when(p.obito, p.ao) : '', hide = hideLiving && n.living;
    n.name = hide ? p.n.split(' ')[0] : p.n; n.hidden = hide;
    n.date = hide ? '' : b && o ? `${b} – ${o}` : b ? `n. ${b}` : o ? `f. ${o}` : '';
    const words = n.name.split(' ');
    n.lines = [n.name];
    if (n.name.length > 17) { let best = 1e9; for (let i = 1; i < words.length; i++) { const a = words.slice(0, i).join(' '), z = words.slice(i).join(' '), m = Math.max(a.length, z.length) + (/^(de|da|do|dos|das)$/i.test(words[i - 1]) ? 4 : 0); if (m < best) { best = m; n.lines = [a, z]; } } }
    n.initials = words.filter(x => !/^(de|da|do|dos|das|e)$/i.test(x)).map(x => x.replace(/^d’/, '')[0]).filter((_, i, a) => i === 0 || i === a.length - 1).join('');
    const s = n.s = scale * ([1.75, 1.45, 1.3, 1.2, 1.1, 1, .9, .86, .84][n.d] ?? .84);
    n.fs = 6.3 * s; n.rad = 10.5 * s;
    n.rw = Math.max(34 * s, ...n.lines.map(t => measure(t, n.fs) + 9 * s), n.date ? measure(n.date, n.fs * .74) + 14 * s : 0);
    n.rh = (n.lines.length * 6.6 + (n.date ? 5.2 : 0) + 3.6) * s;
    n.bw = n.rw + 15 * s; n.up = n.rad * 2 + (n.more ? 4 : 1.5) * s; n.down = n.rh + 4 * s; n.bh = n.up + n.down; // âncora: base do medalhão
  }

  // ---------- copa: ângulo pelo peso do ramo, raio pela geração
  const O = { x: W / 2, y: H - 258 }, RX = W / 2 - 140, RY = H - 400, SPAN = 96 * Math.PI / 180;
  const box = n => ({ x0: n.x - n.bw / 2, x1: n.x + n.bw / 2, y0: n.y - n.up, y1: n.y + n.down });
  const L = { x0: FRAME + 12, x1: W - FRAME - 12, y0: FRAME + BAND + 12, y1: H - 150 };
  // Cabem mais cartões lado a lado na vertical que na horizontal: o contorno da copa é medido em cartões, não em graus.
  const rim = a => { const c = Math.sin(a), s = -Math.cos(a), m = (Math.abs(c) ** 3 + Math.abs(s) ** 3) ** (-1 / 3); return [c * m * RX, s * m * RY]; };
  const turn = [[0, -SPAN]]; for (let i = 1; i <= 400; i++) { const a = -SPAN + 2 * SPAN * i / 400, p = rim(a), q = rim(turn[i - 1][1]); turn.push([turn[i - 1][0] + Math.abs(p[0] - q[0]) / 80 + Math.abs(p[1] - q[1]) / 62, a]); }
  const angle = u => { const v = u * turn[400][0]; return turn.find(t => t[0] >= v - 1e-9)[1]; };
  let outer = 0;
  const spread = (n, a, b) => {
    const t = angle((a + b) / 2);
    if (n.d === 0) { n.x = W / 2; n.y = H - 204; n.r = 0; }
    else {
      n.r = Math.min(.5 * n.d / depth + .5 * (n.child.r + (1 - n.child.r) / (n.h + 1)), n.d <= 3 && !n.h ? .8 : 1) * (n.d === depth && outer++ % 2 ? .88 : 1);
      const c = Math.sin(t), s = -Math.cos(t), m = (Math.abs(c) ** 3 + Math.abs(s) ** 3) ** (-1 / 3);
      n.x = O.x + c * m * RX * n.r; n.y = O.y + s * m * RY * n.r + n.bh / 4;
    }
    n.ix = n.x; n.iy = n.y;
    let u = a; for (const k of n.kids) { const v = u + (b - a) * k.w / n.w; spread(k, u, v); u = v; }
  };
  spread(top, 0, 1);
  const curve = k => { // do filho para o pai ou a mãe
    const c = k.child, dir = m => { if (!m.child) return [0, -1]; let x = m.x - m.child.x, y = m.y - m.child.y; const l = Math.hypot(x, y) || 1; x /= l; y = y / l - .35; const q = Math.hypot(x, y) || 1; return [x / q, y / q]; };
    const a = [c.x, c.y - c.rad], b = [k.x, k.y - k.rad * .6], l = Math.hypot(b[0] - a[0], b[1] - a[1]), da = dir(c), db = dir(k), g = c.d ? .4 : .55;
    return [a, [a[0] + da[0] * l * g, a[1] + da[1] * l * g], [b[0] - db[0] * l * .35, b[1] - db[1] * l * .35], b];
  };
  const at = ([a, b, c, d], t) => { const u = 1 - t; return [0, 1].map(i => u * u * u * a[i] + 3 * u * u * t * b[i] + 3 * u * t * t * c[i] + t * t * t * d[i]); };
  const edges = nodes.filter(n => n.child), PAD = 5;
  const crossing = move => {
    let bad = 0;
    for (const e of edges) { const cv = curve(e), pts = []; let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9;
      for (let i = 1; i < 14; i++) { const p = at(cv, i / 14); pts.push(p); x0 = Math.min(x0, p[0]); x1 = Math.max(x1, p[0]); y0 = Math.min(y0, p[1]); y1 = Math.max(y1, p[1]); }
      for (const n of nodes) { if (n === e || n === e.child) continue; const cy = n.y + (n.down - n.up) / 2; if (n.x + n.bw / 2 + 3 <= x0 || n.x - n.bw / 2 - 3 >= x1 || cy + n.bh / 2 + 3 <= y0 || cy - n.bh / 2 - 3 >= y1) continue; let hit = 0, sx = 0, sy = 0;
        for (const p of pts) { const dx = n.x - p[0], dy = cy - p[1]; if (Math.abs(dx) < n.bw / 2 + 3 && Math.abs(dy) < n.bh / 2 + 3) { hit++; sx += dx; sy += dy; } }
        if (hit) { bad++; if (move && n.d) { const tx = cv[3][0] - cv[0][0], ty = cv[3][1] - cv[0][1], l = Math.hypot(tx, ty) || 1, side = Math.sign(-ty * sx + tx * sy) || 1; n.x += side * -ty / l * 1.6 * move; n.y += side * tx / l * 1.6 * move; } } } }
    return bad;
  };
  const ROUNDS = 1100, settle = push => { for (let it = 0; it < ROUNDS; it++) {
    const pull = it < ROUNDS * .75 ? .02 : .004;
    if (it > 100 && it < ROUNDS - 250 && it % 2) crossing(push);
    for (const n of nodes) if (n.d) { n.x += (n.ix - n.x) * pull; n.y += (n.iy - n.y) * pull; }
    for (let i = 0; i < nodes.length; i++) for (let j = i + 1; j < nodes.length; j++) {
      const a = nodes[i], b = nodes[j], dx = b.x - a.x, dy = b.y + (b.down - b.up) / 2 - a.y - (a.down - a.up) / 2, ox = (a.bw + b.bw) / 2 + PAD - Math.abs(dx), oy = (a.bh + b.bh) / 2 + PAD - Math.abs(dy);
      if (ox <= 0 || oy <= 0) continue;
      const m = a.d ? b.d ? .5 : 1 : 0; // a raiz não sai do tronco
      if (ox * .8 < oy) { const s = (Math.sign(dx) || 1) * ox * .6; a.x -= s * m; b.x += s * (a.d ? 1 - m : 1); } else { const s = (Math.sign(dy) || 1) * oy * .6; a.y -= s * m; b.y += s * (a.d ? 1 - m : 1); }
    }
    for (const n of nodes) if (n.d) { n.x = Math.min(L.x1 - n.bw / 2, Math.max(L.x0 + n.bw / 2, n.x)); n.y = Math.min(L.y1 - n.down, Math.max(L.y0 + n.up, n.y)); }
  } };
  const clash = () => { let overlaps = 0; for (let i = 0; i < nodes.length; i++) for (let j = i + 1; j < nodes.length; j++) { const a = box(nodes[i]), b = box(nodes[j]); if (a.x0 < b.x1 && b.x0 < a.x1 && a.y0 < b.y1 && b.y0 < a.y1) overlaps++; } return overlaps; };
  let best = null;
  for (let k = 0; k < tries; k++) { // várias partidas; fica a de menos conflitos
    for (const n of nodes) if (n.d) { n.x = n.ix + (k ? (rnd() - .5) * 60 : 0); n.y = n.iy + (k ? (rnd() - .5) * 60 : 0); }
    settle([1, 1.8, .6][k % 3]);
    const cost = clash() * 10 + crossing(0);
    if (!best || cost < best.cost) best = { cost, at: nodes.map(n => [n.x, n.y]) };
  }
  nodes.forEach((n, i) => { [n.x, n.y] = best.at[i]; });
  // Têmpera: desloca pessoas ou ramos pequenos para que nenhum galho passe atrás de outra pessoa nem cruze outro galho.
  const S = 12, sample = e => { const cv = curve(e), q = new Float64Array(2 * S + 2); let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9; for (let i = 0; i <= S; i++) { const [x, y] = at(cv, i / S); q[2 * i] = x; q[2 * i + 1] = y; x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); } e.pts = q; e.bb = [x0, y0, x1, y1]; };
  edges.forEach(sample); edges.forEach((e, i) => { e.ei = i; });
  const behind = (e, n) => { if (n === e || n === e.child) return 0; const x0 = n.x - n.bw / 2 - 3, x1 = n.x + n.bw / 2 + 3, y0 = n.y - n.up - 3, y1 = n.y + n.down + 3, b = e.bb; if (b[0] > x1 || b[2] < x0 || b[1] > y1 || b[3] < y0) return 0; let c = 0; for (let i = 1; i < 2 * S; i++) { const j = i >> 1, x = i & 1 ? (e.pts[2 * j] + e.pts[2 * j + 2]) / 2 : e.pts[2 * j], y = i & 1 ? (e.pts[2 * j + 1] + e.pts[2 * j + 3]) / 2 : e.pts[2 * j + 1]; if (x > x0 && x < x1 && y > y0 && y < y1) c++; } return c ? 5 + c * .6 : 0; };
  const cross = (e, g) => { const b = e.bb, d = g.bb; if (e.child === g.child || e.child === g || g.child === e || b[0] > d[2] || d[0] > b[2] || b[1] > d[3] || d[1] > b[3]) return 0; const p = e.pts, q = g.pts; let c = 0; for (let i = 0; i < S; i += 2) { const ax = p[2 * i], ay = p[2 * i + 1], bx = p[2 * i + 4] - ax, by = p[2 * i + 5] - ay; for (let j = 0; j < S; j += 2) { const cx = q[2 * j] - ax, cy = q[2 * j + 1] - ay, dx = q[2 * j + 4] - ax, dy = q[2 * j + 5] - ay; if ((bx * cy - by * cx) * (bx * dy - by * dx) >= 0) continue; const ux = dx - cx, uy = dy - cy; if ((ux * -cy - uy * -cx) * (ux * (by - cy) - uy * (bx - cx)) < 0) c++; } } return c * 6; };
  const near = (a, b) => { const ox = (a.bw + b.bw) / 2 + PAD - Math.abs(a.x - b.x), oy = (a.bh + b.bh) / 2 + PAD - Math.abs(a.y + (a.down - a.up) / 2 - b.y - (b.down - b.up) / 2); return ox > 0 && oy > 0 ? 6 + Math.min(ox, oy) * .5 : 0; };
  const lead = [...top.kids].sort((a, b) => b.size - a.size)[0]; // o ramo mais cheio continua o tronco
  const own = e => { const l = Math.hypot(e.x - e.child.x, e.y - e.child.y); return l / 70 + Math.max(0, l - 170) / 25 + Math.max(0, e.y - e.child.y - 5) / 12 + Math.hypot(e.x - e.ix, e.y - e.iy) / 160 + Math.max(0, e.bb[3] - (H - 154)) / 2 + (e === lead ? Math.abs(e.x - W / 2) / 6 + Math.max(0, e.y - (H - 310)) / 8 : 0); };
  // Caixas em vetores numéricos: quase todos os pares se descartam aqui, sem chamar as medidas completas.
  const N = nodes.length, E = edges.length, X = new Float64Array(N), Y = new Float64Array(N), BW = new Float64Array(N), BH = new Float64Array(N), EB = new Float64Array(4 * E), inA = new Int32Array(E), inM = new Int32Array(N); let marks = 0;
  const place = n => { X[n.ni] = n.x; Y[n.ni] = n.y + (n.down - n.up) / 2; }, box4 = e => { EB.set(e.bb, 4 * e.ei); };
  nodes.forEach((n, i) => { n.ni = i; BW[i] = n.bw / 2; BH[i] = n.bh / 2; place(n); }); edges.forEach(box4);
  const local = (M, A) => {
    let c = 0; const mark = ++marks; for (const e of A) inA[e.ei] = mark; for (const n of M) inM[n.ni] = mark;
    for (const e of A) {
      c += own(e); const [x0, y0, x1, y1] = e.bb, k = e.ei;
      for (let i = 0; i < N; i++) if (X[i] + BW[i] + 3.001 > x0 && X[i] - BW[i] - 3.001 < x1 && Y[i] + BH[i] + 3.001 > y0 && Y[i] - BH[i] - 3.001 < y1) c += behind(e, nodes[i]);
      for (let i = 0, j = 0; i < E; i++, j += 4) if (EB[j] <= x1 && EB[j + 2] >= x0 && EB[j + 1] <= y1 && EB[j + 3] >= y0 && (inA[i] !== mark || i > k)) c += cross(e, edges[i]);
    }
    for (const n of M) {
      const k = n.ni, x = X[k], y = Y[k], w = BW[k], h = BH[k];
      for (let i = 0; i < N; i++) if (Math.abs(X[i] - x) < BW[i] + w + PAD + .001 && Math.abs(Y[i] - y) < BH[i] + h + PAD + .001 && i !== k) { const m = nodes[i]; if (inM[i] !== mark || m.d > n.d || (m.d === n.d && m.ix > n.ix)) c += near(n, m); }
      for (let i = 0, j = 0; i < E; i++, j += 4) if (EB[j] < x + w + 3.001 && EB[j + 2] > x - w - 3.001 && EB[j + 1] < y + h + 3.001 && EB[j + 3] > y - h - 3.001 && inA[i] !== mark) c += behind(edges[i], n);
    }
    return c;
  };
  const whole = n => [n, ...n.kids.flatMap(whole)], small = edges.filter(e => e.size > 1 && e.size < 16), clampX = (n, x) => Math.min(L.x1 - n.bw / 2, Math.max(L.x0 + n.bw / 2, x)), clampY = (n, y) => Math.min(L.y1 - n.down, Math.max(L.y0 + n.up, y));
  for (const n of nodes) { n.touch = [n.child && n, ...n.kids, ...n.kids.flatMap(k => k.kids)].filter(Boolean); n.all = whole(n); }
  for (const n of nodes) { n.allTouch = [...new Set(n.all.flatMap(m => m.touch))]; }
  const nudge = (n, group, reach, heat, mate) => { // com «mate», o casal troca de lugar, cada um com o seu ramo
    const M = mate ? [...n.all, ...mate.all] : group ? n.all : [n], A = mate ? [...new Set([...n.allTouch, ...mate.allTouch])] : group ? n.allTouch : n.touch, dx = mate ? mate.x - n.x : (rnd() - .5) * 2 * reach, dy = mate ? mate.y - n.y : (rnd() - .5) * 2 * reach, before = local(M, A), old = M.map(m => [m.x, m.y]), kept = A.map(e => [e.pts, e.bb]);
    M.forEach((m, i) => { const q = mate && i >= n.all.length ? -1 : 1; m.x = clampX(m, m.x + q * dx); m.y = clampY(m, m.y + q * dy); place(m); });
    for (const e of A) { sample(e); box4(e); }
    const gain = local(M, A) - before;
    if (gain > 0 && rnd() >= Math.exp(-gain / heat)) { M.forEach((m, j) => { [m.x, m.y] = old[j]; place(m); }); A.forEach((e, j) => { [e.pts, e.bb] = kept[j]; box4(e); }); }
  };
  for (let i = 0; edges.length && i < steps; i++) {
    const t = i / steps, group = small.length && rnd() < .15, n = group ? small[Math.floor(rnd() * small.length)] : edges[Math.floor(rnd() * edges.length)];
    nudge(n, group, 8 + 110 * (1 - t) * rnd(), 3 * (1 - t) ** 2 + .02);
  }
  // Reparo: insiste só em quem ainda tem galho cruzado ou escondido, e guarda a melhor situação encontrada.
  const sick = () => { const who = new Set(); let faults = 0; for (const e of edges) { for (const g of edges) if (g.ei > e.ei && cross(e, g)) { faults++; [e, g, e.child, g.child, ...e.kids, ...g.kids].forEach(n => who.add(n)); } for (const n of nodes) if (behind(e, n)) { faults++; [e, e.child, n, ...n.kids].forEach(m => who.add(m)); } } for (const a of nodes) for (const b of nodes) if (b.ni > a.ni && near(a, b) > 6 + PAD * .5) { faults++; who.add(a); who.add(b); } return { faults, who: [...who].filter(n => n.child) }; };
  let ill = sick(), good = { faults: ill.faults, at: nodes.map(n => [n.x, n.y]) };
  for (let round = 0; round < 24 && ill.faults; round++) {
    const wide = round % 3 === 2, many = 5000;
    for (let i = 0; i < many; i++) { const t = i / many, n = ill.who[Math.floor(rnd() * ill.who.length)]; const mate = n.child.kids.find(k => k !== n && k.size + n.size < 60); nudge(n, n.size > 1 && n.size < 40 && rnd() < .4, 6 + (wide ? 220 : 110) * (1 - t) * rnd(), (wide ? 5 : 2.5) * (1 - t) ** 2 + .02, rnd() < .06 && mate); }
    ill = sick(); if (ill.faults < good.faults) good = { faults: ill.faults, at: nodes.map(n => [n.x, n.y]) };
  }
  if (ill.faults > good.faults) { nodes.forEach((n, i) => { [n.x, n.y] = good.at[i]; place(n); }); edges.forEach(e => { sample(e); box4(e); }); }
  const overlaps = clash(); let cruzados = 0, atras = 0; for (const e of edges) { for (const g of edges) if (g.ei > e.ei && cross(e, g)) cruzados++; for (const n of nodes) if (behind(e, n)) atras++; }

  // ---------- galhos principais
  const poly = pts => 'M' + pts.map(p => `${f(p[0])} ${f(p[1])}`).join('L') + 'Z';
  const thick = n => 2 + 1.75 * n ** .72;
  let limbs = '', grain = ''; const net = [];
  const limb = (cv, w0, w1, n = 26) => {
    const l = [], r = [], ph = rnd() * 6, mid = [];
    for (let i = 0; i <= n; i++) { const t = i / n, p = at(cv, t), q = at(cv, Math.min(1, t + .01)), o = at(cv, Math.max(0, t - .01)), tx = q[0] - o[0], ty = q[1] - o[1], k = Math.hypot(tx, ty) || 1, w = (w0 + (w1 - w0) * t ** .7) / 2 * (1 + .09 * Math.sin(ph + t * 13)), nx = -ty / k, ny = tx / k; l.push([p[0] + nx * w, p[1] + ny * w]); r.push([p[0] - nx * w, p[1] - ny * w]); mid.push([p, nx, ny, w]); }
    limbs += `<path d="${poly([...l, ...r.reverse()])}"/>`;
    for (let j = 0, m = Math.min(9, Math.floor(w0 / 3.4)); j < m; j++) { // veios da casca
      const o = (j + .5) / m * 2 - 1, a = Math.floor(rnd() * n * .3), z = Math.floor(n * (.6 + rnd() * .4));
      grain += 'M' + mid.slice(a, z).map(([p, nx, ny, w], i) => `${f(p[0] + nx * w * o * .85 + Math.sin(i * .9 + j) * .5)} ${f(p[1] + ny * w * o * .85)}`).join('L'); }
    return mid;
  };
  for (const e of [...edges].sort((a, b) => b.size - a.size)) { const m = limb(curve(e), Math.min(thick(e.size) * 1.12, thick(e.child.size)), thick(e.size)); m.forEach(([p], i) => { if (i % 2 === 0) net.push({ x: p[0], y: p[1], up: null, n: 0 }); }); }
  const T = thick(top.size) * 1.15, ground = H - 138;
  limb([[W / 2, ground + 14], [W / 2 + 8, ground - 30], [W / 2 - 6, H - 210], [W / 2, H - 258]], T * 1.35, T * .95);
  for (const [dx, dy, w] of [[-190, 20, 30], [-120, 27, 26], [-60, 30, 24], [55, 30, 24], [125, 27, 27], [200, 19, 30]]) limb([[W / 2 + dx * .1, ground - 36], [W / 2 + dx * .3, ground], [W / 2 + dx * .6, ground - 6], [W / 2 + dx, ground + dy]], w, 1.5);

  // ---------- ramos finos: crescem para dentro dos vazios
  const boxes = nodes.map(box), inside = (x, y, p) => boxes.some(b => x > b.x0 - p && x < b.x1 + p && y > b.y0 - p && y < b.y1 + p);
  let goals = [];
  for (let i = 0; i < 26000 * big * big && goals.length < 2600 * big * big; i++) { const x = L.x0 + rnd() * (L.x1 - L.x0), y = L.y0 - 4 + rnd() * (L.y1 - 28 - L.y0); if (inside(x, y, 5) || (Math.abs(x - W / 2) < 90 && y > H - 300) || goals.some(g => Math.abs(g.x - x) < 12 && Math.abs(g.y - y) < 12 && Math.hypot(g.x - x, g.y - y) < 12)) continue; goals.push({ x, y, near: null, d: 1e9 }); }
  let fresh = net.slice(); const STEP = 5.5, twigs = [];
  for (let it = 0; it < 140 * big && fresh.length; it++) {
    for (const g of goals) for (const n of fresh) { const dx = Math.abs(g.x - n.x), dy = Math.abs(g.y - n.y); if (dx >= g.d || dy >= g.d) continue; const d = Math.hypot(dx, dy); if (d < g.d) { g.d = d; g.near = n; } }
    goals = goals.filter(g => g.d > 9);
    const pull = new Map();
    for (const g of goals) if (g.d < 150) { const v = pull.get(g.near) || [0, 0]; v[0] += (g.x - g.near.x) / g.d; v[1] += (g.y - g.near.y) / g.d; pull.set(g.near, v); }
    fresh = [];
    for (const [n, v] of pull) { const a = Math.atan2(v[1], v[0]) + (rnd() - .5) * .5, x = n.x + Math.cos(a) * STEP, y = n.y + Math.sin(a) * STEP; if (n.forks >= 3) continue; n.forks = (n.forks || 0) + 1; const k = { x, y, a, up: n, n: 0 }; fresh.push(k); twigs.push(k); }
  }
  for (let i = twigs.length - 1; i >= 0; i--) { const t = twigs[i]; t.n += 1; t.up.n += t.n; if (t.up.up) t.up.hasKid = true; }
  const bucket = {}; for (const t of twigs) { const w = Math.min(3.2, .55 + .3 * Math.sqrt(t.n)).toFixed(1); (bucket[w] ||= []).push(`M${f(t.up.x)} ${f(t.up.y)}L${f(t.x)} ${f(t.y)}`); }
  const twigArt = Object.entries(bucket).map(([w, d]) => `<path stroke-width="${w}" d="${d.join('')}"/>`).join('');

  const leaf = (x, y, a, s, c) => `<use href="#tp-folha" transform="translate(${f(x)} ${f(y)}) rotate(${f(a * 180 / Math.PI)}) scale(${f(s)})" fill="${c}"/>`;
  const flower = (x, y, r, c, c2 = C.gold, n = 6, a = rnd() * 60) => `<g transform="translate(${f(x)} ${f(y)}) rotate(${f(a)}) scale(${f(r / 10)})">${Array.from({ length: n }, (_, i) => `<path transform="rotate(${f(i * 360 / n)})" d="M0 0C-5 -3 -4.5 -10 0 -9C4.5 -10 5 -3 0 0Z" fill="${c}" stroke="${C.cream}" stroke-width=".7"/><path transform="rotate(${f(i * 360 / n)})" d="M0 -2.5V-6.5" stroke="${C.cream}" stroke-width=".5"/>`).join('')}<circle r="2.6" fill="${c2}" stroke="${C.dark}" stroke-width=".5"/></g>`;
  let leaves = '', side = 1; const blooms = []; const tone = () => C.leaf[Math.floor(rnd() * C.leaf.length)];
  twigs.forEach((t, i) => {
    if (!t.hasKid) {
      if (inside(t.x, t.y, 1)) return;
      if (rnd() < .2 && !inside(t.x, t.y, 7) && blooms.every(b => Math.hypot(b[0] - t.x, b[1] - t.y) > 48)) { blooms.push([t.x, t.y]); return; }
      for (const o of [-.75, 0, .75]) leaves += leaf(t.x, t.y, t.a + o, .85 + rnd() * .3, tone());
    } else if (i % 2 === 0) { side = -side; leaves += leaf(t.x, t.y, t.a + side * (.8 + rnd() * .4), .65 + rnd() * .3, tone()); }
  });
  const bloomArt = blooms.map(([x, y], i) => flower(x, y, 8 + rnd() * 3, [C.wine, C.ochre, C.blue][i % 3], C.gold, 5 + i % 3)).join('');

  // ---------- medalhão e faixa
  const card = n => {
    const { s, rw: w, rh: h, rad: r } = n, sag = 2.6 * s, hw = w / 2, t = 7.5 * s, col = n.d < 2 ? C.gold : QUARTER[n.q];
    const arcTo = (y, back) => back ? `Q0 ${f(y + sag * 2)} ${f(-hw)} ${f(y)}` : `Q0 ${f(y + sag * 2)} ${f(hw)} ${f(y)}`;
    const y0 = -1.2 * s, band = `M${f(-hw)} ${f(y0)}${arcTo(y0)}V${f(y0 + h)}${arcTo(y0 + h, true)}Z`;
    const tail = q => `<path d="M${f(q * (hw - 5 * s))} ${f(y0 + 3 * s)}L${f(q * (hw + t))} ${f(y0 - 1.2 * s)}L${f(q * (hw + t * .5))} ${f(y0 + h * .42)}L${f(q * (hw + t))} ${f(y0 + h * .86)}L${f(q * (hw - 5 * s))} ${f(y0 + h + 1.6 * s)}Z" fill="#b9a56e" stroke="${C.dark}" stroke-width="${f(.45 * s)}"/><path d="M${f(q * hw)} ${f(y0 + h)}L${f(q * (hw - 5 * s))} ${f(y0 + h + 1.6 * s)}V${f(y0 + h * .8)}Z" fill="${C.dark}"/>`;
    const wreath = n.d <= 3 ? Array.from({ length: 18 }, (_, i) => { const a = (i + .5) / 18 * 2 * Math.PI; return leaf(Math.cos(a) * r * 1.02, -r + Math.sin(a) * r * 1.02, a + (Math.sin(a - Math.PI / 2) > 0 ? .9 : -.9), .42 * s, C.leaf[i % 3]); }).join('') : '';
    const scallop = Array.from({ length: 16 }, (_, i) => { const a = i / 16 * 2 * Math.PI; return `<circle cx="${f(Math.cos(a) * r * .93)}" cy="${f(-r + Math.sin(a) * r * .93)}" r="${f(r * .15)}"/>`; }).join('');
    const id = `tp-f${nodes.indexOf(n)}`; let text = '', y = y0 + 6.1 * s;
    n.lines.forEach((l, i) => { text += `<path id="${id}${i}" d="M${f(-hw)} ${f(y)}${arcTo(y)}" fill="none"/><text font-size="${f(n.fs)}" letter-spacing="${f(n.fs * .02)}"><textPath href="#${id}${i}" startOffset="50%">${esc(l)}</textPath></text>`; y += 6.6 * s; });
    if (n.date) { y -= .9 * s; text += `<path id="${id}d" d="M${f(-hw)} ${f(y)}${arcTo(y)}" fill="none"/><text font-size="${f(n.fs * .74)}" fill="${C.wine}"><textPath href="#${id}d" startOffset="50%">${esc(n.date)}</textPath></text>`; }
    const fruit = n.more ? `<g transform="translate(${f(r * .95)} ${f(-r * 1.75)}) scale(${f(s)})"><path d="M-3 3Q-1 -1 0 -3" stroke="${C.bark}" stroke-width="1" fill="none"/><path d="M-1.6 -7.5L-.8 -9.6L0 -8L.8 -9.6L1.6 -7.5Z" fill="${C.gold}"/><circle cy="-4.4" r="3.4" fill="${C.gold}" stroke="${C.dark}" stroke-width=".45"/><path d="M0 -7Q-2.2 -4.4 0 -1.8Q2.2 -4.4 0 -7Z" fill="${C.wine}"/></g>` : '';
    return `<g transform="translate(${f(n.x)} ${f(n.y)})"><g fill="${C.deep}" stroke="${C.deep}" stroke-width="${f(3.4 * s)}" stroke-linejoin="round" opacity=".85"><circle cy="${f(-r)}" r="${f(r)}"/><path d="${band}"/></g>${wreath}<g fill="${C.gold}" stroke="${C.dark}" stroke-width="${f(.35 * s)}">${scallop}</g><circle cy="${f(-r)}" r="${f(r * .92)}" fill="${C.gold}"/><circle cy="${f(-r)}" r="${f(r * .8)}" fill="${n.d < 2 ? C.deep : col}" stroke="${C.cream}" stroke-width="${f(.6 * s)}"/><text y="${f(-r * .66)}" font-family="${CHANCERY}" font-variant="normal" font-size="${f(r * (n.initials.length > 1 ? .92 : 1.15))}" fill="${C.cream}">${esc(n.initials)}</text>${fruit}${tail(-1)}${tail(1)}<path d="${band}" fill="${C.cream}" stroke="${C.dark}" stroke-width="${f(.55 * s)}"/>${text}</g>`;
  };

  // ---------- chão, faixas e moldura
  let meadow = ''; const hill = x => ground + 8 + 6 * Math.sin(x / 90) - 8 * Math.exp(-(((x - W / 2) / 190) ** 2));
  let hillPath = `M${FRAME} ${H - FRAME}`; for (let x = FRAME; x <= W - FRAME; x += 12) hillPath += `L${x} ${f(hill(x))}`; hillPath += `L${W - FRAME} ${H - FRAME}Z`;
  for (let x = FRAME + 10; x < W - FRAME - 8; x += 9 + rnd() * 8) { const y = hill(x) + 6, far = Math.abs(x - W / 2) > 150, big = far && rnd() < .3, h = big ? 22 + rnd() * 22 : 8 + rnd() * 9;
    if (inside(x, y - h, 9)) continue;
    meadow += `<path d="M${f(x)} ${f(y)}q${f(rnd() * 6 - 3)} ${f(-h / 2)} 0 ${f(-h)}" stroke="${C.leaf[2]}" stroke-width="1.1" fill="none"/>`;
    if (big) { meadow += leaf(x, y - h * .35, -.6, .8, C.leaf[1]) + leaf(x, y - h * .5, -2.5, .8, C.leaf[2]) + flower(x, y - h, 7 + rnd() * 4, [C.wine, C.ochre, C.blue][Math.floor(rnd() * 3)], C.gold, 7); }
    else meadow += `<path d="M${f(x)} ${f(y)}q-4 ${f(-h * .4)} -6 ${f(-h * .75)}M${f(x)} ${f(y)}q4 ${f(-h * .4)} 6 ${f(-h * .7)}" stroke="${C.leaf[2]}" stroke-width="1" fill="none"/>`; }
  const known = nodes.filter(n => !n.hidden), count = {};
  for (const n of known) { const w = n.p.n.split(' ').pop().replace(/^d’/, ''); if (n.d >= 1 && w.length > 3) count[w] = (count[w] || 0) + n.w; }
  const main = tree[root].n.split(' ').pop(), years = known.map(n => n.p.an).filter(Boolean);
  const names = Object.keys(count).sort((a, b) => (b === main) - (a === main) || count[b] - count[a]);
  const strip = (y, words) => { const size = 20, wide = t => measure(t, size) + size * .1 * t.length; let line = '', i = 0; const limit = W - 2 * FRAME - 60; while (i < words.length && wide(line + '  ◆  ' + words[i]) < limit) line += (line && '  ◆  ') + words[i++];
    return `<rect x="${FRAME}" y="${y}" width="${W - 2 * FRAME}" height="${BAND}" fill="${C.cream}"/><path d="M${FRAME} ${y + 2.5}H${W - FRAME}M${FRAME} ${y + BAND - 2.5}H${W - FRAME}" stroke="${C.wine}" stroke-width="1.6"/><path d="M${FRAME} ${y}H${W - FRAME}M${FRAME} ${y + BAND}H${W - FRAME}" stroke="${C.dark}" stroke-width="1"/><text x="${W / 2}" y="${y + BAND / 2 + 6.6}" font-size="${size}" fill="${C.ink}" textLength="${limit}" lengthAdjust="spacing" xml:space="preserve">${esc(line).replace(/◆/g, `<tspan fill="${C.wine}" font-size="13">◆</tspan>`)}</text>`; };
  if (!names.length) names.push(main);
  const cycle = n => Array.from({ length: n }, (_, i) => names[i % names.length].toUpperCase());
  const lower = ['ÁRVORE DA FAMÍLIA ' + main.toUpperCase(), `${['', 'UMA', 'DUAS', 'TRÊS', 'QUATRO', 'CINCO', 'SEIS', 'SETE', 'OITO', 'NOVE', 'DEZ', 'ONZE', 'DOZE', 'TREZE', 'CATORZE', 'QUINZE', 'DEZESSEIS'][top.h + 1] || top.h + 1} ${top.h ? 'GERAÇÕES' : 'GERAÇÃO'}`, years.length ? `DESDE ${Math.min(...years)}` : ''].filter(Boolean);
  const vine = (len, n) => { const u = len / n, m = FRAME / 2, a = 11; let d = `M0 ${m}`, o = ''; for (let i = 0; i < n; i++) { const q = i % 2 ? 1 : -1, x = i * u; d += `q${f(u / 2)} ${f(q * a * 2)} ${f(u)} 0`; const c = [C.wine, C.ochre, C.blue][i % 3];
      o += leaf(x, m, .5 * q, 1.5, C.leaf[2]) + leaf(x, m, Math.PI - .5 * q, 1.5, C.leaf[1]) + leaf(x + u / 2, m + q * a, -q * .5, 1.1, C.leaf[0]) + leaf(x + u / 2, m + q * a, Math.PI + q * .5, 1.1, C.leaf[0]) + flower(x + u / 2, m - q * 4, 14, c, C.gold, 8, 0) + `<circle cx="${f(x)}" cy="${f(m + q * 15)}" r="2.6" fill="${C.gold}"/>`; }
    return `<path d="${d}" fill="none" stroke="${C.bark}" stroke-width="2.4"/>${o}`; };
  const tiles = l => Math.round((l / 65 - 1) / 2) * 2 + 1, hz = W - 2 * FRAME, vt = H - 2 * FRAME, corner = [[0, 0], [W - FRAME, 0], [0, H - FRAME], [W - FRAME, H - FRAME]].map(([x, y]) => `<g transform="translate(${x} ${y})"><rect width="${FRAME}" height="${FRAME}" fill="${C.wine}" stroke="${C.gold}" stroke-width="2"/>${[45, 135, 225, 315].map(a => leaf(FRAME / 2, FRAME / 2, a * Math.PI / 180, 2.5, C.leaf[0])).join('')}${flower(FRAME / 2, FRAME / 2, 21, C.cream, C.gold, 8, 0)}${flower(FRAME / 2, FRAME / 2, 12, C.blue, C.gold, 8, 22)}</g>`).join('');
  const frame = `<path fill-rule="evenodd" fill="#33191a" d="M0 0H${W}V${H}H0ZM${FRAME} ${FRAME}V${H - FRAME}H${W - FRAME}V${FRAME}Z"/><g transform="translate(${FRAME} 0)">${vine(hz, tiles(hz))}</g><g transform="translate(${W - FRAME} ${H}) rotate(180)">${vine(hz, tiles(hz))}</g><g transform="translate(0 ${H - FRAME}) rotate(-90)">${vine(vt, tiles(vt))}</g><g transform="translate(${W} ${FRAME}) rotate(90)">${vine(vt, tiles(vt))}</g>${corner}<g fill="none" stroke="${C.gold}"><rect x="3" y="3" width="${W - 6}" height="${H - 6}" stroke-width="2.5"/><rect x="${FRAME}" y="${FRAME}" width="${hz}" height="${vt}" stroke-width="2.5"/><rect x="7" y="7" width="${W - 14}" height="${H - 14}" stroke-width=".8"/></g>`;

  const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${H}" class="tapecaria" role="img" aria-label="Árvore da família ${esc(main)}" font-family="${FONT}" font-variant="small-caps" text-anchor="middle" fill="${C.ink}"><defs><radialGradient id="tp-fundo" cx=".5" cy=".5" r=".65"><stop offset="0" stop-color="${C.lite}"/><stop offset=".6" stop-color="${C.bg}"/><stop offset="1" stop-color="${C.deep}"/></radialGradient><g id="tp-folha"><path d="M0 0C2 -1 2.5 -3.4 4.4 -3.2C5 -4.6 7 -4.4 7.6 -3C9.4 -3.4 10.6 -1.4 13 0C10.6 1.4 9.4 3.4 7.6 3C7 4.4 5 4.6 4.4 3.2C2.5 3.4 2 1 0 0Z"/><path d="M1 0H10.5" stroke="${C.deep}" stroke-width=".5"/></g></defs>
<rect width="${W}" height="${H}" fill="${C.bg}"/><rect width="${W}" height="${H}" fill="url(#tp-fundo)"/><path d="${hillPath}" fill="#46542f"/><path d="${hillPath}" fill="none" stroke="${C.leaf[2]}" stroke-width="1.2"/>
<g stroke="${C.bark}" stroke-linecap="round" fill="none">${twigArt}</g><g fill="${C.dark}" stroke="${C.dark}" stroke-width="2.2" stroke-linejoin="round">${limbs}</g><g fill="${C.bark}">${limbs}</g><path d="${grain}" stroke="${C.shade}" stroke-width=".75" fill="none" stroke-linecap="round"/>
${leaves}${bloomArt}${meadow}${[...nodes].reverse().map(card).join('')}${strip(FRAME, cycle(60))}${strip(H - FRAME - BAND, [...lower, ...lower, ...lower, ...lower])}${frame}</svg>`;
  return { svg, W, H, stats: { pessoas: nodes.length, distintas: new Set(nodes.map(n => n.id)).size, abreviadas: nodes.filter(n => n.hidden).length, sobreposicoes: overlaps, galhos_sob_outra_pessoa: atras, galhos_cruzados: cruzados, menor_letra_mm: +Math.min(...nodes.map(n => n.date ? n.fs * .74 : n.fs)).toFixed(1), nome_mm: +Math.min(...nodes.map(n => n.fs)).toFixed(1) } };
}
