"""Links para a fonte original de cada citação, tirados da referência, da fonte, do campo url e das notas."""
from __future__ import annotations

import html
import re
from urllib.parse import urlsplit

DIGITARQ = 'https://digitarq.arquivos.pt'
COTA = r'\bPT/[A-Z][\w./-]*[\w]'
TOKEN = re.compile(rf'(?P<cota>{COTA})|(?P<img>\bm\d{{4}}[LR]?\b(?:[–-]m?\d{{4}}[LR]?\b)?)'
                   r'|fileIds?:?\s*(?P<ids>\d{5,}(?:(?:\s*,\s*|\s+e\s+|\s*[–-]\s*)\d{5,})*)')
URL = re.compile(r'https?://[^\s"<>«»]+')
SITE = re.compile(r'(?<![\w@/.-])(?:[a-z0-9-]+\.)+(?:gov\.br|jus\.br|org|gov\.pt)\b(?:/[\w./-]*\w)?')
MAX_RANGE = 40  # um intervalo maior que isto é erro de leitura da referência


def expand(text: str) -> list[str]:
    """«38255327–38255328 e 38255400» vira a lista de números."""
    out = []
    for part in re.split(r'\s*,\s*|\s+e\s+', text):
        ends = [int(x) for x in re.findall(r'\d+', part)]
        full = range(ends[0], ends[-1] + 1)
        out += [str(x) for x in (full if len(full) <= MAX_RANGE else ends)]
    return out


def pages(names: list[str]) -> list[str]:
    """«m0013–m0014» vira m0013 e m0014."""
    out = []
    for n in names:
        ends = [int(x) for x in re.findall(r'\d{4}', n)]
        full = range(ends[0], ends[-1] + 1)
        out += [f'm{x:04d}' for x in (full if len(full) <= MAX_RANGE else ends)]
    return out


def digitarq(page: str, pubinfo: str, ids: dict) -> list:
    """Cada fileId abre no visualizador do livro citado logo antes dele; cada cota abre a sua ficha."""
    fallback = re.findall(COTA, pubinfo)
    cota, names, images, records = next((c for c in fallback if c in ids), None), [], [], []
    for m in TOKEN.finditer(page):
        if m['cota']:
            cota, names = m['cota'], []
            records.append(cota)
        elif m['img']:
            names.append(m['img'])
        else:
            files, labels = expand(m['ids']), pages(names)
            if len(labels) != len(files):
                labels = [f'imagem {f}' for f in files]
            doc = ids.get(cota)
            images += [[f'Digitarq, {n}', f'{DIGITARQ}/fileViewer/{doc}?isRepresentation=false&selectedFile={f}&fileType=IMAGE' if doc
                        else f'{DIGITARQ}/api/rdigital/dissemination?fileId={f}'] for n, f in zip(labels, files)]
            names = []
    books = [c for c in dict.fromkeys(records or fallback) if ids.get(c)]
    return images + [[f'Digitarq, ficha de {c}', f'{DIGITARQ}/documentDetails/{ids[c]}'] for c in books]


def links(page: str, title: str, pubinfo: str, notes: list, attrs: list, ids: dict) -> dict:
    """{'links': [[rótulo, endereço]], 'busca': bool}. busca: só há o site da fonte, não o registro."""
    out, sites = digitarq(page, pubinfo, ids), []
    if bib := re.search(r'\bbib (\w+)', pubinfo):
        out += [[f'Hemeroteca Digital, página {p}', f'http://memoria.bn.gov.br/DocReader/docreader.aspx?bib={bib[1]}&pagfis={p}']
                for p in re.findall(r'pagfis (\d+)', page)]
    out += [['FamilySearch', f'https://www.familysearch.org/{a}'] for a in re.findall(r'ark:/61903/[\w:.-]*\w', page)]
    if case := re.search(r'registro (\d{4})/(\d{7})-(\d)', title):
        out.append(['STJ, processo', f'https://processo.stj.jus.br/processo/pesquisa/?num_registro={"".join(case.groups())}'])
    records = [m for a in attrs if (m := re.fullmatch(r'(\d+):([\w-]*\w)-?:\w*', a))]
    out += [['MyHeritage, registro', f'https://www.myheritage.com.br/research/record-{m[1]}-{m[2]}'] for m in records]
    page, pub, *notes = (html.unescape(html.unescape(html.unescape(t))) for t in (page, pubinfo, *notes))  # vêm escapados até 3 vezes
    for t in (page, pub, *notes):
        for u in URL.findall(t):
            u = u.rstrip('.,;:)]')
            host = urlsplit(u).netloc.removeprefix('www.')
            # Na mesma imagem do Digitarq, o visualizador já basta; no MyHeritage, o registro do atributo.
            if (f := re.search(r'fileId=(\d+)', u)) and any(x[1].endswith(f'={f[1]}') for x in out):
                continue
            if records and 'myheritage' in host:
                continue
            # Na descrição da fonte, um endereço sem número é a página de busca, não o registro.
            if t is pub and not re.search(r'\d', u.split('/', 3)[-1]):
                sites.append([host, u])
            else:
                out.append([host, u])
    seen = {}
    for label, u in out:
        seen.setdefault(u, label)
    found = [[label, u] for u, label in seen.items()]
    if found:
        return {'links': found, 'busca': False}
    names = dict.fromkeys(m[0] for t in (page, pub) for m in SITE.finditer(URL.sub('', t)))
    sites = [x for x in sites if 'AAAA' not in x[1]] + [[s.split('/')[0], f'https://{s}'] for s in names]
    return {'links': sites, 'busca': bool(sites)}
