#!/usr/bin/env python3
"""Tudo o que se faz com a árvore da família (minha-familia/arvore.json).

    python ferramentas/arvore.py iniciar [--titulo "Família de Fulano"]
    python ferramentas/arvore.py importar arquivo.ged [--origem FamilySearch] [--inicial "Nome"]
    python ferramentas/arvore.py comparar arquivo.ged            # o que há no GEDCOM e falta aqui
    python ferramentas/arvore.py buscar "nome"
    python ferramentas/arvore.py mostrar I0001
    python ferramentas/arvore.py guardar foto.jpg --nome 1870-05-12-batismo-fulano
    python ferramentas/arvore.py aplicar lote.json [--gravar]    # sem --gravar, só mostra o que faria
    python ferramentas/arvore.py desfazer                        # volta à versão anterior; de novo, refaz
    python ferramentas/arvore.py conferir
    python ferramentas/arvore.py pontas [--conferir]
    python ferramentas/arvore.py copia [--para PASTA]            # ZIP de tudo, para guardar em outro lugar
    python ferramentas/arvore.py exportar arvore.ged [--com-vivos]

Antes de gravar, a versão atual vai para minha-familia/copias/. Saída 1 = há algo a corrigir; 2 = erro.
"""
from __future__ import annotations

import argparse
from datetime import datetime
import json
import os
from pathlib import Path
import re
import shutil
import sys
import unicodedata
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import arvore_local as al  # noqa: E402
import gedcom  # noqa: E402
import grafias  # noqa: E402
import pontas  # noqa: E402

SUBPASTAS = ('entrada', 'documentos', 'transcricoes', 'lotes', 'notas/conclusoes', 'notas/pesquisas', 'notas/historias',
             'notas/curiosidades', 'notas/lugares')
ARQUIVOS = ('COBERTURA.md', 'BUSCAS.md', 'DIARIO.md')
ASSINATURAS = {b'\xff\xd8\xff': ('.jpg', '.jpeg'), b'\x89PNG\r\n\x1a\n': ('.png',), b'%PDF': ('.pdf',), b'II*\x00': ('.tif', '.tiff'),
               b'MM\x00*': ('.tif', '.tiff')}


def dobrar(t: str) -> str:
    return ''.join(c for c in unicodedata.normalize('NFD', t) if not unicodedata.combining(c)).lower()


def preparar(pasta: Path, titulo: str | None) -> None:
    for s in SUBPASTAS:
        (pasta / s).mkdir(parents=True, exist_ok=True)
    for n in ARQUIVOS:
        if not (pasta / n).exists():
            shutil.copyfile(al.RAIZ / 'modelos' / n, pasta / n)
    if not (pasta / 'PONTAS.md').exists():
        (pasta / 'PONTAS.md').write_text(pontas.MODELO, encoding='utf-8')
    if not (pasta / 'arvore.json').exists():
        a = al.vazia()
        a['titulo'] = titulo or a['titulo']
        al.gravar(a, pasta)


def legenda(a: dict, i: str) -> str:
    y = al.anos(a, i)
    vida = f" ({y.get('n', '?')}–{y.get('o', '?' if 'ox' in y else '')})" if y else ''
    return f'{i} {al.nome(a, i)}{vida}'


def gravar_conferido(a: dict, pasta: Path, antes: dict | None = None) -> bool:
    erros, _ = al.conferir(a, pasta)
    if erros:
        print('NÃO GRAVADO. Corrija primeiro:')
        for e in erros:
            print(' -', e)
        return False
    copia = al.gravar(a, pasta)
    print(f'Gravado em {pasta / "arvore.json"}.' + (f' Versão anterior: {copia.name}' if copia else ''))
    atualizar_pontas(a, pasta)
    return True


def gente(a: dict, pasta: Path) -> tuple[dict, dict]:
    d = al.converter(a, pasta)
    return {p['handle']: p for p in d['people']}, {f['handle']: f for f in d['families']}


