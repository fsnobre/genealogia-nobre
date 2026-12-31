"""Lê e escreve GEDCOM (5.5.1 e 7.0), o formato que os programas de genealogia trocam entre si.

Tudo o que entra por aqui veio da árvore de alguém: cada pessoa ganha uma citação de confiança 1, e as fontes
citadas no arquivo entram como «original não conferido». Os documentos é que vão subir essa confiança depois.
"""
from __future__ import annotations

from datetime import date
import re

import arvore_local as al

MESES = {'JAN': 1, 'FEB': 2, 'MAR': 3, 'APR': 4, 'MAY': 5, 'JUN': 6, 'JUL': 7, 'AUG': 8, 'SEP': 9, 'OCT': 10, 'NOV': 11, 'DEC': 12}
PT = {m: n for n, m in enumerate('janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro'.split(), 1)} | {'marco': 3}
ETIQUETAS = {'BIRT': 'Nascimento', 'DEAT': 'Óbito', 'BAPM': 'Batismo', 'CHR': 'Batismo', 'BURI': 'Sepultamento', 'CREM': 'Cremação',
             'RESI': 'Residência', 'IMMI': 'Imigração', 'EMIG': 'Emigração', 'OCCU': 'Ocupação', 'PROB': 'Inventário',
             'WILL': 'Testamento', 'NATU': 'Naturalização', 'CENS': 'Censo', 'EDUC': 'Educação', 'GRAD': 'Formatura', 'PROP': 'Propriedade'}
FAMILIA = {'MARR': 'Casamento', 'DIV': 'Divórcio', 'ENGA': 'Noivado', 'MARB': 'Proclamas'}
ID_FS = re.compile(r'\b[A-Z0-9]{4}-[A-Z0-9]{3,4}\b')


class No:
    __slots__ = ('tag', 'xref', 'valor', 'filhos')

    def __init__(self, tag, xref='', valor=''):
        self.tag, self.xref, self.valor, self.filhos = tag, xref, valor, []

    def todos(self, *tags):
        return [f for f in self.filhos if f.tag in tags]

    def um(self, tag) -> str:
        return next((f.texto() for f in self.filhos if f.tag == tag), '')

    def texto(self) -> str:
        t = self.valor
        for f in self.filhos:
            t += {'CONC': '', 'CONT': '\n'}[f.tag] + f.valor if f.tag in ('CONC', 'CONT') else ''
        return t.strip()


def decodificar(bruto: bytes) -> tuple[str, str]:
    """(texto, aviso)."""
    if bruto[:2] in (b'\xff\xfe', b'\xfe\xff'):
        return bruto.decode('utf-16'), ''
    try:
        return bruto.decode('utf-8-sig'), ''
    except UnicodeDecodeError:
        aviso = ('O arquivo usa a codificação antiga ANSEL: confira os acentos, ou exporte de novo em UTF-8.'
                 if re.search(rb'1 CHAR ANSEL', bruto[:2000]) else '')
        return bruto.decode('cp1252', 'replace'), aviso


def arvore_de_nos(texto: str) -> list[No]:
    raiz = No('')
    pilha = [raiz]
    for n, linha in enumerate(texto.splitlines(), 1):
        if not linha.strip():
            continue
        m = re.match(r'\s*(\d+)\s+(?:(@[^@\s]+@)\s+)?(\w+)(?: (.*))?$', linha)
        if not m or int(m[1]) >= len(pilha):
            if n == 1:
                raise al.Erro('isto não parece um arquivo GEDCOM')
            if len(pilha) > 1:                          # quebra de linha solta dentro de uma nota
                pilha[-1].filhos.append(No('CONT', '', linha.strip()))
            continue
        nivel, no = int(m[1]), No(m[3].upper(), m[2] or '', (m[4] or '').replace('@@', '@'))
        del pilha[nivel + 1:]
        pilha[nivel].filhos.append(no)
        pilha.append(no)
    if not raiz.filhos or raiz.filhos[0].tag != 'HEAD':
        raise al.Erro('isto não parece um arquivo GEDCOM')
    return raiz.filhos


