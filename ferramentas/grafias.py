#!/usr/bin/env python3
"""Lista grafias antigas, curingas e regex para nomes/sobrenomes em português.

Adaptado de jotage0410/genealogia-brasil (`ferramentas/grafias.py`, licença MIT),
com trocas adicionais frequentes em registros portugueses e brasileiros antigos
(como X/G/J em Ximenes/Gemenes).

Uso:
  python ferramentas/grafias.py Peixoto
  python ferramentas/grafias.py Moraes Vasconcellos --duas
"""
from __future__ import annotations

import argparse
import itertools
import re
import unicodedata

# (padrão, trocas). Vale a primeira linha que casar; o mais longo vem antes.
TROCAS = [
    (r"aens$|aes$|ais$", ["aes", "ais", "aens"]),
    (r"oens$|oes$|oez$", ["oes", "oens", "oez"]),
    (r"ao$|am$", ["ao", "am", "an"]),
    (r"(?:mp|m|n)(?=[çc]a[om]$)", ["n", "mp", "m", "nn"]),
    (r"es$|ez$", ["es", "ez", "is"]),
    (r"ph|ff|f", ["f", "ph", "ff"]),
    (r"pt|t(?=ista)", ["t", "pt", "tt", "th", "ct"]),
    (r"th|tt|ct|t", ["t", "th", "tt", "ct"]),
    (r"ch", ["ch", "x", "c"]),
    (r"qu", ["qu", "cu", "gu", "co"]),
    (r"sc(?=[eiy])", ["sc", "c", "s", "ss"]),
    (r"(?<=[aeiou])c(?=[eiy])", ["c", "s", "z", "ss", "sc"]),
    (r"ss|ç|c(?=[eiy])|s|z", ["s", "z", "ss", "c"]),
    (r"cc|c|k|q", ["c", "cc", "k", "q", "g"]),
    (r"g(?=[eiy])|j", ["g", "j", "i", "x"]),
    (r"gu(?=[eiy])", ["gu", "g"]),
    (r"g", ["g", "q", "c"]),
    (r"x", ["x", "ch", "s", "g", "j"]),
    (r"ll|l", ["l", "ll", "r"]),
    (r"rr|r", ["r", "rr", "l"]),
    (r"nn|n", ["n", "nn", "m"]),
    (r"mm|m", ["m", "mm", "n"]),
    (r"pp|p", ["p", "pp"]),
    (r"dd|d", ["d", "dd"]),
    (r"ei?a(?=s?$)", ["eia", "ea", "eya"]),
    (r"y|i", ["i", "y", "e"]),
    (r"e[iy](?=[jrx])", ["ei", "ey", "e"]),
    (r"a[iy](?=x)", ["ai", "ay", "a"]),
    (r"e", ["e", "i"]),
    (r"ou", ["ou", "o", "oi", "u", "ov"]),
    (r"o", ["o", "u"]),
    (r"v|w", ["v", "w", "u", "b"]),
    (r"u", ["u", "o", "v"]),
    (r"b", ["b", "v"]),
    (r"h", ["h", ""]),
]
PADROES = tuple((re.compile(padrao), trocas) for padrao, trocas in TROCAS)
VOGAIS = tuple("aeiouy")


def limpo(texto: str) -> str:
    """Minúsculas e sem acento, preservando ç para preservar o som de s."""
    fora = []
    for letra in texto.lower():
        if letra == "ç":
            fora.append("ç")
            continue
        fora += [c for c in unicodedata.normalize("NFD", letra) if not unicodedata.combining(c)]
    return "".join(fora)


def dobrar(texto: str) -> str:
    """Minúsculas, sem acentos e ç -> c (compatível com expressao())."""
    return limpo(texto).replace("ç", "c")


