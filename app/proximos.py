"""O que fazer a seguir: ordena pontas abertas e elos frágeis por quanto da árvore depende de cada um.

Função pura. O texto de PONTAS.md é lido como está; daqui só saem ordem, responsável e custo.
"""
from __future__ import annotations

from collections import defaultdict
import re

from pesquisa import fold, plain

BLOCKED = r'^(depende de um elo fragil|resolver antes)'
NO_PATH = r'^sem fonte on-line conhecida|recorrer a fontes nao online|^livros? de .* nao est(a|ao) on-line$'
PAPER = r'(inventario|dispensa|testamento|autos|sentenca|duplicados)'      # só em papel: é preciso pedir
ASK = [r'\bpedir\b(?! (a )?(\w+ )?revisao)', r'\bpedidos? a', r'\benviar\b', r'\bresponder ao\b', r'\bobter os autos\b', r'\bcertidao\b',
       r'\busuario conferir\b', r'\bconfirmar a guarda\b', r'\bprocurar no arquivo\b', r'\bsem imagens\b',
       r'\bautos (de )?\d{5}\b', rf'^{PAPER}\b', rf'\b(buscar|procurar|localizar|ler)( [ao]s?)? {PAPER}\b']
READ = r'\b(ler|reler|buscar|procurar|conferir|verificar|seguir|continuar|localizar|decidir|provar|consultar|revisao independente|casamentos?|batismos?|obitos?|genealogia)\b'
VERB = r'^((proximo|depois): )?(em [^,]+, )?(resta )?(ler|reler|buscar|procurar|conferir|verificar|seguir|continuar|localizar|decidir|provar|pedir|enviar|obter|responder|usuario)\b'
RECENT = r'\b19(1[5-9]|[2-9]\d)\b'      # livros e registros desta época não estão em linha
BOOK = r'\b\d{3}/\d{4,5}M?\b|\b[A-Z]{3,4}\d{2}\b|\bm\d{4}\b|(?<![\d.])\d{5}(?![\d.])'
OFFICE = r'cartorio|registro civil|rcpn|certidao|subdistrito|inteiro teor'


def sentences(text: str) -> list:
    """Frases e orações separadas por ponto e vírgula, sem cortar dentro de parênteses."""
    out, start, depth = [], 0, 0
    for i, c in enumerate(text):
        depth = max(0, depth + (c in '([') - (c in ')]'))
        if not depth and c in '.;' and re.match(r'\s+\S' if c == ';' else r'\s+[«A-ZÀ-Ý]', text[i + 1:]):
            out.append(text[start:i + 1].strip(' ;'))
            start = i + 1
    return [s for s in out + [text[start:].strip(' ;')] if s]


def asks(sentence: str) -> bool:
    flat = fold(sentence)
    return any(re.search(rx, flat) for rx in ASK) or bool(re.search(RECENT, flat) and re.search(READ, flat))


def reads(sentence: str) -> bool:
    return not asks(sentence) and bool(re.search(READ, fold(sentence)))


def classify(text: str) -> dict:
    """quem ('voce', 'agente' ou None = parado), a frase que diz o que fazer, o custo e o que mais o passo traz."""
    text = re.sub(r'\s*\(Nota: [^)]*\)', '', re.sub(r'^Sugestão:\s*', '', plain(text)))
    flat, parts = fold(text), sentences(text)
    out = {'passo': parts[0] if parts else '', 'quem': None, 'custo': '', 'tambem': False, 'rascunho': 'rascunho' in flat,
           'espera': bool(re.search(r'(lembretes?|pedidos?) enviad|aguard', flat)), 'livro': bool(re.search(BOOK, text))}
    if re.search(BLOCKED, flat):
        return {**out, 'motivo': 'elo'}
    if re.search(NO_PATH, flat.rstrip('. ')):
        return {**out, 'motivo': 'fonte'}
    # «Casamento não achado em…» conta o que já foi feito; a ação vem depois.
    # Vale a primeira frase, a não ser que ela só conte o que já foi feito («Casamento não achado em…»).
    done = r'\bnao (ha|esta|estao|achad|apareceu)|^ja eram|\blid[oa]s?\b|\btriad[oa]s\b|\blacuna\b|\bso comecam?\b'
    todo = [s for s in parts if asks(s) or reads(s) and not re.search(done, fold(s))]
    if parts and parts[0] not in todo:
        todo = [s for s in parts if re.search(VERB, fold(s))] or todo
    todo = todo or parts or ['']
    first = todo[0]
    mine = asks(first)
    out.update(passo=first, quem='voce' if mine else 'agente', motivo='',
               tambem=any((reads if mine else asks)(s) for s in parts if s != first))
    if 'usuario conferir' in fold(first):
        out['custo'] = 'grátis, conferir uma imagem'
    elif mine:
        out['custo'] = 'taxa do cartório' if re.search(OFFICE, fold(first)) else 'pedido por e-mail; o arquivo informa o preço'
    else:
        out['custo'] = 'grátis, em linha'
    return out


