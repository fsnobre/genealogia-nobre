// Quem pode estar vivo: a mesma regra na Tapeçaria e no Pomar. Na dúvida, conta como vivo.
const MAXAGE = 110;

// Último ano em que cada pessoa pode ter nascido, pelos filhos e pelos pais: sem óbito, decide quem pode estar viva.
function latestBirths(tree) {
  const max = {}, ids = Object.keys(tree); for (const id of ids) max[id] = tree[id].an ?? tree[id].ao ?? 9999;
  for (let turn = 0, moved = true; moved && turn < 60; turn++) { moved = false;
    for (const id of ids) for (const [par, gap] of [[tree[id].pais?.pai, 80], [tree[id].pais?.mae, 55]]) if (par && tree[par]) {
      if (max[id] - 12 < max[par] && tree[par].an == null) { max[par] = max[id] - 12; moved = true; }
      if (max[par] + gap < max[id] && tree[id].an == null) { max[id] = max[par] + gap; moved = true; }
    } }
  return max;
}

export const living = (tree, year) => { const latest = latestBirths(tree); return id => !tree[id].obito && tree[id].ao == null && latest[id] > year - MAXAGE; };