def pedacos(nome: str) -> list[tuple[str, list[str]]]:
    """Quebra o nome em pedaços: [(o que está escrito, [trocas])]."""
    nome_l, i = limpo(nome), 0
    saida: list[tuple[str, list[str]]] = []
    while i < len(nome_l):
        for padrao, trocas in PADROES:
            m = padrao.match(nome_l, i)
            if m and m.group():
                atual = "c" if m.group() == "ç" else m.group()
                # Letra dobrada no começo do nome quase não existe; queda de H inicial (troca vazia) existe.
                saida.append(
                    (
                        atual,
                        [t for t in trocas if t != atual and (i or not t or t[:1] != t[1:2])],
                    )
                )
                i = m.end()
                break
        else:
            saida.append((nome_l[i], []))
            i += 1
    return saida


def peso(pedaco: str) -> int:
    """Quanto menor, mais comum é a troca."""
    if pedaco in ("s", "ss", "z", "c", "es", "ez", "aes", "ais", "aens", "oes", "oens", "i", "y", "ph", "th"):
        return 0
    return 2 if pedaco in ("e", "o", "u") else 1


def variantes(nome: str, duas: bool = False) -> list[str]:
    p = pedacos(nome)
    base = [x for x, _ in p]
    vistos, saida = {"".join(base)}, []
    uma = sorted(
        ((ordem, i, t) for i, (_, ts) in enumerate(p) for ordem, t in enumerate(ts)),
        key=lambda x: (x[0] + peso(base[x[1]]), x[1]),
    )
    grupos = [[(i, t)] for _, i, t in uma]
    if duas:
        comuns = [(i, t) for ordem, i, t in uma if ordem == 0]
        grupos += [list(par) for par in itertools.combinations(comuns, 2) if par[0][0] != par[1][0]]
    for grupo in grupos:
        novo = list(base)
        for i, t in grupo:
            novo[i] = t
        novo_s = "".join(novo)
        if novo_s not in vistos:
            vistos.add(novo_s)
            saida.append(novo_s)
    if base and base[0] in VOGAIS:
        h_ini = "h" + "".join(base)
        if h_ini not in vistos:
            saida.append(h_ini)
    return saida


def curingas(nome: str) -> list[str]:
    """Gera buscas com curinga (? e *), mantendo ao menos três letras fixas."""
    p, saida = pedacos(nome), []
    for i, (atual, trocas) in enumerate(p):
        if not trocas or i == 0:
            continue
        sinal = "?" * len(atual) if all(len(t) == len(atual) for t in trocas[:2]) else "*"
        novo = "".join(sinal if j == i else x for j, (x, _) in enumerate(p))
        if len(re.sub(r"[?*]", "", novo)) >= 3 and novo not in saida:
            saida.append(novo)
    return saida


def expressao(nome: str) -> str:
    """Regex que casa o nome e combinações das trocas em texto passado por dobrar()."""
    p = pedacos(nome)
    prefixo = "h?" if p and p[0][0] in VOGAIS else ""
    return prefixo + "".join(
        re.escape(a)
        if not ts
        else "(?:" + "|".join(re.escape(x) for x in [a, *ts] if x) + ")" + ("?" if "" in ts else "")
        for a, ts in p
    )


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Lista grafias antigas, curingas e regex de nomes/sobrenomes.")
    ap.add_argument("nome", nargs="+", help="um ou mais nomes ou sobrenomes")
    ap.add_argument("--duas", action="store_true", help="inclui duas trocas simultâneas")
    ap.add_argument("--max", type=int, default=40, help="máximo de grafias exibidas (padrão: 40)")
    args = ap.parse_args(argv)
    for nome in args.nome:
        v = variantes(nome, args.duas)
        suf = " ..." if len(v) > args.max else ""
        print(f"\n{nome}")
        print("  Grafias:  " + ", ".join(x.capitalize() for x in v[: args.max]) + suf)
        print("  Curinga:  " + ", ".join(x.capitalize() for x in curingas(nome)))
        print("  Regex:    " + expressao(nome))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
