// Painel de pesquisa: próximos passos, lugares a conferir, pontas, elos, conclusões, cobertura dos livros, padrinhos e alertas.
import { h, s, load, person, search, has } from './util.js';
import { md, line } from './texto.js';
import { next, unplaced } from './proximos.js';

const TABS = { proximos: 'Próximos passos', lugares: 'Lugares a conferir', pontas: 'Pontas', elos: 'Elos frágeis', conclusoes: 'Conclusões', cobertura: 'Cobertura', padrinhos: 'Padrinhos', alertas: 'Alertas' };
const missing = what => h('p', { class: 'empty' }, `${what} não foi lida nesta versão do site.`);

function ends(d) {
  const box = h('div'), status = h('p', { class: 'nota', role: 'status' }), lines = [...new Set(d.pontas.map(e => e.linha))];
  let words = [], only_line = '', only = '';
  const draw = () => {
    const on = d.pontas.filter(e => (!only_line || e.linha === only_line) && has(words, Object.values(e).join(' ')) && (!only || (only === 'contestada' ? e.contestada : !e.validada && !e.contestada)));
    status.textContent = `${on.length} de ${d.pontas.length} pontas abertas.`;
    box.replaceChildren(...lines.filter(l => on.some(e => e.linha === l)).map(l => h('section', {}, h('h2', {}, l), on.filter(e => e.linha === l).map(e => h('details', { class: 'ficha' },
      h('summary', {}, h('b', {}, e.rotulo), h('small', {}, ` ${e.grau}`), e.contestada ? h('span', { class: 'selo ruim', title: 'Um agente releu o original e discordou; ainda sem solução' }, 'contestada') : e.validada ? h('span', { class: 'selo bom', title: 'Outro agente releu o original e confirmou' }, 'validada') : ''),
      h('p', {}, line(e.sabe)), h('p', {}, h('b', {}, 'Próximo passo. '), line(e.proximo)), h('p', { class: 'nota' }, line(e.validacao), ` Revisto em ${e.revisto}.`),
      h('p', {}, 'De ', line(e.de)))))));
  };
  const pick = (label, options, set) => h('label', {}, label, h('select', { onchange: e => { set(e.target.value); draw(); } }, options.map(([v, t]) => h('option', { value: v }, t))));
  draw();
  return [h('div', { class: 'filtros' }, search('Procurar nas pontas', w => { words = w; draw(); }), pick('Linha', [['', 'Todas'], ...lines.map(l => [l, l])], v => { only_line = v; }),
      pick('Situação', [['', 'Todas'], ['falta', 'Sem segunda leitura'], ['contestada', 'Contestadas']], v => { only = v; })), status, box];
}

const weak = d => [h('p', { class: 'nota' }, `${d.elos.length} ligações com identidade inferida, fontes divergentes ou fonte única.`),
  d.elos.map(e => {
    const near = (d.conclusoes || []).filter(c => c.ids.some(i => e.ids.includes(i)));
    return h('details', { class: 'ficha' }, h('summary', {}, line(e.elo)), h('p', {}, line(e.problema)), h('p', {}, h('b', {}, 'O que resolveria. '), line(e.resolve)),
      near.length > 0 && h('p', {}, 'Conclusão escrita: ', near.map((c, i) => [i ? '; ' : '', h('a', { href: `#/pesquisa/conclusoes/${encodeURIComponent(c.id)}` }, c.titulo)])));
  })];

const conclusions = (d, open) => !d.conclusoes ? missing('A pasta de conclusões') : d.conclusoes.map(c => h('details', { class: 'ficha', open: c.id === open, id: c.id === open ? 'aberta' : null },
  h('summary', {}, h('b', {}, c.titulo), h('span', { class: `selo ${c.certeza === 'provada' ? 'bom' : ''}` }, c.certeza)), md(c.texto)));

// -- cobertura: uma faixa de anos por série de cada paróquia
const FROM = 1550, TO = 1980, X = y => (y - FROM) / (TO - FROM) * 1000;
export function strips(cover, codes) {
  const row = (code, kind) => {
    const own = cover.linhas.filter(r => r.paroquia === code && r.tipo === kind), dated = own.filter(r => r.de);
    if (!own.length) return null;
    const bar = r => s('rect', { x: X(Math.max(FROM, r.de)), width: Math.max(3, X(Math.min(TO, r.ate + 1)) - X(Math.max(FROM, r.de))), y: 2, height: 14, class: r.tudo ? 'inteiro' : 'parte' }, s('title', {}, `${r.oque}: ${r.registro}`));
    return h('details', { class: 'serie' }, h('summary', {}, h('span', {}, kind), s('svg', { viewBox: '0 0 1000 18', preserveAspectRatio: 'none', role: 'img', 'aria-label': dated.map(r => `${r.de}–${r.ate}${r.tudo ? '' : ' em parte'}`).join('; ') || 'sem anos no registro' },
      [1600, 1700, 1800, 1900].map(y => s('line', { x1: X(y), x2: X(y), y1: 0, y2: 18 })), dated.sort((a, b) => a.tudo - b.tudo).map(bar))),
      h('ul', { class: 'linhas' }, own.sort((a, b) => (a.de || 0) - (b.de || 0)).map(r => h('li', {}, h('b', {}, r.oque), h('small', {}, ` ${[r.arquivo, r.cota].filter(Boolean).join(', ')}`), h('p', {}, line(r.registro))))));
  };
  return h('div', { class: 'cobertura' }, h('div', { class: 'escala-anos', 'aria-hidden': 'true' }, h('span', {}), h('div', {}, [1600, 1700, 1800, 1900].map(y => { const e = h('span', {}, y); e.style.left = `${X(y) / 10}%`; return e; }))),
    codes.map(c => h('section', {}, h('h3', {}, cover.paroquias[c], ), ['Nascimentos', 'Batismos', 'Casamentos', 'Óbitos', 'Outros'].map(k => row(c, k)))));
}
function coverage(d) {
  const c = d.cobertura;
  if (!c) return missing('A cobertura dos livros');
  const box = h('div'), codes = Object.keys(c.paroquias).filter(k => c.linhas.some(r => r.paroquia === k)).sort((a, b) => c.paroquias[a].localeCompare(c.paroquias[b], 'pt'));
  const draw = words => box.replaceChildren(strips(c, codes.filter(k => has(words, `${c.paroquias[k]} ${k}`))));
  draw([]);
  return [h('p', {}, `${c.linhas.length} buscas em livros e coleções, de ${codes.length} lugares.`),
    h('p', { class: 'nota' }, 'Faixa cheia: todas as páginas do período foram lidas. Faixa clara: só parte. Não achar num livro não prova que o fato não ocorreu.'),
    h('div', { class: 'filtros' }, search('Procurar lugar', draw)), box];
}