def _um_dia(t: str) -> str | None:
    t = re.sub(r'^(?:@#D\w+@|GREGORIAN)\s*', '', t.strip(), flags=re.I)
    if m := re.fullmatch(r'(?:(?:(\d{1,2})\s+)?([A-Z]{3})\s+)?(\d{3,4})(?:/\d\d)?', t.upper()):
        if m[2] and m[2] not in MESES:
            return None
        d, mes, ano = m[1], MESES.get(m[2]), int(m[3])
    elif m := re.fullmatch(r'(?:(\d{1,2})º?\s+(?:de\s+)?)?([a-zç]+)\s+(?:de\s+)?(\d{4})', t.lower()):
        if m[2] not in PT:
            return None
        d, mes, ano = m[1], PT[m[2]], int(m[3])
    elif re.fullmatch(r'\d{1,2}/\d{1,2}/\d{4}', t):
        d, mes, ano = t.split('/')
        mes, ano = int(mes), int(ano)
    else:
        return None
    s = (f'{int(d):02d}/' if d else '') + (f'{mes:02d}/' if mes else '') + f'{ano:04d}'
    try:
        al.data(s)
    except al.Erro:
        return None
    return s


def ler_data(t: str) -> str:
    """«ABT 12 MAY 1870» -> «c. 12/05/1870». O que não entende fica como veio."""
    t = re.sub(r'\s+', ' ', t).strip()
    if m := re.match(r'INT (.+?) \(', t, re.I):
        t = m[1]
    for rx, molde in ((r'(?:ABT|ABOUT|CIRCA|cerca de) (.+)', 'c. {}'), (r'BEF(?:ORE)? (.+)', 'antes de {}'), (r'AFT(?:ER)? (.+)', 'depois de {}'),
                      (r'CAL (.+)', '{} (calculada)'), (r'EST (.+)', '{} (estimada)'), (r'(?:BET|FROM) (.+?) (?:AND|TO) (.+)', '{} a {}'),
                      (r'FROM (.+)', 'depois de {}'), (r'TO (.+)', 'antes de {}'), (r'(.+)', '{}')):
        if m := re.fullmatch(rx, t, re.I):
            partes = [_um_dia(x) for x in m.groups()]
            if all(partes):
                return molde.format(*partes)
    return t.strip('()')


def _nome(no: No) -> dict:
    m = re.match(r'([^/]*)(?:/([^/]*)/)?(.*)', no.valor)
    dado = ' '.join(f'{m[1]} {m[3]}'.split()) or no.um('GIVN')
    return {'nome': dado, 'sobrenome': (m[2] or '').strip() or no.um('SURN').replace(',', ' ').strip()}


def _coordenada(t: str) -> float | None:
    m = re.fullmatch(r'([NSEWOL]?)\s*(-?\d+(?:\.\d+)?)', t.strip().upper())
    return None if not m else -float(m[2]) if m[1] in ('S', 'W', 'O') else float(m[2])


