// Neste dia, e o que mudou desde a última vez que se marcou tudo como visto (guardado só neste navegador).
import { db, h, person } from './util.js';
import { ready, list } from './eventos.js';

const KEY = 'genealogia-visto';
const hash = x => { let n = 5381; for (const c of JSON.stringify(x)) n = (n * 33 ^ c.charCodeAt(0)) >>> 0; return n.toString(36); };
const now = () => ({ em: db.build.gerado, p: Object.fromEntries(Object.entries(db.tree).map(([i, p]) => [i, hash([p.n, p.alt, p.nasc, p.obito, p.pais, p.unioes])])),
  d: Object.fromEntries(db.docs.map(d => [d.id, d.marca?.toString(36) ?? hash([d.ref, d.data, d.texto, d.img, d.conf])])) });
const save = () => { try { localStorage.setItem(KEY, JSON.stringify(now())); } catch { /* navegação privada: fica sem memória */ } };

export function news() {
  let old = null;
  try { old = JSON.parse(localStorage.getItem(KEY)); } catch { /* sem memória ou estragada */ }
  if (!old?.p || !old?.d) { save(); return { first: true, total: 0 }; }
  const cur = now(), diff = k => [Object.keys(cur[k]).filter(i => !(i in old[k])), Object.keys(cur[k]).filter(i => i in old[k] && old[k][i] !== cur[k][i])];
  const [np, cp] = diff('p'), [nd, cd] = diff('d');
  return { since: old.em, np, cp, nd, cd, total: np.length + cp.length + nd.length + cd.length };
}

const doc = id => { const d = db.doc.get(id); return h('li', {}, h('a', { href: `#/d/${id}` }, d.tipo, d.data ? `, ${d.data}` : ''), h('small', {}, ` ${d.fonte}`)); };
const group = (title, ids, row) => ids.length > 0 && h('details', { open: ids.length < 30 }, h('summary', {}, title, h('small', {}, ` ${ids.length}`)), h('ul', { class: 'linhas' }, ids.map(row)));

export async function today(main, args, query, { current, badge }) {
  await ready();
  if (!current()) return;
  const base = new Date(), shift = +query.get('dia') || 0, day = new Date(base.getFullYear(), base.getMonth(), base.getDate() + shift);
  const code = d => `${String(d.getDate()).padStart(2, '0')}/${String(d.getMonth() + 1).padStart(2, '0')}/`;
  const on = d => db.events.filter(e => e.d?.startsWith(code(d)) && /^\d\d\/\d\d\/\d{4}$/.test(e.d)).sort((a, b) => a.a - b.a);
  const here = on(day), week = [1, 2, 3, 4, 5, 6, 7].map(n => new Date(day.getFullYear(), day.getMonth(), day.getDate() + n)).map(d => [d, on(d)]).filter(([, l]) => l.length);
  const label = d => d.toLocaleDateString('pt-BR', { day: 'numeric', month: 'long' }), to = n => `#/hoje${n ? `?dia=${n}` : ''}`, x = news();
  main.replaceChildren(h('div', { class: 'pagina' }, h('h1', {}, shift ? label(day) : `Hoje, ${label(day)}`),
    h('p', { class: 'acoes' }, h('a', { class: 'botao', href: to(shift - 1) }, 'Dia anterior'), shift !== 0 && h('a', { class: 'botao', href: to(0) }, 'Hoje'), h('a', { class: 'botao', href: to(shift + 1) }, 'Dia seguinte')),
    here.length ? list(here) : h('p', { class: 'empty' }, 'Nenhum acontecimento com esta data exata.'),
    week.length > 0 && h('section', {}, h('h2', {}, 'Nos sete dias seguintes'), week.map(([d, l]) => [h('h3', {}, label(d)), list(l)])),
    h('section', { class: 'novidades' }, h('h2', {}, 'Novidades'),
      x.first ? h('p', { class: 'empty' }, 'A partir de agora, o que mudar na árvore aparece aqui.')
        : !x.total ? h('p', { class: 'empty' }, `Nada mudou desde a versão de ${new Date(x.since).toLocaleString('pt-BR')}.`)
          : [h('p', {}, `Desde a versão de ${new Date(x.since).toLocaleString('pt-BR')}: `, h('button', { type: 'button', onclick: () => { save(); badge(0); today(main, args, query, { current, badge }); } }, 'Marcar tudo como visto')),
            group('Pessoas novas', x.np, i => h('li', {}, person(i))), group('Pessoas alteradas', x.cp, i => h('li', {}, person(i))),
            group('Documentos novos', x.nd, doc), group('Documentos alterados', x.cd, doc)],
      h('p', { class: 'nota' }, 'A marca fica só neste navegador.'))));
}
