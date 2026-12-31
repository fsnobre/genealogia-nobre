#!/usr/bin/env python3
"""Interpreta graus de dispensas matrimoniais e calcula parentescos na árvore.

Adaptado de jotage0410/genealogia-brasil (`ferramentas/parentesco.py`, licença MIT),
lendo minha-familia/arvore.json, sem nunca gravar.

Uso:
  python ferramentas/parentesco.py papel "no terceiro grau de consanguinidade atingente ao segundo"
  python ferramentas/parentesco.py papel "3.º e 4.º grau de consanguinidade" --casal I0012 I0013
  python ferramentas/parentesco.py entre I0008 I0009
  python ferramentas/parentesco.py casais
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import arvore_local  # noqa: E402
import grafias  # noqa: E402

ORDINAL = ["", "primeiro", "segundo", "terceiro", "quarto", "quinto", "sexto", "sétimo", "oitavo"]
NUMERO = {
    "primeyro": 1, "primro": 1, "segdo": 2, "terceyro": 3, "tercro": 3,
    **{o: n for n, o in enumerate(ORDINAL[:6]) if o},
    **{str(n): n for n in range(1, 6)},
    **dict(zip(("i", "ii", "iii", "iv"), range(1, 5))),
}
GRAU = re.compile(r"gra(?:u|o|us|os)|grs?")
LIGA = re.compile(r"at?tin(?:g|j)entes?|atinentes?|tocantes?|mi[sx]t[oa]s?|mesclad[oa]s?|misturad[oa]s?|desigua(?:l|es|is)")
MIUDAS = set(
    "a ao aos o os as do da dos das de no na nos em por pelo pela e com para linha linhas transversal colateral "
    "collateral lateral obliqua igual iguais simples grau graus grao graos gr grs civil parentesco parentescos "
    "impedimento impedimentos dito ditos outro outra tambem mais vez vezes duas tres dobrado duplicado duplicados "
    "triplicado licita illicita ilicita licito illicito ilicito copula via vias lado lados".split()
)
TIPOS = [
    ("sangue", re.compile(r"(?:con)?s[ae]n?gu?in|consang|sangue$|cogna.*natural")),
    ("afinidade", re.compile(r"aff?in")),
    ("espiritual", re.compile(r"esp[iy]ritua")),
    ("honestidade", re.compile(r"honest")),
]
VEZES = {"duplicado": 2, "duplicados": 2, "dobrado": 2, "triplicado": 3}

DESCE = ["", "filho", "neto", "bisneto", "trineto", "tetraneto"]
SOBE = ["", "pai ou mãe", "avô ou avó", "bisavô ou bisavó", "trisavô ou trisavó", "tataravô ou tataravó"]
GERACAO = ["", "pais", "avós", "bisavós", "trisavós", "tataravós"]
DO_OUTRO = {(1, 1): "irmão ou irmã", (2, 1): "tio, tia, sobrinho ou sobrinha", (2, 2): "primo-irmão ou prima-irmã"}


def pedacos(texto: str) -> list[str]:
    t = "".join(c for c in unicodedata.normalize("NFKD", texto.lower()) if not unicodedata.combining(c))
    t = re.sub(r"(\d)\s?[.°]?\s?o\b|(\d)[.]?(?:ro|do|to)\b", lambda m: (m[1] or m[2]) + " ", t)
    return re.findall(r"[a-z]+|\d+|[,;.:]", re.sub(r"\b(grs?)\.", r"\1 ", t))


def tipo_de(palavra: str) -> str | None:
    return next((t for t, r in TIPOS if r.match(palavra)), None)


def le_graus(texto: str) -> list[dict]:
    """Extrai os impedimentos/graus descritos num trecho de dispensa matrimonial."""
    t = pedacos(texto)

    def passa(x):
        return x in MIUDAS or x in ",;" or bool(LIGA.fullmatch(x) or GRAU.fullmatch(x) or tipo_de(x))

    ordinais = [i for i, x in enumerate(t) if x in NUMERO]
    graus = {
        i
        for i in ordinais
        if any(0 <= j < len(t) and GRAU.fullmatch(t[j]) for j in (i - 1, i + 1))
        or i + 2 < len(t) and t[i + 1] in ("igual", "simples") and GRAU.fullmatch(t[i + 2])
    }
    novos = graus
    while novos:
        novos = {
            j
            for i, j in [*zip(ordinais, ordinais[1:]), *zip(ordinais[1:], ordinais)]
            if i in graus
            and j not in graus
            and all(map(passa, t[min(i, j) + 1 : max(i, j)]))
            and (j + 1 == len(t) or t[j + 1] in ".:" or passa(t[j + 1]))
        }
        graus |= novos
    graus_ord = sorted(graus)

    itens, n = [], 0
    while n < len(graus_ord):
        i = f = graus_ord[n]
        dois = False
        if n + 1 < len(graus_ord):
            meio = t[i + 1 : graus_ord[n + 1]]
            forte = any(LIGA.fullmatch(x) for x in meio) or ("com" in meio or "para" in meio) and "," not in meio
            lista = (
                n and t[i - 1] in ",;" and not itens[-1]["par"]
                or n + 2 < len(graus_ord) and t[graus_ord[n + 1] + 1 : graus_ord[n + 2]] in ([","], ["e"])
            )
            dois = not forte and "e" in meio and not lista and not any(tipo_de(x) or x in ",;" or x in VEZES or x.startswith("vez") for x in meio)
            if forte or dois:
                n += 1
                f = graus_ord[n]
        n += 1
        fim = graus_ord[n] if n < len(graus_ord) else len(t)
        depois = t[f + 1 : fim]
        for corte, x in enumerate(depois):
            if x in ",;.:" or x == "e":
                depois = depois[:corte]
                break
        antes = t[itens[-1]["fim"] if itens else 0 : i][::-1]
        tipo = next((tipo_de(x) for x in [*t[i:f], *depois] if tipo_de(x)), None)
        for x in antes if not tipo else ():
            tipo = tipo_de(x)
            if tipo or x not in MIUDAS:
                break
        perto = [*t[i:f], *depois]
        vezes = max(
            [1]
            + [VEZES.get(x, 1) for x in perto]
            + [{"duas": 2, "2": 2, "tres": 3, "3": 3}.get(perto[k - 1], 1) for k, x in enumerate(perto) if x == "vezes" and k]
        )
        par = sorted((NUMERO[t[i]], NUMERO[t[f]]), reverse=True)
        itens.append({
            "tipo": tipo,
            "graus": tuple(par),
            "vezes": vezes,
            "dois": dois and par[0] != par[1],
            "civil": "civil" in perto,
            "ilicita": any(re.match(r"ill?icit", x) for x in perto),
            "par": f != i,
            "fim": f + 1,
        })
    no_texto = list(dict.fromkeys(filter(None, map(tipo_de, t))))
    for x in itens:
        x["tipo"] = x["tipo"] or (no_texto[0] if len(no_texto) == 1 else "sangue")
    itens += [
        {"tipo": k, "graus": None, "vezes": 1, "dois": False, "civil": False, "ilicita": False}
        for k in ("espiritual", "honestidade")
        if k in no_texto and k not in [x["tipo"] for x in itens]
    ]
    if "afinidade" in no_texto and not itens:
        itens.append({"tipo": "afinidade", "graus": None, "vezes": 1, "dois": False, "civil": False, "ilicita": any(re.match(r"ill?icit", x) for x in t)})
    return itens


def nome_do_grau(m: int, n: int) -> str:
    return f"{ORDINAL[m]} grau igual" if m == n else f"{ORDINAL[m]} grau atingente ao {ORDINAL[n]}"


def servem(x: dict) -> list[tuple[int, int]]:
    m, n = x["graus"]
    return [(m - k, k) for k in range(m // 2, 0, -1)] if x["civil"] else [(m, n), (m, m), (n, n)] if x["dois"] else [(m, n)]


def hoje_se_diz(m: int, n: int) -> str:
    if n == 1:
        return "irmãos" if m == 1 else "tio e sobrinha, ou tia e sobrinho" if m == 2 else f"um é irmão ou irmã do {SOBE[m - 1].replace(' ou ', ' ou da ')} do outro"
    if n == 2:
        return "primos-irmãos" if m == 2 else f"um é primo-irmão do {SOBE[m - 2].replace(' ou ', ' ou da ')} do outro"
    return f"os dois são {DESCE[m - 2]}s de primos-irmãos" if m == n else f"um é {DESCE[m - 2]} e o outro é {DESCE[n - 2]} de primos-irmãos"


def explica(x: dict) -> list[str]:
    if x["tipo"] == "espiritual":
        return [
            "PARENTESCO ESPIRITUAL",
            "Não é de sangue: um batizou ou foi padrinho do outro, ou de um filho do outro.",
            "Onde procurar: nos batismos dos dois e nos dos filhos de casamento anterior (padrinhos).",
        ]
    if x["tipo"] == "honestidade":
        return [
            "PÚBLICA HONESTIDADE",
            "Não é de sangue: um dos noivos já havia contratado casamento com parente próximo do outro (irmão, pai ou filho).",
            "Onde procurar: em proclamas e processos matrimoniais anteriores das duas famílias.",
        ]
    m, n = x["graus"] or (None, None)
    if x["tipo"] == "afinidade":
        titulo = "AFINIDADE" + (" ILÍCITA" if x["ilicita"] else "") + (f", {nome_do_grau(m, n).upper()}" if m else "")
        quem = f"{DO_OUTRO.get((m, n)) or 'parente de sangue'} do outro" + (f" ({hoje_se_diz(m, n)})" if m and (m, n) not in DO_OUTRO else "")
        if x["ilicita"]:
            return [
                titulo,
                f"Um dos noivos teve relação fora do casamento com alguém que era {quem}.",
                "Onde procurar: nos autos da dispensa (Câmara Eclesiástica) e em batismos de filhos naturais.",
            ]
        return [
            titulo,
            f"Um dos noivos era viúvo, e o cônjuge falecido era {quem}.",
            "Onde procurar: no primeiro casamento e no óbito desse cônjuge anterior.",
        ]
    if x["civil"]:
        return [
            f"{ORDINAL[m].upper()} GRAU NA CONTA CIVIL",
            "A lei civil soma as gerações dos dois lados até o ancestral comum. Pode corresponder a:",
            *(f"- {hoje_se_diz(*g)} (na conta canônica pré-1983: {nome_do_grau(*g)})" for g in servem(x)),
        ]
    casal = "do mesmo casal (ou da mesma pessoa)"
    linhas = [nome_do_grau(m, n).upper() + (f", {['DUAS', 'TRÊS'][x['vezes'] - 2]} VEZES" if x["vezes"] > 1 else "")]
    linhas.append(f"Os dois são {DESCE[m]}s {casal}." if m == n else f"Um é {DESCE[m]} e o outro é {DESCE[n]} {casal}.")
    linhas.append(f"Hoje se diz: {hoje_se_diz(m, n)}.")
    if m > 2:
        linhas.append(
            f"Quem eram irmãos: um {SOBE[m - 1]} de um e um {SOBE[n - 1]} do outro."
            if n > 1
            else f"Quem eram irmãos: um {SOBE[m - 1]} de um e o outro noivo."
        )
    if m < len(GERACAO) and n < len(GERACAO):
        linhas.append(
            f"Onde procurar: entre os {2 ** m} {GERACAO[m]} de cada um."
            if m == n
            else f"Onde procurar: entre os {2 ** m} {GERACAO[m]} de um e os {f'{2 ** n} ' if n > 1 else ''}{GERACAO[n]} do outro."
        )
    linhas.append(f"Na conta civil: {ORDINAL[m + n] if m + n < len(ORDINAL) else f'{m + n}º'} grau.")
    if x["vezes"] > 1:
        linhas.append("Parentesco múltiplo: há mais de um casal ancestral comum para localizar.")
    if x["dois"]:
        linhas.append(f"Pode representar grau desigual ({ORDINAL[m]} atingente ao {ORDINAL[n]}) ou dois vínculos distintos ({ORDINAL[n]} e {ORDINAL[m]}). Os autos da dispensa esclarecem.")
    return linhas


class Arvore:
    """Grafo leve em memória (somente leitura) a partir da árvore da família ou de um JSON local."""

    def __init__(self, pessoas: dict[str, dict], casais: list[tuple[str, str]]):
        self.p = pessoas  # gid -> {id, nome, sexo, pai, mae}
        self.casais = casais

    @classmethod
    def de_json(cls, caminho: Path) -> "Arvore":
        raw = json.loads(caminho.read_text(encoding="utf-8"))
        pessoas = {}
        for item in raw.get("people", []):
            gid = item["id"]
            pessoas[gid] = {
                "id": gid,
                "nome": item["nome"],
                "sexo": item.get("sexo", ""),
                "pai": item.get("pai"),
                "mae": item.get("mae"),
            }
        casais = [tuple(c) for c in raw.get("couples", []) if len(c) == 2]
        return cls(pessoas, casais)

    @classmethod
    def da_familia(cls) -> "Arvore":
        a = arvore_local.ler()
        pessoas = {i: {"id": i, "nome": arvore_local.nome(a, i), "sexo": p.get("sexo", ""), "pai": None, "mae": None}
                   for i, p in a["pessoas"].items()}
        casais = []
        for f in a["familias"].values():
            pai, mae = f.get("pai"), f.get("mae")
            if pai and mae:
                casais.append((pai, mae))
            for c in f.get("filhos", {}):
                pessoas[c]["pai"] = pessoas[c]["pai"] or pai
                pessoas[c]["mae"] = pessoas[c]["mae"] or mae
        return cls(pessoas, casais)

    def resolver(self, termo: str) -> str:
        if termo in self.p:
            return termo
        alvo = grafias.dobrar(termo)
        exatos = [gid for gid, d in self.p.items() if grafias.dobrar(d["nome"]) == alvo]
        if len(exatos) == 1:
            return exatos[0]
        parciais = [gid for gid, d in self.p.items() if alvo in grafias.dobrar(d["nome"])]
        if len(parciais) == 1:
            return parciais[0]
        if not parciais:
            raise ValueError(f'Não encontrei "{termo}" na árvore.')
        lista = ", ".join(f"{gid} ({self.p[gid]['nome']})" for gid in parciais[:8])
        raise ValueError(f'"{termo}" é ambíguo ({len(parciais)}): {lista}. Use o código (ex.: I0008).')

    def lacos(self, a: str, b: str, teto: int = 6) -> list[tuple[int, int, list[str], tuple[str, ...], tuple[str, ...]]]:
        subidas = []
        for k in (a, b):
            todos: dict[str, list[tuple[str, ...]]] = {}
            linha = [(k,)]
            for _ in range(teto + 1):
                for c in linha:
                    todos.setdefault(c[-1], []).append(c[:-1])
                linha = [
                    (*c, q)
                    for c in linha
                    for q in (self.p[c[-1]]["pai"], self.p[c[-1]]["mae"])
                    if q and q in self.p
                ]
            subidas.append(todos)
        achados: dict[tuple[tuple[str, ...], tuple[str, ...]], list[str]] = {}
        for q in sorted(subidas[0].keys() & subidas[1].keys()):
            for c in subidas[0][q]:
                for d in subidas[1][q]:
                    if not set(c) & set(d):
                        achados.setdefault((c, d), []).append(q)
        return sorted(
            ((len(c), len(d), troncos, c, d) for (c, d), troncos in achados.items()),
            key=lambda x: (max(x[:2]), x[0] + x[1]),
        )

    def geracao(self, k: str, n: int) -> list[str]:
        atual = [k]
        for _ in range(n):
            atual = [q for x in atual for q in (self.p[x]["pai"], self.p[x]["mae"]) if q and q in self.p]
        return list(dict.fromkeys(atual))


def _carregar_arvore(caminho: Path | None) -> Arvore:
    return Arvore.de_json(caminho) if caminho else Arvore.da_familia()


def cmd_papel(o) -> int:
    itens = le_graus(o.texto)
    if not itens:
        print('Não achei nenhum grau nesse texto (ex.: "no terceiro grau de consanguinidade").', file=sys.stderr)
        return 1
    arv = _carregar_arvore(o.arvore) if o.casal else None
    par_ids = (arv.resolver(o.casal[0]), arv.resolver(o.casal[1])) if arv and o.casal else None
    for x in itens:
        titulo, *resto = explica(x)
        print(titulo)
        for linha in resto:
            print(f"  {linha}")
        print()
        if arv and par_ids and x["tipo"] == "sangue" and x["graus"]:
            a, b = par_ids
            alvos = set(servem(x))
            lacos = arv.lacos(a, b, max(4, x["graus"][0]))
            batem = [t for i, j, t, *_ in lacos if (max(i, j), min(i, j)) in alvos]
            print(f"  CONFERÊNCIA NA ÁRVORE ({a} {arv.p[a]['nome']} × {b} {arv.p[b]['nome']}):")
            if batem:
                for t in batem:
                    nomes_t = " × ".join(f"{q} ({arv.p[q]['nome']})" for q in t)
                    print(f"    Confirmado na árvore: descendem de {nomes_t}.")
            else:
                print("    Ancestral comum desse grau ainda não está lançado na árvore.")
                m, n = x["graus"]
                for dono, g in ((a, m - 1), (b, n - 1)):
                    if g <= 0:
                        continue
                    conhecidos = arv.geracao(dono, g)
                    sem_pais = [f"{q} ({arv.p[q]['nome']})" for q in conhecidos if not arv.p[q]["pai"] or not arv.p[q]["mae"]]
                    if sem_pais:
                        print(f"    Pontas abertas a {g} geração(ões) de {arv.p[dono]['nome']}: {', '.join(sem_pais)}")
            print()
    return 0


def cmd_entre(o) -> int:
    arv = _carregar_arvore(o.arvore)
    a, b = arv.resolver(o.um), arv.resolver(o.outro)
    if a == b:
        print("São a mesma pessoa na árvore.", file=sys.stderr)
        return 1
    lacos = arv.lacos(a, b, 12)
    if not lacos:
        print(f"Sem ancestral comum conhecido na árvore entre {a} ({arv.p[a]['nome']}) e {b} ({arv.p[b]['nome']}).")
        return 0
    for m, n, troncos, ca, cb in lacos:
        nomes_t = " × ".join(f"{q} ({arv.p[q]['nome']})" for q in troncos)
        maior, menor = max(m, n), min(m, n)
        if menor == 0:
            print(f" Linha direta ({maior} geração(ões)): {arv.p[a]['nome']} e {arv.p[b]['nome']} (tronco: {nomes_t}).")
        else:
            canon = nome_do_grau(maior, menor) if maior < len(ORDINAL) else f"{maior}º grau atingente ao {menor}º"
            hoje = hoje_se_diz(maior, menor) if maior < len(DESCE) + 2 else f"{maior}×{menor} gerações"
            print(f"{arv.p[a]['nome']} [{a}] e {arv.p[b]['nome']} [{b}]: {hoje} — por {nomes_t}.")
            print(f"  Canônico (pré-1983): {canon} | Civil: {m + n}º grau.")
        for caminho in (ca, cb):
            if caminho:
                print("  " + " > ".join(f"{q} ({arv.p[q]['nome']})" for q in (*caminho, troncos[0])))
    return 0


def cmd_casais(o) -> int:
    arv = _carregar_arvore(o.arvore)
    achados = 0
    for a, b in arv.casais:
        lacos = [(max(i, j), min(i, j), t) for i, j, t, *_ in arv.lacos(a, b, 4) if i and j]
        if not lacos:
            continue
        achados += 1
        print(f"{arv.p[a]['nome']} [{a}] × {arv.p[b]['nome']} [{b}]")
        for m, n, t in lacos:
            nomes_t = " × ".join(f"{q} ({arv.p[q]['nome']})" for q in t)
            print(f"  {nome_do_grau(m, n)} ({hoje_se_diz(m, n)}) — por {nomes_t}")
    if not achados:
        print(f"Nenhum casal com ancestral comum até o 4º grau canônico entre os {len(arv.casais)} casais verificados.")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="comando", required=True)

    p = sub.add_parser("papel", help="interpreta o grau de parentesco escrito num assento/dispensa")
    p.add_argument("texto", help="trecho da dispensa, entre aspas")
    p.add_argument("--casal", nargs=2, metavar=("NOIVO", "NOIVA"), help="códigos (ex.: I0008 I0009) ou nomes para conferir na árvore")
    p.add_argument("--arvore", type=Path, default=None, help="JSON local opcional (padrão: minha-familia/arvore.json)")
    p.set_defaults(faz=cmd_papel)

    p = sub.add_parser("entre", help="calcula o parentesco entre duas pessoas da árvore")
    p.add_argument("um", help="código (ex.: I0008) ou nome")
    p.add_argument("outro", help="código (ex.: I0009) ou nome")
    p.add_argument("--arvore", type=Path, default=None, help="JSON local opcional (padrão: minha-familia/arvore.json)")
    p.set_defaults(faz=cmd_entre)

    p = sub.add_parser("casais", help="lista casais da árvore com ancestral comum até o 4º grau canônico")
    p.add_argument("--arvore", type=Path, default=None, help="JSON local opcional (padrão: minha-familia/arvore.json)")
    p.set_defaults(faz=cmd_casais)

    o = ap.parse_args(argv)
    try:
        return o.faz(o)
    except ValueError as erro:
        print(f"Erro: {erro}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    for _s in (sys.stdout, sys.stderr):
        if hasattr(_s, "reconfigure"):
            _s.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
