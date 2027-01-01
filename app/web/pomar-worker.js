// O cálculo das posições leva alguns segundos: roda aqui para a página não travar.
import { orchard } from './pomar-desenho.js';
const fonts = Promise.all([['Lato', 'lato-semibold.ttf', '600'], ['TeX Gyre Pagella', 'texgyrepagella-bold.otf', '700']].map(async ([n, f, weight]) => self.fonts?.add(await new FontFace(n, `url(${new URL(`fontes/${f}`, import.meta.url)})`, { weight }).load())));
onmessage = async ({ data: { tree, root, options } }) => { await fonts; postMessage(orchard(tree, root, options)); };