def atualizar_pontas(a: dict, pasta: Path, so_conferir: bool = False) -> int:
    f = pasta / 'PONTAS.md'
    if not a['raizes']:
        print('Pontas: falta dizer quem é a pessoa inicial («raizes»).')
        return 1
    texto = f.read_text(encoding='utf-8-sig') if f.exists() else pontas.MODELO
    people, families = gente(a, pasta)
    mudou, falta = pontas.diferencas(texto, people, families, a['raizes'])
    if not so_conferir:
        f.write_text(pontas.atualizado(texto, people, families, a['raizes']), encoding='utf-8')
    for x in mudou:
        print('ponta', x)
    for x in falta if so_conferir else ():
        print('falta escrever:', x)
    print(f'Pontas: {len(mudou)} mudanças, {len(falta)} por escrever em PONTAS.md.')
    return 1 if so_conferir and (mudou or falta) else 0


def achar(a: dict, termo: str) -> list:
    if termo in a['pessoas']:
        return [termo]
    palavras = [re.compile(grafias.expressao(p)) for p in termo.split()] if hasattr(grafias, 'expressao') else None
    alvo = dobrar(termo).split()

    def tem(i):
        p = a['pessoas'][i]
        nomes = [al.nome(a, i)] + [f"{n.get('nome', '')} {n.get('sobrenome', '')}" for n in p.get('outros_nomes', [])]
        for n in map(dobrar, nomes):
            if all(w in n for w in alvo) or palavras and all(rx.search(n) for rx in palavras):
                return True
        return p.get('familysearch') == termo.upper()
    return [i for i in a['pessoas'] if tem(i)]


def mostrar(a: dict, i: str) -> None:
    p = a['pessoas'][i]
    print(legenda(a, i), f"| sexo {p.get('sexo', '?')}", f"| FamilySearch {p['familysearch']}" if p.get('familysearch') else '',
          '| talvez viva' if al.talvez_vivo(a, i) else '')
    for n in p.get('outros_nomes', []):
        print('  também:', n.get('nome', ''), n.get('sobrenome', ''))

    def cita(lista):
        return ' '.join(f"[{c} conf. {a['citacoes'][c]['confianca']}]" for c in lista) or '[sem citação]'
    for f in al.pais(a, i):
        x = a['familias'][f]
        nomes = ' e '.join(legenda(a, q) for q in (x.get('pai'), x.get('mae')) if q)
        print(f"  pais ({f}): {nomes or 'desconhecidos'} {cita(x['filhos'][i].get('citacoes', []))}")
    for f, x in a['familias'].items():
        if i in (x.get('pai'), x.get('mae')):
            outro = x.get('mae') if x.get('pai') == i else x.get('pai')
            print(f"  união ({f}) com {legenda(a, outro) if outro else 'pessoa desconhecida'}; filhos: {', '.join(legenda(a, c) for c in x.get('filhos', {})) or 'nenhum'}")
    uniao = {f for f, x in a['familias'].items() if i in (x.get('pai'), x.get('mae'))}
    fatos = [(k, e) for k, e in a['eventos'].items() if i in e.get('pessoas', {}) or e.get('familia') in uniao]
    for k, e in sorted(fatos, key=lambda x: al.data(x[1].get('data'))['sortval'] or 9e9):
        papel = e.get('pessoas', {}).get(i, 'principal')
        print(f"  {k} {e['tipo']}{'' if papel == 'principal' else f' ({papel})'}: {e.get('data') or 'sem data'}"
              + (f", {a['lugares'][e['lugar']]['nome']}" if e.get('lugar') else '') + (f". {e['descricao']}" if e.get('descricao') else '')
              + ' ' + cita(e.get('citacoes', [])))
    for n in p.get('notas', []):
        print('  nota:', n[:300])


def comparar(a: dict, novo: dict) -> int:
    """Pessoas do GEDCOM sem par aqui. O par é o código do FamilySearch ou, sem ele, nome e ano próximos."""
    por_fs = {p['familysearch']: i for i, p in a['pessoas'].items() if p.get('familysearch')}
    por_nome = {}
    for i in a['pessoas']:
        por_nome.setdefault(dobrar(al.nome(a, i)), []).append(i)
    faltam = []
    for i, p in novo['pessoas'].items():
        if p.get('familysearch') in por_fs:
            continue
        ano = al.anos(novo, i).get('n')
        if any(ano is None or (y := al.anos(a, j).get('n')) is None or abs(y - ano) <= 3 for j in por_nome.get(dobrar(al.nome(novo, i)), [])):
            continue
        faltam.append(i)
    for i in faltam:
        fam = [' e '.join(al.nome(novo, q) for q in (novo['familias'][f].get('pai'), novo['familias'][f].get('mae')) if q) for f in al.pais(novo, i)]
        fs = novo['pessoas'][i].get('familysearch', '')
        print(f"falta aqui: {legenda(novo, i)[6:]} {fs}" + (f' | filho(a) de {fam[0]}' if fam and fam[0] else ''))
    print(f"{len(novo['pessoas'])} pessoas no GEDCOM; {len(faltam)} sem par nesta árvore. Nada foi gravado.")
    return 0


