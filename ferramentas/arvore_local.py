"""A árvore da família guardada num arquivo só: minha-familia/arvore.json.

Lê, confere, grava com cópia de segurança e converte para o formato que o app usa.
Só biblioteca padrão. O formato está descrito em docs/FORMATO_DA_ARVORE.md.
"""
from __future__ import annotations

import copy
from datetime import date, datetime
import json
import os
from pathlib import Path
import re
import sys

RAIZ = Path(__file__).resolve().parents[1]
PASTA = RAIZ / 'minha-familia'
EXEMPLO = RAIZ / 'exemplo'
SECOES = {'pessoas': 'I', 'familias': 'F', 'eventos': 'E', 'lugares': 'P', 'fontes': 'S', 'citacoes': 'C', 'midias': 'O'}
# Nome em português -> nome interno, o mesmo usado pelo Gramps.
TIPOS = {
    'Nascimento': 'Birth', 'Óbito': 'Death', 'Casamento': 'Marriage', 'Batismo': 'Baptism',
    'Sepultamento': 'Burial', 'Cremação': 'Cremation', 'Residência': 'Residence', 'Imigração': 'Immigration',
    'Emigração': 'Emigration', 'Ocupação': 'Occupation', 'Serviço militar': 'Military Service',
    'Inventário': 'Probate', 'Testamento': 'Will', 'Propriedade': 'Property', 'Naturalização': 'Naturalization',
    'Censo': 'Census', 'Educação': 'Education', 'Formatura': 'Graduation', 'Noivado': 'Engagement',
    'Divórcio': 'Divorce', 'Proclamas': 'Marriage Banns',
}
ROTULOS = {v: k for k, v in TIPOS.items()}
PROVA = {'fonte': ('original', 'derivada', 'autoral', 'arvore'), 'informante': ('primario', 'secundario', 'desconhecido'),
         'evidencia': ('direta', 'indireta', 'negativa')}
MIME = {'.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.png': 'image/png', '.webp': 'image/webp', '.tif': 'image/tiff',
        '.tiff': 'image/tiff', '.pdf': 'application/pdf', '.txt': 'text/plain'}
CAMPOS = {
    'pessoas': {'nome', 'sobrenome', 'sexo', 'vivo', 'outros_nomes', 'familysearch', 'notas', 'citacoes'},
    'familias': {'pai', 'mae', 'filhos', 'citacoes', 'notas'},
    'eventos': {'tipo', 'data', 'lugar', 'descricao', 'pessoas', 'familia', 'citacoes'},
    'lugares': {'nome', 'lat', 'long', 'fonte_coordenadas'},
    'fontes': {'titulo', 'autor', 'publicacao', 'url'},
    'citacoes': {'fonte', 'referencia', 'data', 'confianca', 'prova', 'transcricao', 'observacao', 'url', 'midias'},
    'midias': {'arquivo', 'descricao'},
}
LISTAS = {'outros_nomes', 'notas', 'citacoes', 'midias'}
GUARDAR = 50   # cópias automáticas de arvore.json


class Erro(ValueError):
    """Problema nos dados que a pessoa ou o agente precisa corrigir."""


def utf8() -> None:
    """O terminal do Windows pode não aceitar acentos; força UTF-8 na saída."""
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, 'reconfigure'):
            s.reconfigure(encoding='utf-8', errors='replace')


def vazia() -> dict:
    return {'formato': 1, 'titulo': 'Árvore da família', 'raizes': [], **{s: {} for s in SECOES}}


def ler(pasta: Path = PASTA) -> dict:
    arquivo = pasta / 'arvore.json'
    try:
        a = json.loads(arquivo.read_text(encoding='utf-8-sig'))
    except FileNotFoundError:
        raise Erro(f'não existe {arquivo}. Crie com: arvore.py iniciar') from None
    except json.JSONDecodeError as e:
        raise Erro(f'{arquivo} tem um erro de escrita na linha {e.lineno}: {e.msg}. Há cópias em {pasta / "copias"}') from None
    if not isinstance(a, dict) or a.get('formato') != 1:
        raise Erro(f'{arquivo}: formato desconhecido (esperado "formato": 1)')
    return {**vazia(), **a}


