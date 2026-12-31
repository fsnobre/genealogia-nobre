#!/usr/bin/env python3
"""Estima que imagem abrir num livro sem índice, a partir das datas de imagens já lidas.

Adaptado de jotage0410/genealogia-brasil (`ferramentas/pagina.py`, licença MIT). Offline; só faz conta, não lê imagem.

Uso:
  python ferramentas/achar_imagem.py 12/11/1899 --imagens 312 m0005=03/02/1895 m0290=20/07/1903
  python ferramentas/achar_imagem.py 11/1899 5=1895 "150=dezoito de setembro de 1899" 290=07/1903

Abra a imagem indicada, leia a data, acrescente IMAGEM=DATA e rode de novo. A data procurada pode ser
dia, mês (11/1899) ou ano (1899). Avisa quando as datas voltam para trás (dois livros juntos, folhas
trocadas ou data mal lida). É estimativa: não achar na imagem indicada não prova ausência.
"""
from __future__ import annotations

import argparse
import datetime
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import datas  # noqa: E402

UM = datetime.timedelta(1)


def le_data(texto):
    """(primeiro dia, último dia) do que foi escrito, ou None."""
    texto = texto.strip()
    m = re.fullmatch(r"(?:(\d{1,2})[/.-])?(\d{4})", texto)
    if m:
        ano, mes = int(m[2]), int(m[1] or 0)
        if not 1400 <= ano <= 2100 or m[1] and not 1 <= mes <= 12:
            return None
        if not mes:
            return datetime.date(ano, 1, 1), datetime.date(ano, 12, 31)
        return datetime.date(ano, mes, 1), datetime.date(ano + mes // 12, mes % 12 + 1, 1) - UM
    x = next((x for x in datas.ler(texto) if x["de"]), None)
    return (x["de"], x["ate"]) if x else None


def le_ponto(texto):
    imagem, sinal, data = texto.partition("=")
    imagem = re.sub(r"^m", "", imagem.strip())  # m0150, como no cache do Digitarq
    d = le_data(data) if sinal and imagem.strip().isdigit() else None
    if not d or int(imagem) < 1:
        raise ValueError(f'Não entendi "{texto}". Escreva o número da imagem, o sinal de igual e a data que está nela: 150=18/09/1899')
    return int(imagem), d[0] + (d[1] - d[0]) / 2


def fora_de_ordem(pontos):
    """Os pares de imagens seguidas em que a data volta para trás mais de um mês."""
    return [(a, b) for a, b in zip(pontos, pontos[1:]) if b[1] < a[1] - 31 * UM]


def procura(pontos, alvo, total=None):
    """{de, ate, abra, como, passo}: as imagens entre as quais o dia está e qual abrir agora."""
    antes = max((p for p in pontos if p[1] <= alvo), default=None)
    depois = min((p for p in pontos if p[1] > alvo and (not antes or p[0] > antes[0])), default=None)
    fim = total or max(p[0] for p in pontos)
    dias = (pontos[-1][1] - pontos[0][1]).days
    imagens = pontos[-1][0] - pontos[0][0]
    passo = dias / imagens if imagens and dias > 0 else None  # quantos dias o livro anda por imagem
    if antes and depois:
        vao, falta = (depois[1] - antes[1]).days, (alvo - antes[1]).days
        k = antes[0] + round((depois[0] - antes[0]) * falta / vao)
        dentro = depois[0] - antes[0] - 1
        if dentro < 1:
            return {"de": antes[0], "ate": depois[0], "abra": None, "como": "achou", "passo": passo}
        return {"de": antes[0], "ate": depois[0], "abra": min(max(k, antes[0] + 1), depois[0] - 1), "como": "entre", "passo": passo}
    if antes:
        k = antes[0] + (round((alvo - antes[1]).days / passo) if passo else 10)
        ultima = antes[0] >= fim if total else False
        return {"de": antes[0], "ate": fim if total else None, "abra": None if ultima else min(max(k, antes[0] + 1), total or k + 1), "como": "acabou" if ultima or total and k > total else "depois", "passo": passo}
    primeira = min(pontos)
    k = primeira[0] - (round((primeira[1] - alvo).days / passo) if passo else 10)
    return {"de": 1, "ate": primeira[0], "abra": None if primeira[0] == 1 else max(1, min(k, primeira[0] - 1)), "como": "comecou" if primeira[0] == 1 or k < 1 else "antes", "passo": passo}


def ritmo(passo):
    if not passo:
        return ""
    return f"O livro anda {passo:.0f} dia{'s' if passo >= 1.5 else ''} por imagem, em média." if passo >= 1 else f"O livro tem perto de {1 / passo:.0f} imagens por dia."


def conta_periodo(pontos, de, ate, total, quer):
    """Um mês ou um ano ocupa muitas imagens: diz a do começo, a do fim e qual abrir para acertar. None quando o período todo cai fora do livro."""
    a, b = procura(pontos, de, total), procura(pontos, ate, total)
    if a["como"] == b["como"] and a["como"] in ("acabou", "comecou"):
        return None
    comeco = a["abra"] or (a["de"] if a["como"] == "achou" else 1)
    fim = b["abra"] or (b["ate"] if b["como"] == "achou" else b["de"])
    abra = a["abra"] or b["abra"]
    if not abra:
        r = [f"{quer}: vai da imagem {comeco} à {fim}. Leia todas, até o fim da última página."]
    else:
        r = [f"{quer}: pela conta, vai mais ou menos da imagem {comeco} à {fim}. É o trecho todo para ler, e não uma imagem só.",
             f"Para acertar o {'começo' if a['abra'] else 'fim'}, abra a imagem {abra}, leia a data e rode de novo com {abra}=DATA."]
    if b["passo"]:
        folga = round(31 / b["passo"])
        r.append(ritmo(b["passo"]))
        if not abra and folga and (not total or fim < total):
            r.append(f"Não está ali? O batismo podia vir semanas depois do nascimento: leia até a imagem {min(fim + folga, total or fim + folga)}.")
    return r


def conta(pontos, de, ate, total):
    volta = [f"Atenção: a imagem {b[0]} ({b[1]:%d/%m/%Y}) é mais antiga que a {a[0]} ({a[1]:%d/%m/%Y})." for a, b in fora_de_ordem(pontos)]
    if volta:  # com dois livros no mesmo filme, a conta única mandaria para o lugar errado
        return volta + ["Pode haver dois livros no mesmo filme, folhas fora de ordem ou uma data lida errado. Releia a data; se for isso mesmo, faça a conta em cada parte, só com as imagens dela."]
    quer = f"{de:%d/%m/%Y}" if de == ate else f"{de:%d/%m/%Y} a {ate:%d/%m/%Y}"
    periodo = conta_periodo(pontos, de, ate, total, quer) if de != ate else None
    if periodo:
        return periodo
    alvo = de + (ate - de) / 2
    r, x = [], procura(pontos, alvo, total)
    if x["como"] == "achou":
        r.append(f"{quer}: está na imagem {x['de']} ou na {x['ate']}. Leia as duas, até o fim da página.")
    elif x["como"] == "entre":
        r.append(f"{quer}: abra a imagem {x['abra']}. O dia está entre a {x['de']} e a {x['ate']}.")
        r.append(f"Leia a data e rode de novo com {x['abra']}=DATA.")
    elif x["como"] in ("depois", "antes"):
        r.append(f"{quer}: abra a imagem {x['abra']}. O dia fica {'depois' if x['como'] == 'depois' else 'antes'} de tudo o que você já leu, e por isso a conta é menos certa.")
    else:
        lado, livro = ("depois da última", "seguinte") if x["como"] == "acabou" else ("antes da primeira", "anterior")
        r.append(f"{quer}: pela conta, fica {lado} imagem. Pode ser o livro {livro}.")
        if x["abra"]:
            r.append(f"Confira antes: abra a imagem {x['abra']} e leia a data.")
    if x["passo"]:
        r.append(ritmo(x["passo"]))
        folga = round(31 / x["passo"])
        if x["como"] == "achou" and folga:
            r.append(f"Não está ali? O batismo podia vir semanas depois do nascimento: leia até a imagem {min(x['ate'] + folga, total or x['ate'] + folga)}.")
    return r


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dia", help="data procurada: 12/11/1899, 11/1899 ou 1899")
    ap.add_argument("lidas", nargs="+", help="imagens já abertas: IMAGEM=DATA")
    ap.add_argument("--imagens", type=int, help="total de imagens do livro")
    o = ap.parse_intermixed_args(argv)
    try:
        alvo = le_data(o.dia)
        if not alvo:
            raise ValueError(f'Não entendi a data "{o.dia}". Escreva 12/11/1899, 11/1899 ou 1899.')
        pontos = sorted(dict(map(le_ponto, o.lidas)).items())
        if o.imagens is not None and o.imagens < pontos[-1][0]:
            raise ValueError(f"O livro não pode ter {o.imagens} imagens: você leu a {pontos[-1][0]}.")
    except ValueError as erro:
        print(f"Erro: {erro}", file=sys.stderr)
        return 1
    print("\n".join(conta(pontos, *alvo, o.imagens)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