def importar(bruto: bytes, origem: str) -> tuple[dict, list]:
    """(árvore, avisos)."""
    texto, aviso = decodificar(bruto)
    nos = arvore_de_nos(texto)
    a, avisos = al.vazia(), [aviso] if aviso else []
    notas = {n.xref: n.texto() for n in nos if n.tag in ('NOTE', 'SNOTE') and n.xref}
    fontes = {n.xref: n for n in nos if n.tag == 'SOUR' and n.xref}
    pessoas = {n.xref: f'I{i:04d}' for i, n in enumerate((n for n in nos if n.tag == 'INDI'), 1)}
    if not pessoas:
        raise al.Erro('o arquivo não tem nenhuma pessoa')
    hoje = f'{date.today():%d/%m/%Y}'
    a['fontes']['S0001'] = {'titulo': f'Árvore on-line importada de {origem}', 'publicacao': f'GEDCOM importado em {hoje}'}
    feitas, lugares, titulos = {}, {}, {}

    def novo(secao, x):
        i = f'{al.SECOES[secao]}{len(a[secao]) + 1:04d}'
        a[secao][i] = x
        return i

    def nota(no):
        v = no.texto()
        return notas.get(v, '') if v.startswith('@') else v

    def fonte(no) -> str | None:
        ref = no.valor.strip()
        alvo = fontes.get(ref)
        if ref.startswith('@') and not alvo:
            return None
        titulo = (alvo.um('TITL') or alvo.um('ABBR') if alvo else no.texto()) or 'Fonte sem título'
        if titulo not in titulos:
            x = {'titulo': titulo, 'autor': alvo.um('AUTH') if alvo else '', 'publicacao': alvo.um('PUBL') if alvo else ''}
            titulos[titulo] = novo('fontes', {k: v for k, v in x.items() if v})
        return titulos[titulo]

    def citacoes(no) -> list:
        out = []
        for s in no.todos('SOUR'):
            if not (f := fonte(s)):
                continue
            chave = (f, s.um('PAGE'))
            if chave not in feitas:
                feitas[chave] = novo('citacoes', {
                    'fonte': f, 'referencia': s.um('PAGE'), 'confianca': 1,
                    'prova': {'fonte': 'derivada', 'informante': 'desconhecido', 'evidencia': 'indireta'},
                    'observacao': f'Citação que veio no GEDCOM de {hoje}. Original não conferido.'})
            out.append(feitas[chave])
        return out

    def lugar(no) -> str | None:
        nome = no.texto()
        if not nome:
            return None
        if nome not in lugares:
            x = {'nome': nome}
            for mapa in no.todos('MAP'):
                lat, lon = _coordenada(mapa.um('LATI')), _coordenada(mapa.um('LONG'))
                if lat is not None and lon is not None:
                    x.update(lat=lat, long=lon, fonte_coordenadas=origem)
            lugares[nome] = novo('lugares', x)
        return lugares[nome]

    def evento(no, tipo, padrao, **quem):
        valor = no.texto()
        texto = [valor if valor not in ('Y', 'y') else '', no.um('TYPE') if no.tag not in ('EVEN', 'FACT') else '', *map(nota, no.todos('NOTE'))]
        x = {'tipo': tipo, 'data': ler_data(no.um('DATE')), 'descricao': '. '.join(t for t in texto if t), **quem}
        if locais := no.todos('PLAC'):
            x['lugar'] = lugar(locais[0])
        x['citacoes'] = list(dict.fromkeys([*citacoes(no), padrao]))
        novo('eventos', {k: v for k, v in x.items() if v})

    base = {}
    for no in nos:
        if no.tag != 'INDI':
            continue
        i = pessoas[no.xref]
        nomes = [_nome(n) for n in no.todos('NAME')] or [{'nome': '', 'sobrenome': ''}]
        fs = no.um('_FSFTID') or no.um('_FID') or next((x.valor for x in no.todos('EXID') if 'familysearch' in x.um('TYPE').lower()), '')
        fs = m[0] if (m := ID_FS.search(fs)) else ''
        p = {**nomes[0], 'sexo': {'M': 'M', 'F': 'F'}.get(no.um('SEX')[:1].upper(), '?')}
        base[i] = novo('citacoes', {
            'fonte': 'S0001', 'referencia': ' '.join(filter(None, (nomes[0]['nome'], nomes[0]['sobrenome'], f'({fs})' if fs else ''))) or i,
            'data': hoje, 'confianca': 1, 'prova': {'fonte': 'arvore', 'informante': 'desconhecido', 'evidencia': 'direta'},
            **({'url': f'https://www.familysearch.org/tree/person/details/{fs}'} if fs else {})})
        if fs:
            p['familysearch'] = fs
        if nomes[1:]:
            p['outros_nomes'] = [{**n, 'citacoes': [base[i]]} for n in nomes[1:]]
        if textos := [t for t in map(nota, no.todos('NOTE')) if t]:
            p['notas'] = textos
        p['citacoes'] = [base[i], *citacoes(no)]
        a['pessoas'][i] = p
        for e in no.filhos:
            if e.tag in ETIQUETAS or e.tag in ('EVEN', 'FACT'):
                tipo = ETIQUETAS.get(e.tag) or al.ROTULOS.get(e.um('TYPE'), e.um('TYPE')) or 'Outro'
                evento(e, tipo, base[i], pessoas={i: 'principal'})
    for no in nos:
        if no.tag != 'FAM':
            continue
        pai, mae = (pessoas.get(no.um(t)) for t in ('HUSB', 'WIFE'))
        filhos = [pessoas[c.valor] for c in no.todos('CHIL') if c.valor in pessoas]
        if not (pai or mae or filhos):
            continue
        f = novo('familias', {**({'pai': pai} if pai else {}), **({'mae': mae} if mae else {}),
                              'filhos': {c: {'citacoes': [base[c]]} for c in filhos}, 'citacoes': citacoes(no)})
        for e in no.filhos:
            if e.tag in FAMILIA and (pai or mae):
                evento(e, FAMILIA[e.tag], base[pai or mae], familia=f)
    outros = sorted({n.tag for n in nos} - {'HEAD', 'INDI', 'FAM', 'SOUR', 'NOTE', 'SNOTE', 'REPO', 'SUBM', 'SUBN', 'TRLR'})
    if outros:
        avisos.append(f'Partes do GEDCOM que não foram importadas: {", ".join(outros)}.')
    a['raizes'] = [next(iter(a['pessoas']))]
    return a, avisos