def guardar(origem: Path, nome: str, pasta: Path) -> int:
    inicio = origem.open('rb').read(16)
    tipos = next((e for m, e in ASSINATURAS.items() if inicio.startswith(m)), None)
    if inicio[:4] == b'RIFF' and inicio[8:12] == b'WEBP':
        tipos = ('.webp',)
    if not tipos:
        raise al.Erro(f'{origem.name} não é uma imagem nem um PDF. Se veio de um site, talvez seja uma página de erro: baixe de novo')
    limpo = re.sub(r'[^a-z0-9]+', '-', dobrar(nome)).strip('-')
    if not limpo:
        raise al.Erro('diga um nome para o arquivo')
    ext = origem.suffix.lower() if origem.suffix.lower() in tipos else tipos[0]
    destino = pasta / 'documentos' / f'{limpo}{ext}'
    if destino.exists():
        if destino.read_bytes() != origem.read_bytes():
            raise al.Erro(f'já existe outro arquivo com esse nome: {destino.name}')
    else:
        destino.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(origem, destino)
    print(f'"arquivo": "documentos/{destino.name}"')
    return 0


def aplicar(arquivo: Path, pasta: Path, gravar: bool) -> int:
    try:
        lote = json.loads(arquivo.read_text(encoding='utf-8-sig'))
    except json.JSONDecodeError as e:
        raise al.Erro(f'{arquivo.name}: erro de escrita na linha {e.lineno}: {e.msg}') from None
    a = al.ler(pasta)
    nova, ids = al.aplicar(a, lote)
    antes = set(al.conferir(a, pasta)[1])
    erros, avisos = al.conferir(nova, pasta)
    for apelido, i in ids.items():
        print(f'criar {apelido} -> {i}')
    for secao in al.SECOES:
        for i in nova[secao]:
            if i in a[secao] and a[secao][i] != nova[secao][i]:
                campos = [k for k in nova[secao][i] if nova[secao][i][k] != a[secao][i].get(k)]
                print(f'mudar {i}: {", ".join(campos)}')
        for i in set(a[secao]) - set(nova[secao]):
            print(f'REMOVER {i}')
    for x in avisos:
        if x not in antes:
            print('aviso:', x)
    if erros:
        print('NÃO PODE SER GRAVADO:')
        for e in erros:
            print(' -', e)
        return 1
    if nova == a:
        print('O lote não muda nada.')
        return 0
    if not gravar:
        print('Ensaio: nada foi gravado. Se estiver certo, repita com --gravar.')
        return 0
    return 0 if gravar_conferido(nova, pasta) else 1


def desfazer(pasta: Path) -> int:
    copias = sorted((pasta / 'copias').glob('arvore-*.json'))
    if not copias:
        raise al.Erro('não há versão anterior')
    antiga = json.loads(copias[-1].read_text(encoding='utf-8'))
    print(f'Voltando a {copias[-1].name}.')
    return 0 if gravar_conferido(antiga, pasta) else 1


def copia(pasta: Path, para: Path) -> int:
    para.mkdir(parents=True, exist_ok=True)
    destino = para / f'genealogia-{datetime.now():%Y-%m-%d-%H%M%S}.zip'
    n = 0
    with zipfile.ZipFile(destino, 'w', zipfile.ZIP_DEFLATED) as z:
        for raiz, dirs, arquivos in os.walk(pasta):
            if Path(raiz) == pasta:
                dirs[:] = [d for d in dirs if d not in ('site', 'copias')]
            for f in arquivos:
                c = Path(raiz) / f
                z.write(c, Path(pasta.name) / c.relative_to(pasta))
                n += 1
    with zipfile.ZipFile(destino) as z:
        if z.testzip():
            raise al.Erro('a cópia saiu com defeito; tente de novo')
    print(f'{n} arquivos em {destino}\nGuarde esse arquivo fora deste computador (pendrive, nuvem particular). Ele tem dados da família.')
    return 0


