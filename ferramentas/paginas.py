"""Folhas de contato para ler livros digitalizados gastando pouco (uma folha custa quase o mesmo que uma página).

    python ferramentas/paginas.py margins PASTA [--frac 0.20] [--per 12] [--gutter 0.10]   # margem de cada página
    python ferramentas/paginas.py views   PASTA [--width 1500]                             # páginas reduzidas, duas por folha
    python ferramentas/paginas.py crop    IMAGEM x0 y0 x1 y1 [saída] [--contrast | --irongall] [--max 1600]  # frações 0..1

Ler uma página inteira é o passo mais caro. Faça a triagem nas folhas de margens e depois
abra com ``crop`` só o assento que interessa.

O que o script já resolve:
* A imagem costuma ser o livro aberto e não ocupa o quadro todo. As páginas são achadas pela
  área clara sobre o fundo escuro, e o livro aberto é dividido em página esquerda e direita.
* A pilha de folhas pode fazer a página esquerda parecer mais larga; ela é cortada na largura
  da direita, medida a partir da dobra. Página avulsa (P) não é corrigida: se a folha de
  margens só mostrar bordas, use ``views``.
* Tinta apagada é realçada subtraindo da imagem a sua cópia desfocada.
* Cada recorte leva o nome da imagem e o lado, e uma linha de cobertura lista as páginas
  achadas, para que uma imagem pulada apareça.
* Se as tiras mostrarem o meio do texto, uma linha de margem foi tomada pela dobra:
  repita com ``--gutter 0.03``.
A margem só mostra o que o padre escreveu ali (muitas vezes só o nome da criança, ou um número
e a data). Os pais estão no corpo do assento: use ``crop``.
"""
from __future__ import annotations

from collections import deque
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps


def _bright_span(values: list[float], thr: float) -> tuple[int, int]:
    idx = [i for i, v in enumerate(values) if v > thr]
    return (idx[0], idx[-1]) if idx else (0, len(values) - 1)


def pages_of(im: Image.Image, gutter: float = 0.10) -> list[tuple[str, tuple[int, int, int, int]]]:
    """Return [(side, box)] for the page(s) in a scan: 'L'/'R' for spreads, 'P' for single pages.

    ``gutter``: half-width of the central band searched for the fold (fraction of the content)."""
    g = im.convert('L')
    w, h = g.size
    small = g.resize((400, max(1, int(400 * h / w))))
    sw, sh = small.size
    px = small.load()
    cols = [sum(px[x, y] for y in range(sh)) / sh for x in range(sw)]
    rows = [sum(px[x, y] for x in range(sw)) / sw for y in range(sh)]
    x0, x1 = _bright_span(cols, 70)
    y0, y1 = _bright_span(rows, 70)
    X0, X1, Y0, Y1 = int(x0 * w / sw), int((x1 + 1) * w / sw), int(y0 * h / sh), int((y1 + 1) * h / sh)
    if (Y1 - Y0) < 0.2 * h or (X1 - X0) < 0.2 * w:  # dark cover: nothing reliable detected
        return [('P', (0, 0, w, h))]
    if (X1 - X0) < 1.05 * (Y1 - Y0):  # portrait: one page
        return [('P', (X0, Y0, X1, Y1))]
    # spread: gutter = darkest column in the central band of the content
    a, b = x0 + int((0.5 - gutter) * (x1 - x0)), x0 + int((0.5 + gutter) * (x1 - x0))
    gut = min(range(a, b + 1), key=lambda x: cols[x])
    G = int(gut * w / sw)
    # Both pages of a book have the same width. Stacked sheet edges on the outer side make
    # the left page look wider, and a margin strip taken from there showed only blank
    # edges. The right page starts at the gutter, so it gives the
    # true width.
    L = X0
    if (G - X0) > 1.08 * (X1 - G):
        L = max(X0, G - int(1.02 * (X1 - G)))
    return [('L', (L, Y0, G, Y1)), ('R', (G, Y0, X1, Y1))]


def enhance(c: Image.Image) -> Image.Image:
    c = c.convert('L')
    ink = ImageChops.subtract(c.filter(ImageFilter.GaussianBlur(4)), c)
    return ink.point(lambda t: max(0, 255 - 7 * t))