function godparents(d) {
  const w = d.padrinhos;
  if (!w) return missing('A tabela de padrinhos');
  const acts = new Map(), names = new Map();
  for (const r of w.linhas) { acts.has(r.ato) ? acts.get(r.ato).push(r) : acts.set(r.ato, [r]); if (r.tipo !== 'outro') names.has(r.chave) ? names.get(r.chave).push(r) : names.set(r.chave, [r]); }
  const again = [...names.values()].filter(l => new Set(l.map(r => r.ato)).size > 1).sort((a, b) => b.length - a.length);
  const act = r => h('li', {}, h('b', {}, r.nome), h('span', {}, `, ${r.papel}`), h('small', {}, ` ${[r.evento, r.data, r.lugar].filter(Boolean).join(' · ')}`), r.parentesco && h('p', {}, line(r.parentesco)),
    h('p', { class: 'nota' }, [r.cota, r.nota.replace('/findings', '')].filter(Boolean).join(' · ')),
    acts.get(r.ato).length > 1 && h('p', { class: 'nota' }, 'No mesmo assento: ', acts.get(r.ato).filter(o => o !== r).map(o => `${o.nome} (${o.papel})`).join('; ')));
  const box = h('div'), draw = words => box.replaceChildren(...(words.length
    ? [h('ul', { class: 'linhas' }, w.linhas.filter(r => has(words, `${r.nome} ${r.chave} ${r.evento || ''} ${r.lugar || ''} ${r.parentesco || ''}`)).map(act))]
    : [h('h2', {}, 'Nomes que se repetem'), ...again.map(l => h('details', { class: 'ficha' }, h('summary', {}, h('b', {}, l[0].nome), h('small', {}, ` ${l.length} vezes`)), h('ul', { class: 'linhas' }, l.map(act))))]));
  draw([]);
  return [h('p', {}, `${w.linhas.length} ocorrências em ${acts.size} assentos, das tabelas das notas de pesquisa.`),
    h('p', { class: 'nota' }, 'Os nomes são agrupados por grafia aproximada. Nome igual não prova que é a mesma pessoa: recorrência é indício. Assentos citados em duas notas aparecem duas vezes.'),
    h('div', { class: 'filtros' }, search('Procurar nome, evento ou lugar', draw)), box];
}

const WHAT = { 'impossível': 'Impossível', 'improvável': 'Improvável', conferir: 'Conferir' };
const alerts = d => [h('p', { class: 'nota' }, 'Verificações automáticas sobre a árvore. Datas aproximadas só geram alerta quando falham em todo o intervalo possível. Nada é corrigido sozinho.'),
  d.alertas.length ? Object.entries(WHAT).map(([k, t]) => { const l = d.alertas.filter(a => a.nivel === k); return l.length > 0 && h('section', {}, h('h2', {}, t, h('small', {}, ` ${l.length}`)),
    h('ul', { class: 'linhas' }, l.map(a => h('li', {}, h('b', {}, a.tipo), h('p', {}, a.texto), a.ids.length > 0 && h('p', {}, a.ids.map((i, n) => [n ? ', ' : '', person(i)])))))); }) : h('p', { class: 'empty' }, 'Nenhuma incoerência encontrada.')];

const count = { lugares: d => d.sem_lugar.eventos.length, pontas: d => d.pontas.length, elos: d => d.elos.length, conclusoes: d => d.conclusoes?.length, padrinhos: d => d.padrinhos?.linhas.length, alertas: d => d.alertas.length };
export async function research(main, [tab, arg], query, { current }) {
  const d = await load('pesquisa.json');
  if (!current()) return;
  if (!TABS[tab]) tab = 'proximos';
  const body = { proximos: next, lugares: unplaced, pontas: ends, elos: weak, conclusoes: x => conclusions(x, decodeURIComponent(arg || '')), cobertura: coverage, padrinhos: godparents, alertas: alerts }[tab](d);
  main.replaceChildren(h('div', { class: 'pagina' }, h('h1', {}, 'Pesquisa'), h('div', { class: 'abas', role: 'navigation', 'aria-label': 'Partes da pesquisa' }, Object.entries(TABS).map(([k, t]) =>
    h('a', { href: `#/pesquisa/${k}`, 'aria-current': k === tab ? 'page' : null }, t, count[k] && h('small', {}, ` ${count[k](d) ?? ''}`)))), body));
  main.querySelector('#aberta')?.scrollIntoView();
}
