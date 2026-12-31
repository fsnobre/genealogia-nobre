// Transição entre as telas: cada pessoa sai de onde estava e vai para o lugar que ocupa na tela nova.
import { tone } from './util.js';

const TIME = 850;
const still = matchMedia('(prefers-reduced-motion: reduce)');
const paint = new Map();
function colour(id) { // cor forte do ramo, em [r, g, b]
  const t = tone(id);
  if (!paint.has(t)) {
    const v = getComputedStyle(document.documentElement).getPropertyValue(`--f-${t}`).trim();
    paint.set(t, [1, 3, 5].map(i => parseInt(v.slice(i, i + 2), 16)));
  }
  return paint.get(t);
}

// Fotografia da tela atual: id -> [x, y, largura, altura, cor], em coordenadas da janela.
export const shot = view => view?.places ? new Map([...view.places()].map(([id, p]) => [id, [...p, colour(id)]])) : null;

let running = null;
export function fly(main, from, to) {
  running?.();
  if (still.matches || document.hidden) return;
  if (!from?.size || !to?.size) { main.animate([{ opacity: 0 }, { opacity: 1 }], 300); return; } // sem pessoas a mover, só aparece
  const box = main.getBoundingClientRect(), dpr = Math.min(2, devicePixelRatio || 1), c = document.createElement('canvas');
  c.className = 'voo';
  c.width = box.width * dpr; c.height = box.height * dpr;
  Object.assign(c.style, { left: `${main.offsetLeft}px`, top: `${main.offsetTop}px`, width: `${box.width}px`, height: `${box.height}px` });
  main.parentNode.append(c);
  const g = c.getContext('2d'), start = performance.now();
  const all = [...new Set([...from.keys(), ...to.keys()])].map(id => ({ a: from.get(id), b: to.get(id) }));
  const show = main.animate([{ opacity: 0 }, { opacity: 0, offset: 0.55 }, { opacity: 1 }], TIME);
  const end = () => { clearTimeout(timer); cancelAnimationFrame(frame); c.remove(); show.cancel(); running = null; };
  const timer = setTimeout(end, TIME + 80);      // vale mesmo se a aba parar de desenhar
  running = end;
  let frame = requestAnimationFrame(function draw(t) {
    const p = Math.min(1, Math.max(0, (t - start) / TIME)), q = Math.min(1, p / 0.8), e = q < 0.5 ? 4 * q ** 3 : 1 - (2 - 2 * q) ** 3 / 2;
    g.setTransform(dpr, 0, 0, dpr, -box.left * dpr, -box.top * dpr);
    g.clearRect(box.left, box.top, box.width, box.height);
    for (const { a, b } of all) {
      const m = a && b ? a.map((v, i) => i < 4 ? v + (b[i] - v) * e : v.map((w, j) => Math.round(w + (b[4][j] - w) * e))) : a || b;
      g.globalAlpha = (a && b ? 1 : a ? 1 - e : e) * (p > 0.75 ? (1 - p) / 0.25 : 1) * 0.9;
      g.fillStyle = `rgb(${m[4]})`;
      g.beginPath();
      g.roundRect(m[0] - m[2] / 2, m[1] - m[3] / 2, m[2], m[3], Math.min(m[2], m[3], 12) / 2);
      g.fill();
    }
    if (p < 1) frame = requestAnimationFrame(draw);
  });
}
