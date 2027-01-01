// Árvore com pessoas como frutos: um galho e uma cor por ramo, cor mais clara a cada geração. Tudo em vetor, em milímetros.
// Serve a dois sentidos: antepassados de uma pessoa ou descendentes de um casal.
import { living } from './vivos.js';

const FONT = "'Lato','Carlito',sans-serif", SERIF = "'TeX Gyre Pagella','Palatino Linotype',Palatino,serif";
const HUES = ['#17649a', '#b0501f', '#a3196a', '#5a4f94', '#1f7f86', '#a0476c', '#5d7a1f', '#a87710', '#3f5fb0', '#8d3b2f'];

const limit = (y, d) => y && (/^antes/.test(d) ? 'ant. ' : /^depois/.test(d) ? 'dep. ' : '') + y; // como em util.js, que não roda no worker
const years = p => { const n = limit(p.an, p.nasc), o = limit(p.ao, p.obito); return n && o ? `${n}–${o}` : n ? `n. ${n}` : o ? `f. ${o}` : ''; };

export function orchard(tree, base, { depth = 8, hideLiving = true, seed = 1, year = new Date().getFullYear() } = {}) {
  let st = seed * 7919; const rnd = () => { st = (st + 0x6D2B79F5) | 0; let t = Math.imul(st ^ st >>> 15, 1 | st); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
  const f = v => (Math.round(v * 100) / 100).toString(), esc = t => t.replace(/[&<>]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;' }[c]));
  const ctx = new OffscreenCanvas(10, 10).getContext('2d'), wide = {};
  const measure = t => { if (wide[t]) return wide[t]; ctx.font = `600 100px ${FONT}`; return wide[t] = ctx.measureText(t).width / 100; };
  const up = base.length === 1, alive = living(tree, year), shown = new Set(base.filter(Boolean)), clip = (a, x, b) => Math.min(b, Math.max(a, x));

  // ---------- pessoas: quem aparece por dois caminhos fica inteiro no ramo maior e volta como fruto tracejado
  const all = [], next = id => up ? [tree[id].pais?.pai, tree[id].pais?.mae].filter(x => x && tree[x]) : [...new Set(tree[id].unioes.flatMap(([, k]) => k))].filter(x => tree[x]);
  const person = (id, d, dad) => { const p = tree[id], n = { id, p, d, dad, kids: [] }; n.living = alive(id); n.hidden = hideLiving && n.living; n.name = n.hidden ? p.n.split(' ')[0] : p.n; n.when = n.hidden ? '' : years(p); all.push(n); return n; };
  const grow = (ids, d, dad) => { const made = ids.map(id => { const n = person(id, d, dad); n.again = shown.has(id); shown.add(id); return n; }); for (const n of made) { if (n.again) continue; const more = next(n.id); if (d < depth) n.kids = grow(more, d + 1, n); else n.more = more.length > 0; } return made; };
  let feet, limbs;
  if (up) { const root = person(base[0], 0, null), folk = depth ? next(base[0]).map(x => { shown.add(x); return person(x, 1, root); }) : []; feet = [root, ...folk]; limbs = depth > 1 ? folk.flatMap(n => grow(next(n.id), 2, n)) : []; }
  else { feet = base.filter(Boolean).map(x => person(x, 0, null)); const [a, b] = base, one = tree[a || b]; limbs = grow((one.unioes.find(([w]) => (w || null) === (a ? b || null : null))?.[1] || []).filter(x => tree[x]), 1, null); }
  const weigh = n => { n.size = 1 + n.kids.reduce((s, k) => s + weigh(k), 0); return n.size; }; limbs.forEach(weigh);
  const paint = (n, hue, t) => { n.hue = hue; n.t = t; const forks = limbs.length === 1 && !t && n.kids.length > 1; n.kids.forEach((k, i) => paint(k, forks ? HUES[(i + 1) % HUES.length] : hue, t + 1)); }; limbs.forEach((n, i) => paint(n, HUES[i % HUES.length], 0));
  const SPAN = Math.max(4, ...all.map(n => n.t || 0)), blend = (hex, k, to = 255) => '#' + [1, 3, 5].map(i => Math.round(parseInt(hex.slice(i, i + 2), 16) * (1 - k) + to * k).toString(16).padStart(2, '0')).join('');

  // ---------- frutos: o nome escolhe quantas linhas ocupa, no maior corpo que cabe no círculo
  const fit = (n, r) => { const w = n.name.split(' '); let best = null; const m = w.length;
    for (let mask = 0; mask < 1 << m - 1; mask++) { const lines = [w[0]]; for (let i = 1; i < m; i++) mask >> i - 1 & 1 ? lines.push(w[i]) : lines[lines.length - 1] += ' ' + w[i]; if (lines.length > 4 || lines.slice(0, -1).some(l => /(^| )(de|da|do|dos|das|e)$/i.test(l))) continue;
      const rows = lines.map(t => [t, 1]); if (n.when) rows.push([n.when, .8]); const tall = rows.reduce((s, [, k]) => s + k * 1.12, 0); let y = -tall / 2, fs = .4 * r;
      for (const [t, k] of rows) { const y0 = Math.abs(y), y1 = Math.abs(y + k * 1.12), h = Math.max(y0, y1) - .12; fs = Math.min(fs, .88 * r / Math.hypot(measure(t) * k / 2, h)); y += k * 1.12; }
      if (!best || fs > best.fs) best = { fs, rows, tall }; }
    return best; };
  for (const n of all) { n.r = n.dad || !up ? feet.includes(n) ? 46 : n.t === 0 ? 40 : n.t === 1 ? 31 : n.t === 2 ? 28 : 25.5 : 46; n.text = fit(n, n.r); if (!feet.includes(n)) while (n.text.fs < 5.6 && n.r < 34) { n.r += 1; n.text = fit(n, n.r); } }

  // ---------- ramos: o caminho mais cheio passa pelos frutos; os outros filhos pendem dele, logo adiante de quem os liga
  const fruits = all.filter(n => !feet.includes(n)), dots = [...fruits], stems = [], segs = [];
  const bough = (first, from) => { // from: { host, at } no galho de onde sai, ou null no tronco
    const s = { path: [first], from, segs: [] }; stems.push(s);
    let n = first; while (n) {
      const kids = [...n.kids].sort((a, b) => b.size - a.size), heir = kids[0]?.size > 2 || kids.length === 1 ? kids.shift() : null; let end = heir;
      if (!end && kids.length) { end = { tip: true, r: 5, kids: [], size: 1, d: n.d + 1, t: n.t, hue: n.hue, dad: n }; dots.push(end); }
      n.heir = end; n.side = kids; if (end) s.path.push(end); n = heir;
    }
    s.path.forEach((b, i) => { const a = s.path[i - 1], m = a ? a.side.length : 0, g = { a, b, from: i ? null : from, stem: s, i, w: b.size, want: i ? a.r + b.r + 13 + m * 17 : b.r + (from ? 22 : 0), hang: [] }; b.seg = g; segs.push(g); s.segs.push(g); });
    s.path.forEach(a => (a.side || []).sort((x, y) => x.size - y.size).forEach((k, i) => { bough(k, { host: a.heir.seg, at: 0, i, of: a.side.length }); a.heir.seg.hang.push(k.seg); }));
  };
  limbs.forEach(n => bough(n, null));

  // ---------- tela: a área acompanha o número de frutos
  const area = dots.reduce((s, n) => s + (n.r + 9) ** 2 * Math.PI, 0), W = Math.round(Math.max(900, Math.sqrt(area / .27 * 1.5) + 150) / 30) * 30, H = W / 3 * 2, K = Math.max(.62, W / 1500);
  const ground = H - 78 * K, crown = { x: W / 2, y: H - 285 * K }, B = { x0: 26, x1: W - 26, y0: 92 * K, y1: H - 100 * K }, trunk = 46 * K;
  const spots = []; { const hang = up ? feet.slice(1) : feet; hang.forEach((n, i) => { const side = hang.length === 1 ? -1 : i ? 1 : -1; n.x = W / 2 + side * (trunk + 78 * K + 24); n.y = ground - 62 * K; n.side0 = side; }); if (up) { feet[0].x = W / 2; feet[0].y = ground - 74 * K; } feet.forEach(n => spots.push({ x: n.x, y: n.y, r: n.r + 8 }));
    for (let y = crown.y + 24 * K; y < ground; y += trunk) spots.push({ x: W / 2, y, r: trunk + 6 }); }
  const heft = limbs.map(n => (n.size + 3) ** .82), sum = heft.reduce((a, b) => a + b, 0); let acc = 0;
  const RIM = 90 * Math.PI / 180, far = n => (n.seg ? n.seg.want : 0) + Math.max(0, ...n.kids.map(far)), rx = W / 2 - 60, ry = crown.y - B.y0 - 30;
  const lay = (n, a, b, r) => { // setor por peso, raio pelo comprimento acumulado
    const t = (a + b) / 2, c = Math.sin(t), s = -Math.cos(t), k = 1 / (Math.abs(c) ** 2.6 + Math.abs(s) ** 2.6) ** (1 / 2.6), reach = n.seg.want, rest = Math.max(0, ...n.kids.map(far)), q = !n.kids.length && limbs.includes(n) ? (limbs.indexOf(n) % 2 ? .58 : .82) : r + (1 - r) * reach / (reach + rest); // galho de um fruto só não vai até a borda
    n.x = n.ix = crown.x + c * k * rx * Math.max(q, .2); n.y = n.iy = crown.y + s * k * ry * Math.max(q, .2); if (n.heir?.tip) { n.heir.x = n.heir.ix = n.x + c * 40; n.heir.y = n.heir.iy = n.y + s * 40; }
    const w = n.kids.map(x => x.size ** .85), all = w.reduce((x, y) => x + y, 0); let u = a; n.kids.forEach((x, i) => { const v = u + (b - a) * w[i] / all; lay(x, u, v, q); u = v; });
  };
  limbs.forEach((n, i) => { const a = -RIM + 2 * RIM * acc / sum; acc += heft[i]; lay(n, a, -RIM + 2 * RIM * acc / sum, 0); });

  // ---------- acomodação por têmpera: sem frutos sobrepostos, sem ramo atrás de fruto, sem ramos cruzados
  const ends = g => { if (g.a) { g.x0 = g.a.x; g.y0 = g.a.y; } else if (g.from) { const h = g.from.host, l = Math.hypot(h.x1 - h.x0, h.y1 - h.y0) || 1, lo = Math.min(.45, (h.a ? h.a.r + 5 : 6) / l), hi = Math.max(.55, 1 - (h.b.tip ? 3 : h.b.r + 5) / l), q = lo + (hi - lo) * (g.from.i + 1) / (g.from.of + 1); g.x0 = h.x0 + (h.x1 - h.x0) * q; g.y0 = h.y0 + (h.y1 - h.y0) * q; g.q = q; } else { g.x0 = crown.x; g.y0 = crown.y; } g.x1 = g.b.x; g.y1 = g.b.y; };
  const D = dots.length, G = segs.length; dots.forEach((n, i) => { n.i = i; }); segs.forEach((g, i) => { g.n = i; }); const settle = () => { for (const s of stems) for (const g of s.segs) ends(g); }; settle();
  const far2 = (px, py, g) => { const dx = g.x1 - g.x0, dy = g.y1 - g.y0, t = clip(0, ((px - g.x0) * dx + (py - g.y0) * dy) / (dx * dx + dy * dy || 1), 1); return Math.hypot(px - g.x0 - dx * t, py - g.y0 - dy * t); };
  const kin = (g, h) => g.stem === h.stem && Math.abs(g.i - h.i) === 1 || g.from?.host === h || h.from?.host === g || !g.a && !g.from && !h.a && !h.from;
  const side = (ax, ay, bx, by, x, y) => (bx - ax) * (y - ay) - (by - ay) * (x - ax);
  const cut = (g, h) => side(g.x0, g.y0, g.x1, g.y1, h.x0, h.y0) * side(g.x0, g.y0, g.x1, g.y1, h.x1, h.y1) < 0 && side(h.x0, h.y0, h.x1, h.y1, g.x0, g.y0) * side(h.x0, h.y0, h.x1, h.y1, g.x1, g.y1) < 0;
  const apart = g => (g.w > 3 ? 7 : 5), over = (g, n) => { if (n === g.a || n === g.b) return 0; const o = n.r + apart(g) - far2(n.x, n.y, g); return o > 0 ? 5 + o * .5 : 0; };
  const touch2 = (a, b) => { const dx = a.x - b.x, dy = a.y - b.y, r = a.r + b.r + 7; if (dx > r || dx < -r || dy > r || dy < -r) return 0; const o = r - Math.hypot(dx, dy); return o > 0 ? 5 + o * .7 : 0; };
  const shape = g => { const l = Math.hypot(g.x1 - g.x0, g.y1 - g.y0) || 1; let c = l < g.want ? (g.want - l) / 3 : (l - g.want) / (g.a || g.from ? 42 : 120); // comprimento e curva
    const p = g.i ? g.stem.segs[g.i - 1] : g.from?.host; if (p) { const m = Math.hypot(p.x1 - p.x0, p.y1 - p.y0) || 1, cos = ((g.x1 - g.x0) * (p.x1 - p.x0) + (g.y1 - g.y0) * (p.y1 - p.y0)) / l / m; c += g.i ? (1 - cos) * 3 + Math.max(0, .3 - cos) * 9 : Math.max(0, cos - .7) * 8 + Math.max(0, -.2 - cos) * 5; } else c += Math.max(0, g.y1 - crown.y - 60 * K) / 8;
    return c; };
  const place = n => { let c = n.ix == null ? 0 : Math.hypot(n.x - n.ix, n.y - n.iy) / 85; for (const s of spots) { const o = s.r + n.r + 4 - Math.hypot(n.x - s.x, n.y - s.y); if (o > 0) c += 5 + o * .6; } return c; };
  const block = g => { let c = 0; for (const s of spots) { const o = s.r + 3 - far2(s.x, s.y, g); if (o > 0 && (g.a || g.from)) c += 4 + o * .4; } return c; };
  const inN = new Int32Array(D), inG = new Int32Array(G); let mark = 0;
  const local = (M, A) => { let c = 0; mark++; for (const n of M) inN[n.i] = mark; for (const g of A) inG[g.n] = mark;
    for (const g of A) { c += shape(g) + block(g); const x0 = Math.min(g.x0, g.x1), x1 = Math.max(g.x0, g.x1), y0 = Math.min(g.y0, g.y1), y1 = Math.max(g.y0, g.y1);
      for (let i = 0; i < D; i++) { const n = dots[i], r = n.r + 7; if (n.x + r > x0 && n.x - r < x1 && n.y + r > y0 && n.y - r < y1) c += over(g, n); }
      for (let i = 0; i < G; i++) { const h = segs[i]; if (h === g || inG[i] === mark && i < g.n || Math.max(h.x0, h.x1) < x0 || Math.min(h.x0, h.x1) > x1 || Math.max(h.y0, h.y1) < y0 || Math.min(h.y0, h.y1) > y1) continue; if (!kin(g, h) && cut(g, h)) c += 9; } }
    for (const n of M) { c += place(n); for (let i = 0; i < D; i++) { const m = dots[i]; if (m !== n && !(inN[i] === mark && i < n.i)) c += touch2(n, m); } for (let i = 0; i < G; i++) if (inG[i] !== mark) c += over(segs[i], n); }
    return c; };
  const whole = n => [n, ...(n.heir?.tip ? [n.heir] : []), ...n.kids.flatMap(whole)];
  const reached = n => { const set = new Set(), add = g => { if (!g || set.has(g)) return; set.add(g); g.hang.forEach(add); const s = g.stem.segs[g.i + 1]; if (s) set.add(s); }; add(n.seg); if (n.heir) add(n.heir.seg); return [...set]; };
  for (const n of dots) { n.touch = reached(n); n.all = n.tip ? [n] : whole(n); }
  for (const n of dots) n.touchAll = [...new Set(n.all.flatMap(m => m.touch))].sort((a, b) => a.n - b.n);
  for (const n of dots) n.touch.sort((a, b) => a.n - b.n); // hospedeiro sempre antes de quem pende dele
  const keep = n => { n.x = clip(B.x0 + n.r, n.x, B.x1 - n.r); n.y = clip(B.y0 + n.r, n.y, B.y1 - n.r); };
  dots.forEach(keep); settle();
  const nudge = (n, group, reach, heat, turn) => { const M = group ? n.all : [n], A = group ? n.touchAll : n.touch, before = local(M, A), old = M.map(m => [m.x, m.y]), dx = (rnd() - .5) * 2 * reach, dy = (rnd() - .5) * 2 * reach, cx = n.seg.x0, cy = n.seg.y0, c = Math.cos(turn || 0), s = Math.sin(turn || 0);
    for (const m of M) { if (turn) { const x = m.x - cx, y = m.y - cy; m.x = cx + x * c - y * s; m.y = cy + x * s + y * c; } else { m.x += dx; m.y += dy; } keep(m); }
    A.forEach(ends); const gain = local(M, A) - before; if (gain > 0 && rnd() >= Math.exp(-gain / heat)) { M.forEach((m, j) => { [m.x, m.y] = old[j]; }); A.forEach(ends); } };
  const branches = dots.filter(n => n.all.length > 1), steps = Math.round(90000 * clip(.4, D / 60, 3));
  for (let i = 0; D && i < steps; i++) { const t = i / steps, g = branches.length && rnd() < .22, pool = g ? branches : dots, n = pool[Math.floor(rnd() * pool.length)]; nudge(n, g, 6 + 130 * (1 - t) * rnd(), 4 * (1 - t) ** 2 + .02, g && rnd() < .5 ? (rnd() - .5) * 2.4 * (1.05 - t) : 0); }
  const sick = () => { const who = new Set(); let faults = 0, a = 0, b = 0, c = 0; for (const n of dots) for (const m of dots) if (m.i > n.i && touch2(n, m) > 7.5) { a++; who.add(n); who.add(m); } for (const g of segs) { for (const n of dots) if (over(g, n) > 6) { b++; who.add(g.b); who.add(n); if (g.a) who.add(g.a); } for (const h of segs) if (h.n > g.n && !kin(g, h) && cut(g, h)) { c++; for (const x of [g, h]) { who.add(x.b); if (x.a) who.add(x.a); } } if (block(g) > 5.2) { b++; who.add(g.b); } } faults = a + b + c; return { a, b, c, faults, who: [...who] }; };
  let ill = sick(), good = { ill, at: dots.map(n => [n.x, n.y]) };
  for (let round = 0; round < 24 && ill.faults; round++) { for (let i = 0; i < 4000; i++) { const t = i / 4000, n = ill.who[Math.floor(rnd() * ill.who.length)]; nudge(n, rnd() < .4, 5 + 150 * (1 - t) * rnd(), 4 * (1 - t) ** 2 + .02, rnd() < .25 ? (rnd() - .5) * 3 : 0); } ill = sick(); if (ill.faults < good.ill.faults) good = { ill, at: dots.map(n => [n.x, n.y]) }; }
  dots.forEach((n, i) => { [n.x, n.y] = good.at[i]; }); settle(); ill = good.ill;

  // ---------- madeira
  const defs = [], wood = [], mains = [], leaves = []; let serial = 0;
  const spline = pts => { const out = []; for (let i = 0; i < pts.length - 1; i++) { const p0 = pts[i - 1] || pts[i], p1 = pts[i], p2 = pts[i + 1], p3 = pts[i + 2] || p2, l = Math.hypot(p2[0] - p1[0], p2[1] - p1[1]), tan = (a, b) => { const d = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1; return [(b[0] - a[0]) / d * l, (b[1] - a[1]) / d * l]; }, m1 = tan(p0, p2), m2 = tan(p1, p3), N = Math.max(8, Math.round(l / 5)), k1 = p1[2] ?? i, k2 = p2[2] ?? i + 1; for (let j = i ? 1 : 0; j <= N; j++) { const t = j / N, a = 2 * t ** 3 - 3 * t * t + 1, b = t ** 3 - 2 * t * t + t, c = -2 * t ** 3 + 3 * t * t, d = t ** 3 - t * t; out.push([a * p1[0] + b * m1[0] * .8 + c * p2[0] + d * m2[0] * .8, a * p1[1] + b * m1[1] * .8 + c * p2[1] + d * m2[1] * .8, k1 + (k2 - k1) * t]); } } return out; };
  const bend = (g, a, z, knot) => { const l = Math.hypot(z[0] - a[0], z[1] - a[1]); if (l < 100) return []; // trecho longo ganha curva, a maior que não encoste em nada
    const out = z[0] < W / 2 ? 1 : -1, nx = -(z[1] - a[1]) / l * out, ny = (z[0] - a[0]) / l * out;
    for (const k of g.a || g.from ? [.08, -.08, .05, -.05] : [.13, .1, .07, .04, -.05]) { const m = [(a[0] + z[0]) / 2 + nx * l * k, (a[1] + z[1]) / 2 + ny * l * k, knot], parts = [[a, m], [m, z]].map(([p, q]) => ({ x0: p[0], y0: p[1], x1: q[0], y1: q[1] }));
      if (parts.every(p => dots.every(n => n === g.a || n === g.b || far2(n.x, n.y, p) > n.r + 9) && segs.every(h => h === g || kin(g, h) || !cut(p, h)))) return [m]; }
    return []; };
  const normal = (l, i) => { const a = l[Math.max(0, i - 1)], b = l[Math.min(l.length - 1, i + 1)], d = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1; return [-(b[1] - a[1]) / d, (b[0] - a[0]) / d]; };
  const path = (p, close = true) => 'M' + p.map(q => `${f(q[0])} ${f(q[1])}`).join('L') + (close ? 'Z' : '');
  const timber = (line, width, dark, light) => { const id = `pm-m${serial++}`, a = line[0], z = line[line.length - 1], n = line.map((_, i) => normal(line, i)), w = line.map((p, i) => width(i / (line.length - 1), p) / 2), at = k => line.map((p, i) => [p[0] + n[i][0] * w[i] * k, p[1] + n[i][1] * w[i] * k]);
    defs.push(`<linearGradient id="${id}" gradientUnits="userSpaceOnUse" x1="${f(a[0])}" y1="${f(a[1])}" x2="${f(z[0])}" y2="${f(z[1])}"><stop offset="0" stop-color="${dark}"/><stop offset="1" stop-color="${light}"/></linearGradient>`);
    const low = n[Math.floor(n.length / 2)][1] > 0 ? 1 : -1; let out = `<path d="${path([...at(1), ...at(-1).reverse()])}" fill="url(#${id})"/>`;
    if (Math.max(...w) > 2.2) out += `<path d="${path([...at(low), ...at(low * .25).reverse()])}" fill="#3d1a08" opacity=".28"/><path d="${path([...at(-low * .85), ...at(-low * .45).reverse()])}" fill="#ffdca6" opacity=".3"/>`;
    return out; };
  const girth = n => 3 + 3.1 * K * n ** .55;
  const order = stems.filter(s => !s.from).sort((a, b) => Math.atan2(a.segs[0].x1 - crown.x, crown.y + 60 * K - a.segs[0].y1) - Math.atan2(b.segs[0].x1 - crown.x, crown.y + 60 * K - b.segs[0].y1)); // no alto do tronco, lado a lado
  for (const s of stems) { // cada galho é uma curva só, do ponto de saída à ponta
    const g0 = s.segs[0]; let from; if (!s.from) { const o = ((order.indexOf(s) + .5) / order.length * 2 - 1) * trunk * .72; from = [[crown.x + o * .8, ground - 60 * K], [crown.x + o, crown.y + 34 * K]]; }
    else { const host = s.from.host, l = host.stem.line, want = host.i + (host.stem.from ? 0 : 1) + g0.q; from = [l.reduce((b, p) => Math.abs(p[2] - want) < Math.abs(b[2] - want) ? p : b)]; }
    const pts = from.map((p, i) => [p[0], p[1], i]); s.path.forEach((n, i) => { const k = from.length + i, z = [n.x, n.y, k]; pts.push(...bend(s.segs[i], pts[pts.length - 1], z, k - .5), z); });
    s.line = spline(pts); s.w0 = s.from ? Math.min(girth(s.path[0].size) * .9, 1.0 * (s.from.host.stem.w0 || 9)) : Math.max(15 * K, trunk * 1.25 / order.length, girth(s.path[0].size) * 1.75); if (s.path.length === 1 && s.from) s.w0 = Math.min(s.w0, 4.2);
    const w1 = s.path.length === 1 ? 2.2 : 2; (s.from ? wood : mains).push(timber(s.line, (t, p) => (s.w0 + (w1 - s.w0) * t ** (s.from ? .75 : .6)) * (s.from ? 1 : Math.min(1, .04 + p[2] ** 1.5)), s.from ? '#a8541f' : '#9a4a1c', s.from ? '#c98a4b' : '#e3b36d'));
  }

  // ---------- folhas: só onde não encostam em fruto, em ramo ou em outra folha
  const taken = []; const free = (x, y, r) => [...dots, ...spots].every(n => n.tip || Math.hypot(n.x - x, n.y - y) > n.r + r) && taken.every(p => Math.hypot(p[0] - x, p[1] - y) > r * 1.7);
  const leaf = (x, y, a, s, sure) => { const cx = x + Math.cos(a) * 13 * s, cy = y + Math.sin(a) * 13 * s; if (!sure && (!free(cx, cy, 9 * s) || cx < 12 || cx > W - 12 || cy < 12 || segs.some(g => far2(cx, cy, g) < 6.5 * s && far2(x, y, g) > 4))) return false; taken.push([cx, cy]); leaves.push(`<use href="#pm-folha" transform="translate(${f(x)} ${f(y)}) rotate(${f(a * 180 / Math.PI)}) scale(${f(s)})"/>`); return true; };
  for (const s of stems) { let run = 0, side = 1; const big = !s.from || s.path.length > 2; for (let i = 1; i < s.line.length; i++) { const p = s.line[i], q = s.line[i - 1]; run += Math.hypot(p[0] - q[0], p[1] - q[1]); if (run < (big ? 40 : 26) || !s.from && p[2] < 1.1) continue; const [nx, ny] = normal(s.line, i), a = Math.atan2(-nx, ny), size = (big ? 1.05 : .75) + rnd() * .25; side = -side; let done = false; for (const k of [side, -side]) done = leaf(p[0], p[1], a + k * (.75 + rnd() * .3), size) || done; if (done) run = 0; }
    const z = s.path[s.path.length - 1], l = s.line, p = l[l.length - 1], q = l[l.length - 4], a = Math.atan2(p[1] - q[1], p[0] - q[0]); if (z.tip) for (const o of [0, -.8, .8]) leaf(p[0], p[1], a + o, .95 - Math.abs(o) * .2); }
  const calyx = dots.filter(n => !n.tip).map(n => { const l = n.seg.stem.line, on = n.seg.i ? null : l[l.length - 3 > 0 ? Math.max(0, l.findIndex(p => Math.hypot(p[0] - n.x, p[1] - n.y) < n.r)) : 0], a = on ? Math.atan2(on[1] - n.y, on[0] - n.x) : Math.PI / 2, x = n.x + Math.cos(a) * (n.r + .5), y = n.y + Math.sin(a) * (n.r + .5); return [-1, 1].map(k => `<use href="#pm-folha" transform="translate(${f(x)} ${f(y)}) rotate(${f((a + k * 1.75) * 180 / Math.PI)}) scale(.62)"/>`).join(''); }).join('');

  const twigsArt = wood.reverse().join(''), limbArt = mains.reverse().join('');
  // ---------- frutos desenhados
  let least = 99, names = 99; const lum = hex => [1, 3, 5].map(i => parseInt(hex.slice(i, i + 2), 16) / 255).map(v => v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4).reduce((s, v, i) => s + v * [.2126, .7152, .0722][i], 0);
  const fruit = n => { const foot = feet.includes(n), col = foot ? '#fdb57c' : blend(n.hue, .66 * n.t / SPAN), ink = 1.05 / (lum(col) + .05) > (lum(col) + .05) / .06 ? '#fff' : '#1c1a17', { fs, rows, tall } = n.text; let y = -tall / 2 * fs;
    const text = rows.map(([t, k]) => { const s = fs * k; y += s * .92; const out = `<text y="${f(y)}" font-size="${f(s)}">${esc(t)}</text>`; y += s * .2; least = Math.min(least, s); if (k === 1) names = Math.min(names, s); return out; }).join('');
    const seedling = n.more ? `<circle cx="${f(n.r * .72)}" cy="${f(-n.r * .72)}" r="4.6" fill="#f2c230" stroke="#fff" stroke-width="1.2"/>` : '';
    return `<g transform="translate(${f(n.x)} ${f(n.y)})" fill="${ink}"><circle r="${f(n.r)}" fill="${col}"${n.again ? ` stroke="${blend(n.hue, .1)}" stroke-width="1.6" stroke-dasharray="4 3"` : ''}/><circle r="${f(n.r)}" fill="url(#pm-luz)"/>${text}${seedling}</g>`; };

  // ---------- tronco, raízes e paisagem
  const cx = W / 2, T = trunk, top = crown.y + 24 * K, bark = `M${f(cx - T * .72)} ${f(top)}C${f(cx - T * .8)} ${f(top + (ground - top) * .5)} ${f(cx - T * .8)} ${f(ground - 40 * K)} ${f(cx - T * 1.9)} ${f(ground + 4 * K)}C${f(cx - T * 1.2)} ${f(ground + 5 * K)} ${f(cx - T * .9)} ${f(ground + 2 * K)} ${f(cx - T * .5)} ${f(ground + 12 * K)}C${f(cx - T * .2)} ${f(ground + 3 * K)} ${f(cx + T * .3)} ${f(ground + 3 * K)} ${f(cx + T * .55)} ${f(ground + 13 * K)}C${f(cx + T * .9)} ${f(ground + 2 * K)} ${f(cx + T * 1.3)} ${f(ground + 6 * K)} ${f(cx + T * 2)} ${f(ground + 4 * K)}C${f(cx + T * .8)} ${f(ground - 40 * K)} ${f(cx + T * .8)} ${f(top + (ground - top) * .5)} ${f(cx + T * .72)} ${f(top)}Q${f(cx)} ${f(top + T * .3)} ${f(cx - T * .72)} ${f(top)}Z`;
  const root = (dx, dy, w) => timber(spline([[cx + dx * .16, ground - 34 * K], [cx + dx * .45, ground - 4 * K], [cx + dx, ground + dy]]), t => w * (1 - t) ** .8 + 1, '#7c3410', '#5c260b');
  const roots = [[-190, 9, 30], [-130, 17, 26], [135, 18, 26], [195, 8, 30], [-60, 20, 22], [66, 21, 22]].map(([a, b, c]) => root(a * K, b * K, c * K)).join('');
  let veins = ''; for (let i = 0; i < 15; i++) { const o = (i + .5) / 15 * 2 - 1, y0 = top + (10 + rnd() * 60) * K, y1 = ground - rnd() * 30 * K, sway = (rnd() - .5) * 12 * K; veins += `M${f(cx + o * T * .66)} ${f(y0)}C${f(cx + o * T * .7 + sway)} ${f(y0 + (y1 - y0) * .35)} ${f(cx + o * T * .62 - sway)} ${f(y0 + (y1 - y0) * .7)} ${f(cx + o * T * (.8 + Math.abs(o) * .25))} ${f(y1)}`; }
  const hang = feet.filter(n => n.side0).map(n => { const a = [cx + n.side0 * T * .66, top + 44 * K], z = [n.x, n.y - n.r]; return timber(spline([a, [(a[0] + z[0] * 2) / 3, Math.min(a[1] + 8 * K, z[1] - 14)], z]), t => 7 - 4 * t, '#7c3410', '#c98a4b') + [-1, 1].map(k => `<use href="#pm-folha" transform="translate(${f(z[0])} ${f(z[1] + 1)}) rotate(${k < 0 ? 165 : 15}) scale(1.1)"/>`).join(''); }).join('');
  const hill = (y, amp, col, ph) => { const p = []; for (let i = 0; i <= 60; i++) p.push([W * i / 60, y + Math.sin(i / 60 * 5 + ph) * amp + Math.sin(i / 60 * 11 + ph * 2) * amp * .3]); return `<path d="${path([...p, [W, H], [0, H]])}" fill="${col}"/>`; };
  const blades = (n, y, h, cols) => cols.map((c, j) => { let d = ''; for (let i = 0; i < n; i++) { const u = rnd(), x = u * W, edge = Math.abs(u - .5) * 2, t = h * (.45 + rnd() * .75) * (.55 + edge ** 3 * 1.5), b = (rnd() - .5) * 12 * K, yy = y + rnd() * 16 * K - edge ** 4 * 14 * K; d += `M${f(x - 2.4 * K)} ${f(yy)}Q${f(x)} ${f(yy - t * .6)} ${f(x + b)} ${f(yy - t)}Q${f(x + 2 * K)} ${f(yy - t * .5)} ${f(x + 2.6 * K)} ${f(yy)}Z`; } return `<path d="${d}" fill="${c}"/>`; }).join('');
  const label = n => n.name, title = up ? `Antepassados de ${label(feet[0])}` : `Família de ${feet.map(label).join(' e ')}`; ctx.font = `100px ${SERIF}`; const ts = Math.min(50 * K, W * .8 / (ctx.measureText(title).width / 100 * 1.06));
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" class="pomar" viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(title).replace(/"/g, '')}"><defs>`
    + `<linearGradient id="pm-ceu" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#d3edf9"/><stop offset=".55" stop-color="#eef7fb"/><stop offset="1" stop-color="#dfe5f0"/></linearGradient><linearGradient id="pm-tronco"><stop offset="0" stop-color="#5c260b"/><stop offset=".3" stop-color="#9a4a1c"/><stop offset=".55" stop-color="#b9642c"/><stop offset="1" stop-color="#5f280c"/></linearGradient><radialGradient id="pm-luz" cx=".36" cy=".28" r=".8"><stop offset="0" stop-color="#fff" stop-opacity=".22"/><stop offset=".55" stop-color="#fff" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".1"/></radialGradient>`
    + `<g id="pm-folha"><path d="M0 0C3 -8 14 -12 26 -3C20 7 8 8 0 0Z" fill="#23a94b"/><path d="M0 0C8 -2 17 -4 26 -3C20 7 8 8 0 0Z" fill="#128138"/></g>${defs.join('')}</defs>`
    + `<rect width="${W}" height="${H}" fill="url(#pm-ceu)"/>${hill(H * .46, 26 * K, '#e9eef5', .6)}${hill(H * .62, 24 * K, '#dde3ee', 2.4)}${hill(H * .77, 16 * K, '#d3dbe9', 4)}${hill(ground - 8 * K, 9 * K, '#9ed06b', 1)}${hill(ground + 10 * K, 7 * K, '#86c44c', 3.2)}`
    + `<text x="${W / 2}" y="${f(62 * K)}" text-anchor="middle" font-family="${SERIF}" font-weight="700" font-size="${f(ts)}" fill="#1c1a17">${esc(title)}</text>`
    + `<ellipse cx="${cx}" cy="${f(ground + 12 * K)}" rx="${f(T * 4.6)}" ry="${f(11 * K)}" fill="#2f7a2c" opacity=".45"/>${twigsArt}${roots}<path d="${bark}" fill="url(#pm-tronco)"/>${limbArt}<path d="${veins}" fill="none" stroke="#3d1a08" stroke-opacity=".5" stroke-width="${f(1.5 * K)}" stroke-linecap="round"/>${leaves.join('')}${calyx}${hang}`
    + `<g font-family="${FONT}" font-weight="600" text-anchor="middle">${all.map(fruit).join('')}</g>${blades(Math.round(W / 4), H + 2, 46 * K, ['#0d8a43', '#0a7438', '#1a9c4e'])}</svg>`;
  return { svg, W, H, stats: { pessoas: all.length, distintas: new Set(all.map(n => n.id)).size, abreviadas: all.filter(n => n.hidden).length, repetidas: all.filter(n => n.again).length, continuam: all.filter(n => n.more).length, sobreposicoes: ill.a, galhos_sob_outra_pessoa: ill.b, galhos_cruzados: ill.c, menor_letra_mm: least, nome_mm: names } };
}
