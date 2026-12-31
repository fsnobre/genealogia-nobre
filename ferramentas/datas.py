#!/usr/bin/env python3
"""Interpreta datas de documentos antigos: por extenso, relativas, dias da semana e festas da Igreja.

Adaptado de jotage0410/genealogia-brasil (`ferramentas/datas.py`, licença MIT).
100% offline, sem dependências externas. Respeita a reforma gregoriana de 15/10/1582
em Portugal e no Brasil.

Uso:
  python ferramentas/datas.py ler "Aos vinte e tres dias do mez de 8bro de mil setecentos e quarenta e dous"
  python ferramentas/datas.py ler "nascido a cinco do corrente" --do-papel 20/05/1880
  python ferramentas/datas.py idade 12/05/1870:45 1882:60
  python ferramentas/datas.py quanto 12/05/1880 03/08/1950
  python ferramentas/datas.py semana 12/02/1787
  python ferramentas/datas.py semana segunda 12/02 --de 1780 --ate 1795
  python ferramentas/datas.py festa 1725
  python ferramentas/datas.py festa "véspera de São João" 1743
"""
from __future__ import annotations

import argparse
import datetime
import re
import sys
import unicodedata
from pathlib import Path

SEMANA = ["segunda-feira", "terça-feira", "quarta-feira", "quinta-feira", "sexta-feira", "sábado", "domingo"]
MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"]
ABREVIADOS = {
    1: "jan janro jano janero",
    2: "fev fevro fevo febreiro fevero",
    3: "mar mco marso",
    4: "abr abrl abl",
    5: "mayo",
    6: "jun juno junh junho",
    7: "jul julo julh",
    8: "ago agto agt agosto",
    9: "set 7bro 7bre 7br 7mbro septembro setbro setro",
    10: "out 8bro 8bre 8br octubro outbro outro8",
    11: "nov 9bro 9bre 9br novbro",
    12: "dez 10bro 10bre 10br xbro xbre xbr decembro dezbro desembro",
}
NUMEROS = {
    1: "um uma primeiro hum huma",
    2: "dois duas dous",
    3: "tres",
    4: "quatro",
    5: "cinco",
    6: "seis",
    7: "sete",
    8: "oito",
    9: "nove",
    10: "dez",
    11: "onze",
    12: "doze",
    13: "treze",
    14: "quatorze catorze",
    15: "quinze",
    16: "dezesseis",
    17: "dezessete",
    18: "dezoito",
    19: "dezenove",
    20: "vinte",
    30: "trinta",
    40: "quarenta corenta",
    50: "cinquenta cincoenta",
    60: "sessenta",
    70: "setenta",
    80: "oitenta",
    90: "noventa",
    100: "cem cento",
    200: "duzentos",
    300: "trezentos",
    400: "quatrocentos",
    500: "quinhentos",
    600: "seiscentos",
    700: "setecentos",
    800: "oitocentos",
    900: "novecentos",
    1000: "mil",
}
MEIO = set("de do da o dias dia mez mes no em d este deste".split())
MESMO = set("corrente presente dito mesmo sobredito referido supradito deste".split())
PASSADO = set("proximo passado findo preterito p pp".split())
UNIDADES = {"anno": 0, "annos": 0, "ano": 0, "anos": 0, "mez": 1, "mezes": 1, "mes": 1, "meses": 1, "semana": 2, "semanas": 2, "dia": 3, "dias": 3}
ACONTECEU = re.compile(r"fal+ec|morr|nasc|sepult|enterr|pari[ou]")
ANO = set("de do da anno ano annos no nascimento nosso senhor n s j c sr snr snro jesus christo cristo era graca e d presente".split())


def reta(texto: str):
    return [(y, i) for i, x in enumerate(texto) for y in unicodedata.normalize("NFKD", x).lower() if not unicodedata.combining(y)]


def som(palavra: str) -> str:
    p = re.sub(r"^h", "", palavra.replace("y", "i").replace("ctos", "centos"))
    p = re.sub(r"c(?=[ei])", "s", p.replace("z", "s").replace("pt", "t"))
    return re.sub(r"^desa", "dese", re.sub(r"(.)\1", r"\1", p).replace("ou", "oi"))


NUM = {som(p): n for n, grafias in NUMEROS.items() for p in grafias.split()}
MES = {
    **{unicodedata.normalize("NFKD", m).encode("ascii", "ignore").decode(): n for n, m in enumerate(MESES, 1)},
    **{p: n for n, grafias in ABREVIADOS.items() for p in grafias.split()},
}


