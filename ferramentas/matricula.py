#!/usr/bin/env python3
"""Decodifica a matrícula de 32 dígitos de certidões civis brasileiras e valida o DV.

Regra nacional: art. 473 do Provimento CNJ 149/2023 e Anexo IV do Provimento 63/2017.
Adaptado de jotage0410/genealogia-brasil (`ferramentas/matricula.py`, licença MIT).

Uso:
  python ferramentas/matricula.py "000000 01 55 1935 1 00012 034 0000567 17"

Aviso de privacidade: matrícula de pessoa viva é dado pessoal — não registre em arquivos
versionados no Git.
"""
from __future__ import annotations

import datetime
import re
import sys

TIPOS = {
    "1": "nascimento (livro A)",
    "2": "casamento (livro B)",
    "3": "casamento religioso com efeito civil (livro B auxiliar)",
    "4": "óbito (livro C)",
    "5": "natimorto (livro C auxiliar)",
    "6": "proclamas (livro D)",
    "7": "outros atos (livro E)",
}

# Ficha pública do CNJ: endereço, telefone, data de instalação e acervos recolhidos.
FICHA_CNJ = "https://justicaaberta.cnj.jus.br/produtividade-serventia-extrajudicial/"


def digito(base30: str) -> str:
    """Calcula os dois dígitos verificadores (módulo 11, Provimentos CNJ 3/2009 e 63/2017)."""
    b = re.sub(r"\D", "", str(base30))
    if len(b) != 30:
        raise ValueError(f"a base da matrícula tem 30 números; aqui há {len(b)}")
    r1 = sum(int(b[i]) * ((i + 2) % 11) for i in range(30)) % 11
    d1 = 1 if r1 == 10 else r1
    s31 = b + str(d1)
    r2 = sum(int(s31[i]) * ((i + 1) % 11) for i in range(31)) % 11
    d2 = 1 if r2 == 10 else r2
    return f"{d1}{d2}"


def conferir(matricula: str) -> tuple[bool, str]:
    """Devolve (valido, dv_esperado) para uma matrícula de 32 dígitos."""
    n = re.sub(r"\D", "", str(matricula))
    if len(n) != 32:
        raise ValueError(f"a matrícula tem 32 números; aqui há {len(n)}")
    esperado = digito(n[:30])
    return n[30:] == esperado, esperado


def ler(matricula: str) -> dict[str, str]:
    """Extrai cartório (CNS), link CNJ, acervo, ano, tipo, livro, folha, termo e valida o DV."""
    n = re.sub(r"\D", "", matricula)
    if len(n) != 32:
        raise ValueError(f"a matrícula tem 32 números; aqui há {len(n)}")
    if n[8:10] != "55":
        raise ValueError("os dígitos 9 e 10 devem ser 55 (registro civil); confira a cópia")
    if n[14] not in TIPOS:
        raise ValueError(f"tipo de livro desconhecido: {n[14]}")
    ano = int(n[10:14])
    hoje = datetime.date.today().year
    ano_txt = n[10:14] if 1874 <= ano <= hoje + 1 else f"{n[10:14]} (fora do intervalo usual; confira)"
    certo, esperado = conferir(n)
    dv_txt = f"{n[30:]} (válido)" if certo else f"{n[30:]} (inválido; esperado {esperado})"
    acervo_txt = (
        "01 (próprio)"
        if n[6:8] == "01"
        else f'{n[6:8]} (cartório incorporado — veja "Acervos recolhidos" na ficha CNJ)'
    )
    return {
        "cartorio_cns": n[:6],
        "ficha_cnj": FICHA_CNJ + n[:6],
        "acervo": acervo_txt,
        "ano_registro": ano_txt,
        "tipo": TIPOS[n[14]],
        "livro": str(int(n[15:20])),
        "folha": str(int(n[20:23])),
        "termo": str(int(n[23:30])),
        "digito_verificador": dv_txt,
    }


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if not args or args[0] in ("-h", "--help"):
        print(__doc__.strip())
        return 0
    try:
        dados = ler(" ".join(args))
    except ValueError as erro:
        print(f"Erro: {erro}", file=sys.stderr)
        return 1
    for campo, valor in dados.items():
        print(f"{campo}: {valor}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
