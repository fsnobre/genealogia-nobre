"""Dados da vista Pesquisa e das notas. Só lê: PONTAS.md, notas/ e COBERTURA.md da pasta da família.

Cada fonte é independente: se uma pasta faltar, a parte dela vem como None e o site avisa.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from pathlib import Path
import re
import unicodedata

YEAR = 365.2425


def fold(text: str) -> str:
    return ''.join(c for c in unicodedata.normalize('NFD', text) if not unicodedata.combining(c)).lower()


def cells(line: str) -> list:
    return [c.strip() for c in re.split(r'(?<!\\)\|', line.strip())[1:-1]]


def plain(text: str) -> str:
    """Tira links, negrito e crases do Markdown; fica o texto que se lê."""
    text = re.sub(r'!?\[((?:[^\[\]]|\[[^\]]*\])*)\]\([^)]*\)', r'\1', text)
    text = re.sub(r'\[\[(?:[^\]|]*\\?\|)?([^\]]*)\]\]', r'\1', text)
    return re.sub(r'\*\*|`', '', text).strip()


def tables(text: str):
    """(cabeçalho, linhas) de cada tabela Markdown."""
    head, rows = None, []
    for line in [*text.splitlines(), '']:
        if line.lstrip().startswith('|'):
            row = cells(line)
            if head is None:
                head = row
            elif not all(re.fullmatch(r':?-+:?', c) for c in row):
                rows.append(row)
        elif head is not None:
            yield head, rows
            head, rows = None, []


# -- PONTAS.md ---------------------------------------------------------------
def verdict(text: str) -> dict:
    """Vale a última palavra: contestação seguida de validação ou comprovação está resolvida."""
    good = max(text.rfind('Validado por'), text.rfind('Comprovado por'))
    bad = text.rfind('Contestado por')
    return {'validada': good > bad, 'contestada': bad > good}


def status(text: str, start: str, end: str) -> dict:
    """Pontas com a linha (seção) e o grau, mais o parágrafo «Próxima pesquisa»."""
    ends, section = [], ''
    for line in text.split(start, 1)[1].split(end, 1)[0].splitlines():
        if line.startswith('## '):
            section = re.sub(r'\s*\(.*', '', line[3:]).strip()
        elif line.startswith('|') and not line.startswith(('|---', '| IDs ')):
            c = cells(line)
            ends.append({'key': c[0], 'linha': section, 'rotulo': c[1], 'grau': c[2], 'de': c[3], 'sabe': c[4],
                         'proximo': c[5], 'validacao': c[6], 'revisto': c[7],
                         **verdict(c[6])})
    following = re.search(r'\*\*Próxima pesquisa\.\*\*\s*(.+)', text)
    return {'pontas': ends, 'proxima': following[1].strip() if following else ''}


# -- notas -------------------------------------------------------------------
def front(text: str) -> tuple[dict, str]:
    """Cabeçalho YAML simples (chave: valor) e o corpo da nota."""
    m = re.match(r'---\n(.*?)\n---\n?', text, re.S)
    if not m:
        return {}, text
    pairs = (line.split(':', 1) for line in m[1].splitlines() if re.match(r'\w[\w-]*:', line))
    return {k.strip(): v.strip().strip('"\'') for k, v in pairs}, text[m.end():]


def conclusions(pasta: Path) -> list:
    out = []
    for f in sorted((pasta / 'conclusoes').glob('*.md')):
        body = front(f.read_text(encoding='utf-8-sig'))[1]
        title = re.search(r'^# (.+)', body, re.M)
        said = re.search(r'\*\*Conclusão:\*\*\s*(.+?)(?:\s*·\s*\*\*Certeza:\*\*\s*(.+?))?(?:\s*·\s*\*\*Data e autor:\*\*\s*(.+))?$', body, re.M)
        name = re.sub(r'^(Conclusão|Pergunta em aberto)\s*[—:-]\s*', '', title[1]) if title else f.stem
        sure = plain(said[2] or '') if said else ''
        level = re.match(r'não provad[ao]|provad[ao]|provável|possível', sure)
        out.append({'id': f.stem, 'titulo': plain(name), 'conclusao': plain(said[1]) if said else '',
                    'certeza': re.sub('ado$', 'ada', level[0]) if level else sure or 'em aberto', 'data': plain(said[3] or '') if said else '',
                    'ids': sorted(set(re.findall(r'\bI\d{4,6}\b', title[1] if title else ''))), 'texto': body.strip()})
    return out


COLUMNS = {'nome': r'^(pessoa|nome)\b(?!.*papel)', 'papel': r'^papel', 'evento': r'^evento', 'data': r'^data$',
           'parentesco': r'^parentesco', 'cota': r'^(cota|imagem)', 'lugar': r'^(local|lugar|onde|bairro)', 'grupo': r'^grupo$'}
SHORT = {'miz': 'martins', 'mis': 'martins', 'frz': 'fernandes', 'glz': 'goncalves', 'gls': 'goncalves', 'roiz': 'rodrigues',
         'mel': 'manoel', 'manuel': 'manoel', 'ma': 'maria', 'dos': 'domingos', 'joam': 'joao', 'izabel': 'isabel',
         'joze': 'jose', 'joseph': 'jose', 'anna': 'ana', 'chaterina': 'catarina', 'catherina': 'catarina', 'catharina': 'catarina',
         'afonso': 'affonso', 'alz': 'alvares', 'pz': 'pires', 'piz': 'pires', 'franco': 'francisco', 'anto': 'antonio'}
ROLE = [('padrinho', r'padrinh|madrinh|compadre|comadre'), ('testemunha', r'test'), ('outro', r'')]


def alike(name: str) -> str:
    """Chave para juntar grafias do mesmo nome. Aproxima nomes, não identifica pessoas."""
    name = re.sub(r'\(.*?\)|,.*|;.*', '', name)
    name = fold(re.sub(r'[\[\]?*«»"]', '', name).replace('ª', 'a').replace('º', 'o'))
    first, *rest = re.sub(r'(?<=\w)\.(?=\w)|\.', '', name).split() or ['']
    words = [SHORT.get(first, first)] + [SHORT.get(w, w) for w in rest if w not in ('de', 'da', 'do', 'dos', 'das', 'e')]
    return ' '.join(words)


def witnesses(pasta: Path) -> dict:
    """Ocorrências das tabelas com colunas de nome e papel, nas notas de pesquisa."""
    rows, notes = [], Counter()
    for f in sorted((pasta / 'pesquisas').rglob('*.md')):
        note = f.relative_to(pasta / 'pesquisas').with_suffix('').as_posix()
        for n, (head, body) in enumerate(tables(f.read_text(encoding='utf-8-sig'))):
            at = {k: next((i for i, h in enumerate(head) if re.search(rx, fold(plain(h)))), None) for k, rx in COLUMNS.items()}
            if at['nome'] is None or at['papel'] is None or at['evento'] is None and at['data'] is None:
                continue
            for r in body:
                if len(r) != len(head):
                    continue
                one = {k: plain(r[i]) if i is not None else '' for k, i in at.items()}
                if not one['nome'] or one['nome'] in '—-':
                    continue
                kind = next(t for t, rx in ROLE if re.search(rx, fold(one['papel'])))
                when = one['data'] or one['evento']
                years = re.findall(r'\b1[5-9]\d\d\b', when)
                one = {k: v for k, v in one.items() if v and v != '—'}
                rows.append({**one, 'tipo': kind, 'chave': alike(one['nome']), 'ano': int(years[0]) if years else None,
                             'nota': note, 'ato': f"{note}#{n}#{one.get('data', '')}#{one.get('evento', '')}"})
                notes[note] += 1
    acts = {a: i for i, a in enumerate(dict.fromkeys(r['ato'] for r in rows))}
    for r in rows:
        r['ato'] = acts[r['ato']]
    return {'linhas': rows, 'notas': dict(notes)}


def notes(folder: Path) -> list:
    """Notas publicáveis: só as que têm `titulo` ou `lugar` no cabeçalho."""
    out = []
    for f in sorted(folder.glob('*.md')) if folder.is_dir() else []:
        meta, body = front(f.read_text(encoding='utf-8-sig'))
        if meta.get('titulo') or meta.get('lugar'):
            out.append({'id': f.stem, **meta, 'texto': body.strip()})
    return out


# -- cobertura dos livros ----------------------------------------------------
KINDS = {'batismo': 'Batismos', 'nascimento': 'Nascimentos', 'casamento': 'Casamentos', 'obito': 'Óbitos', 'sepultamento': 'Óbitos'}


def coverage(path: Path) -> dict:
    """COBERTURA.md: tabela com Lugar, Livro ou coleção, Tipo, De, Até, Imagens lidas, Completo e Resultado."""
    rows, need = [], ['lugar', 'livro', 'tipo', 'de', 'ate', 'imagens', 'completo', 'resultado']
    for head, body in tables(path.read_text(encoding='utf-8-sig')):
        names = [fold(plain(h)).split()[0] if h.strip() else '' for h in head]
        if names != need:
            continue
        for r in body:
            if len(r) != len(need):
                raise ValueError(f'COBERTURA.md: linha com {len(r)} colunas em vez de {len(need)}: {r[0]}')
            r = [plain(c) for c in r]
            place, book, kind, start, end, images, full, result = r
            year = lambda c: int(m[0]) if (m := re.search(r'\b1[4-9]\d\d\b|\b20\d\d\b', c)) else None
            a, b = year(start), year(end) or year(start)
            rows.append({'arquivo': '', 'paroquia': place, 'serie': kind, 'cota': f'imagens {images}' if images not in ('', '—') else '',
                         'tipo': next((v for k, v in KINDS.items() if k in fold(kind)), 'Outros'), 'livros': [book], 'de': a, 'ate': b,
                         'oque': book, 'registro': result, 'tudo': fold(full).startswith('sim')})
    return {'linhas': rows, 'paroquias': {r['paroquia']: r['paroquia'] for r in sorted(rows, key=lambda r: fold(r['paroquia']))}}


# -- alertas -----------------------------------------------------------------
def bounds(value: dict | None) -> tuple | None:
    """Primeiro e último dia possíveis, em dias. Um alerta só vale se falhar em todo o intervalo."""
    value = value or {}
    v = value.get('dateval') or []
    if len(v) < 3 or not v[2]:
        return None

    def ends(d, m, y):
        base = y * YEAR
        if not m:
            return base, base + 365
        base += (m - 1) * 30.44
        return (base + d, base + d) if d else (base + 1, base + 31)

    a, b = ends(*v[:3])
    mod = value.get('modifier', 0)
    if mod in (4, 5) and len(v) >= 7 and v[6]:
        return a, ends(*v[4:7])[1]
    if mod == 1:
        return float('-inf'), a
    if mod == 2:
        return b, float('inf')
    if mod == 3 or value.get('quality'):
        return a - 10 * YEAR, b + 10 * YEAR
    return (a, b) if mod == 0 else None


AFTER = {'Death', 'Burial', 'Cremation', 'Probate', 'Will'}   # podem vir depois da morte
BEFORE_OK = {'Birth'}


def alerts(data: dict, name) -> list:
    """Incoerências para conferir no original. Não corrige nada."""
    people = {p['handle']: p for p in data['people']}
    families = {f['handle']: f for f in data['families']}
    events = {e['handle']: e for e in data['events']}
    out, n = [], lambda h: name(people[h]['primary_name'])

    def warn(level, kind, text, *who):
        out.append({'nivel': level, 'tipo': kind, 'texto': text, 'ids': [people[h]['gramps_id'] for h in who]})

    def dated(refs, *types):
        return [b for r in refs if r['role'] in ('Primary', 'Family') and events[r['ref']]['type'] in types
                and (b := bounds(events[r['ref']]['date']))]

    born, died = {}, {}
    for h, p in people.items():
        birth, bapt = (dated(p['event_ref_list'], t) for t in ('Birth', 'Baptism'))
        dead, buried = (dated(p['event_ref_list'], t) for t in ('Death', 'Burial'))
        if birth:
            born[h] = birth[0]
        elif bapt:                      # quase sempre até dois anos depois do nascimento
            born[h] = (bapt[0][0] - 2 * YEAR, bapt[0][1])
        if dead:
            died[h] = dead[0]
        elif buried:
            died[h] = (buried[0][0] - 15, buried[0][1])
        for kind, label in (('Birth', 'nascimento'), ('Death', 'óbito'), ('Baptism', 'batismo'), ('Burial', 'sepultamento')):
            # Batismo em casa, por necessidade, e depois sob condição na igreja são dois atos legítimos.
            many = [r for r in p['event_ref_list'] if r['role'] == 'Primary' and events[r['ref']]['type'] == kind
                    and not (kind == 'Baptism' and 'sob condi' in fold(events[r['ref']]['description']))]
            if len(many) > 1:
                warn('conferir', 'Evento repetido', f'{n(h)} tem {len(many)} eventos de {label}.', h)
        if birth and bapt:
            if bapt[0][1] < birth[0][0]:
                warn('impossível', 'Ordem das datas', f'{n(h)}: batismo antes do nascimento.', h)
            elif bapt[0][0] - birth[0][1] > 3 * YEAR:
                warn('conferir', 'Batismo tardio', f'{n(h)}: batismo mais de três anos depois do nascimento.', h)
        if dead and buried and buried[0][1] < dead[0][0]:
            warn('impossível', 'Ordem das datas', f'{n(h)}: sepultamento antes do óbito.', h)
        b, d = born.get(h), died.get(h)
        if b and d:
            if d[1] < b[0]:
                warn('impossível', 'Ordem das datas', f'{n(h)}: óbito antes do nascimento.', h)
            elif d[0] - b[1] > 105 * YEAR:
                warn('improvável', 'Idade', f'{n(h)}: mais de 105 anos entre nascimento e óbito.', h)
        refs = p['event_ref_list'] + [r for f in p['family_list'] for r in families[f]['event_ref_list']]
        for r in refs:
            e = events[r['ref']]
            when = bounds(e['date'])
            if e['type'].startswith('_') or r['role'] not in ('Primary', 'Family') or not when:
                continue
            what = LABEL.get(e['type'], e['type']).lower()
            if d and e['type'] not in AFTER and when[0] > d[1] + 1:
                warn('impossível', 'Depois da morte', f'{n(h)}: {what} depois do óbito.', h)
            if b and e['type'] not in BEFORE_OK | AFTER | {'Baptism'} and when[1] < b[0]:
                warn('impossível', 'Antes do nascimento', f'{n(h)}: {what} antes do nascimento.', h)
            if b and e['type'] == 'Marriage' and 0 <= when[1] - b[0] < 13 * YEAR:
                warn('improvável', 'Idade', f'{n(h)}: casamento antes dos 13 anos.', h)

    for f in families.values():
        kids = [r['ref'] for r in f['child_ref_list']]
        for k in kids:
            if k not in born:
                continue
            low, high = born[k]
            for h, role, young, old, grace in ((f['mother_handle'], 'mãe', 13, 50, 2), (f['father_handle'], 'pai', 14, 75, 300)):
                if not h:
                    continue
                if h in born:
                    if high < born[h][0]:
                        warn('impossível', 'Idade dos pais', f'{n(k)} nasce antes de {n(h)} ({role}).', k, h)
                    elif high - born[h][0] < young * YEAR:
                        warn('improvável', 'Idade dos pais', f'{n(h)} teria menos de {young} anos no nascimento de {n(k)}.', h, k)
                    elif low - born[h][1] > old * YEAR:
                        warn('improvável', 'Idade dos pais', f'{n(h)} teria mais de {old} anos no nascimento de {n(k)}.', h, k)
                if h in died and low > died[h][1] + grace:
                    warn('impossível', 'Depois da morte', f'{n(k)} nasce depois da morte de {n(h)} ({role}).', k, h)
        exact = sorted((dated(people[k]['event_ref_list'], 'Birth')[0], k) for k in kids if dated(people[k]['event_ref_list'], 'Birth'))
        for (a, x), (b, y) in zip(exact, exact[1:]):
            if b[1] - a[0] < 240 and b[0] - a[1] > 3:
                warn('improvável', 'Irmãos próximos', f'{n(x)} e {n(y)}, irmãos, nascem com menos de oito meses de diferença.', x, y)

    same = defaultdict(list)
    for h in people:
        if len(key := alike(n(h))) > 3 and ' ' in key:
            same[key].append(h)
    # Aparentados em linha reta com o mesmo nome (avô e neto) não são duplicados.
    def above(h):
        seen, todo = set(), [h]
        while todo:
            for fh in people[todo.pop()]['parent_family_list']:
                for x in (families[fh]['father_handle'], families[fh]['mother_handle']):
                    if x and x not in seen:
                        seen.add(x)
                        todo.append(x)
        return seen
    for group in same.values():
        for i, a in enumerate(group):
            for b in group[i + 1:]:
                if a in above(b) or b in above(a):
                    continue
                parents = set(people[a]['parent_family_list']) & set(people[b]['parent_family_list'])
                if a in born and b in born:
                    if born[a][0] > born[b][1] + YEAR or born[b][0] > born[a][1] + YEAR:
                        continue
                    warn('conferir', 'Possível duplicado', f'{n(a)} e {n(b)}: mesmo nome e nascimento na mesma época.', a, b)
                elif parents or {alike(n(s)) for s in mates(a, people, families)} & {alike(n(s)) for s in mates(b, people, families)}:
                    warn('conferir', 'Possível duplicado', f"{n(a)} e {n(b)}: mesmo nome e {'mesmos pais' if parents else 'cônjuge de mesmo nome'}.", a, b)
    order = {'impossível': 0, 'improvável': 1, 'conferir': 2}
    seen = {(x['nivel'], x['tipo'], x['texto'], tuple(x['ids'])): x for x in out}
    return sorted(seen.values(), key=lambda x: (order[x['nivel']], x['tipo'], x['texto']))


def mates(h: str, people: dict, families: dict) -> set:
    return {x for f in people[h]['family_list'] for x in (families[f]['father_handle'], families[f]['mother_handle'])
            if x and x != h}


def same_places(data: dict, position) -> list:
    """Fichas de lugar com o mesmo nome ou as mesmas coordenadas."""
    title = {p['handle']: p['title'] or p['name']['value'] for p in data['places']}
    group = defaultdict(list)
    for p in data['places']:
        key = position(p) or fold(title[p['handle']]).replace('brazil', 'brasil')
        group[key].append(f"{title[p['handle']]} ({p['gramps_id']})")
    return [{'nivel': 'conferir', 'tipo': 'Lugar repetido', 'texto': 'Fichas do mesmo lugar: ' + '; '.join(sorted(v)) + '.', 'ids': []}
            for v in group.values() if len(v) > 1]


LABEL: dict = {}   # rótulos em português, preenchido por gerar.py


def gather(data: dict, text: str, marks: tuple, name, position, pasta: Path, cover: Path) -> dict:
    """Tudo que não vem do modelo principal. Falha de leitura vira None mais um aviso."""
    problems = []

    def attempt(label, make, *args):
        try:
            return make(*args)
        except (OSError, ValueError) as e:
            problems.append(f'{label}: {type(e).__name__}')
            return None

    def folder(sub):
        if not pasta.is_dir():
            raise FileNotFoundError(pasta)
        return notes(pasta / sub)

    return {
        'pesquisa': {**status(text, *marks), 'alertas': alerts(data, name) + same_places(data, position),
                     'conclusoes': attempt('conclusões', lambda: conclusions(pasta) if pasta.is_dir() else folder('')),
                     'padrinhos': attempt('padrinhos', lambda: witnesses(pasta) if pasta.is_dir() else folder('')),
                     'cobertura': attempt('cobertura', coverage, cover)},
        'notas': {'historias': attempt('histórias', folder, 'historias'), 'lugares': attempt('lugares', folder, 'lugares'),
                  'curiosidades': attempt('curiosidades', folder, 'curiosidades')},
        'problemas': problems}