class Texto:
    def __init__(self, texto: str):
        self.texto = re.sub(r"[-=]\s*\n\s*", "", texto)
        letras = reta(self.texto)
        liso = "".join(x for x, _ in letras)
        soltas = []
        for m in re.finditer(r"[a-z0-9]+(?:[.:][a-z0-9]{1,4}(?![a-z0-9]))?", liso):
            junto = re.sub(r"[.:]", "", m.group())
            inteira = junto == m.group() or junto in MES or som(junto) in NUM or re.fullmatch(r"1\d{3}|[2-6]a|fra", junto)
            soltas += (
                [(junto, m.start(), m.end())]
                if inteira
                else [(p.group(), m.start() + p.start(), m.start() + p.end()) for p in re.finditer(r"[a-z0-9]+", m.group())]
            )
        self.p, i = [], 0
        while i < len(soltas):
            n, j = self._numero(soltas, i, liso)
            self.p.append((soltas[i][0] if n is None else n, letras[soltas[i][1]][1], letras[soltas[j - 1][2] - 1][1] + 1))
            i = j

    def _numero(self, soltas, i, liso):
        def palavra(k):
            return soltas[k][0] if k < len(soltas) else ""

        def colada(k):
            return not liso[soltas[k - 1][2] : soltas[k][1]].strip()

        if palavra(i).isdigit():
            return int(palavra(i)), i + 1
        partes, j = [], i
        while j < len(soltas):
            com_e = bool(partes) and palavra(j) == "e"
            k = j + com_e
            v, usou = NUM.get(som(palavra(k)), 0), 1
            if 2 <= v <= 9 and palavra(k + 1) in ("centos", "sentos") and colada(k + 1):
                v, usou = v * 100, 2
            elif 2 <= v <= 9 and palavra(k + 1) == "mil" and not partes:
                v, usou = v * 1000, 2
            if not v or partes and not (v < partes[-1] and (com_e or v >= 10 and partes[-1] >= 100 and colada(k))):
                break
            partes.append(v)
            j = k + usou
        return (sum(partes), j) if partes else (None, i + 1)

    def trecho(self, i, j):
        return " ".join(self.texto[self.p[i][1] : self.p[j][2]].split())


