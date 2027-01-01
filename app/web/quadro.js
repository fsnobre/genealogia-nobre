// Quadros de parede (Tapeçaria e Pomar): cálculo em segundo plano, tamanho do papel, impressão e SVG.
import { db, h } from './util.js';

const SIZES = { a3: ['A3', 420, 297], a2: ['A2', 594, 420], a1: ['A1', 841, 594], a0: ['A0', 1189, 841], '150': ['1,5 × 1 m', 1500, 1000], '200': ['2 × 1,33 m', 2000, 1333], '300': ['3 × 2 m', 3000, 2000] };
const size = new CSSStyleSheet(); document.adoptedStyleSheets = [...document.adoptedStyleSheets, size];
let running = []; const done = new Map(), stop = () => { running.forEach(w => w.terminate()); running = []; };
addEventListener('hashchange', () => { if (!/^#\/(tapecaria|pomar)/.test(location.hash)) { size.replaceSync(''); stop(); } });

const SEEDS = [2, 3, 5, 4]; // partidas testadas em paralelo
const faults = s => s.sobreposicoes * 3 + s.galhos_sob_outra_pessoa + s.galhos_cruzados;
function draw(kind, root, options) { // várias partidas ao mesmo tempo; fica a primeira sem falhas ou, no fim, a melhor
  const k = JSON.stringify([kind, root, options]);
  stop();
  if (done.has(k)) return Promise.resolve(done.get(k));
  const seeds = SEEDS.slice(0, Math.max(1, Math.min(4, (navigator.hardwareConcurrency || 2) - 1)));
  return new Promise((ok, no) => {
    let best = null, left = seeds.length;
    const end = () => { stop(); if (best) { done.set(k, best); ok(best); } else no(new Error('o desenho não pôde ser calculado')); };
    running = seeds.map(seed => {
      const w = new Worker(new URL(`${kind}-worker.js`, import.meta.url), { type: 'module' });
      w.onmessage = ({ data }) => { left--; if (!best || faults(data.stats) < faults(best.stats)) best = data; if (!left || !faults(best.stats)) end(); };
      w.onerror = () => { if (!--left) end(); };
      w.postMessage({ tree: db.tree, root, options: { ...options, seed } });
      return w;
    });
  });
}
const FONTS = { tapecaria: [['TeX Gyre Pagella', 'texgyrepagella-regular.otf'], ['TeX Gyre Chorus', 'texgyrechorus-mediumitalic.otf']], pomar: [['Lato', 'lato-semibold.ttf', 600], ['TeX Gyre Pagella', 'texgyrepagella-bold.otf', 700]] };
async function download(kind, art, name) { // leva as fontes dentro do arquivo
  const face = async (n, f, w = 400) => { const b = new Uint8Array(await (await fetch(`fontes/${f}`)).arrayBuffer()); let t = ''; for (let i = 0; i < b.length; i += 8192) t += String.fromCharCode(...b.subarray(i, i + 8192)); return `@font-face{font-family:'${n}';font-weight:${w};src:url(data:font/${f.slice(-3)};base64,${btoa(t)})}`; };
  const css = (await Promise.all(FONTS[kind].map(x => face(...x)))).join('');
  const url = URL.createObjectURL(new Blob([art.svg.replace('<defs>', `<defs><style>${css}</style>`).replace('<svg ', `<svg width="${art.W}mm" height="${art.H}mm" `)], { type: 'image/svg+xml' }));
  h('a', { href: url, download: `${name}.svg` }).click();
  setTimeout(() => URL.revokeObjectURL(url), 5000);
}

export const picker = (go, text, name, options, value) => h('label', {}, text, h('select', { onchange: e => go(name, e.target.value) }, options.map(([v, x]) => h('option', { value: v, selected: String(v) === String(value) }, x))));

// Monta a página inteira: título, controles da vista, papel, botões, nota e desenho.
export async function board(main, { kind, title, controls, query, go, current, root, options, wait, live, describe, name }) {
  const paper = SIZES[query.get('papel')] ? query.get('papel') : '150', [label, w, t] = SIZES[paper];
  const print = h('button', { type: 'button', class: 'forte', disabled: true, onclick: () => window.print() }, 'Imprimir ou salvar PDF'), save = h('button', { type: 'button', disabled: true }, 'Baixar SVG'), note = h('p', { class: 'nota', role: 'status' }, `Desenhando a árvore. Leva ${wait}…`), stage = h('div', { class: 'tapete' });
  size.replaceSync('');
  main.replaceChildren(h('div', { class: 'preparo' }, h('h1', {}, title), h('div', { class: 'filtros' }, controls, picker(go, 'Papel', 'papel', Object.entries(SIZES).map(([k, [x]]) => [k, x]), paper), print, save), note), stage);
  let art;
  try { art = await draw(kind, root, options); } catch (e) { if (current()) note.textContent = `Não foi possível desenhar: ${e.message}.`; return; }
  if (!current()) return;
  const k = Math.min(w / art.W, t / art.H), mm = v => (v * k).toLocaleString('pt-BR', { maximumFractionDigits: 1 });
  stage.innerHTML = art.svg;
  stage.title = 'Clique para aproximar ou afastar';
  stage.onclick = e => { // aproxima no ponto clicado
    const b = stage.getBoundingClientRect(), x = (e.clientX - b.left + stage.scrollLeft) / stage.scrollWidth, y = (e.clientY - b.top + stage.scrollTop) / stage.scrollHeight;
    stage.classList.toggle('perto');
    stage.scrollLeft = x * stage.scrollWidth - stage.clientWidth / 2; stage.scrollTop = y * stage.scrollHeight - stage.clientHeight / 2;
  };
  note.textContent = `${describe(art.stats)} Em ${label}, a menor letra tem ${mm(art.stats.menor_letra_mm)} mm. ${live ? 'Este desenho tem dados de pessoas vivas: não o envie para fora da família.' : art.stats.abreviadas ? `${art.stats.abreviadas} possivelmente vivas, só com o primeiro nome.` : ''}${faults(art.stats) ? ' Há galhos que se cruzam neste desenho.' : ''} Clique no desenho para aproximar.`;
  size.replaceSync(`@page { size: ${w}mm ${t}mm; margin: 0; } @media print { .tapete { width: ${w}mm !important; height: ${t - .4}mm !important; } }`);
  print.disabled = save.disabled = false;
  save.onclick = () => download(kind, art, name);
}
