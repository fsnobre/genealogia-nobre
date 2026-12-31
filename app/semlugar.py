"""Eventos sem lugar na árvore e o lugar que o texto ou a fonte deles sugere. É uma lista para conferir: nada é gravado.

Função pura. `base` diz de onde vem a sugestão e `forca` quanto ela vale:
direta (o próprio evento diz), provável (vem do livro ou do batismo) ou conferir (o texto só menciona o lugar).
"""
from __future__ import annotations

from collections import defaultdict
import re

from pesquisa import fold

SAINT = r'(?:Nossa Senhora|Santo|Santa|São|S\.)(?: [A-ZÀ-Ý][\wÀ-ÿ]+| d[aeo]s? [A-ZÀ-Ý][\wÀ-ÿ]+?| e){0,4}? d[aeo]s? '
NAME = r'(?:[A-ZÀ-Ý][\wÀ-ÿ]+(?: d[aeo]s? [A-ZÀ-Ý][\wÀ-ÿ]+| (?:Novo|Nova|Velha|Velho|Grande|Alegre|Preto|Verde)(?: d[aeo]s? [A-ZÀ-Ý][\wÀ-ÿ]+)?)*)'
IN = r'(?:em|n[ao]s?)'
LEAD = r'^(?:Casamento |Casaram )?(?:[Ee]m |[Nn][ao] )?(?:(?:[Mm]atriz|[Ii]greja|[Cc]apela)(?: matriz)? (?:d[aeo]s? )?)?'
BIRTH = [r'\b[Nn]atural e morador[a]? (?:em|n[ao]|d[aeo]) ', r'\b[Nn]atural d(?:e|a|o)(?: lugar d[aeo]| vila d[aeo])? ', rf'\b[Nn]asc(?:eu|ida|ido)\b[^.;]*? {IN} ']
BAPTISM = [rf'\b[Bb]atizad[oa]\b[^.;]*? {IN} (?:matriz de |igreja (?:matriz )?d[aeo] )?']
MARRIAGE = [rf'\b[Cc]asa(?:ram|mento)\b[^.;]*? {IN} ']
DEATH = [rf'\b(?:[Mm]orreu|[Ff]aleceu|[Ss]epultad[oa]|[Ee]nterrad[oa])\b[^.;]*? {IN} (?:matriz de |igreja (?:matriz )?d[aeo] )?']
HOME = [r'\b[Ff]regu[eê]s(?:a|es)? d[aeo] ', rf'\b[Mm]orador(?:a|es|as)? {IN} ', r'\b[Nn]atural e morador[a]? d[aeo] ']
WORK = [rf'^[A-ZÀ-Ý][\wÀ-ÿ]+ {IN} ', *HOME, ]
DIRECT = {'Birth': BIRTH, 'Baptism': BAPTISM, 'Marriage': MARRIAGE, 'Death': DEATH, 'Burial': DEATH, 'Residence': HOME,
          'Occupation': WORK, 'Emigration': [r'\b[Ee]mbarque em '], 'Immigration': [r'\b[Dd]esembar(?:que|cou) (?:n[ao] (?:porto )?)?em ']}
STARTS = {'Birth', 'Baptism', 'Marriage', 'Death', 'Burial', 'Residence', 'Emigration', 'Immigration'}   # «Vila Nova, comarca de Santa Fé»
BOOK = {'Birth': 'bati|bapt', 'Baptism': 'bati|bapt', 'Marriage': 'casament', 'Death': 'obito', 'Burial': 'obito'}
SURNAMES = {'silva', 'santos', 'oliveira', 'pereira', 'campos', 'rocha', 'castro', 'sampaio'}           # só valem com «em»
WIDE = {'brasil', 'portugal', 'espanha', 'italia', 'alemanha', 'africa', 'japao', 'polonia', 'siria', 'libano'}                     # largos demais para sugerir
NOT_PLACE = r'(?:Natural|Fregu[eê]s|Falecid|Viv[oa]|Morador|Casad|Solteir|Batizad|Filh|Viúv|Marid|Mulher|Padrinh|Sapateir|Data|Idade|Calculad|Estimad)'
LATER = r'^(?:Já (?:defunt|falecid)|Falecid[oa] antes)'                                                  # o texto fala de outro momento


def short(title: str) -> str:
    """«São Miguel de Vila Nova (comarca)» -> «Vila Nova»."""
    name = re.sub(r'\s*\(.*', '', title.split(',')[0]).strip()
    return re.sub(rf'^{SAINT}(?=[A-ZÀ-Ý])', '', name)


def from_source(title: str) -> str:
    m = re.match(r'Paróquia de (.+?),? regist', title)
    if not m:
        return ''
    annex = re.search(r'anexa de (.+)', m[1])
    return short(annex[1] if annex else m[1])


def gazetteer(places: list, sources: list, parishes) -> dict:
    """nome sem acento -> (nome, código do lugar ou None)."""
    out = {}
    for p in places:
        name = short(p['name']['value'])
        if str(p.get('place_type')) != 'Address' and fold(name) not in WIDE:
            out.setdefault(fold(name), (name, p['gramps_id']))
    for name in [from_source(s['title']) for s in sources] + [short(p) for p in parishes if not re.fullmatch(r'[A-Z]+\d+', p)]:
        if name:
            out.setdefault(fold(name), (name, None))
    return out