def _dark_border_mask(gray: Image.Image, thr: int = 45) -> Image.Image:
    """Flood-fill dark pixels (L < thr) connected to the image edges to protect bindings/margins."""
    w, h = gray.size
    scale = min(1.0, 400.0 / max(w, h, 1))
    sw, sh = max(1, int(w * scale)), max(1, int(h * scale))
    small = gray.resize((sw, sh), Image.BILINEAR) if scale < 1.0 else gray
    px = small.load()
    visited = bytearray(sw * sh)
    q: deque[tuple[int, int]] = deque()

    def push(x: int, y: int) -> None:
        idx = y * sw + x
        if not visited[idx] and px[x, y] < thr:
            visited[idx] = 1
            q.append((x, y))

    for x in range(sw):
        push(x, 0)
        push(x, sh - 1)
    for y in range(sh):
        push(0, y)
        push(sw - 1, y)

    while q:
        x, y = q.popleft()
        if x > 0:
            push(x - 1, y)
        if x + 1 < sw:
            push(x + 1, y)
        if y > 0:
            push(x, y - 1)
        if y + 1 < sh:
            push(x, y + 1)

    mask_small = Image.frombytes('L', (sw, sh), bytes(255 if v else 0 for v in visited))
    return mask_small.resize((w, h), Image.NEAREST) if scale < 1.0 else mask_small


