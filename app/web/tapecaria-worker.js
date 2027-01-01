// O cálculo das posições leva alguns segundos: roda aqui para a página não travar.
import { tapestry } from './tapecaria-desenho.js';
const fonts = Promise.all([['TeX Gyre Pagella', 'texgyrepagella-regular'], ['TeX Gyre Chorus', 'texgyrechorus-mediumitalic']].map(async ([n, f]) => self.fonts?.add(await new FontFace(n, `url(${new URL(`fontes/${f}.otf`, import.meta.url)})`).load())));
onmessage = async ({ data: { tree, root, options } }) => { await fonts; postMessage(tapestry(tree, root, options)); };