def suggest(kind: str, text: str, titles: list, known: dict, baptism: str = '') -> dict | None:
    """Sugestão para um evento. baptism: nome do lugar do batismo da mesma pessoa, se houver."""
    names = sorted(known, key=len, reverse=True)

    def at(rest):
        """Lugar escrito logo no início de rest, conhecido ou com cara de nome de lugar."""
        for tail in (rest, re.sub(rf'^{SAINT}(?=[A-ZÀ-Ý])', '', rest)):
            flat = fold(tail)
            if hit := next((n for n in names if re.match(rf'{re.escape(n)}(?!\w| d[aeo]s? [a-z]|-)', flat)), None):
                return known[hit][0]
        m = re.match(NAME, rest)
        return m[0] if m and fold(m[0]) not in WIDE and fold(m[0].split()[0]) not in ('sao', 'santa', 'santo', 'nossa', 'inquisicao') else None

    if not re.match(LATER, text):
        rest = re.sub(LEAD, '', text) if kind in STARTS else ''
        first = at(rest) if rest else None
        if first and fold(first) in known:
            return {'lugar': first, 'forca': 'direta', 'base': 'texto do evento'}
        for rx in DIRECT.get(kind, ()):
            for m in re.finditer(rx, text):
                if place := at(text[m.end():]):
                    other = kind in ('Occupation', 'Residence') and re.search(r'\b(?:filh[oa]|pai|mãe|marido|mulher)\b', text[:m.start()].rpartition('. ')[2])
                    return ({'lugar': place, 'forca': 'conferir', 'base': 'o texto fala de um parente'} if other else
                            {'lugar': place, 'forca': 'direta', 'base': 'texto do evento'})
        # Um nome desconhecido só vale no início se vier com cara de endereço: «Lugar, concelho» ou «Lugar.»
        if first and not re.match(NOT_PLACE, first) and re.match(rf'{re.escape(first)}(?:,| \(|\. |\.?$)', rest):
            return {'lugar': first, 'forca': 'direta', 'base': 'texto do evento'}
        if rx := BOOK.get(kind):
            for t in titles:
                if re.search(rx, fold(t)) and (place := from_source(t)):
                    sure = kind != 'Birth'
                    return {'lugar': known.get(fold(place), (place,))[0], 'forca': 'direta' if sure else 'provável',
                            'base': 'livro da paróquia' if sure else 'livro de batismos da paróquia'}
        if kind == 'Birth' and baptism:
            return {'lugar': baptism, 'forca': 'provável', 'base': 'lugar do batismo'}
    flat = fold(text)
    seen = []
    for n in names:
        before = r'(?:em|n[ao]s?)' if n in SURNAMES else r'(?:em|n[ao]s?|d[aeo]s?|para|ate)'
        if n not in WIDE and (m := re.search(rf'\b{before} (?:(?:sao|santa|santo) \w+ d[aeo] )?({re.escape(n)})(?!\w| d[aeo]s? [a-z])', flat)):
            seen.append((m.start(1), n))
    if seen:
        return {'lugar': known[min(seen)[1]][0], 'forca': 'conferir', 'base': 'o texto menciona o lugar'}
    return None


def review(data: dict, show_date, label: dict, parishes=()) -> dict:
    """Todos os eventos sem lugar: os que têm sugestão, em ordem de lugar, e a conta dos que não têm nenhuma."""
    events = {e['handle']: e for e in data['events']}
    places = {p['handle']: p for p in data['places']}
    sources = {s['handle']: s for s in data['sources']}
    cits = {c['handle']: c for c in data['citations']}
    people = {p['handle']: p for p in data['people']}
    known = gazetteer(data['places'], data['sources'], parishes)
    who = defaultdict(list)
    for p in people.values():
        for r in p['event_ref_list']:
            if r['role'] in ('Primary', 'Family'):
                who[r['ref']].append(p['handle'])
    for f in data['families']:
        for r in f['event_ref_list']:
            who[r['ref']] += [h for h in (f['father_handle'], f['mother_handle']) if h and h not in who[r['ref']]]

    def look(e, baptism=''):
        books = [sources[cits[c]['source_handle']]['title'] for c in e['citation_list']]
        return suggest(e['type'], re.sub(r'\s+', ' ', e['description']).strip(), books, known, baptism)

    def christened(h):
        """Lugar do batismo: o da árvore ou o sugerido com base direta."""
        for r in people[h]['event_ref_list']:
            e = events[r['ref']]
            if e['type'] == 'Baptism' and r['role'] == 'Primary':
                if e['place']:
                    return short(places[e['place']]['name']['value'])
                s = look(e)
                return s['lugar'] if s and s['forca'] == 'direta' else ''
        return ''

    out, none = [], 0
    for h, persons in who.items():
        e = events[h]
        if e['place'] or e['type'].startswith('_'):
            continue
        s = look(e, christened(persons[0]) if e['type'] == 'Birth' else '')
        if not s:
            none += 1
            continue
        text = re.sub(r'\s+', ' ', e['description']).strip()
        if s['forca'] == 'direta' and re.search(r'candidat|identi(?:dade|ficação) (?:muito )?prov', text, re.I):
            s = {**s, 'forca': 'provável', 'base': s['base'] + ', com identidade provável'}
        own = known.get(fold(s['lugar']), ('', None))[1]
        out.append({'id': e['gramps_id'], 'tipo': label.get(e['type'], e['type']), 'data': show_date(e['date']), 's': e['date'].get('sortval', 0),
                    'pessoas': [people[p]['gramps_id'] for p in persons], **s, 'ficha': own,
                    'trecho': text[:180] + ('…' if len(text) > 180 else ''), 'docs': [cits[c]['gramps_id'] for c in e['citation_list']]})
    out.sort(key=lambda x: (fold(x['lugar']), ('direta', 'provável', 'conferir').index(x['forca']), x['s'], x['id']))
    return {'eventos': out, 'sem_sugestao': none, 'total': len(out) + none}
