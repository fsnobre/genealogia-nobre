// Régua de anos: quem vivia em cada ano. Vivo «por estimativa» é quem não tem documento antes e depois daquele ano.
import { db, h, s, tone } from './util.js';
import { spans, interval } from './vidas.js';

export const SPAN = 10; // no mapa, a régua mostra os acontecimentos de 10 anos antes a 10 depois
export const middle = q => { const a = +q.get('de'), b = +q.get('ate'); return a && b - a === 2 * SPAN ? a + SPAN : null; };

const at = (v, y) => !v || y < v.de || y > v.ate ? 'apagado' : v.a != null && y >= v.a && y <= v.b ? '' : 'talvez';
const TONES = ['tronco', 'r0', 'r1', 'r2', 'r3'];

// `change(ano, solto)` recebe null quando a régua é desligada. `say` troca o texto (usado no mapa).
export function ruler(root, limit, change, say) {
  const { rows, years, now } = spans(root, limit), life = new Map();
  for (const n of rows) if (!life.has(n.id)) life.set(n.id, n.v);
  const lives = [...life].filter(([id]) => id !== root);
  const y0 = Math.floor(Math.min(now - 50, ...rows.map(n => n.v.de)) / 10) * 10;
  const of = id => {
    if (!life.has(id)) { // irmãos, cônjuges e filhos da árvore
      const born = db.tree[id].unioes.flatMap(([, k]) => k).map(k => db.tree[k].an).filter(Boolean);
      life.set(id, interval(db.tree[id], years.get(id) || [], born.length ? Math.min(...born) : null, now));
    }
    return life.get(id);
  };

  // Faixas empilhadas: antepassados vivos em cada ano, por ramo.
  const steps = [], base = [];
  for (let y = y0; y < now; y += 4) steps.push(y);
  steps.push(now);
  const count = TONES.map(t => { const of = lives.filter(([id]) => tone(id) === t); return steps.map(y => of.filter(([, v]) => at(v, y) !== 'apagado').length); });
  const most = Math.max(1, ...steps.map((_, i) => count.reduce((n, c) => n + c[i], 0))), X = y => ((y - y0) / (now - y0) * 1000).toFixed(1), Y = n => (40 - n / most * 38).toFixed(1);
  steps.forEach((_, i) => { base[i] = 0; });
  const areas = count.map((c, t) => {
    const low = steps.map((y, i) => `${X(y)} ${Y(base[i])}`).reverse(), high = steps.map((y, i) => `${X(y)} ${Y(base[i] += c[i])}`);
    return s('path', { class: `faixa ${TONES[t]}`, d: `M${high.join('L')}L${low.join('L')}Z` });
  });
  const marks = h('div', { class: 'anos-regua', 'aria-hidden': 'true' });
  const every = now - y0 > 260 ? 100 : 50;
  for (let y = Math.ceil(y0 / every) * every; y < now - every / 4; y += every) { const m = h('span', {}, y); m.style.left = `${X(y) / 10}%`; marks.append(m); }

  const input = h('input', { type: 'range', min: y0, max: now, step: 1, value: now, 'aria-label': 'Ano' });
  const text = h('p', { class: 'leitura' }), off = h('button', { type: 'button', onclick: () => { change(null, true); input.focus(); } }, 'Todos os anos');
  input.addEventListener('input', () => change(+input.value, false));
  input.addEventListener('change', () => change(+input.value, true));
  const el = h('div', { class: 'regua', role: 'group', 'aria-label': 'Régua de anos' }, h('div', { class: 'linha' }, text, off),
    h('div', { class: 'trilho' }, h('div', { class: 'fundo' }, s('svg', { viewBox: '0 0 1000 40', preserveAspectRatio: 'none', 'aria-hidden': 'true' }, areas), marks), input));

  const tell = y => {
    if (say) return say(y);
    if (y == null) return ['Arraste para ver quem vivia em cada ano'];
    const all = lives.map(([, v]) => at(v, y)).filter(x => x !== 'apagado'), guess = all.filter(Boolean).length;
    return [h('b', {}, y), ` · ${all.length} de ${lives.length} vivos` + (guess ? `, ${guess} por estimativa` : '')];
  };
  return {
    el,
    clear: () => change(null, true),
    show(y) {
      input.value = y ?? now;
      el.classList.toggle('ligada', y != null);
      off.disabled = y == null;
      text.replaceChildren(...tell(y));
      input.setAttribute('aria-valuetext', text.textContent);
    },
    mark(main, y) {
      main.classList.toggle('por-ano', y != null);
      for (const e of main.querySelectorAll('.no[data-id], .vida-l, .lista li')) {
        const id = e.dataset.id ?? e.firstChild.dataset.id, c = y == null ? '' : id ? at(of(id), y) : 'apagado';
        e.classList.toggle('apagado', c === 'apagado');
        e.classList.toggle('talvez', c === 'talvez');
      }
    },
  };
}
