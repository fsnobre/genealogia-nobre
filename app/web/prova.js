// Força da prova de cada ligação entre filho e pai ou mãe, e o que ela sustenta acima.
import { db } from './util.js';
import { layout } from './fan.js';

export const LEVELS = { provado: 'comprovada por documento', depende: 'comprovada, mas acima de um elo frágil', fragil: 'elo frágil', sem: 'sem documento' };

// Só a ligação: a melhor citação da filiação e a lista de elos frágeis do PONTAS.md.
export function link(child, parent) {
  const p = db.tree[child].pais;
  if (p.conf == null || p.conf < 2) return 'sem';
  return p.conf < 3 || p.fraco.includes(p.pai === parent ? 'pai' : 'mae') ? 'fragil' : 'provado';
}
// A ligação dentro do caminho até o centro: acima de um elo que não está provado, nada fica provado.
export function strength(n) {
  if (!n.d || !n.id) return null;
  const own = link(n.child.id, n.id);
  return own !== 'provado' || !n.child.d || strength(n.child) === 'provado' ? own : 'depende';
}
export const byId = root => new Map(layout(root, 99).filter(n => n.id && n.d).map(n => [n.id, strength(n)]));
