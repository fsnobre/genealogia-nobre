// Duas abas da Pesquisa: o que fazer agora, na ordem do que mais abre a árvore, e os lugares que os eventos já dizem.
import { db, h, fold, person, has, search } from './util.js';
import { line } from './texto.js';

const SHOW = 5;
const people = n => `${n} ${n === 1 ? 'antepassado' : 'antepassados'}`;
const why = x => x.tipo === 'ponta'
  ? `Pode abrir até ${people(x.abre)}${x.grau ? `, na ${x.grau}ª geração acima` : ''}.`
  : [x.sustenta ? `Confirma ${people(x.sustenta)} que já ${x.sustenta === 1 ? 'está' : 'estão'} na árvore.` : 'Confirma uma ligação incerta.',
    x.libera.length > 0 && ` Libera ${x.libera.length} ${x.libera.length === 1 ? 'ponta parada' : 'pontas paradas'}.`];
const chip = (text, cls = '', title) => h('span', { class: `selo ${cls}`, title }, text);

function step(x, list = 'li') {
  const other = x.quem === 'voce' ? 'também há imagens para ler' : 'também há papel a pedir';
  return h(list, { class: 'passo' }, h('h3', {}, x.titulo), h('p', {}, x.quem ? line(x.passo) : line(x.texto)),
    h('p', { class: 'nota' }, why(x)),
    x.elo && h('p', { class: 'nota' }, h('b', {}, 'Antes disso há um elo frágil. '), x.elo, '.'),
    h('p', { class: 'selos' }, x.custo && chip(x.custo, 'triste'), x.rascunho && chip('rascunho pronto', 'bom'), x.espera && chip('à espera de resposta', '', 'Já há um pedido enviado'), x.tambem && chip(other)),
    h('details', {}, h('summary', {}, 'Texto completo e pessoas'), x.quem && h('p', {}, line(x.texto)),
      h('p', {}, x.ids.filter(i => db.tree[i]).map((i, n) => [n ? ', ' : '', person(i)]))));
}

function group(title, note, all) {
  if (!all.length) return '';
  const list = h('ol', { class: 'passos' }, all.slice(0, SHOW).map(x => step(x))), rest = all.length - SHOW;
  const more = rest > 0 && h('button', { type: 'button', onclick: () => {
    list.append(...all.slice(SHOW).map(x => step(x)));
    more.remove();
    list.children[SHOW].tabIndex = -1;
    list.children[SHOW].focus();
  } }, `Mostrar mais ${rest}`);
  return h('section', {}, h('h2', {}, title, h('small', {}, ` ${all.length}`)), h('p', { class: 'nota' }, note), list, more);
}

export function next(d) {
  const mine = d.passos.filter(x => x.quem === 'voce'), agent = d.passos.filter(x => x.quem === 'agente'), idle = d.passos.filter(x => !x.quem);
  return [h('p', { class: 'nota' }, 'Em ordem: primeiro o que pode abrir a parte maior e mais próxima da árvore. A ordem é calculada; os passos vêm do arquivo PONTAS.md.'),
    group('Para você: pedir papéis', 'Pedidos a cartórios e arquivos, ou imagens que só você pode conferir. O site não sabe o preço de cada pedido.', mine),
    group('Para o Claude: ler imagens e pesquisar', 'Peça ao Claude, uma ponta de cada vez. As imagens você baixa e põe na pasta entrada. O passo que não diz em que livro procurar desce na ordem.', agent),
    idle.length > 0 && h('details', { class: 'ficha' }, h('summary', {}, h('b', {}, 'Parados por enquanto'), h('small', {}, ` ${idle.length}, sem fonte conhecida ou à espera de um elo frágil`)), h('ul', { class: 'passos' }, idle.map(x => step(x)))),
    d.proxima && h('details', { class: 'ficha' }, h('summary', {}, h('b', {}, 'Nota de trabalho')), h('p', {}, line(d.proxima)))];
}

// -- lugares a conferir ---------------------------------------------------------------
const FORCE = { direta: ['escrito no evento', 'bom'], 'provável': ['provável', ''], conferir: ['conferir', 'ruim'] };
const KEY = 'lugares-conferidos';
const saved = () => { try { return new Set(JSON.parse(localStorage.getItem(KEY)) || []); } catch { return new Set(); } };
const cell = v => `"${String(v ?? '').replace(/^(?=[=+\-@])/, "'").replaceAll('"', '""')}"`;