def steps(tree: dict, ends: list, links: list, weak: dict, roots) -> list:
    """tree: do modelo do site. weak: posição do elo -> {(filho, 'pai'|'mae')}. Devolve os passos já em ordem."""
    share, degree = defaultdict(float), {}

    def walk(i, part, deg):
        share[i] += part
        degree[i] = min(deg, degree.get(i, deg))
        for p in filter(None, ((tree[i]['pais'] or {}).get(k) for k in ('pai', 'mae'))):
            walk(p, part / 2, deg + 1)
    for r in roots:
        if r in tree:
            walk(r, 1.0, 0)

    def above(i, seen):
        if i and i not in seen:
            seen.add(i)
            for k in ('pai', 'mae'):
                above((tree[i]['pais'] or {}).get(k), seen)
        return seen

    lean = {}                                               # elo -> quem fica acima dele
    for n, sides in weak.items():
        lean[n] = set().union(*(above(tree[c]['pais'][k], set()) for c, k in sides)) if sides else set()

    out = {}
    for e in ends:
        ids = [i for i in e['ids'] if i in tree]
        side = e['key'].rpartition(':')[2] if ':' in e['key'] else ''
        what = classify(e['proximo'])
        below = [n for n, up in lean.items() if set(ids) & up]
        near = min(below, key=lambda n: len(lean[n]), default=None)
        part = sum(share[i] for i in ids) / (2 if side else 1)
        group = (what['passo'], what['quem'])
        if group in out:                                    # o mesmo papel responde a duas pontas
            old = out[group]
            old['ids'] += [i for i in ids if i not in old['ids']]
            old['parte'] += part
            old['abre'] = 2 * len(old['ids'])
            old['titulo'] += '; ' + e['rotulo']
            continue
        out[group] = {'tipo': 'ponta', 'titulo': e['rotulo'], 'ids': ids, 'texto': e['proximo'], **what, 'parte': part,
                      'abre': 1 if side else 2 * len(ids), 'grau': min((degree[i] for i in ids if i in degree), default=0) + 1,
                      'elo': plain(links[near]['elo']) if near is not None else '', 'preso': near}
    items = list(out.values())
    last = ''
    for n, e in enumerate(links):
        text = last if fold(e['resolve']).strip('. ') == 'o mesmo' else e['resolve']
        last = text
        held = [x['titulo'] for x in items if x['tipo'] == 'ponta' and x['preso'] == n and x['motivo'] == 'elo']
        items.append({'tipo': 'elo', 'titulo': plain(e['elo']), 'ids': e['ids'], 'texto': text, **classify(text),
                      'parte': sum(share[c] / 2 for c, _ in weak.get(n, ())), 'sustenta': len(lean.get(n, ())), 'libera': held,
                      'grau': min((degree[c] + 1 for c, _ in weak.get(n, ()) if c in degree), default=0)})
    for x in items:
        x.pop('preso', None)
        # Sem livro indicado, um agente ainda tem de achar onde ler; com um elo frágil abaixo, o trabalho pode se perder.
        x['peso'] = x['parte'] * (.5 if x['quem'] == 'agente' and not x['livro'] else 1) * (.5 if x.get('elo') else 1)
    return sorted(items, key=lambda x: (-x['peso'], x['titulo']))