def juliano(d: int, m: int, a: int) -> datetime.date:
    b = (14 - m) // 12
    y, x = a + 4800 - b, m + 12 * b - 3
    return datetime.date.fromordinal(d + (153 * x + 2) // 5 + 365 * y + y // 4 - 32083 - 1721425)


def dia_da_semana(d: datetime.date) -> str:
    return SEMANA[(d if d >= datetime.date(1582, 10, 15) else juliano(d.day, d.month, d.year)).weekday()]


def valida(d: int, m: int, a: int) -> datetime.date | None:
    try:
        return datetime.date(a, m, d)
    except ValueError:
        return None


def anos_em_que_foi(semana: str, d: int, m: int, de: int, ate: int) -> list[int]:
    return [a for a in range(de, ate + 1) if (dt := valida(d, m, a)) and dia_da_semana(dt) == semana]


MOVEIS = {
    "Septuagésima": -63,
    "Sexagésima": -56,
    "Quinquagésima, domingo de Carnaval": -49,
    "Terça-feira de Carnaval, Entrudo": -47,
    "Quarta-feira de Cinzas": -46,
    "Domingo de Ramos": -7,
    "Quinta-feira Santa, Endoenças": -3,
    "Sexta-feira Santa, da Paixão": -2,
    "Sábado de Aleluia": -1,
    "Páscoa, domingo da Ressurreição": 0,
    "Pascoela, Dominga in Albis": 7,
    "Ascensão": 39,
    "Pentecostes, Espírito Santo": 49,
    "Santíssima Trindade": 56,
    "Corpus Christi, Corpo de Deus": 60,
}
FIXAS = {
    "Ano-Bom, Circuncisão": (1, 1),
    "Reis, Epifania": (6, 1),
    "São Sebastião": (20, 1),
    "Nossa Senhora das Candeias, Purificação": (2, 2),
    "São José": (19, 3),
    "Anunciação, Encarnação": (25, 3),
    "Santa Cruz": (3, 5),
    "Santo Antônio": (13, 6),
    "São João": (24, 6),
    "São Pedro": (29, 6),
    "Santiago, São Tiago": (25, 7),
    "Santana, Santa Ana": (26, 7),
    "Bom Jesus, Transfiguração": (6, 8),
    "São Lourenço": (10, 8),
    "Assunção, Nossa Senhora da Glória": (15, 8),
    "São Bartolomeu": (24, 8),
    "Natividade de Nossa Senhora": (8, 9),
    "São Miguel": (29, 9),
    "Todos os Santos": (1, 11),
    "Finados": (2, 11),
    "São Martinho": (11, 11),
    "Santa Catarina": (25, 11),
    "Santo André": (30, 11),
    "Conceição": (8, 12),
    "Santa Luzia": (13, 12),
    "Natal": (25, 12),
    "Santo Estêvão": (26, 12),
    "Santos Inocentes": (28, 12),
    "São Silvestre": (31, 12),
}
ADVENTO = "Primeiro domingo do Advento"


def pascoa(a: int) -> datetime.date:
    if a <= 1582:
        d = (19 * (a % 19) + 15) % 30
        n = d + (2 * (a % 4) + 4 * (a % 7) - d + 34) % 7 + 114
    else:
        b, c, x = a // 100, a % 100, a % 19
        h = (19 * x + b - b // 4 - (b - (b + 8) // 25 + 1) // 3 + 15) % 30
        k = (32 + 2 * (b % 4) + 2 * (c // 4) - h - c % 4) % 7
        n = h + k - 7 * ((x + 11 * h + 22 * k) // 451) + 114
    return datetime.date(a, n // 31, n % 31 + 1)


def festas(a: int) -> dict[str, datetime.date]:
    r = {
        **{n: pascoa(a) + datetime.timedelta(d) for n, d in MOVEIS.items()},
        **{n: datetime.date(a, m, d) for n, (d, m) in FIXAS.items()},
    }
    natal = datetime.date(a, 12, 25)
    r[ADVENTO] = natal - datetime.timedelta((natal.weekday() + 1) % 7 or 7) - datetime.timedelta(21)
    return dict(sorted(r.items(), key=lambda x: x[1]))


def acha_festa(pedido: str) -> tuple[str, int]:
    def palavras(x):
        liso = re.sub(r"mp(?=[ct])", "n", re.sub(r"(?<=[cpt])h", "", "".join(y for y, _ in reta(x))))
        return {som(y) for y in re.findall(r"[a-z]+", liso)}

    dela = palavras(pedido) - palavras("dia de da do dos domingo festa santo santa sto sta são nossa senhora n s sra feira no na em véspera")
    achadas = [n for n in [*MOVEIS, *FIXAS, ADVENTO] if dela and all(any(y.startswith(x) for y in palavras(n)) for x in dela)]
    if len(achadas) != 1:
        msg = (f'"{pedido}" pode ser: {"; ".join(achadas)}.' if achadas else f'Não conheço a festa "{pedido}".')
        raise ValueError(msg + " Veja os nomes com: datas.py festa 1750")
    return achadas[0], -1 if re.search(r"v[ée]spera", pedido, re.I) else 0


REVOLUCAO = {
    n: m
    for m, nomes in enumerate(
        "vendemiaire vendemmiale vendemmiaio|brumaire brumale brumaio|frimaire frimale frimaio|nivose nevoso|"
        "pluviose piovoso|ventose ventoso|germinal germile germinale|floreal fiorile floreale|prairial pratile|"
        "messidor messidoro|thermidor termidoro|fructidor fruttidoro|complementaire complementaires complementare".split("|"),
        1,
    )
    for n in nomes.split()
}
FRANCES = {
    p: n
    for n, grafias in {
        1: "un premier primo", 2: "deux", 3: "trois", 4: "quatre", 5: "cinq cinquieme", 6: "six",
        7: "sept", 8: "huit", 9: "neuf neuvieme", 10: "dix", 11: "onze", 12: "douze",
        13: "treize", 14: "quatorze", 15: "quinze", 16: "seize", 20: "vingt", 30: "trente",
    }.items()
    for g in grafias.split()
    for p in (g, re.sub(r"e$", "", g) + "ieme")
}
ROMANOS = {x: n for n, x in enumerate("i ii iii iv v vi vii viii ix x xi xii xiii xiv".split(), 1)}


def da_revolucao(texto: str) -> datetime.date | None:
    p = re.findall(r"[a-z]+|\d+", "".join(x for x, _ in reta(texto)))
    mes = next((i for i, x in enumerate(p) if x in REVOLUCAO), None)
    if mes is None:
        return None

    def valor(palavras):
        return sum(int(x) if x.isdigit() else FRANCES.get(x, 0) for x in palavras)

    an = next((i for i, x in enumerate(p[:-1]) if x in ("an", "anno", "annee", "lan")), None)
    ano = 0 if an is None else ROMANOS.get(p[an + 1]) or valor(p[an + 1 : an + 2])
    i = mes
    while i and (p[i - 1] in FRANCES or p[i - 1].isdigit() or p[i - 1] in ("et", "jour", "jours", "giorno", "du", "mois", "de")):
        i -= 1
    dia, m = valor(p[i:mes]), REVOLUCAO[p[mes]]
    if not 1 <= ano <= 14 or not 1 <= dia <= (30 if m < 13 else 6 if ano in (3, 7, 11) else 5):
        raise ValueError(f'Reconheci o mês em "{texto}", mas não o dia ou o ano (ex.: 3 floréal an 11).')
    return datetime.date(1792, 9, 22) + datetime.timedelta((ano - 1) * 365 + ano // 4 + (m - 1) * 30 + dia - 1)


def le_semana(palavras, sem_feira: bool = False) -> str | None:
    for i, x in enumerate(palavras):
        x, seguinte = str(x), str(palavras[i + 1]) if i + 1 < len(palavras) else ""
        if x in ("sabado", "sabbado", "sabb", "domingo"):
            return "domingo" if x == "domingo" else "sábado"
        n = next((n for n, y in enumerate("segunda terca quarta quinta sexta".split()) if x in (y, f"{n + 2}a", str(n + 2))), None)
        if n is not None and (sem_feira and x.isalpha() or re.fullmatch(r"feira|fra|fa|feyra|fera", seguinte)):
            return SEMANA[n]
    return None


def recua(d: datetime.date, anos: int = 0, meses: int = 0) -> datetime.date:
    a, m = divmod(d.year * 12 + d.month - 1 - anos * 12 - meses, 12)
    ultimo = (datetime.date(a + (m + 1) // 12, (m + 1) % 12 + 1, 1) - datetime.timedelta(1)).day
    return datetime.date(a, m + 1, min(d.day, ultimo))


def nasceu(de: datetime.date, ate: datetime.date, anos: int = 0, meses: int = 0, dias: int = 0) -> tuple[datetime.date, datetime.date]:
    um = datetime.timedelta(1)
    if dias:
        return recua(de, anos, meses) - dias * um, min(recua(ate, anos, meses) - (dias - 1) * um, ate)
    return recua(de, anos, meses + 1) + um if meses else recua(de, anos + 1) + um, recua(ate, anos, meses)


def dia_do_mez(p, i: int) -> bool:
    """«Cinco dias do corrente mez» é o dia 5, e não uma idade de cinco dias. `i` é a posição do número."""
    k, ditas = i + 2, set()
    if p[i + 1][0] not in ("dia", "dias") or k >= len(p) or p[k][0] not in ("do", "deste", "d"):
        return False
    while k < len(p) and p[k][0] in MEIO | MESMO | PASSADO:
        ditas.add(p[k][0])
        k += 1
    return bool(ditas & {"mez", "mes", "corrente", "proximo", "passado", "findo", "preterito"})


def anno_passado(p, i: int) -> int:
    """Posição final de «do anno proximo passado» ou «do anno p. p.», que começa em `i`. 0 se não for isso."""
    k = i + 1
    while k < len(p) and p[k][0] in PASSADO | {"anno", "ano"}:
        k += 1
    ditas = [x[0] for x in p[i + 1 : k]]
    passado = set(ditas) & {"proximo", "passado", "findo", "preterito", "pp"} or ditas.count("p") >= 2
    return k - 1 if passado and set(ditas) & {"anno", "ano"} and p[i][0] == "do" else 0


def pelo_papel(t: Texto, base: datetime.date, usadas: set[int]):
    p, r = t.p, []

    def poe(i, j, de, ate, como):
        r.append({"trecho": t.trecho(i, j), "de": de, "ate": ate, "como": como, "onde": p[i][1]})

    def palavras(i, j):
        return [x[0] for x in p[max(i, 0) : j]]

    i = 0
    while i < len(p):
        x, j = p[i][0], i + 1
        if i in usadas:
            pass
        elif x in ("hoje", "hontem", "ontem", "anteontem", "antehontem"):
            if any(ACONTECEU.match(str(y)) for y in palavras(i - 6, i + 4)):
                antes = x.startswith("ante") or i > 0 and p[i - 1][0] == "ante"
                d = base - datetime.timedelta(0 if x == "hoje" else 2 if antes else 1)
                poe(i, i, d, d, "pela data do papel")
        elif isinstance(x, int) and j < len(p) and p[j][0] in UNIDADES and not dia_do_mez(p, i):
            idade, k = [0, 0, 0, 0], i
            while k + 1 < len(p) and isinstance(p[k][0], int) and p[k + 1][0] in UNIDADES:
                idade[UNIDADES[p[k + 1][0]]] += p[k][0]
                j = k + 2
                k = j + (j < len(p) and p[j][0] == "e")
            antes, depois = palavras(i - 4, i), palavras(j, j + 3)
            if idade[0] + idade[1] / 12 + idade[2] / 52 + idade[3] / 365 > 130:
                pass
            elif (
                "idade" in antes + depois
                or antes[-1:] and antes[-1] in ("de", "com", "tem", "tendo", "tinha", "contando")
                or any(str(y).startswith("nascid") for y in antes + depois)
            ):
                de, ate = nasceu(base, base, idade[0], idade[1], idade[2] * 7 + idade[3])
                poe(i, j - 1, de, ate, "nascimento, pela idade")
        elif isinstance(x, int) and 1 <= x <= 31:
            while j < len(p) and j - i < 9 and p[j][0] in MEIO | MESMO | PASSADO | {"e", "anno", "ano"}:
                j += 1
            ditas = set(palavras(i + 1, j))
            while p[j - 1][0] in ("e", "de", "do", "da", "o", "em", "no") and j > i + 1:
                j -= 1
            if ditas & {"proximo", "passado", "findo", "preterito"} or ditas & MESMO:
                mes = recua(base.replace(day=1), meses=0 if ditas & MESMO and not ditas & PASSADO else 1)
                d = valida(x, mes.month, mes.year)
                poe(i, j - 1, d, d, "pela data do papel" if d else f"{x} de {MESES[mes.month - 1]} de {mes.year} não existe. Releia o dia na foto")
        i = max(j, i + 1)
    return r


def ler(texto: str, do_papel: datetime.date | None = None) -> list[dict]:
    t, r, usadas = Texto(texto), [], set()
    p = t.p
    for m in re.finditer(r"\b(\d{1,2})[/.-](\d{1,2})[/.-](1[4-9]\d\d|20\d\d)\b", t.texto):
        d = valida(*map(int, m.groups()))
        if d:
            r.append({"trecho": m.group(), "de": d, "ate": d, "como": "", "onde": m.start()})
    for i, (palavra, onde, _) in enumerate(p):
        mes = MES.get(palavra)
        if palavra == 10 and i and isinstance(p[i - 1][0], int) and t.trecho(i, i).lower() == "dez":
            mes = 12
        if not mes or not i:
            continue
        j = i - 1
        while j > 0 and p[j][0] in MEIO:
            j -= 1
        dia = p[j][0] if isinstance(p[j][0], int) and 1 <= p[j][0] <= 31 else None
        k = i + 1
        while k < len(p) - 1 and p[k][0] in ANO and k - i < 14:
            k += 1
        ano = p[k][0] if k < len(p) and isinstance(p[k][0], int) and 1400 <= p[k][0] <= 2100 else None
        passou = anno_passado(p, i + 1) if dia else 0
        antes = (
            next((q for q in range(j - 1, max(j - 14, -1), -1) if q not in usadas and isinstance(p[q][0], int) and 1400 <= p[q][0] <= 2100), None)
            if ano is None and dia and not passou
            else None
        )
        if antes is not None:
            ano, inicio, fim = p[antes][0], antes, i
        else:
            inicio, fim = (j if dia else i), (k if ano else i)
        if ano and dia:
            d = valida(dia, mes, ano)
            escrita = le_semana([x[0] for x in p[max(inicio - 4, 0) : fim + 5]])
            como = "" if d else f"{dia} de {MESES[mes - 1]} de {ano} não existe. Releia o dia na foto"
            if d and escrita and escrita != dia_da_semana(d):
                perto = sorted(anos_em_que_foi(escrita, dia, mes, ano - 11, ano + 11), key=lambda a: abs(a - ano))[:3]
                como = f"mas o papel diz {escrita}. Releia o ano: {dia:02}/{mes:02} foi {escrita} em {', '.join(map(str, sorted(perto)))}"
            r.append({"trecho": t.trecho(inicio, fim), "de": d, "ate": d, "como": como, "onde": onde})
        elif ano:
            fim_mes = datetime.date(ano + mes // 12, mes % 12 + 1, 1) - datetime.timedelta(1)
            r.append({"trecho": t.trecho(inicio, fim), "de": datetime.date(ano, mes, 1), "ate": fim_mes, "como": "sem o dia", "onde": onde})
        elif dia:
            while k < len(p) and k - i < 9 and p[k][0] in ANO | MESMO:
                fim, k = (k if p[k][0] in ("anno", "ano") else fim), k + 1
            fim = passou or fim
            r.append({"trecho": t.trecho(inicio, fim), "de": None, "ate": None, "como": f"{dia} de {MESES[mes - 1]}, sem o ano", "onde": onde, "dia": dia, "mes": mes, "passou": bool(passou)})
        if dia or ano:
            usadas |= set(range(inicio, fim + 1))
    r.sort(key=lambda x: x["onde"])
    base = do_papel or next((x["de"] for x in r if x["de"] and x["de"] == x["ate"]), None)
    if base:
        for x in r:
            if "mes" in x:
                depois = (x["mes"], x["dia"]) > (base.month, base.day)
                x["de"] = x["ate"] = valida(x["dia"], x["mes"], base.year - (x["passou"] or depois))
                x["como"] = ("o ano é o anterior ao do papel" if x["passou"] else "o ano é o anterior ao do papel, por dedução" if depois else "o ano é o do papel") if x["de"] else x["como"]
        r = sorted(r + pelo_papel(t, base, usadas), key=lambda x: x["onde"])
    return [{k: x[k] for k in ("trecho", "de", "ate", "como", "dia", "mes") if k in x} for x in r]


def mostra(x: dict) -> str:
    if not x["de"]:
        return x["como"]
    if x["de"] == x["ate"]:
        r = f"{x['de']:%d/%m/%Y}, {dia_da_semana(x['de'])}"
    else:
        r = f"entre {x['de']:%d/%m/%Y} e {x['ate']:%d/%m/%Y}"
    return r + (f" ({x['como']})" if x["como"] else "")


def le_idade(pedido: str):
    papel, _, idade = pedido.rpartition(":")
    m = re.fullmatch(r"(\d{1,3})\s*(a|anos?|m|mes|mês|meses|s|semanas?|d|dias?)?", idade.strip().lower())
    so_ano = re.fullmatch(r"1[4-9]\d\d|20\d\d", papel.strip())
    achada = [{"de": datetime.date(int(papel), 1, 1), "ate": datetime.date(int(papel), 12, 31)}] if so_ano else ler(papel)[:1]
    if not m or not achada or not achada[0]["de"] or (m[2] or "a")[0] == "a" and int(m[1]) > 130:
        raise ValueError(f'Não entendi "{pedido}". Use DATA:IDADE, como 12/05/1870:45 ou 1882:60.')
    n, u = int(m[1]), (m[2] or "a")[0]
    return papel.strip(), achada[0]["de"], achada[0]["ate"], n if u == "a" else 0, n if u == "m" else 0, n * 7 if u == "s" else n if u == "d" else 0


def cmd_ler(o) -> int:
    arquivo = Path(o.texto) if len(o.texto) < 260 and "\n" not in o.texto else None
    texto = arquivo.read_text(encoding="utf-8-sig", errors="replace") if arquivo and arquivo.is_file() else o.texto
    papel = ler(o.do_papel)[:1] if o.do_papel else []
    if o.do_papel and not (papel and papel[0]["de"] and papel[0]["de"] == papel[0]["ate"]):
        print(f'Não entendi "{o.do_papel}". Escreva a data do papel assim: 20/05/1880', file=sys.stderr)
        return 1
    achadas = ler(texto, papel[0]["de"] if papel else None)
    if not achadas:
        print("Não achei data nenhuma.", file=sys.stderr)
        return 1
    for x in achadas:
        print(f'{mostra(x)}\n    "{x["trecho"]}"')
    return 0


def cmd_idade(o) -> int:
    contas = []
    for pedido in o.papeis:
        papel, de, ate, anos, meses, dias = le_idade(pedido)
        a, b = nasceu(de, ate, anos, meses, dias)
        contas.append({"papel": papel, "de": a, "ate": b, "anos": anos, "quando": de})
        redonda = " Idade redonda: pode ter sido arredondada." if anos >= 20 and anos % 5 == 0 else ""
        suf = " anos" if pedido.rpartition(":")[2].strip().isdigit() else ""
        print(f"{papel}, com {pedido.rpartition(':')[2].strip()}{suf}: nasceu entre {a:%d/%m/%Y} e {b:%d/%m/%Y}.{redonda}")
    cedo, tarde = max(contas, key=lambda x: x["de"]), min(contas, key=lambda x: x["ate"])
    perto = min(contas, key=lambda x: x["anos"])
    if len(contas) > 1:
        print()
        if cedo["de"] <= tarde["ate"]:
            print(f"Todos cabem entre {cedo['de']:%d/%m/%Y} e {tarde['ate']:%d/%m/%Y}.")
        else:
            n = (cedo["de"] - tarde["ate"]).days / 365.25
            quanto = "menos de um ano separa" if n < 0.8 else "cerca de um ano separa" if n < 1.5 else f"uns {n:.0f} anos separam"
            print(f"Não há dia que sirva para todos: {quanto} o papel de {tarde['papel']} do de {cedo['papel']}.")
        dica = f" Costuma pesar mais o que foi feito mais perto do nascimento, o de {perto['papel']}." if len({x["anos"] for x in contas}) > 1 else ""
        print("Não tire a média: anote cada idade com o papel dela." + dica)
    crianca = [x for x in contas if x["anos"] < 15]
    base, folga = (crianca, 1) if crianca else (contas, 5)
    print(f"Para procurar o batismo: de {min(x['de'] for x in base).year - folga} a {max(x['ate'] for x in base).year + folga}.")
    return 0


def intervalo(a: datetime.date, b: datetime.date) -> tuple[int, int, int]:
    """(anos, meses, dias) de a até b. Quem nasceu dia 31 completa o mês no último dia dos meses curtos."""
    meses = (b.year - a.year) * 12 + b.month - a.month
    if recua(a, meses=-meses) > b:
        meses -= 1
    return meses // 12, meses % 12, (b - recua(a, meses=-meses)).days


def cmd_quanto(o) -> int:
    lidas = []
    for pedido in (o.primeira, o.segunda):
        if re.fullmatch(r"1[4-9]\d\d|20\d\d", pedido.strip()):
            lidas.append((datetime.date(int(pedido), 1, 1), datetime.date(int(pedido), 12, 31)))
            continue
        x = next((x for x in ler("em " + pedido) if x["de"]), None)
        if not x:
            raise ValueError(f'Não entendi "{pedido}". Escreva 12/05/1880, "maio de 1880" ou só 1880.')
        lidas.append((x["de"], x["ate"]))
    (a1, a2), (b1, b2) = lidas
    if a2 > b2 or a1 > b1:
        raise ValueError("A segunda data vem antes da primeira. Confira os papéis ou troque a ordem.")
    if a1 == a2 and b1 == b2:
        nomes = (("ano", "anos"), ("mês", "meses"), ("dia", "dias"))
        partes = [f"{n} {um if n == 1 else mais}" for n, (um, mais) in zip(intervalo(a1, b1), nomes) if n]
        print(f"{a1:%d/%m/%Y} a {b1:%d/%m/%Y}: {', '.join(partes) or 'o mesmo dia'}.")
        return 0
    menos, mais = intervalo(a2, b1)[0] if a2 <= b1 else 0, intervalo(a1, b2)[0]
    anos = f"entre {menos} e {mais} anos" if menos != mais else f"{mais} {'ano' if mais == 1 else 'anos'}"
    print(f"{o.primeira} a {o.segunda}: {anos}. Sem o dia exato dos dois, não dá para precisar mais.")
    return 0


def cmd_semana(o) -> int:
    pedido = " ".join(o.quando)
    escrita, achadas = le_semana([x[0] for x in Texto(pedido).p], sem_feira=True), ler(pedido)
    d = next((x["de"] for x in achadas if x["de"] and x["de"] == x["ate"]), None)
    if d:
        aviso = "" if not escrita or escrita == dia_da_semana(d) else f" Não foi {escrita}: releia o dia ou o ano."
        print(f"{d:%d/%m/%Y} foi {dia_da_semana(d)}." + aviso)
        if d < datetime.date(1582, 10, 15):
            print("A conta é pelo calendário juliano, vigente antes de 15/10/1582.")
        return 0
    m = re.search(r"\b(\d{1,2})[/.-](\d{1,2})\b", pedido)
    dia, mes = map(int, m.groups()) if m else next(((x["dia"], x["mes"]) for x in achadas if "mes" in x), (0, 0))
    if not escrita or not valida(dia, mes, 2000):
        print("Diga a data inteira (12/02/1787), ou o dia da semana e o dia/mês (segunda 12/02) com --de e --ate.", file=sys.stderr)
        return 1
    if o.ate < o.de or o.ate - o.de > 300:
        print("O período vai de --de até --ate, com até 300 anos.", file=sys.stderr)
        return 1
    anos = anos_em_que_foi(escrita, dia, mes, o.de, o.ate)
    print(f"{dia:02}/{mes:02} foi {escrita} em: {', '.join(map(str, anos)) or 'nenhum ano deste período'}.")
    return 0


def cmd_festa(o) -> int:
    pedido = " ".join(o.qual)
    ano = re.search(r"\b(1[4-9]\d\d|20\d\d)\b", pedido)
    m = None if ano else re.search(r"\b(\d{1,2})[/.-](\d{1,2})\b", pedido)
    nome = re.sub(r"[\d/.-]+", " ", pedido).strip()
    if ano and not nome:
        for n, d in festas(int(ano.group())).items():
            print(f"{d:%d/%m}  {dia_da_semana(d):<14} {n}")
    elif ano:
        festa, soma = acha_festa(nome)
        d = festas(int(ano.group()))[festa] + datetime.timedelta(soma)
        print(f"{'Véspera de ' if soma else ''}{festa}, {ano.group()}: {d:%d/%m/%Y}, {dia_da_semana(d)}.")
    elif m and nome:
        festa, soma = acha_festa(nome)
        dias = {a: festas(a)[festa] + datetime.timedelta(soma) for a in range(o.de, o.ate + 1)}
        anos = [a for a, d in dias.items() if (d.day, d.month) == (int(m[1]), int(m[2]))]
        print(f"{'Véspera de ' if soma else ''}{festa} em {int(m[1]):02}/{int(m[2]):02}: {', '.join(map(str, anos)) or 'nenhum ano deste período'}.")
    else:
        print("Diga o ano (festa 1750), a festa e o ano (festa ramos 1750), ou a festa e o dia (festa páscoa 31/03).", file=sys.stderr)
        return 1
    return 0


def cmd_converte(o) -> int:
    pedido = " ".join(o.data)
    if o.juliano:
        d = next((x["de"] for x in ler(pedido) if x["de"] and x["de"] == x["ate"]), None)
        if not d:
            print("Diga a data inteira, como 12/05/1880.", file=sys.stderr)
            return 1
        novo = juliano(d.day, d.month, d.year)
        print(f"{d:%d/%m/%Y} no calendário juliano é {novo:%d/%m/%Y} no gregoriano, {SEMANA[novo.weekday()]}.")
        return 0
    d = da_revolucao(pedido)
    if d:
        print(f"{pedido}: {d:%d/%m/%Y}, {dia_da_semana(d)}.")
        return 0
    print('Não reconheci o calendário. Exemplos: "3 floréal an 11" ou 12/05/1880 --juliano.', file=sys.stderr)
    return 1


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(required=True, metavar="subcomando")
    p = sub.add_parser("ler", help="extrai datas de um texto antigo")
    p.add_argument("texto", help="trecho ou caminho de arquivo .txt/.md")
    p.add_argument("--do-papel", help="data de referência do assento (ex.: 20/05/1880)")
    p.set_defaults(faz=cmd_ler)
    p = sub.add_parser("idade", help="intervalo de nascimento a partir de DATA:IDADE em um ou mais papéis")
    p.add_argument("papeis", nargs="+", help='ex.: 12/05/1870:45 1882:60 "20/05/1880:2 meses"')
    p.set_defaults(faz=cmd_idade)
    p = sub.add_parser("quanto", help="tempo entre duas datas: a idade exata")
    p.add_argument("primeira", help='12/05/1880, "maio de 1880" ou só 1880')
    p.add_argument("segunda", help="a data posterior")
    p.set_defaults(faz=cmd_quanto)
    p = sub.add_parser("semana", help="dia da semana de uma data ou anos em que DD/MM caiu naquele dia")
    p.add_argument("quando", nargs="+", help="12/02/1787, ou segunda 12/02")
    p.add_argument("--de", type=int, default=1600)
    p.add_argument("--ate", type=int, default=1950)
    p.set_defaults(faz=cmd_semana)
    p = sub.add_parser("festa", help="datas das festas móveis e fixas da Igreja em um ano")
    p.add_argument("qual", nargs="+", help='1750, ou "domingo de Ramos" 1750, ou páscoa 31/03')
    p.add_argument("--de", type=int, default=1600)
    p.add_argument("--ate", type=int, default=1950)
    p.set_defaults(faz=cmd_festa)
    p = sub.add_parser("converte", help="converte data republicana francesa ou juliana")
    p.add_argument("data", nargs="+")
    p.add_argument("--juliano", action="store_true")
    p.set_defaults(faz=cmd_converte)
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