# -- escrita ----------------------------------------------------------------------
_EN = {v: k for k, v in MESES.items()}


def _data_gedcom(t: str) -> str:
    d = al.data(t)
    if d['text'] or not d['dateval'][2]:
        return f'({d["text"]})' if d['text'] else ''

    def um(v):
        return ' '.join(str(x) for x in (v[0] or None, _EN.get(v[1]), v[2]) if x)
    v = d['dateval']
    if d['modifier'] == 4:
        return f'BET {um(v)} AND {um(v[4:])}'
    return ({1: 'BEF ', 2: 'AFT ', 3: 'ABT '}.get(d['modifier'], '') or {1: 'EST ', 2: 'CAL '}.get(d['quality'], '')) + um(v)


def exportar(a: dict, com_vivos: bool = False) -> tuple[str, int]:
    """(texto GEDCOM 5.5.1, quantas pessoas ficaram de fora por talvez estarem vivas)."""
    fica = {i for i in a['pessoas'] if com_vivos or not al.talvez_vivo(a, i)}
    linhas, tag = [], {v: k for k, v in {**ETIQUETAS, **FAMILIA}.items() if k != 'CHR'}
    usadas = set()

    # Título de fonte, referência e descrição são texto livre e podem citar quem ficou de fora pelo nome.
    vivos = set()
    for i in set(a['pessoas']) - fica:
        p = a['pessoas'][i]
        for n in [p, *p.get('outros_nomes', [])]:
            proprio, sobrenomes = n.get('nome', '').split(), n.get('sobrenome', '').split()
            if proprio and sobrenomes:
                meio = r'(?:\s+[^\W\d_]+){0,5}?\s+'
                vivos.add(re.escape(proprio[0]) + meio + '(?:' + '|'.join(map(re.escape, sobrenomes)) + r')\b(?:\s+(?:' + '|'.join(map(re.escape, sobrenomes)) + r')\b)*')
    esconde = re.compile(r'\b(?:' + '|'.join(sorted(vivos)) + ')', re.I) if vivos else None

    def poe(nivel, etiqueta, valor=''):
        if esconde and etiqueta not in ('NAME', 'PLAC'):
            valor = esconde.sub('[pessoa viva]', str(valor))
        partes = str(valor).replace('@', '@@').split('\n') if not re.fullmatch(r'@\w+@', str(valor)) else [valor]
        for n, parte in enumerate(partes):
            pedacos = [parte[k:k + 200] for k in range(0, len(parte), 200)] or ['']
            for k, p in enumerate(pedacos):
                nv, et = (nivel, etiqueta) if n == k == 0 else (nivel + 1, 'CONC' if k else 'CONT')
                linhas.append(f'{nv} {et} {p}'.rstrip() if et != 'CONC' else f'{nv} {et} {p}')

    def cita(nivel, lista):
        for c in lista:
            x = a['citacoes'][c]
            usadas.add(x['fonte'])
            poe(nivel, 'SOUR', f"@{x['fonte']}@")
            if x.get('referencia'):
                poe(nivel + 1, 'PAGE', x['referencia'])
            poe(nivel + 1, 'QUAY', {0: 0, 1: 0, 2: 1, 3: 2, 4: 3}[x['confianca']])

    def evento(e):
        t = tag.get(e['tipo'], 'EVEN')
        poe(1, t, e.get('descricao', '') if t == 'OCCU' else '')
        if t == 'EVEN':
            poe(2, 'TYPE', e['tipo'])
        if e.get('data'):
            poe(2, 'DATE', _data_gedcom(e['data']))
        if e.get('lugar'):
            poe(2, 'PLAC', a['lugares'][e['lugar']]['nome'])
        if e.get('descricao') and t != 'OCCU':
            poe(2, 'NOTE', e['descricao'])
        cita(2, e.get('citacoes', []))

    linhas += ['0 HEAD', '1 SOUR genealogia-em-casa', '1 GEDC', '2 VERS 5.5.1', '2 FORM LINEAGE-LINKED', '1 CHAR UTF-8', '1 SUBM @U1@',
               '0 @U1@ SUBM', '1 NAME Árvore da família']
    familias = {}
    for f, x in a['familias'].items():
        gente = [p for p in (x.get('pai'), x.get('mae')) if p in fica], [c for c in x.get('filhos', {}) if c in fica]
        if len(gente[0]) + len(gente[1]) > 1:
            familias[f] = gente
    for i in a['pessoas']:
        if i not in fica:
            continue
        p = a['pessoas'][i]
        linhas.append(f'0 @{i}@ INDI')
        for n in [p, *p.get('outros_nomes', [])]:
            poe(1, 'NAME', f"{n.get('nome', '')} /{n.get('sobrenome', '')}/".strip())
        if p.get('sexo') in ('M', 'F'):
            poe(1, 'SEX', p['sexo'])
        if p.get('familysearch'):
            poe(1, '_FSFTID', p['familysearch'])
        for e in a['eventos'].values():
            if e.get('pessoas', {}).get(i) == 'principal' and not e.get('familia'):
                evento(e)
        cita(1, p.get('citacoes', []))
        for f, (casal, filhos) in familias.items():
            if i in filhos:
                poe(1, 'FAMC', f'@{f}@')
            if i in casal:
                poe(1, 'FAMS', f'@{f}@')
    for f, (casal, filhos) in familias.items():
        linhas.append(f'0 @{f}@ FAM')
        for lado, et in (('pai', 'HUSB'), ('mae', 'WIFE')):
            if a['familias'][f].get(lado) in casal:
                poe(1, et, f"@{a['familias'][f][lado]}@")
        for c in filhos:
            poe(1, 'CHIL', f'@{c}@')
        # Casamento de quem ficou de fora não sai com o cônjuge.
        if len(casal) == sum(bool(a['familias'][f].get(k)) for k in ('pai', 'mae')):
            for e in a['eventos'].values():
                if e.get('familia') == f:
                    evento(e)
    for s in sorted(usadas):
        linhas.append(f'0 @{s}@ SOUR')
        for k, et in (('titulo', 'TITL'), ('autor', 'AUTH'), ('publicacao', 'PUBL')):
            if a['fontes'][s].get(k):
                poe(1, et, a['fontes'][s][k])
    return '\n'.join([*linhas, '0 TRLR']) + '\n', len(a['pessoas']) - len(fica)
