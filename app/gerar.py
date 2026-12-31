#!/usr/bin/env python3
"""Gera o site da família (arquivos estáticos) a partir de uma pasta com arvore.json, PONTAS.md e notas/.

    python app/gerar.py [pasta]          # pasta: minha-familia (padrão) ou exemplo

Grava cada versão em <pasta>/site/versoes/<data> e aponta <pasta>/site/atual.txt para ela no fim. Se algo
falhar, a versão anterior continua valendo. Normalmente quem chama isto é o abrir.py.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
import hashlib
import html
import io
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile
from threading import Lock

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1] / 'ferramentas')]
import arvore_local  # noqa: E402
from arvore_local import ROTULOS as LABELS  # noqa: E402
import originais  # noqa: E402
import pesquisa  # noqa: E402
import pontas  # noqa: E402
import proximos  # noqa: E402
import semlugar  # noqa: E402

pesquisa.LABEL = LABELS
WEB = Path(__file__).resolve().parent / 'web'
KINDS = ('people', 'families', 'events', 'places', 'sources', 'citations', 'notes', 'media')
WORKERS = 4
STAMP = r'\d{8}-\d{6}-\d{6}'
KEEP = 3                        # versões guardadas
THUMB, READ = 360, 2600         # maior lado, em pixels
EXT = {'image/jpeg': 'jpg', 'image/png': 'png', 'image/webp': 'webp', 'image/tiff': 'tif',
       'application/pdf': 'pdf', 'text/plain': 'txt'}
CONFIDENCE = ['muito baixa', 'baixa', 'normal', 'alta', 'muito alta']
# Ordem importa: a primeira expressão que casar com o título da fonte define o tipo.
DOC_TYPES = [
    ('Inquisição', r'santo of[íi]cio|inquisi'),
    ('Árvore online', r'myheritage —|árvore (?:genealógica|on-?line|no familysearch)|family tree|geni\b|gedcom'),
    ('Batismo', r'bap?tis'),
    ('Casamento', r'casamento|marriage'),
    ('Óbito', r'óbito|mortalidade|falecimento|find ?a ?grave|billiongraves|sepult|cemitério'),
    ('Imigração', r'imigra|immigra|estrangeiros|consular|passaporte|desembarque'),
    ('Justiça e terras', r'tribunal|justiça|inventário|testamento|terras'),
    ('Registro civil', r'registro civil|civil regist|nascimento|certid'),
    ('Jornal', r'jornal|gazeta|diário|correio'),
    ('Relato da família', r'informação d[aeo]|relato|entrevista'),
]


# -- textos e datas ---------------------------------------------------------
def clean(text: str) -> str:
    """Tira o HTML (às vezes escapado duas vezes) das notas importadas de GEDCOM."""
    if re.search(r'&(amp;)*(lt|gt);|<br|<a ', text):
        for _ in range(3):
            text = html.unescape(text)
        text = re.sub(r'<br\s*/?>|</p>', '\n', text, flags=re.I)
        text = re.sub(r'</?[a-z][^<>]*>', '', text, flags=re.I)
    return re.sub(r'\n{3,}', '\n\n', text).strip()


def show_date(value: dict | None) -> str:
    value = value or {}
    parts = value.get('dateval') or []

    def one(p):
        d, m, y = p[:3]
        if not y:
            return ''
        return f'{d:02d}/{m:02d}/{y}' if d and m else f'{m:02d}/{y}' if m else str(y)

    first = one(parts) if len(parts) >= 3 else ''
    if not first:
        return value.get('text') or ''
    mod = value.get('modifier', 0)
    if mod in (4, 5) and len(parts) >= 8:
        first = f'{first} a {one(parts[4:])}'
    prefix = {1: 'antes de ', 2: 'depois de ', 3: 'c. '}.get(mod, '')
    return prefix + first + {1: ' (estimada)', 2: ' (calculada)'}.get(value.get('quality'), '')


def year(value: dict | None) -> int | None:
    parts = (value or {}).get('dateval') or [0, 0, 0]
    return parts[2] or None


def coordinates(p: dict) -> tuple | None:
    """Latitude e longitude em graus decimais, ou None se faltarem ou não fizerem sentido."""
    try:
        lat, lon = float(p.get('lat') or ''), float(p.get('long') or '')
    except ValueError:
        return None
    return (lat, lon) if abs(lat) <= 90 and abs(lon) <= 180 and (lat, lon) != (0, 0) else None


def doc_type(title: str) -> str:
    return next((t for t, rx in DOC_TYPES if re.search(rx, title, re.I)), 'Outros')


def parish(title: str) -> str | None:
    m = re.match(r'Paróquia de (.+?),? regist', title)
    return re.sub(r',? anexa de .*', '', m[1]) if m else None


def locators(page: str, pubinfo: str) -> dict:
    """Cota, números de imagem e fileIds, quando a referência os traz."""
    cota = next((m[0].rstrip('/.') for t in (page, pubinfo)
                 if (m := re.search(r'\b(?:PT|BR)[/ ][A-Z][\w./-]*(?: OL\.[\w.]+(?:, RTE\.\d+)?)?', t))), '')
    file_ids = re.search(r'fileIds?:?\s*([\d\s,–e-]+)', page)
    return {'cota': cota, 'imagem': ', '.join(re.findall(r'\bm\d{4}\b(?:[–-]m?\d{4}\b)?', page)),
            'fileId': file_ids[1].strip(' ,–-e') if file_ids else ''}


# -- PONTAS.md --------------------------------------------------------------
def read_status(text: str) -> tuple[list, list]:
    block = text.split(pontas.START, 1)[1].split(pontas.END, 1)[0]
    ends = [{'key': c[0], 'ids': sorted(pontas.ids(c[0])), 'rotulo': c[1], 'sabe': c[4], 'proximo': c[5],
             'validacao': c[6], 'revisto': c[7]} for c in pontas.parse(block).values()]
    if '## Elos frágeis' not in text:
        raise ValueError('PONTAS.md sem a seção «Elos frágeis»')
    links = []
    for line in re.split(r'^## ', text.split('## Elos frágeis', 1)[1], maxsplit=1, flags=re.M)[0].splitlines():
        if not line.startswith('|') or line.startswith(('|---', '| Elo ')):
            continue
        cells = [c.strip() for c in re.split(r'(?<!\\)\|', line.strip())[1:-1]]
        if len(cells) != 4:
            raise ValueError(f'elo frágil com {len(cells)} colunas em vez de 4: {line[:80]}')
        links.append({'elo': cells[0], 'problema': cells[1], 'resolve': cells[2],
                      'ids': fragile_ids(cells[0]) or fragile_ids(cells[3])})
    return ends, links


def fragile_ids(cell: str) -> list:
    """IDs da célula; «I0126+I0127 a I0136+I0137» vale pelo intervalo inteiro."""
    out = set(re.findall(r'\bI\d+\b', cell))
    for a, b in re.findall(r'\bI(\d+) a I(\d+)', cell):
        last = re.search(rf'\bI{b}\+I(\d+)', cell)
        out |= {f'I{n:0{len(a)}d}' for n in range(int(a), int(last[1] if last else b) + 1)}
    return sorted(out)


def fragile_links(cell: str, ids: list, parents: dict) -> set:
    """Ligações (filho, 'pai' ou 'mae') de que trata um elo frágil. parents: id -> {'pai', 'mae'}."""
    def up(child, only=()):
        sides = {k: v for k, v in (parents.get(child) or {}).items() if v}
        return {(child, k) for k, v in sides.items() if v in only} or {(child, k) for k in sides}

    if not re.search(r'\bI\d+\b', cell):                     # «pais dos noivos»: os IDs são os dos pais
        return {(c, k) for c, p in parents.items() for k, v in p.items() if v and v in ids}
    if m := re.match(r'(Pai|Mãe) de .*?\b(I\d+)', cell):
        side = 'pai' if m[1] == 'Pai' else 'mae'
        return {(m[2], side)} if (parents.get(m[2]) or {}).get(side) else set()
    who, _, rest = cell.partition(' como ')
    who = re.sub(r'\b(mãe|pai|mulher|marido|filh[ao]) de [^()]*\(I\d+\)', '', who)   # «mãe de Fulano (I…)» só identifica
    named = re.findall(r'\bI\d+\b', rest)
    return set().union(*(up(i, named) for i in re.findall(r'\bI\d+\b', who)))


# -- modelo -----------------------------------------------------------------
def person_name(n: dict) -> str:
    surnames = ' '.join(' '.join(filter(None, (s.get('prefix'), s['surname'], s.get('connector'))))
                        for s in n['surname_list'])
    return ' '.join(f"{n['first_name']} {surnames} {n.get('suffix') or ''}".split()) or 'Sem nome'


def kinship(degree: int, gender: int) -> str:
    if degree == 0:
        return 'raiz da árvore'
    if degree == 1:
        return {0: 'mãe', 1: 'pai'}.get(gender, 'genitor')
    prefix = ['a', 'bisa', 'trisa', 'tetra', 'penta', 'hexa', 'hepta', 'octa']
    if degree - 2 >= len(prefix):
        return f'ascendente de {degree}º grau'
    return prefix[degree - 2] + ('vó' if gender == 0 else 'vô')


def ancestors(root: str, people: dict, families: dict) -> dict:
    """handle -> {'g': grau mínimo, 'r': ramos (0–3, um por avô ou avó), 'n': posições no leque}."""
    out, stack = {}, [(root, 0, 0, frozenset())]
    while stack:
        h, deg, slot, below = stack.pop()
        if h in below:
            raise ValueError(f"ciclo na ascendência de {people[h]['gramps_id']}")
        a = out.setdefault(h, {'g': deg, 'r': set(), 'n': 0})
        a['g'], a['n'] = min(a['g'], deg), a['n'] + 1
        if deg >= 2:
            a['r'].add(slot)
        for fh in people[h]['parent_family_list'][:1]:
            for i, key in enumerate(('father_handle', 'mother_handle')):
                if ph := families[fh][key]:
                    stack.append((ph, deg + 1, slot * 2 + i if deg < 2 else slot, below | {h}))
    return {h: {**a, 'r': sorted(a['r'])} for h, a in out.items()}


def model(data: dict, ends: list, links: list, roots) -> dict:
    """Converte os objetos da árvore nos arquivos do site. Função pura, sem rede nem disco."""
    d = {k: {o['handle']: o for o in v} for k, v in data.items()}
    people, families, events, cits = d['people'], d['families'], d['events'], d['citations']
    pid = {h: p['gramps_id'] for h, p in people.items()}
    cid = {h: c['gramps_id'] for h, c in cits.items()}
    by_id = {v: k for k, v in pid.items()}
    # A importação do GEDCOM deixou eventos «_UPD», que são só a data de edição no site de origem.
    skipped_events = sorted(e['gramps_id'] for e in events.values() if e['type'].startswith('_'))
    broken = sorted(m['gramps_id'] for m in d['media'].values() if '://' in m['path'])
    unknown = sorted(m['gramps_id'] for m in d['media'].values()
                     if '://' not in m['path'] and m['mime'] not in EXT)
    media = {m['gramps_id']: {'cs': m['checksum'] or hashlib.md5(m['handle'].encode()).hexdigest(),
                              'ext': EXT[m['mime']], 'desc': m['desc'], 'h': m['handle']}
             for m in d['media'].values() if m['gramps_id'] not in broken + unknown}
    place = {h: p['title'] or p['name']['value'] or p['gramps_id'] for h, p in d['places'].items()}
    note = {h: clean(n['text']['string']) for h, n in d['notes'].items()}
    uses = defaultdict(lambda: defaultdict(list))   # citação -> pessoa -> para que foi usada
    doc_places = defaultdict(set)
    shown, used_places = {}, set()                  # eventos e lugares da linha do tempo e do mapa

    def use(handles, person, what):
        for c in handles:
            if person and what not in uses[c][person]:
                uses[c][person].append(what)

    def event(ref, persons, partner=None):
        e = events[ref['ref']]
        if e['type'].startswith('_'):
            return None
        label = LABELS.get(e['type'], e['type'])
        for p in persons:
            use(e['citation_list'] + ref['citation_list'], p, label)
        where = place.get(e['place'], '')
        for c in e['citation_list']:
            if where:
                doc_places[c].add(where)
        out = {'id': e['gramps_id'], 't': label, 'd': show_date(e['date']), 's': e['date'].get('sortval', 0),
               'a': year(e['date']), 'l': where, 'x': clean(e['description']),
               'c': [cid[c] for c in dict.fromkeys(e['citation_list'] + ref['citation_list'])],
               'papel': '' if ref['role'] in ('Primary', 'Family') else ref['role'], 'com': partner}
        one = shown.setdefault(out['id'], {**{k: out[k] for k in ('id', 't', 'd', 's', 'a', 'l', 'x')},
                                           'g': d['places'][e['place']]['gramps_id'] if where else None, 'c': [], 'p': []})
        one['c'] += [c for c in out['c'] if c not in one['c']]
        one['p'] += [[pid[p], out['papel']] for p in persons if [pid[p], out['papel']] not in one['p']]
        if where:
            used_places.add(e['place'])
        return out

    trees = {r: ancestors(by_id[r], people, families) for r in roots}
    end_of = defaultdict(list)
    for e in ends:
        for i in e['ids']:
            end_of[i].append(e)
    couple = {}
    for h, p in people.items():
        for fh in p['parent_family_list'][:1]:
            couple[pid[h]] = {'pai': pid.get(families[fh]['father_handle']), 'mae': pid.get(families[fh]['mother_handle'])}
    link_of = defaultdict(list)
    weak, vague = set(), []
    for e in links:
        found = fragile_links(e['elo'], e['ids'], couple)
        weak |= found
        if not found:
            vague.append(e['elo'][:80])
        involved = sorted({i for c, k in found for i in (c, couple[c][k]) if i}) or e['ids']
        item = {k: e[k] for k in ('elo', 'problema', 'resolve')}
        for i in involved:
            link_of[i].append(item)

    tree, files, no_link = {}, {}, []
    for h, p in people.items():
        life = [event(r, [h]) for r in p['event_ref_list']]
        unions, parents = [], []
        for fh in p['family_list']:
            f = families[fh]
            other = f['mother_handle'] if f['father_handle'] == h else f['father_handle']
            use(f['citation_list'], h, 'União')
            life += [event(r, [h], pid.get(other)) for r in f['event_ref_list']]
            unions.append({'id': f['gramps_id'], 'com': pid.get(other), 'filhos': [pid[r['ref']] for r in f['child_ref_list']],
                           'c': [cid[c] for c in f['citation_list']]})
            for r in f['child_ref_list']:
                use(r['citation_list'], h, 'Filiação de ' + person_name(people[r['ref']]['primary_name']))
        for fh in p['parent_family_list']:
            f = families[fh]
            ref = next(r for r in f['child_ref_list'] if r['ref'] == h)
            use(ref['citation_list'], h, 'Filiação')
            if not ref['citation_list']:
                no_link.append(p['gramps_id'])
            sure = max((cits[c]['confidence'] for c in ref['citation_list']), default=None)
            parents.append({'conf': sure, 'id': f['gramps_id'], 'pai': pid.get(f['father_handle']), 'mae': pid.get(f['mother_handle']),
                            'irmaos': [pid[r['ref']] for r in f['child_ref_list'] if r['ref'] != h],
                            'c': [cid[c] for c in ref['citation_list']],
                            'cf': [cid[c] for c in f['citation_list']]})
        use(p['citation_list'], h, 'Pessoa')
        for n in [p['primary_name'], *p['alternate_names']]:
            use(n['citation_list'], h, 'Nome')
        life = sorted(filter(None, life), key=lambda e: (e['a'] is None, e['s'], e['id']))
        i = p['gramps_id']

        def when(*types):
            return next((e for t in types for e in life if e['t'] == t and e['d'] and not e['papel']), None)
        born, died = when('Nascimento', 'Batismo'), when('Óbito', 'Sepultamento')
        kin = {r: {**t[h], 'k': kinship(t[h]['g'], p['gender'])} for r, t in trees.items() if h in t}
        if not kin:  # irmãos da linha direta: diz de quem é irmão
            for r, t in trees.items():
                line = [x['ref'] for fh in p['parent_family_list'] for x in families[fh]['child_ref_list']
                        if x['ref'] in t]
                if line:
                    kin[r] = {'k': ({0: 'irmã de ', 1: 'irmão de '}.get(p['gender'], 'irmão ou irmã de ')
                                    + person_name(people[line[0]]['primary_name'])), 'r': t[line[0]]['r']}
        tree[i] = {'n': person_name(p['primary_name']), 's': p['gender'],
                   'alt': [person_name(n) for n in p['alternate_names']],
                   'nasc': born and born['d'], 'obito': died and died['d'],
                   'an': born and born['a'], 'ao': died and died['a'],
                   'pais': parents and {'pai': parents[0]['pai'], 'mae': parents[0]['mae'],
                                        'fonte': bool(parents[0]['c']), 'conf': parents[0]['conf'],
                                        'fraco': [k for k in ('pai', 'mae') if (i, k) in weak]} or None,
                   'unioes': [[u['com'], u['filhos']] for u in unions], 'kin': kin,
                   'ponta': [e['key'] for e in end_of.get(i, [])], 'fragil': i in link_of}
        files[i] = {'id': i, 'vida': life, 'pais': parents, 'unioes': unions,
                    'pontas': end_of.get(i, []), 'elos': link_of.get(i, []),
                    'notas': [note[n] for n in p['note_list'] if note.get(n)]}

    docs = []
    for h, c in cits.items():
        s = d['sources'][c['source_handle']]
        where = set(doc_places[h]) | ({parish(s['title'])} - {None})
        docs.append({
            'id': c['gramps_id'], 'fonte': s['title'], 'autor': s['author'], 'pub': s['pubinfo'], 'ref': c['page'],
            **locators(c['page'], s['pubinfo']),
            'original': originais.links(c['page'], s['title'], s['pubinfo'],
                                        [d['notes'][n]['text']['string'] for n in c['note_list']] + [c.get('url', '')],
                                        [], {}),
            'conf': c['confidence'], 'data': show_date(c['date']),
            'ano': year(c['date']), 's': c['date'].get('sortval', 0), 'tipo': doc_type(s['title']),
            'lugares': sorted(where), 'texto': [note[n] for n in c['note_list'] if note.get(n)],
            'img': [i for r in c['media_list'] if (i := d['media'][r['ref']]['gramps_id']) in media],
            'pessoas': [[pid[p], w] for p, w in uses[h].items()]})
    docs.sort(key=lambda x: (x['ano'] is None, x['s'], x['id']))
    for p in files:
        files[p]['docs'] = [[x['id'], w] for x in docs for q, w in x['pessoas'] if q == p]

    timeline = sorted(shown.values(), key=lambda e: (e['a'] is None, e['s'], e['id']))
    spots = {p['gramps_id']: {'n': place[h], 'pos': coordinates(p)}
             for h, p in d['places'].items() if h in used_places}

    cited = {i for x in docs for i in x['img']}
    known = set(tree)
    build = {
        'arvore': {k: len(v) for k, v in data.items()},
        'site': {'pessoas': len(tree), 'eventos': len(timeline),
                 'documentos': len(docs), 'com_imagem': sum(bool(x['img']) for x in docs),
                 'com_imagem_e_texto': sum(bool(x['img'] and x['texto']) for x in docs), 'midias': len(media),
                 'com_link_original': sum(bool(x['original']['links']) and not x['original']['busca'] for x in docs),
                 'eventos_no_mapa': sum(bool(e['g'] and spots[e['g']]['pos']) for e in timeline)},
        'ignorados': {'eventos_upd': skipped_events, 'midias_com_endereco_externo': broken,
                      'midias_de_tipo_desconhecido': unknown},
        'avisos': {'documentos_so_com_site_da_fonte': [x['id'] for x in docs if x['original']['busca']],
                   'documentos_sem_link': [x['id'] for x in docs if not x['original']['links']],
                   'filiacao_sem_citacao': sorted(set(no_link)), 'midias_sem_citacao': sorted(set(media) - cited),
                   'elos_frageis_sem_ligacao': vague,
                   'eventos_sem_pessoa': [], 'codigos_ausentes_na_arvore': sorted(
                       ({i for e in ends for i in e['ids']} | {i for e in links for i in e['ids']}) - known)},
        'pontas': len(ends), 'elos_frageis': len(links), 'raizes': list(roots), 'confianca': CONFIDENCE}
    build['avisos']['eventos_sem_pessoa'] = sorted(
        {e['gramps_id'] for e in events.values()} - set(shown) - set(skipped_events))
    build['avisos']['lugares_sem_coordenadas'] = sorted(i for i, p in spots.items() if not p['pos'])
    return {'tree': tree, 'people': files, 'docs': docs, 'media': media, 'events': timeline, 'places': spots,
            'build': build}


def next_steps(m: dict, ends: list, links: list) -> list:
    """Pontas e elos em ordem do que mais abre a árvore; as ligações de cada elo vêm do modelo já montado."""
    couple = {i: {k: (p['pais'] or {}).get(k) for k in ('pai', 'mae')} for i, p in m['tree'].items()}
    weak = {n: fragile_links(e['elo'], e['ids'], couple) for n, e in enumerate(links)}
    return proximos.steps(m['tree'], ends, links, weak, m['build']['raizes'])


def verify(m: dict) -> list:
    """Contagens do site contra as da árvore, descontado o que foi ignorado e listado."""
    b, g, bad = m['build'], m['build']['arvore'], []
    for label, got, want in (
            ('pessoas', b['site']['pessoas'], g['people']),
            ('documentos', b['site']['documentos'], g['citations']),
            ('eventos', b['site']['eventos'] + len(b['ignorados']['eventos_upd'])
             + len(b['avisos']['eventos_sem_pessoa']), g['events']),
            ('mídias', b['site']['midias'] + len(b['ignorados']['midias_com_endereco_externo'])
             + len(b['ignorados']['midias_de_tipo_desconhecido']), g['media'])):
        if got != want:
            bad.append(f'{label}: site {got}, árvore {want}')
    return bad


_PDF = Lock()


# -- arquivos ---------------------------------------------------------------
def derive(raw: bytes, ext: str, folder: Path, cs: str) -> dict:
    """Original, versão de leitura e miniatura. De um PDF, só a primeira página."""
    from PIL import Image, ImageOps
    (folder / f'{cs}.{ext}').write_bytes(raw)
    info = {'paginas': 0}
    if ext == 'txt':
        return info
    if ext == 'pdf':
        import pypdfium2
        with _PDF:                                  # o PDFium não aceita dois fios ao mesmo tempo
            pdf = pypdfium2.PdfDocument(raw)
            info['paginas'], page = len(pdf), pdf[0].render(scale=150 / 72).to_pil()
            pdf.close()
        buffer = io.BytesIO()
        page.save(buffer, 'PNG')
        raw = buffer.getvalue()
    im = ImageOps.exif_transpose(Image.open(io.BytesIO(raw))).convert('RGB')
    for side, name, quality in ((READ, 'leitura', 82), (THUMB, 'mini', 74)):
        im.thumbnail((side, side), Image.LANCZOS)
        im.save(folder / f'{cs}.{name}.webp', quality=quality, method=4)
        if name == 'leitura':
            info.update(w=im.width, h=im.height)
    return info


def link_or_copy(a: Path, b: Path) -> None:
    try:
        os.link(a, b)
    except OSError:                                 # pendrive, pasta de rede ou outro disco
        shutil.copy2(a, b)


def build_media(files: dict, media: dict, new: Path, old: Path | None) -> tuple[dict, int]:
    """Reaproveita o que tem o mesmo checksum na versão anterior."""
    folder = new / 'media'
    folder.mkdir()
    cache = {}
    if old and (old / 'media.json').exists():
        cache = {m['cs']: m for m in json.loads((old / 'media.json').read_text(encoding='utf-8')).values()}
    done, todo = {}, {}
    for m in media.values():
        cs, ext = m['cs'], m['ext']
        names = [f'{cs}.{ext}'] + ([] if ext == 'txt' else [f'{cs}.leitura.webp', f'{cs}.mini.webp'])
        if cs in done or cs in todo:
            continue
        if cs in cache and all((old / 'media' / n).exists() for n in names):
            for n in names:
                link_or_copy(old / 'media' / n, folder / n)
            done[cs] = {k: v for k, v in cache[cs].items() if k in ('w', 'h', 'paginas')}
        else:
            todo[cs] = m
    # O Pillow libera o GIL ao converter.
    with ThreadPoolExecutor(min(WORKERS, os.cpu_count() or 1)) as pool:
        done.update(zip(todo, pool.map(lambda m: derive(files[m['h']].read_bytes(), m['ext'], folder, m['cs']), todo.values())))
    return {i: {'cs': m['cs'], 'ext': m['ext'], 'desc': m['desc'], **done[m['cs']]} for i, m in media.items()}, len(todo)


def dump(path: Path, value) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')


def current(out: Path) -> Path | None:
    """Pasta da versão em vigor, ou None."""
    try:
        name = (out / 'atual.txt').read_text(encoding='utf-8').strip()
    except OSError:
        return None
    folder = out / 'versoes' / name
    return folder if re.fullmatch(STAMP, name) and folder.is_dir() else None


def publish(files: dict, m: dict, out: Path) -> tuple[Path, int]:
    releases = out / 'versoes'
    releases.mkdir(parents=True, exist_ok=True)
    old = current(out)
    stamp = datetime.now()
    new = Path(tempfile.mkdtemp(prefix='.parcial-', dir=releases))
    try:
        shutil.copytree(WEB, new, dirs_exist_ok=True)
        media, fresh = build_media(files, m['media'], new, old)
        (new / 'people').mkdir()
        for i, p in m['people'].items():
            dump(new / 'people' / f'{i}.json', p)
        dump(new / 'tree.json', m['tree'])
        dump(new / 'docs.json', m['docs'])
        # Same change marker as hoje.js, including astral code points (charCodeAt(0)).
        (new / 'docs').mkdir()
        index = []
        for doc in m['docs']:
            ident = doc['id']
            if not re.fullmatch(r'[A-Za-z0-9_-]+', ident):
                raise ValueError('Identificador de documento inválido')
            dump(new / 'docs' / f'{ident}.json', doc)
            key = [doc[k] for k in ('ref', 'data', 'texto', 'img', 'conf')]
            n = 5381
            for ch in json.dumps(key, ensure_ascii=False, separators=(',', ':')):
                unit = ord(ch)
                if unit > 0xffff:
                    unit = 0xd800 + ((unit - 0x10000) >> 10)
                n = (n * 33 ^ unit) & 0xffffffff
            index.append({**{k: v for k, v in doc.items() if k in ('id', 'tipo', 'data', 'img', 'fonte', 'conf', 'original', 'ref')}, 'marca': n})
        dump(new / 'docs-index.json', index)
        dump(new / 'docs-search.json', [
            {k: doc.get(k) for k in ('id', 'ano', 'lugares', 'pessoas', 'autor', 'pub')}
            | {'busca': ' '.join(doc['texto'])}
            for doc in m['docs']
        ])
        dump(new / 'media.json', media)
        dump(new / 'eventos.json', {'eventos': m['events'], 'lugares': m['places']})
        for part in ('pesquisa', 'notas'):
            dump(new / f'{part}.json', m.get(part, {}))
        dump(new / 'build.json', {'gerado': stamp.isoformat(timespec='seconds'), **m['build']})
        new.chmod(0o755)
        final = releases / stamp.strftime('%Y%m%d-%H%M%S-%f')
        new.rename(final)
    except BaseException:
        shutil.rmtree(new, ignore_errors=True)
        raise
    pointer = out / 'atual.novo'
    pointer.write_text(final.name, encoding='utf-8')
    os.replace(pointer, out / 'atual.txt')
    for stale in sorted(p for p in releases.iterdir() if re.fullmatch(STAMP, p.name))[:-KEEP]:
        shutil.rmtree(stale, ignore_errors=True)    # no Windows um arquivo aberto impede; sai na próxima
    return final, fresh


def fingerprint(data: dict, ends: list, links: list, extra: dict | None = None) -> str:
    """Muda quando mudam a árvore, as pontas abertas, as notas, a cobertura ou o próprio site."""
    h = hashlib.sha256()
    for kind in sorted(data):
        for row in sorted(json.dumps(x, sort_keys=True) for x in data[kind]):
            h.update(row.encode())
    h.update(json.dumps([ends, links, extra], sort_keys=True).encode())
    code = [Path(x).resolve() for x in (__file__, arvore_local.__file__, *(m.__file__ for m in (originais, pesquisa, pontas, proximos, semlugar)))]
    for f in code + sorted(p for p in WEB.rglob('*') if p.is_file()):
        h.update(f.read_bytes())
    return h.hexdigest()


def gerar(pasta: Path, forcar: bool = False) -> tuple[Path, dict | None]:
    """Gera o site da pasta se algo mudou. Devolve (pasta da versão, relatório ou None se nada mudou)."""
    out = pasta / 'site'
    tree = arvore_local.ler(pasta)
    errors, _ = arvore_local.conferir(tree)
    if errors:
        raise arvore_local.Erro('a árvore tem erros: ' + '; '.join(errors[:5]))
    if not tree['raizes']:
        raise arvore_local.Erro('falta dizer quem é a pessoa inicial: «raizes» está vazio em arvore.json')
    data = arvore_local.converter(tree, pasta)
    files = {m['handle']: Path(m['path']) for m in data['media']}
    for m in data['media']:                         # o caminho completo não entra no site
        m['path'] = tree['midias'][m['handle']].get('arquivo', '')
    people = {p['handle']: p for p in data['people']}
    families = {f['handle']: f for f in data['families']}
    status = pasta / 'PONTAS.md'
    text = pontas.atualizado(status.read_text(encoding='utf-8-sig') if status.exists() else pontas.MODELO, people, families, tree['raizes'])
    ends, links = read_status(text)
    extra = pesquisa.gather(data, text, (pontas.START, pontas.END), person_name, coordinates, pasta / 'notas', pasta / 'COBERTURA.md')
    mark, last = fingerprint(data, ends, links, {**extra, 'raizes': tree['raizes'], 'titulo': tree['titulo']}), current(out)
    if last and not forcar:
        try:
            if json.loads((last / 'build.json').read_text(encoding='utf-8')).get('entrada') == mark:
                return last, None
        except (OSError, ValueError):
            pass
    m = model(data, ends, links, tuple(tree['raizes']))
    m['build'].update(entrada=mark, titulo=tree['titulo'])
    extra['pesquisa']['elos'] = links
    extra['pesquisa']['passos'] = next_steps(m, ends, links)
    extra['pesquisa']['sem_lugar'] = semlugar.review(data, show_date, LABELS, ((extra['pesquisa'].get('cobertura') or {}).get('paroquias') or {}).values())
    m.update(pesquisa=extra['pesquisa'], notas=extra['notas'])
    m['build']['avisos']['partes_nao_lidas'] = extra['problemas']
    if bad := verify(m):
        raise ValueError('contagens divergem: ' + '; '.join(bad))
    return publish(files, m, out)[0], m['build']


def main() -> int:
    arvore_local.utf8()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('pasta', type=Path, nargs='?', default=arvore_local.PASTA)
    ap.add_argument('--forcar', action='store_true', help='gera mesmo que nada tenha mudado')
    args = ap.parse_args()
    try:
        final, b = gerar(args.pasta.resolve(), args.forcar)
    except (OSError, ValueError, IndexError) as e:
        print(f'ERRO: site não atualizado: {e}', file=sys.stderr)
        return 2
    if not b:
        print('Nada mudou; site mantido.')
        return 0
    print(f"{final}\nsite: {b['site']}")
    for group in ('ignorados', 'avisos'):
        for k, v in b[group].items():
            if v:
                print(f"{group} {k}: {len(v)} ({', '.join(v[:8])}{'…' if len(v) > 8 else ''})")
    return 0


if __name__ == '__main__':
    sys.exit(main())
