"""Pontas abertas: pessoas da linha direta sem pais conhecidos -> minha-familia/PONTAS.md.

Só o trecho entre os dois marcadores é reescrito, e as colunas escritas à mão são mantidas. O comando é
«arvore.py pontas» (atualiza) ou «arvore.py pontas --conferir».
"""
from __future__ import annotations

import re

START, END = '<!-- pontas:inicio -->', '<!-- pontas:fim -->'
MODELO = f"""# Pontas abertas

**Próxima pesquisa.** A definir.

{START}
{END}

## Elos frágeis

Ligações entre pais e filhos que estão na árvore, mas com identidade inferida, fontes que divergem ou fonte única.

| Elo | Problema | O que resolve | Pontas afetadas |
|---|---|---|---|
"""
DEGREES = {1: 'pais', 2: 'avós', 3: 'bisavós', 4: 'trisavós', 5: 'tetravós', 6: 'pentavós',
           7: 'hexavós', 8: 'heptavós', 9: 'octavós'}
TODO, NEVER = 'a preencher', '—'
HEADER = ['IDs', 'Em aberto', 'Grau', 'Pais de', 'O que se sabe', 'Próximo passo', 'Achado e validação', 'Revisto']
NOTES = slice(4, 7)  # hand-written columns kept across updates; 'Revisto' is the last one


def name(p: dict) -> str:
    n = p['primary_name']
    return ' '.join([n['first_name']] + [s['surname'] for s in n['surname_list']]).strip()


def open_ends(people: dict, families: dict, root: str, degree: int) -> list[dict]:
    """Rows for one branch: parentless couples/people, and children with one parent missing."""
    by_id = {p['gramps_id']: h for h, p in people.items()}
    rows, seen, stack = [], set(), [(by_id[root], degree)]
    while stack:
        h, deg = stack.pop()
        if h in seen:
            continue
        seen.add(h)
        child = people[h]
        if not child['parent_family_list']:
            if h == by_id[root]:
                rows.append(row(f"{child['gramps_id']}:pais", f'Pais de {name(child)}', deg + 1, child))
            continue
        fam = families[child['parent_family_list'][0]]
        parents = [(fam['father_handle'], 'pai'), (fam['mother_handle'], 'mãe')]
        ends = []
        for ph, role in parents:
            if not ph:
                rows.append(row(f"{child['gramps_id']}:{role}",
                                f"{'Pai' if role == 'pai' else 'Mãe'} de {name(child)}", deg + 1, child))
                continue
            stack.append((ph, deg + 1))
            if not people[ph]['parent_family_list']:
                ends.append(people[ph])
        if ends:
            rows.append(row('+'.join(p['gramps_id'] for p in ends),
                            ' × '.join(name(p) for p in ends), deg + 1, child))
    merged = {}  # a couple reached through two of their children is one open end
    for r in sorted(rows, key=lambda r: (r['degree'], r['key'], r['cells'][3])):
        if r['key'] in merged:
            merged[r['key']]['cells'][3] += ', ' + r['cells'][3]
        else:
            merged[r['key']] = r
    return list(merged.values())


def row(key: str, label: str, degree: int, child: dict) -> dict:
    return {'key': key, 'label': label, 'degree': degree,
            'cells': [key, label, DEGREES.get(degree, f'{degree}º grau'),
                      f"{name(child)} ({child['gramps_id']})"]}


def parse(block: str) -> dict:
    """key -> full list of cells of every table row in the generated block."""
    rows = {}
    for line in block.splitlines():
        if not line.startswith('| I'):
            continue
        cells = [c.strip() for c in re.split(r'(?<!\\)\|', line.strip())[1:-1]]
        if cells[0] == HEADER[0]:
            continue
        if len(cells) == len(HEADER) - 1:  # table written before the 'Achado e validação' column
            cells.insert(6, TODO)
        if len(cells) != len(HEADER):
            raise ValueError(f'linha com {len(cells)} colunas em vez de {len(HEADER)}: {line[:80]}')
        rows[cells[0]] = cells
    return rows


def render(branches: list, old: dict) -> str:
    total = sum(len(rows) for _, rows in branches)
    out = [START, '', f'Pontas abertas na árvore: **{total}**.']
    for title, rows in branches:
        out += ['', f'## {title}', '', '| ' + ' | '.join(HEADER) + ' |', '|' + '---|' * len(HEADER)]
        for r in rows:
            notes = old[r['key']][NOTES.start:] if r['key'] in old else carried(r['key'], old)
            out.append('| ' + ' | '.join(r['cells'] + notes) + ' |')
    return '\n'.join(out + ['', END])


def ids(key: str) -> set:
    return set(key.split(':')[0].split('+'))


def carried(key: str, old: dict) -> list:
    """Notes for a new key: reuse those of an old row sharing a person, but mark it unreviewed."""
    for k, cells in old.items():
        if ':' not in key and ':' not in k and ids(k) & ids(key):
            return cells[NOTES] + [NEVER]
    return [TODO, TODO, TODO, NEVER]


def branches(people: dict, families: dict, roots) -> list:
    """Uma seção por linha: a do pai e a da mãe de cada pessoa inicial."""
    by_id, out, seen = {p['gramps_id']: h for h, p in people.items()}, [], set()
    for root in roots:
        who = people[by_id[root]]
        fam = families[who['parent_family_list'][0]] if who['parent_family_list'] else {}
        both = [fam.get('father_handle'), fam.get('mother_handle')]
        tops = ([(f"Linha {side} de {name(who)}", people[h]['gramps_id'], 1) for side, h in zip(('do pai', 'da mãe'), both)]
                if all(both) else [(f'Ascendência de {name(who)}', root, 0)])
        for title, top, degree in tops:
            rows = [r for r in open_ends(people, families, top, degree) if r['key'] not in seen]
            seen |= {r['key'] for r in rows}
            out.append((title, rows))
    return out


def dividir(text: str) -> tuple[str, dict, str]:
    if text.count(START) != 1 or text.count(END) != 1:
        raise ValueError(f'PONTAS.md precisa ter uma vez cada marcador: {START} e {END}')
    head, rest = text.split(START, 1)
    block, tail = rest.split(END, 1)
    return head, parse(block), tail


def atualizado(text: str, people: dict, families: dict, roots) -> str:
    """O texto de PONTAS.md com a tabela refeita a partir da árvore."""
    head, old, tail = dividir(text)
    return head + render(branches(people, families, roots), old) + tail


def diferencas(text: str, people: dict, families: dict, roots) -> tuple[list, list]:
    """(o que mudou em relação à árvore, linhas ainda por revisar)."""
    old = dividir(text)[1]
    new = dividir(atualizado(text, people, families, roots))[1]
    changed = [f'nova: {k} {c[1]}' for k, c in new.items() if k not in old]
    changed += [f'fechada ou mudou: {k} {c[1]} | sabia-se: {c[4]} | próximo: {c[5]}' for k, c in old.items() if k not in new]
    changed += [f'dados mudaram: {k} {c[1]}' for k, c in new.items() if k in old and old[k][:4] != c[:4]]
    return changed, [f'{k} {c[1]}' for k, c in new.items() if TODO in c[NOTES] or c[7] == NEVER]
