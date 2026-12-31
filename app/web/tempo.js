// Linha do tempo: acontecimentos em ordem, por década.
import { h } from './util.js';
import { ready, pick, form, list, plural } from './eventos.js';

export async function timeline(main, q, onquery, top) {
  await ready();
  const bars = h('div', { class: 'decadas', role: 'group', 'aria-label': 'Acontecimentos por década' }), ages = h('div', { class: 'seculos', 'aria-hidden': 'true' });
  const status = h('p', { class: 'contagem', role: 'status' }), out = h('div');
  let columns = [];                                         // [barra, acontecimentos] de cada década
  const f = form(q, { kinds: true }, now => {
    onquery(now);
    const found = pick(now), dated = found.filter(e => e.a), loose = found.filter(e => !e.a), by = new Map();
    for (const e of dated) { const d = Math.floor(e.a / 10) * 10; by.has(d) ? by.get(d).push(e) : by.set(d, [e]); }
    status.textContent = plural(found.length) + (loose.length ? `, ${loose.length} sem data no fim da lista` : '');
    const keys = [...by.keys()], most = Math.max(...[...by.values()].map(x => x.length)), all = [];
    if (keys.length) for (let d = keys[0]; d <= keys.at(-1); d += 10) all.push(d);
    bars.hidden = ages.hidden = all.length < 2;
    const place = new Map();
    bars.replaceChildren(...all.map(d => {
      const n = by.get(d)?.length || 0, bar = h('i');
      bar.style.height = `${n ? Math.max(4, n / most * 100) : 0}%`;
      return h('button', { type: 'button', disabled: !n, title: `${d}–${d + 9}: ${n}`, 'aria-label': `Década de ${d}: ${plural(n)}`, onclick: () => place.get(d).scrollIntoView() }, bar);
    }));
    columns = all.map((d, i) => [bars.children[i].firstChild, by.get(d) || []]);
    const century = new Map();
    for (const d of all) { const c = Math.floor(d / 100) * 100; century.has(c) ? century.get(c).n++ : century.set(c, { d, n: 1 }); }
    ages.replaceChildren(...[...century.values()].map(({ d, n }) => { const x = h('span', {}, n > 3 ? d : ''); x.style.flex = n; return x; }));
    out.replaceChildren(...[...by].map(([d, events]) => { const x = h('section', { class: 'decada' }, h('h2', {}, `${d}–${d + 9}`), list(events)); place.set(d, x); return x; }),
      ...(loose.length ? [h('section', { class: 'decada' }, h('h2', {}, 'Sem data'), list(loose))] : []),
      ...(found.length ? [] : [h('p', { class: 'empty' }, 'Nenhum acontecimento com esses filtros.')]));
  });
  main.replaceChildren(h('h1', { class: 'oculto' }, 'Linha do tempo'), top, f.el, status, bars, ages, out);
  f.read();
  return {
    show() {},
    places() { // cada pessoa é um bloco na barra da década do seu primeiro acontecimento datado
      const seen = new Set(), to = new Map(), view = main.getBoundingClientRect(), chart = bars.getBoundingClientRect();
      if (chart.height && chart.bottom > view.top) {
        for (const [bar, events] of columns) {
          const who = [...new Set(events.flatMap(e => e.p.filter(([, role]) => !role).map(([i]) => i)))].filter(i => !seen.has(i)), b = bar.getBoundingClientRect(), tall = b.height / who.length;
          who.forEach((i, n) => { seen.add(i); to.set(i, [b.left + b.width / 2, b.bottom - (n + 0.5) * tall, b.width, Math.max(1.5, tall - 0.5)]); });
        }
        return to;
      }
      for (const li of out.querySelectorAll('.eventos li')) { // lista rolada: sai das linhas à vista
        const b = li.getBoundingClientRect();
        if (b.bottom < view.top) continue;
        if (b.top > view.bottom) break;
        for (const a of li.querySelectorAll('a[href^="#/p/"]')) {
          const id = a.hash.slice(4);
          if (!to.has(id)) to.set(id, [b.left + 3, b.top + b.height / 2, 6, b.height]);
        }
      }
      return to;
    },
  };
}
