// Markdown das notas: títulos, listas, tabelas, citações e parágrafos. Nada vira HTML.
import { h, rich } from './util.js';

// Só links da Wikipédia continuam links; os outros viram texto simples.
const WIKI = /(\[[^\]]+\]\(https:\/\/[a-z]+\.wikipedia\.org\/[^)\s]+\))/;
const inline = t => t.split(WIKI).map((part, i) => {
  if (i % 2 === 0) return plain(part);
  const [, label, href] = part.match(/^\[([^\]]+)\]\((.+)\)$/);
  return h('a', { class: 'wiki', href, target: '_blank', rel: 'noopener noreferrer', title: 'Abrir na Wikipédia' }, label);
});
const plain = t => rich(t.replace(/!?\[\[(?:[^\]|]*\\?\|)?([^\]]*)\]\]/g, '$1').replace(/!?\[([^\]]+)\]\([^)]*\)/g, '$1'));
const cells = l => l.trim().replace(/^\||\|$/g, '').split(/(?<!\\)\|/).map(c => c.trim());

export function md(text) {
  const out = [];
  let para = [], list = null, table = null;
  const flush = () => { if (para.length) out.push(h('p', {}, inline(para.join(' ')))); para = []; list = table = null; };
  for (const line of text.split('\n')) {
    let m;
    if (!line.trim()) flush();
    else if ((m = line.match(/^(#{1,6})\s+(.+)/))) { flush(); if (m[1].length > 1) out.push(h(m[1].length > 2 ? 'h4' : 'h3', {}, inline(m[2]))); } // o título principal já está na página
    else if (line.trim()[0] === '|') {
      const row = cells(line);
      if (!table) { flush(); table = h('tbody'); out.push(h('div', { class: 'rolagem' }, h('table', {}, h('thead', {}, h('tr', {}, row.map(c => h('th', {}, inline(c))))), table))); }
      else if (!row.every(c => /^:?-+:?$/.test(c))) table.append(h('tr', {}, row.map(c => h('td', {}, inline(c)))));
    } else if ((m = line.match(/^\s*(?:[-*]|(\d+)\.)\s+(.+)/))) {
      if (!list) { flush(); list = h(m[1] ? 'ol' : 'ul', { class: 'pontos', start: m[1] }); out.push(list); }
      list.append(h('li', {}, inline(m[2])));
    } else if ((m = line.match(/^>\s?(.*)/))) { flush(); out.push(h('blockquote', {}, inline(m[1]))); }
    else if (list && /^\s/.test(line)) list.lastChild.append(' ', ...inline(line.trim()).flat(9));
    else { if (list || table) flush(); para.push(line.trim()); }
  }
  flush();
  return h('div', { class: 'corrido' }, out);
}
export const line = inline;