def main() -> int:
    al.utf8()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--pasta', type=Path, default=al.PASTA, help='outra pasta de família (padrão: minha-familia)')
    sub = ap.add_subparsers(dest='comando', required=True)
    c = sub.add_parser('iniciar'); c.add_argument('--titulo')
    c = sub.add_parser('importar'); c.add_argument('arquivo', type=Path); c.add_argument('--origem', default='FamilySearch'); c.add_argument('--inicial')
    c = sub.add_parser('comparar'); c.add_argument('arquivo', type=Path)
    c = sub.add_parser('buscar'); c.add_argument('termo')
    c = sub.add_parser('mostrar'); c.add_argument('termo')
    c = sub.add_parser('guardar'); c.add_argument('arquivo', type=Path); c.add_argument('--nome', required=True)
    c = sub.add_parser('aplicar'); c.add_argument('lote', type=Path); c.add_argument('--gravar', action='store_true')
    sub.add_parser('desfazer')
    sub.add_parser('conferir')
    c = sub.add_parser('pontas'); c.add_argument('--conferir', action='store_true')
    c = sub.add_parser('copia'); c.add_argument('--para', type=Path, default=al.RAIZ / 'copias-de-seguranca')
    c = sub.add_parser('exportar'); c.add_argument('arquivo', type=Path); c.add_argument('--com-vivos', action='store_true')
    o = ap.parse_args()
    pasta = o.pasta.resolve()
    try:
        if o.comando == 'iniciar':
            preparar(pasta, o.titulo)
            print(f'Pasta pronta: {pasta}')
            return 0
        if o.comando == 'importar':
            preparar(pasta, None)
            atual = al.ler(pasta)
            if atual['pessoas']:
                raise al.Erro('esta árvore já tem pessoas. Use «comparar» para ver o que falta e lance por lote')
            a, avisos = gedcom.importar(o.arquivo.read_bytes(), o.origem)
            a['titulo'] = atual['titulo']
            if o.inicial:
                achados = achar(a, o.inicial)
                if len(achados) != 1:
                    print(f'«{o.inicial}»: {len(achados)} pessoas.', *(legenda(a, i) for i in achados[:20]), sep='\n  ')
                    raise al.Erro('escolha uma delas e repita com o nome completo ou o código do FamilySearch')
                a['raizes'] = achados
            for x in avisos:
                print('aviso:', x)
            if not gravar_conferido(a, pasta):
                return 1
            print(f"Importadas {len(a['pessoas'])} pessoas, {len(a['familias'])} famílias e {len(a['eventos'])} eventos.")
            print('Pessoa inicial:', legenda(a, a['raizes'][0]))
            return 0
        if o.comando == 'comparar':
            return comparar(al.ler(pasta), gedcom.importar(o.arquivo.read_bytes(), 'comparação')[0])
        if o.comando == 'guardar':
            return guardar(o.arquivo, o.nome, pasta)
        if o.comando == 'aplicar':
            return aplicar(o.lote, pasta, o.gravar)
        if o.comando == 'desfazer':
            return desfazer(pasta)
        if o.comando == 'copia':
            return copia(pasta, o.para.resolve())
        a = al.ler(pasta)
        if o.comando in ('buscar', 'mostrar'):
            achados = achar(a, o.termo)
            if o.comando == 'mostrar' and len(achados) == 1:
                mostrar(a, achados[0])
            else:
                print(*(legenda(a, i) for i in achados), sep='\n')
                print(f'{len(achados)} pessoas')
            return 0 if achados else 1
        if o.comando == 'pontas':
            return atualizar_pontas(a, pasta, o.conferir)
        if o.comando == 'exportar':
            texto, fora = gedcom.exportar(a, o.com_vivos)
            o.arquivo.write_text(texto, encoding='utf-8-sig', newline='\r\n')
            print(f'{o.arquivo}: {len(a["pessoas"]) - fora} pessoas. ' + (f'{fora} ficaram de fora por talvez estarem vivas.' if fora else ''))
            return 0
        erros, avisos = al.conferir(a, pasta)
        for x in erros:
            print('ERRO:', x)
        for x in avisos:
            print('aviso:', x)
        print(f"{len(a['pessoas'])} pessoas, {len(a['citacoes'])} citações; {len(erros)} erros, {len(avisos)} avisos.")
        return 1 if erros else 0
    except (al.Erro, OSError, ValueError) as e:
        print(f'ERRO: {e}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