def gravar(a: dict, pasta: Path = PASTA) -> Path | None:
    """Copia a versão atual para copias/ e troca o arquivo de uma vez. Devolve a cópia feita."""
    pasta.mkdir(parents=True, exist_ok=True)
    arquivo, copia = pasta / 'arvore.json', None
    if arquivo.exists():
        copias = pasta / 'copias'
        copias.mkdir(exist_ok=True)
        copia = copias / f'arvore-{datetime.now():%Y%m%d-%H%M%S-%f}.json'
        copia.write_bytes(arquivo.read_bytes())
        for velha in sorted(copias.glob('arvore-*.json'))[:-GUARDAR]:
            velha.unlink()
    novo = arquivo.with_suffix('.novo')
    novo.write_text(json.dumps(a, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    os.replace(novo, arquivo)
    return copia


# -- datas --------------------------------------------------------------------
_UMA = r'(?:(?:(\d{1,2})/)?(\d{1,2})/)?(\d{4})'


def _partes(m, i=0) -> list:
    d, mes, ano = (int(x or 0) for x in m.groups()[i:i + 3])
    if ano and not (0 <= mes <= 12) or (d and not mes):
        raise Erro(f'data impossível: {m[0]}')
    if d:
        try:
            date(ano, mes, d)
        except ValueError:
            raise Erro(f'data impossível: {m[0]}') from None
    return [d, mes, ano, False]


def data(texto: str | None) -> dict:
    """«12/05/1870», «05/1870», «1870», «c. 1870», «antes de 1870», «depois de 1870», «1870 a 1875».

    O que não couber nesses modelos fica guardado como texto, sem ordem no tempo.
    """
    texto = (texto or '').strip()
    vazio = {'dateval': [0, 0, 0, False], 'modifier': 0, 'quality': 0, 'sortval': 0, 'text': ''}
    if not texto:
        return vazio
    t, qualidade = texto, 0
    if m := re.search(r'\s*\((estimada|calculada)\)$', t):
        qualidade, t = (1 if m[1] == 'estimada' else 2), t[:m.start()]
    mod = 0
    for rx, n in ((r'c(?:erca de|a?\.)\s*', 3), (r'antes de\s+', 1), (r'depois de\s+', 2)):
        if m := re.match(rx, t, re.I):
            mod, t = n, t[m.end():]
            break
    if m := re.fullmatch(_UMA, t):
        val = _partes(m)
    elif not mod and (m := re.fullmatch(rf'(?:entre\s+)?{_UMA}\s+(?:a|e)\s+{_UMA}', t, re.I)):
        val, mod = _partes(m) + _partes(m, 3), 4
    else:
        return {**vazio, 'text': texto}
    d, mes, ano = val[:3]
    return {'dateval': val, 'modifier': mod, 'quality': qualidade, 'text': '',
            'sortval': date(ano, mes or 1, d or 1).toordinal() + 1721425 if ano else 0}


# -- consultas ------------------------------------------------------------------
def nome(a: dict, i: str) -> str:
    p = a['pessoas'].get(i)
    return ' '.join(f"{p.get('nome', '')} {p.get('sobrenome', '')}".split()) or 'Sem nome' if p else f'{i}?'


def pais(a: dict, i: str) -> list:
    """Famílias em que a pessoa é filha, na ordem do arquivo."""
    return [f for f, x in a['familias'].items() if i in x.get('filhos', {})]


def anos(a: dict, i: str) -> dict:
    """Primeiro ano conhecido de nascimento (ou batismo) e de óbito (ou sepultamento)."""
    out = {}
    for chave, tipos in (('n', ('Nascimento', 'Batismo')), ('o', ('Óbito', 'Sepultamento', 'Cremação'))):
        for t in tipos:
            for e in a['eventos'].values():
                if e.get('tipo') == t and e.get('pessoas', {}).get(i) == 'principal':
                    out.setdefault(chave + 'x', True)          # o acontecimento existe, mesmo sem data
                    if (ano := data(e.get('data'))['dateval'][2]):
                        out.setdefault(chave, ano)
    return out


def talvez_vivo(a: dict, i: str, hoje: int | None = None) -> bool:
    """Na dúvida, a pessoa conta como viva. Protege quem pode estar vivo ao sair um arquivo daqui."""
    p, y = a['pessoas'][i], anos(a, i)
    if 'vivo' in p:
        return bool(p['vivo'])
    if 'ox' in y:
        return False
    limite = (hoje or date.today().year) - 110
    if 'n' in y:
        return y['n'] > limite
    # Sem nascimento: só é seguro se um filho nasceu há mais de 110 anos.
    filhos = [f for x in a['familias'].values() if i in (x.get('pai'), x.get('mae')) for f in x.get('filhos', {})]
    return not any(anos(a, f).get('n', 9999) <= limite for f in filhos)


# -- conferência ------------------------------------------------------------------
def conferir(a: dict, pasta: Path | None = None) -> tuple[list, list]:
    """(erros, avisos). Erro impede gravar; aviso pede atenção."""
    erros, avisos = [], []

    def ref(onde, secao, i):
        if i and i not in a[secao]:
            erros.append(f'{onde}: {i} não existe em «{secao}»')

    for secao, letra in SECOES.items():
        if not isinstance(a.get(secao), dict):
            erros.append(f'«{secao}» precisa ser um objeto')
            return erros, avisos
        for i, x in a[secao].items():
            if not re.fullmatch(rf'{letra}\d{{4,6}}', i):
                erros.append(f'{secao}: identificador inválido {i!r} (modelo: {letra}0001)')
            if not isinstance(x, dict):
                erros.append(f'{i}: precisa ser um objeto')
                return erros, avisos
            for k in sorted(set(x) - CAMPOS[secao]):
                erros.append(f'{i}: campo desconhecido «{k}»')
            for k in LISTAS & set(x):
                if not isinstance(x[k], list):
                    erros.append(f'{i}: «{k}» precisa ser uma lista')
                    return erros, avisos
            for c in x.get('citacoes', []):
                ref(i, 'citacoes', c)
            if 'data' in x:
                try:
                    if data(x['data'])['text']:
                        avisos.append(f'{i}: data «{x["data"]}» guardada só como texto')
                except Erro as e:
                    erros.append(f'{i}: {e}')
    for i in a.get('raizes', []):
        ref('raizes', 'pessoas', i)
    for i, p in a['pessoas'].items():
        if p.get('sexo') not in ('M', 'F', '?', None):
            erros.append(f'{i}: sexo precisa ser "M", "F" ou "?"')
        for n in p.get('outros_nomes', []):
            for c in n.get('citacoes', []):
                ref(i, 'citacoes', c)
    for i, f in a['familias'].items():
        for lado in ('pai', 'mae'):
            ref(i, 'pessoas', f.get(lado))
        if not isinstance(f.get('filhos', {}), dict):
            erros.append(f'{i}: «filhos» precisa ser um objeto {{"I0001": {{"citacoes": []}}}}')
            continue
        for c, x in f.get('filhos', {}).items():
            ref(i, 'pessoas', c)
            if c in (f.get('pai'), f.get('mae')):
                erros.append(f'{i}: {c} aparece como filho e como pai ou mãe')
            for cit in x.get('citacoes', []):
                ref(f'{i}/{c}', 'citacoes', cit)
            if not x.get('citacoes'):
                avisos.append(f'{i}: filiação de {nome(a, c)} ({c}) sem citação')
    for i, e in a['eventos'].items():
        ref(i, 'lugares', e.get('lugar'))
        ref(i, 'familias', e.get('familia'))
        if not e.get('tipo'):
            erros.append(f'{i}: falta o tipo')
        elif e['tipo'] not in TIPOS:
            avisos.append(f'{i}: tipo «{e["tipo"]}» fora da lista; aparece como está')
        if not isinstance(e.get('pessoas', {}), dict):
            erros.append(f'{i}: «pessoas» precisa ser um objeto {{"I0001": "principal"}}')
            continue
        for p in e.get('pessoas', {}):
            ref(i, 'pessoas', p)
        if not e.get('familia') and not e.get('pessoas'):
            erros.append(f'{i}: evento sem pessoa e sem família')
        if not e.get('citacoes'):
            avisos.append(f'{i}: {e.get("tipo")} sem citação')
    for i, l in a['lugares'].items():
        if not l.get('nome'):
            erros.append(f'{i}: falta o nome')
        for k, maximo in (('lat', 90), ('long', 180)):
            if l.get(k) not in (None, ''):
                try:
                    if abs(float(l[k])) > maximo:
                        raise ValueError
                except (TypeError, ValueError):
                    erros.append(f'{i}: {k} inválida: {l[k]!r}')
    for i, s in a['fontes'].items():
        if not s.get('titulo'):
            erros.append(f'{i}: falta o título')
    for i, c in a['citacoes'].items():
        if not c.get('fonte'):
            erros.append(f'{i}: falta a fonte')
        ref(i, 'fontes', c.get('fonte'))
        for m in c.get('midias', []):
            ref(i, 'midias', m)
        conf, prova = c.get('confianca'), c.get('prova')
        if conf not in (0, 1, 2, 3, 4) or isinstance(conf, bool):
            erros.append(f'{i}: confiança precisa ser um número de 0 a 4')
            continue
        if not prova:
            avisos.append(f'{i}: sem classificação da prova')
            continue
        for k, vale in PROVA.items():
            if prova.get(k) not in vale:
                erros.append(f'{i}: prova.{k} precisa ser uma destas: {", ".join(vale)}')
        teto = 1 if prova.get('fonte') == 'arvore' else 2 if (prova.get('fonte') in ('autoral', 'derivada')
                                                             or prova.get('evidencia') in ('indireta', 'negativa')) else 4
        if teto == 2 and prova.get('fonte') == 'derivada' and prova.get('evidencia') == 'direta':
            teto = 4                                        # certidão oficial; índice e ficha ficam em 2 por orientação
        if conf > teto:
            erros.append(f'{i}: confiança {conf} acima do teto {teto} para essa prova')
    for i, m in a['midias'].items():
        try:
            if pasta and not caminho(pasta, m.get('arquivo', '')).is_file():
                avisos.append(f'{i}: arquivo não encontrado: {m.get("arquivo")}')
        except Erro as e:
            erros.append(f'{i}: {e}')
    for texto, onde in _textos(a):
        if re.search(r'\b\d{3}\.\d{3}\.\d{3}-\d{2}\b', texto):
            erros.append(f'{onde}: parece haver um CPF no texto. Tire o número; a imagem pode tê-lo')
    if not erros and (volta := ciclo(a)):
        erros.append(f'{volta} aparece como antepassado de si mesmo')
    return erros, avisos


def _textos(x, onde=''):
    if isinstance(x, str):
        yield x, onde
    elif isinstance(x, dict):
        for k, v in x.items():
            yield from _textos(v, f'{onde}/{k}'.strip('/'))
    elif isinstance(x, list):
        for v in x:
            yield from _textos(v, onde)


def caminho(pasta: Path, arquivo: str) -> Path:
    """Só vale arquivo de dentro da pasta da família."""
    p = (pasta / arquivo.replace('\\', '/')).resolve()
    if not arquivo or not p.is_relative_to(pasta.resolve()):
        raise Erro(f'o arquivo precisa ficar dentro de {pasta.name}: {arquivo!r}')
    return p


def ciclo(a: dict) -> str | None:
    acima = {}
    for f in a['familias'].values():
        for c in f.get('filhos', {}):
            acima.setdefault(c, []).extend(x for x in (f.get('pai'), f.get('mae')) if x)
    pronto = set()
    for inicio in acima:
        pilha, caminho_atual = [(inicio, iter(acima[inicio]))], {inicio}
        while pilha:
            i, resto = pilha[-1]
            prox = next(resto, None)
            if prox is None:
                pilha.pop()
                caminho_atual.discard(i)
                pronto.add(i)
            elif prox in caminho_atual:
                return prox
            elif prox not in pronto:
                caminho_atual.add(prox)
                pilha.append((prox, iter(acima.get(prox, []))))
    return None


# -- lote ---------------------------------------------------------------------------
def aplicar(a: dict, lote: dict) -> tuple[dict, dict]:
    """Junta um lote à árvore. Devolve (árvore nova, {apelido: identificador}).

    Chave com «+» cria («+avo»); chave existente (I0001) completa. Listas somam sem repetir. Trocar um valor
    já preenchido só com o caminho em «trocar»; apagar só com o identificador em «remover».
    """
    nova = copy.deepcopy(a)
    extras = set(lote) - set(SECOES) - {'motivo', 'trocar', 'remover', 'titulo', 'raizes'}
    if extras:
        raise Erro(f'partes desconhecidas no lote: {", ".join(sorted(extras))}')
    trocar, usados = set(lote.get('trocar', [])), set()
    if (trocar or lote.get('remover')) and not lote.get('motivo'):
        raise Erro('trocar ou remover pede um «motivo»')
    ids = {}
    for secao, letra in SECOES.items():
        maior = max((int(i[1:]) for i in nova[secao] if i[1:].isdigit()), default=0)
        for chave in lote.get(secao, {}):
            if chave.startswith('+'):
                if chave in ids:
                    raise Erro(f'apelido repetido: {chave}')
                maior += 1
                ids[chave] = f'{letra}{maior:04d}'
            elif chave not in nova[secao]:
                raise Erro(f'{chave} não existe em «{secao}». Para criar, use um apelido com +, como "+{chave.lower()}"')

    def real(x):
        if isinstance(x, dict):
            return {real(k): real(v) for k, v in x.items()}
        if isinstance(x, list):
            return [real(v) for v in x]
        if isinstance(x, str) and re.fullmatch(r'\+[\w-]+', x):
            if x not in ids:
                raise Erro(f'apelido usado e não criado neste lote: {x}')
            return ids[x]
        return x

    def junta(velho, novo, onde):
        if onde in trocar:
            usados.add(onde)
            return novo
        if velho in (None, '', [], {}):
            return novo
        if isinstance(velho, dict) and isinstance(novo, dict):
            return {**velho, **{k: junta(velho.get(k), v, f'{onde}.{k}') for k, v in novo.items()}}
        if isinstance(velho, list) and isinstance(novo, list):
            return velho + [x for x in novo if x not in velho]
        if velho != novo:
            raise Erro(f'{onde} já tem {velho!r}; o lote traz {novo!r}. Se for correção, ponha "{onde}" em «trocar» e diga o motivo')
        return velho

    trocar = {'.'.join(ids.get(p, p) for p in t.split('.')) for t in trocar}
    for secao in SECOES:
        for chave, x in real(lote.get(secao, {})).items():
            nova[secao][chave] = junta(nova[secao].get(chave), x, f'{secao}.{chave}')
    if 'titulo' in lote:
        nova['titulo'] = lote['titulo']
    if 'raizes' in lote:
        nova['raizes'] = real(lote['raizes'])
    if sobra := trocar - usados:
        raise Erro(f'«trocar» cita o que o lote não muda: {", ".join(sorted(sobra))}')
    for i in lote.get('remover', []):
        secao = next((s for s, letra in SECOES.items() if i.startswith(letra)), None)
        if not secao or i not in nova[secao]:
            raise Erro(f'remover: {i} não existe')
        del nova[secao][i]                              # se algo ainda apontar para ele, conferir() acusa
    return nova, ids


# -- conversão para o app -------------------------------------------------------------
def converter(a: dict, pasta: Path) -> dict:
    """Os mesmos objetos que o Gramps Web devolveria; o app foi escrito para esse formato."""
    def nome_g(p):
        return {'first_name': p.get('nome', ''), 'suffix': '', 'citation_list': [],
                'surname_list': [{'surname': p.get('sobrenome', ''), 'prefix': '', 'connector': ''}]}

    notas = []

    def nota(texto):
        notas.append({'handle': f'N{len(notas) + 1:04d}', 'text': {'string': texto}})
        return notas[-1]['handle']

    pessoas, familias = {}, {}
    for i, p in a['pessoas'].items():
        pessoas[i] = {'handle': i, 'gramps_id': i, 'gender': {'F': 0, 'M': 1}.get(p.get('sexo'), 2), 'primary_name': nome_g(p),
                      'alternate_names': [{**nome_g(n), 'citation_list': n.get('citacoes', [])} for n in p.get('outros_nomes', [])],
                      'citation_list': p.get('citacoes', []), 'note_list': [nota(n) for n in p.get('notas', [])],
                      'parent_family_list': [], 'family_list': [], 'event_ref_list': []}
    for i, f in a['familias'].items():
        familias[i] = {'handle': i, 'gramps_id': i, 'father_handle': f.get('pai'), 'mother_handle': f.get('mae'),
                       'citation_list': f.get('citacoes', []), 'event_ref_list': [],
                       'child_ref_list': [{'ref': c, 'citation_list': x.get('citacoes', [])} for c, x in f.get('filhos', {}).items()]}
        for c in f.get('filhos', {}):
            pessoas[c]['parent_family_list'].append(i)
        for lado in {f.get('pai'), f.get('mae')} - {None, ''}:
            pessoas[lado]['family_list'].append(i)
    for i, e in a['eventos'].items():
        if e.get('familia'):
            familias[e['familia']]['event_ref_list'].append({'ref': i, 'role': 'Family', 'citation_list': []})
        casal = {familias[e['familia']][k] for k in ('father_handle', 'mother_handle')} if e.get('familia') else set()
        for p, papel in e.get('pessoas', {}).items():
            if p not in casal:
                pessoas[p]['event_ref_list'].append({'ref': i, 'role': 'Primary' if papel == 'principal' else papel, 'citation_list': []})

    def midia(i, m):
        try:
            f = caminho(pasta, m['arquivo'])
            s = f.stat()
        except (Erro, OSError):
            return {'path': m.get('arquivo', ''), 'mime': '', 'checksum': ''}
        import hashlib
        marca = hashlib.md5(f'{m["arquivo"]}|{s.st_size}|{s.st_mtime_ns}'.encode()).hexdigest()
        return {'path': str(f), 'mime': MIME.get(f.suffix.lower(), ''), 'checksum': marca}

    citacoes = []
    for i, c in a['citacoes'].items():
        prova = c.get('prova')
        linha = f"Prova: fonte {prova['fonte']}, informante {prova['informante']}, evidência {prova['evidencia']}." if prova else ''
        textos = [t for t in (c.get('transcricao'), c.get('observacao'), linha) if t]
        citacoes.append({'handle': i, 'gramps_id': i, 'source_handle': c['fonte'], 'page': c.get('referencia', ''),
                         'confidence': c['confianca'], 'date': data(c.get('data')), 'url': c.get('url', ''),
                         'note_list': [nota(t) for t in textos], 'media_list': [{'ref': m} for m in c.get('midias', [])]})
    return {
        'people': list(pessoas.values()), 'families': list(familias.values()),
        'events': [{'handle': i, 'gramps_id': i, 'type': TIPOS.get(e['tipo'], e['tipo']), 'date': data(e.get('data')),
                    'description': e.get('descricao', ''), 'place': e.get('lugar') or '', 'citation_list': e.get('citacoes', [])}
                   for i, e in a['eventos'].items()],
        'places': [{'handle': i, 'gramps_id': i, 'title': l['nome'], 'name': {'value': l['nome'].split(',')[0].strip()},
                    'lat': str(l.get('lat') or ''), 'long': str(l.get('long') or '')} for i, l in a['lugares'].items()],
        'sources': [{'handle': i, 'gramps_id': i, 'title': s['titulo'], 'author': s.get('autor', ''),
                     'pubinfo': ' '.join(filter(None, (s.get('publicacao'), s.get('url'))))} for i, s in a['fontes'].items()],
        'citations': citacoes, 'notes': notas,
        'media': [{'handle': i, 'gramps_id': i, 'desc': m.get('descricao', ''), **midia(i, m)} for i, m in a['midias'].items()],
    }
