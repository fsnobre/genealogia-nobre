#!/usr/bin/env python3
"""Procura vários nomes ou sobrenomes de uma vez em livros e índices já em texto (OCR).

Adaptado de jotage0410/genealogia-brasil (`ferramentas/buscar_texto.py`, licença MIT).
Ignora acento e maiúscula, junta letras espaçadas ("M A R I A"), junta palavras
hifenizadas na quebra de linha e mostra a página e o trecho encontrado.

Uso:
  python ferramentas/buscar_texto.py livro.txt Moraes Vasconcellos --grafias
  python ferramentas/buscar_texto.py livros/*.txt --lista sobrenomes.txt --grafias
  python ferramentas/buscar_texto.py livro.txt --regex 'moraes.{0,40}costa'

Sempre confira o achado na imagem da página original antes de usar como evidência:
OCR troca letras, números de página e datas.
"""
from __future__ import annotations

import argparse
import re
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from grafias import expressao  # noqa: E402


def ler_texto(caminho: str | Path) -> str:
    """Lê arquivo texto em UTF-8, UTF-16 ou CP1252 (fallback seguro)."""
    dados = Path(caminho).read_bytes()
    try:
        texto = dados.decode("utf-16" if dados[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig")
    except UnicodeDecodeError:
        texto = dados.decode("utf-8-sig", errors="replace")
        perdidas = texto.count("\ufffd")
        if perdidas > sum(c > "\x7f" for c in texto) - perdidas:
            texto = dados.decode("cp1252", errors="replace")
    return texto.replace("\r\n", "\n").replace("\r", "\n")


def limpar(texto: str) -> str:
    """Junta palavras hifenizadas, colapsa letras espaçadas, remove acentos e normaliza espaços."""
    texto = re.sub(r"(\w)-\s*\n\s*(\w)", r"\1\2", texto)
    texto = re.sub(r"(?<!\w)(?:\w ){3,}\w(?!\w)", lambda m: m.group().replace(" ", ""), texto)
    texto = "".join(c for c in unicodedata.normalize("NFD", texto) if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", texto).lower()


def paginas(texto: str) -> list[tuple[int, str]]:
    """Separa páginas por marcador '=== pN' ou quebra de página (\\f)."""
    if re.search(r"(?m)^=== p\d+\r?$", texto):
        partes = re.split(r"(?m)^=== p(\d+)\r?\n", texto)
        return [(int(n), t) for n, t in zip(partes[1::2], partes[2::2])]
    return list(enumerate(texto.split("\f"), 1))


def limpar_regex(padrao: str) -> str:
    """Remove acentos e deixa minúscula preservando escapes como \\s, \\d e \\w."""
    saida, i = [], 0
    while i < len(padrao):
        if padrao[i] == "\\" and i + 1 < len(padrao):
            saida.append(padrao[i : i + 2])
            i += 2
            continue
        decomp = unicodedata.normalize("NFD", padrao[i])
        sem = "".join(c for c in decomp if not unicodedata.combining(c))
        saida.append(sem.lower())
        i += 1
    return "".join(saida)


def compilar_padroes(
    nomes: list[str],
    *,
    usar_grafias: bool = False,
    regexes: list[str] | None = None,
) -> dict[str, re.Pattern[str]]:
    """Compila padrões de busca para nomes (com ou sem grafias antigas) e regexes."""
    padroes: dict[str, re.Pattern[str]] = {}
    for nome in nomes:
        palavras = [expressao(p) if usar_grafias else re.escape(limpar(p)) for p in nome.split()]
        padroes[nome] = re.compile(r"(?<!\w)" + r"\s+(?:d[aeo]s?\s+)?".join(palavras) + r"(?!\w)")
    for r in regexes or []:
        padroes[r] = re.compile(limpar_regex(r), re.I)
    return padroes


def procurar(
    texto: str,
    padroes: dict[str, re.Pattern[str]],
    antes: int = 80,
    depois: int = 130,
) -> dict[str, list[tuple[int, str]]]:
    """Devolve {termo: [(página, trecho)]}."""
    achados: dict[str, list[tuple[int, str]]] = {termo: [] for termo in padroes}
    for numero, corpo in paginas(texto):
        corpo_limpo = limpar(corpo)
        for termo, padrao in padroes.items():
            for m in padrao.finditer(corpo_limpo):
                achados[termo].append((numero, corpo_limpo[max(0, m.start() - antes) : m.end() + depois]))
    return achados


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("arquivos_e_nomes", nargs="+", help="arquivos de texto e nomes a procurar")
    ap.add_argument("--lista", help="arquivo com um nome por linha")
    ap.add_argument("--grafias", action="store_true", help="aceita as grafias antigas de cada nome")
    ap.add_argument("--regex", action="append", default=[], help="expressão regular, sem acento")
    ap.add_argument("--max", type=int, default=8, help="trechos por nome e arquivo (padrão: 8)")
    ap.add_argument("--antes", type=int, default=80, help="caracteres de contexto antes (padrão: 80)")
    ap.add_argument("--depois", type=int, default=130, help="caracteres de contexto depois (padrão: 130)")
    args = ap.parse_args(argv)

    extensoes = (".txt", ".md", ".tsv", ".csv")
    arquivos, nomes = [], []
    for a in args.arquivos_e_nomes:
        if a.lower().endswith(extensoes):
            if not Path(a).is_file():
                ap.error(f"não achei o arquivo: {a}")
            arquivos.append(a)
        else:
            nomes.append(a)
    if args.lista:
        arquivos = [a for a in arquivos if a != args.lista]
        nomes += [x.strip() for x in ler_texto(args.lista).split("\n") if x.strip() and not x.startswith("#")]
    if not arquivos or not (nomes or args.regex):
        ap.error("diga ao menos um arquivo de texto (.txt, .md, .tsv ou .csv) e um nome")

    padroes = compilar_padroes(nomes, usar_grafias=args.grafias, regexes=args.regex)

    for arquivo in arquivos:
        texto = ler_texto(arquivo)
        pags = paginas(texto)
        letras = len(re.sub(r"\s", "", texto))
        print(f"\n=== {arquivo}: {len(pags)} páginas, {letras} letras")
        if pags and letras < 50 * len(pags):
            print("  AVISO: quase sem texto (possível PDF só imagem). Zero aqui não diz nada.")
        for termo, lista in procurar(texto, padroes, antes=args.antes, depois=args.depois).items():
            print(f"  {termo}: {len(lista)}")
            for numero, trecho in lista[: args.max]:
                print(f"    p. {numero}: ...{trecho}...")
            if len(lista) > args.max:
                print(f"    e mais {len(lista) - args.max} (use --max)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