export function unplaced(d) {
  const { eventos: all, sem_sugestao: none, total } = d.sem_lugar, box = h('div'), status = h('p', { class: 'nota', role: 'status' }), ok = saved();
  // A marca vale para a sugestão, não só para o evento: se o lugar sugerido mudar, volta a ficar por conferir.
  const mark = e => `${e.id}:${e.lugar}`, done = () => all.filter(e => ok.has(mark(e)));
  const get = h('button', { type: 'button', onclick: () => {
    const rows = [['evento', 'tipo', 'data', 'pessoas', 'lugar sugerido', 'código do lugar', 'força', 'trecho'],
      ...done().map(e => [e.id, e.tipo, e.data, e.pessoas.map(i => `${db.tree[i]?.n || ''} (${i})`).join('; '), e.lugar, e.ficha || 'sem ficha', e.forca, e.trecho])];
    const url = URL.createObjectURL(new Blob(['\ufeff' + rows.map(r => r.map(cell).join(';')).join('\r\n')], { type: 'text/csv' }));
    h('a', { href: url, download: 'lugares-conferidos.csv' }).click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  } });
  let words = [], force = '', left = false;
  const tally = shown => {
    const n = done().length;
    if (shown != null) status.textContent = `${shown} de ${all.length} sugestões nesta lista.`;
    get.textContent = n ? n === 1 ? 'Baixar a que confere' : `Baixar as ${n} que conferem` : 'Baixar as que conferem';
    get.disabled = !n;
  };
  const row = (e, count) => h('li', {}, h('label', { class: 'confere' }, h('input', { type: 'checkbox', checked: ok.has(mark(e)), 'aria-label': `${e.lugar} confere para ${e.tipo} de ${e.pessoas.map(i => db.tree[i]?.n).join(', ')}`, onchange: x => {
      x.target.checked ? ok.add(mark(e)) : ok.delete(mark(e));
      localStorage.setItem(KEY, JSON.stringify([...ok]));
      tally(); count();
    } }), 'Confere'),
    h('div', {}, h('p', {}, h('b', {}, e.tipo), e.data ? `, ${e.data}` : '', ' · ', e.pessoas.map((i, n) => [n ? ', ' : '', person(i)]), chip(...FORCE[e.forca])),
      h('p', { class: 'nota' }, `${e.base[0].toUpperCase()}${e.base.slice(1)}: `, h('q', {}, e.trecho)),
      h('p', { class: 'nota origem' }, h('span', {}, e.id), e.docs.map(c => h('a', { href: `#/d/${c}` }, c)))));
  const draw = () => {
    const open = new Set([...box.querySelectorAll('details[open]')].map(x => x.dataset.lugar));
    const on = all.filter(e => (!force || e.forca === force) && (!left || !ok.has(mark(e)))
      && has(words, [e.lugar, e.id, e.tipo, e.trecho, ...e.pessoas.map(i => db.tree[i]?.n)].join(' ')));
    const by = new Map();
    for (const e of on) by.has(e.lugar) ? by.get(e.lugar).push(e) : by.set(e.lugar, [e]);
    box.replaceChildren(...[...by].sort((a, b) => b[1].length - a[1].length || a[0].localeCompare(b[0], 'pt')).map(([name, list]) => {
      const n = h('small', {}), count = () => { const c = list.filter(e => ok.has(mark(e))).length; n.textContent = ` ${list.length}${c ? `, ${c} ${c === 1 ? 'confere' : 'conferem'}` : ''}`; };
      count();
      // As linhas só entram quando o lugar é aberto: são centenas.
      const rows = h('ul', { class: 'linhas conferir' }), fill = () => { if (!rows.firstChild) rows.append(...list.map(e => row(e, count))); };
      const one = h('details', { class: 'ficha', 'data-lugar': name, ontoggle: e => { if (e.target.open) fill(); } },
        h('summary', {}, h('b', {}, name), n, list[0].ficha ? h('span', { class: 'selo bom' }, `ficha ${list[0].ficha}`) : h('span', { class: 'selo' }, 'lugar ainda fora da árvore')), rows);
      if (open.has(name) || by.size === 1) { fill(); one.open = true; }
      return one;
    }));
    tally(on.length);
  };
  draw();
  return [h('p', {}, `${total} eventos estão sem lugar na árvore. Para ${all.length} deles, o texto do evento ou a fonte já diz onde foi; para ${none}, não há pista.`),
    h('p', { class: 'nota' }, 'São sugestões para a sua conferência. Nada é gravado na árvore: as marcas ficam neste navegador. Baixe a lista e entregue ao Claude para ele lançar.'),
    h('div', { class: 'filtros' }, search('Procurar lugar, pessoa ou evento', w => { words = w; draw(); }),
      h('label', {}, 'Força', h('select', { onchange: e => { force = e.target.value; draw(); } }, [['', 'Todas'], ...Object.entries(FORCE).map(([k, [t]]) => [k, t[0].toUpperCase() + t.slice(1)])].map(([v, t]) => h('option', { value: v }, t)))),
      h('label', { class: 'marca' }, h('input', { type: 'checkbox', onchange: e => { left = e.target.checked; draw(); } }), 'Só o que falta'), get),
    status, box];
}