def enhance_irongall(im: Image.Image, border_thr: int = 45) -> Image.Image:
    """Deterministic optical enhancement for faded iron-gall ink on yellowed paper.

    Zero generative AI:
    1. Blue-channel-weighted grayscale (sepia/brown iron-gall ink absorbs blue strongly).
    2. Dark scanner border masking to avoid white halos along book bindings.
    3. Local illumination leveling via large-radius Gaussian background estimate.
    4. Gentle autocontrast while restoring dark scanner borders verbatim.

    Technique adapted from starl3xx/ethical-genealogy-agent-kit archival-document-restore (MIT).
    """
    if im.mode in ('RGB', 'RGBA'):
        r, g, b = im.convert('RGB').split()
        # 0.10*R + 0.25*G + 0.65*B without numpy
        rb = Image.blend(r, b, 0.867)  # ~0.133*R + 0.867*B
        gray = Image.blend(rb, g, 0.25)  # 0.10*R + 0.25*G + 0.65*B
    else:
        gray = im.convert('L')

    border_mask = _dark_border_mask(gray, thr=border_thr)
    # Estimate paper brightness from non-border pixels
    hist = gray.histogram(mask=ImageOps.invert(border_mask))
    total = sum(hist)
    paper_lvl = 200
    if total > 0:
        acc, target = 0, int(total * 0.75)
        for val, count in enumerate(hist):
            acc += count
            if acc >= target:
                paper_lvl = max(80, val)
                break

    # Fill masked dark borders with paper tone before estimating local illumination
    filled = Image.composite(Image.new('L', gray.size, paper_lvl), gray, border_mask)
    radius = max(12, min(48, min(gray.size) // 18))
    bg = filled.filter(ImageFilter.GaussianBlur(radius))

    # Deterministic per-pixel illumination division: out = clamp(gray * 235 / max(bg, 32))
    g_bytes = gray.tobytes()
    b_bytes = bg.tobytes()
    leveled_bytes = bytes(
        255 if (v := (gp * 235) // (bp if bp > 32 else 32)) > 255 else v
        for gp, bp in zip(g_bytes, b_bytes)
    )
    leveled = Image.frombytes('L', gray.size, leveled_bytes)
    leveled = ImageOps.autocontrast(leveled, cutoff=0.5)
    # Restore dark border pixels verbatim so bindings never get bright halos
    return Image.composite(gray, leveled, border_mask)


def _images(d: Path) -> list[Path]:
    return sorted(p for p in d.iterdir() if p.suffix.lower() in ('.jpg', '.jpeg', '.png') and not p.name.startswith('_'))


def _label(p: Path) -> str:
    s = p.stem
    return s[s.rfind('_') + 1:] if '_m' in s else s


def margins(d: Path, frac: float = 0.20, per: int = 12, height: int = 1400,
            gutter: float = 0.10) -> list[Path]:
    strips, coverage = [], []
    for p in _images(d):
        im = Image.open(p)
        sides = pages_of(im, gutter)
        coverage.append(_label(p) + ''.join(s for s, _ in sides))
        for side, (x0, y0, x1, y1) in sides:
            c = enhance(im.crop((x0, y0, x0 + int((x1 - x0) * frac), y1)))
            c = c.resize((max(1, int(c.width * height / c.height)), height))
            strips.append((_label(p) + side, c))
    return _sheets(d, 'margins', strips, per, height, coverage)


def views(d: Path, width: int = 1500) -> list[Path]:
    ims = []
    for p in _images(d):
        im = ImageOps.autocontrast(Image.open(p).convert('L'), cutoff=1)
        ims.append((_label(p), im.resize((width, int(im.height * width / im.width)))))
    sheets = []
    for k in range(0, len(ims), 2):
        pair = ims[k:k + 2]
        out = Image.new('L', (width, sum(i.height + 24 for _, i in pair)), 255)
        y = 0
        for lab, i in pair:
            ImageDraw.Draw(out).text((4, y + 4), lab, fill=0); out.paste(i, (0, y + 22)); y += i.height + 24
        sheets.append(out)
    return _save(d, 'views', sheets, [lab for lab, _ in ims])


def _sheets(d, kind, strips, per, height, coverage):
    sheets = []
    for k in range(0, len(strips), per):
        g = strips[k:k + per]
        out = Image.new('L', (sum(s.width + 6 for _, s in g), height + 26), 255)
        x = 0
        for lab, s in g:
            ImageDraw.Draw(out).text((x + 3, 5), lab, fill=0); out.paste(s, (x, 26)); x += s.width + 6
        sheets.append(out)
    return _save(d, kind, sheets, coverage)


def _save(d: Path, kind: str, sheets, coverage) -> list[Path]:
    od = d / f'_{kind}'
    od.mkdir(exist_ok=True)
    paths = []
    for i, s in enumerate(sheets):
        p = od / f'{kind}_{i:02d}.jpg'; s.save(p, quality=85); paths.append(p)
    (od / 'coverage.txt').write_text(' '.join(coverage) + '\n', encoding='utf-8')
    print(f'{len(paths)} folha(s) em {od}; cobertura: {len(coverage)} imagens ->', ' '.join(coverage))
    return paths


def crop(img: str, x0: float, y0: float, x1: float, y1: float, out: str | None = None,
         contrast: bool = False, irongall: bool = False, max_side: int | None = None) -> Path:
    """Crop by fractions. ``contrast``: grayscale + autocontrast. ``irongall``: blue-channel
    iron-gall ink leveling with dark-border protection (deterministic, no generative AI).
    ``max_side``: shrink so the longer side is at most this many pixels (cheaper to read)."""
    im = Image.open(img); w, h = im.size
    o = Path(out) if out else Path(img).with_name(Path(img).stem + f'_crop_{x0:.2f}_{y0:.2f}.jpg')
    c = im.crop((int(w * x0), int(h * y0), int(w * x1), int(h * y1)))
    if irongall:
        c = enhance_irongall(c)
    elif contrast:
        c = ImageOps.autocontrast(c.convert('L'), cutoff=1)
    if max_side and max(c.size) > max_side:
        c.thumbnail((max_side, max_side), Image.LANCZOS)
    c.save(o, quality=90)
    print(o, f'{c.width}x{c.height}')
    return o


if __name__ == '__main__':
    args = sys.argv[1:]
    if not args or args[0] in ('-h', '--help'):
        sys.exit(__doc__)
    FLAGS = {'contrast', 'irongall'}  # options without a value
    opts, pos, i = {}, [], 0
    while i < len(args):
        a = args[i]
        if a.startswith('--'):
            k = a[2:]
            if k in FLAGS:
                opts[k] = True; i += 1
            else:
                opts[k] = args[i + 1]; i += 2
        else:
            pos.append(a); i += 1
    cmd = pos[0]
    if cmd == 'margins':
        margins(Path(pos[1]), float(opts.get('frac', 0.20)), int(opts.get('per', 12)),
                gutter=float(opts.get('gutter', 0.10)))
    elif cmd == 'views':
        views(Path(pos[1]), int(opts.get('width', 1500)))
    elif cmd == 'crop':
        crop(pos[1], *map(float, pos[2:6]), *(pos[6:7]),
             contrast='contrast' in opts, irongall='irongall' in opts,
             max_side=int(opts['max']) if 'max' in opts else None)
    else:
        sys.exit(__doc__)
