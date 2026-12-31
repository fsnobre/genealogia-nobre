"""Árvore local, GEDCOM, comandos, exemplo e servidor. Sem internet: python -m unittest discover -s testes"""
import contextlib
import copy
import io
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ), str(RAIZ / 'app'), str(RAIZ / 'ferramentas')]
import abrir  # noqa: E402
import arvore  # noqa: E402
import arvore_local as al  # noqa: E402
import gedcom  # noqa: E402
import gerar  # noqa: E402

GED = """0 HEAD
1 GEDC
2 VERS 5.5.1
1 CHAR UTF-8
0 @I1@ INDI
1 NAME Ana Clara /Exemplo/
1 SEX F
1 BIRT
2 DATE ABT 12 MAY 1870
2 PLAC Vila do Exemplo
1 DEAT Y
1 _FSFTID ABCD-123
1 FAMC @F1@
0 @I2@ INDI
1 NAME João /Exemplo/
1 SEX M
1 FAMS @F1@
0 @I3@ INDI
1 NAME Bia /Exemplo/
1 SEX F
1 BIRT
2 DATE 2001
0 @F1@ FAM
1 HUSB @I2@
1 CHIL @I1@
1 MARR
2 DATE BET 1860 AND 1865
0 TRLR
"""


class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(tmp.cleanup)
        self.pasta = Path(tmp.name) / 'minha família'          # espaço e acento, como no Windows

    def cli(self, *args):
        out = io.StringIO()
        velho = sys.argv
        sys.argv = ['arvore.py', '--pasta', str(self.pasta), *map(str, args)]
        try:
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
                try:
                    codigo = arvore.main()
                except SystemExit as e:
                    codigo = e.code
        finally:
            sys.argv = velho
        return codigo, out.getvalue()

    def exemplo(self):
        shutil.copytree(RAIZ / 'exemplo', self.pasta, ignore=shutil.ignore_patterns('site', 'copias'))
        return al.ler(self.pasta)


class Local(Base):
    def test_datas(self):
        for texto, val, mod in (('12/05/1870', [12, 5, 1870, False], 0), ('05/1870', [0, 5, 1870, False], 0), ('c. 1870', [0, 0, 1870, False], 3),
                                ('antes de 1870', [0, 0, 1870, False], 1), ('1870 a 1875', [0, 0, 1870, False, 0, 0, 1875, False], 4)):
            d = al.data(texto)
            self.assertEqual((d['dateval'], d['modifier']), (val, mod), texto)
            self.assertEqual(gerar.show_date(d), texto)
        self.assertEqual(al.data('no tempo do avô')['text'], 'no tempo do avô')
        for ruim in ('31/02/1900', '10/13/1900'):
            with self.assertRaises(al.Erro):
                al.data(ruim)

    def test_modelo_de_lote_vale(self):
        nova, ids = al.aplicar(al.vazia(), json.loads((RAIZ / 'modelos/lote.json').read_text(encoding='utf-8')))
        self.assertEqual(al.conferir(nova)[0], [])
        self.assertEqual(ids['+ana'], 'I0001')
        self.assertIn('I0001', nova['familias']['F0001']['filhos'])

    def test_lote_nao_troca_calado(self):
        a = self.exemplo()
        lote = {'pessoas': {'I0001': {'nome': 'Outra'}}}
        with self.assertRaises(al.Erro):
            al.aplicar(a, lote)
        with self.assertRaises(al.Erro):                         # sem motivo
            al.aplicar(a, {**lote, 'trocar': ['pessoas.I0001.nome']})
        nova, _ = al.aplicar(a, {**lote, 'trocar': ['pessoas.I0001.nome'], 'motivo': 'certidão'})
        self.assertEqual((nova['pessoas']['I0001']['nome'], a['pessoas']['I0001']['nome']), ('Outra', 'Clara'))

    def test_conferir_acusa(self):
        a = self.exemplo()
        def erros(muda):
            b = copy.deepcopy(a)
            muda(b)
            return ' '.join(al.conferir(b, self.pasta)[0])
        self.assertEqual(erros(lambda b: None), '')
        self.assertIn('CPF', erros(lambda b: b['pessoas']['I0001'].update(notas=['CPF 123.456.789-00'])))
        self.assertIn('teto 1', erros(lambda b: next(c for c in b['citacoes'].values() if c['prova']['fonte'] == 'arvore').update(confianca=3)))
        self.assertIn('antepassado', erros(lambda b: b['familias']['F0011'].update(pai='I0001')))
        self.assertIn('não existe', erros(lambda b: b['pessoas'].pop('I0005')))
        self.assertIn('dentro de', erros(lambda b: b['midias']['O0001'].update(arquivo='../../segredo.txt')))

    def test_vivos(self):
        a = self.exemplo()
        vivos = {al.nome(a, i) for i in a['pessoas'] if al.talvez_vivo(a, i, 2026)}
        self.assertEqual({n.split()[0] for n in vivos} & {'Clara', 'Davi', 'Marcos', 'Helena', 'Beatriz', 'Joaquim', 'Manuel', 'Rosa'},
                         {'Clara', 'Davi', 'Marcos', 'Helena', 'Beatriz'})


class Gedcom(Base):
    def test_importa(self):
        for bruto in (GED.encode(), b'\xef\xbb\xbf' + GED.encode(), GED.replace('\n', '\r\n').encode()):
            a, _ = gedcom.importar(bruto, 'FamilySearch')
            ana = next(p for p in a['pessoas'].values() if p['nome'] == 'Ana Clara')
            self.assertEqual((ana['sobrenome'], ana['sexo'], ana.get('familysearch')), ('Exemplo', 'F', 'ABCD-123'))
            self.assertIn('c. 12/05/1870', [e.get('data') for e in a['eventos'].values()])
            self.assertIn('1860 a 1865', [e.get('data') for e in a['eventos'].values()])
            self.assertTrue(all(c['confianca'] <= 1 for c in a['citacoes'].values()))
            self.assertEqual(al.conferir(a)[0], [])

    def test_exporta_sem_vivos_e_volta(self):
        a = self.exemplo()
        texto, fora = gedcom.exportar(a)
        for nome in ('Clara', 'Davi', 'Marcos', 'Helena', 'Beatriz'):
            self.assertNotIn(nome, texto)
        self.assertEqual(len(a['pessoas']) - fora, len(re.findall(r'^0 @\w+@ INDI', texto, re.M)))
        self.assertIn('Relato de [pessoa viva]', texto)
        volta, _ = gedcom.importar(texto.encode(), 'volta')
        self.assertEqual(len(volta['pessoas']), len(a['pessoas']) - fora)
        todos, fora = gedcom.exportar(a, com_vivos=True)
        self.assertEqual((fora, len(gedcom.importar(todos.encode(), 'x')[0]['pessoas'])), (0, len(a['pessoas'])))


class Comandos(Base):
    def test_do_zero_ate_o_site(self):
        self.assertEqual(self.cli('iniciar')[0] or 0, 0)
        for f in ('arvore.json', 'PONTAS.md', 'COBERTURA.md', 'BUSCAS.md', 'DIARIO.md', 'entrada', 'notas/conclusoes'):
            self.assertTrue((self.pasta / f).exists(), f)
        ged = self.pasta / 'entrada' / 'arvore.ged'
        ged.write_text(GED, encoding='utf-8')
        codigo, out = self.cli('importar', ged, '--origem', 'FamilySearch', '--inicial', 'Ana Clara')
        self.assertFalse(codigo, out)
        self.assertEqual(len(al.ler(self.pasta)['raizes']), 1, out)
        self.assertIn('Ana Clara', self.cli('buscar', 'Anna Clara')[1])      # grafia antiga
        i = al.ler(self.pasta)['raizes'][0]
        self.assertIn('ABCD-123', self.cli('mostrar', i)[1])
        lote = self.pasta / 'lotes' / '1.json'
        lote.write_text(json.dumps({'pessoas': {'+mae': {'nome': 'Rita', 'sexo': 'F'}}, 'familias': {'F0001': {'mae': '+mae'}}}), encoding='utf-8')
        antes = (self.pasta / 'arvore.json').read_bytes()
        self.assertFalse(self.cli('aplicar', lote)[0])
        self.assertEqual((self.pasta / 'arvore.json').read_bytes(), antes)     # sem --gravar é só ensaio
        self.assertFalse(self.cli('aplicar', lote, '--gravar')[0])
        self.assertIn('Rita', (self.pasta / 'PONTAS.md').read_text(encoding='utf-8'))
        self.assertFalse(self.cli('desfazer')[0])
        self.assertEqual(json.loads((self.pasta / 'arvore.json').read_text(encoding='utf-8')), json.loads(antes))
        self.assertFalse(self.cli('comparar', ged)[0])
        zips = self.pasta.parent / 'guardar'
        self.assertFalse(self.cli('copia', '--para', zips)[0])
        self.assertEqual(len(list(zips.glob('*.zip'))), 1)
        saida, dados = gerar.gerar(self.pasta)
        self.assertTrue((saida / 'index.html').exists() and dados)
        self.assertIsNone(gerar.gerar(self.pasta)[1])                          # nada mudou, nada refeito

    def test_guardar_nao_sobrescreve(self):
        self.cli('iniciar')
        f = self.pasta / 'entrada' / 'IMG 1.JPG'
        um, dois = (b'\xff\xd8\xff\xe0' + c * 20 for c in (b'1', b'2'))
        f.write_bytes(um)
        self.assertFalse(self.cli('guardar', f, '--nome', 'batismo-ana-1870')[0])
        self.assertEqual((self.pasta / 'documentos/batismo-ana-1870.jpg').read_bytes(), um)
        f.write_bytes(dois)
        self.cli('guardar', f, '--nome', 'batismo-ana-1870')
        self.assertEqual((self.pasta / 'documentos/batismo-ana-1870.jpg').read_bytes(), um)


class Site(Base):
    def test_exemplo_em_dia(self):
        a = self.exemplo()
        self.assertEqual(al.conferir(a, self.pasta), ([], []))
        self.assertFalse(self.cli('pontas', '--conferir')[0])
        for l in a['lugares'].values():
            self.assertIn('fictício', l['nome'])

    def test_falha_mantem_a_versao_anterior(self):
        self.exemplo()
        boa, _ = gerar.gerar(self.pasta)
        dados = json.loads((boa / 'build.json').read_text(encoding='utf-8'))
        self.assertEqual(dados['site']['pessoas'], 25)
        (self.pasta / 'arvore.json').write_text('{quebrado', encoding='utf-8')
        with self.assertRaises(ValueError):
            gerar.gerar(self.pasta)
        self.assertEqual(gerar.current(self.pasta / 'site'), boa)

    def test_servidor(self):
        self.exemplo()
        gerar.gerar(self.pasta)
        nomes = set()
        s = abrir.Servidor(('127.0.0.1', 0), abrir.fazer_atendente(self.pasta, nomes, 'marca'))
        porta = s.server_address[1]
        nomes.add(f'127.0.0.1:{porta}')
        threading.Thread(target=s.serve_forever, daemon=True).start()
        self.addCleanup(s.server_close)
        self.addCleanup(s.shutdown)

        def pega(caminho, host=None):
            r = urllib.request.Request(f'http://127.0.0.1:{porta}{caminho}', headers={'Host': host} if host else {})
            try:
                with urllib.request.urlopen(r, timeout=20) as x:
                    return x.status, x.headers['Content-Type'], x.read()
            except urllib.error.HTTPError as e:
                with e:
                    return e.code, e.headers['Content-Type'], e.read()
        self.assertEqual(pega('/')[0], 200)
        self.assertEqual(pega('/app.js')[1], 'text/javascript; charset=utf-8')
        self.assertEqual(pega('/', 'mau.example')[0], 403)
        for fora in ('/../atual.txt', '/%2e%2e/%2e%2e/%2e%2e/arvore.json', '/..%5c..%5carvore.json', '/media'):
            self.assertEqual(pega(fora)[0], 404, fora)
        (self.pasta / 'arvore.json').write_text('{quebrado', encoding='utf-8')
        codigo, _, corpo = pega('/')
        self.assertEqual(codigo, 500)
        self.assertIn('última versão que funcionou', corpo.decode())
        self.assertEqual(pega('/?antiga')[0], 200)


class Kit(unittest.TestCase):
    def test_windows(self):
        for f in RAIZ.glob('*.bat'):
            b = f.read_bytes()
            self.assertTrue(b.isascii() and b.count(b'\n') == b.count(b'\r\n'), f.name)
        for f in [*RAIZ.glob('*.py'), *(RAIZ / 'app').glob('*.py'), *(RAIZ / 'ferramentas').glob('*.py')]:
            for n, l in enumerate(f.read_text(encoding='utf-8').splitlines(), 1):
                if re.search(r'\b(?:read_text|write_text)\(', l):
                    self.assertIn('encoding=', l, f'{f.name}:{n}')

    def test_so_a_familia_fica_fora_do_git(self):
        def ignorado(p):
            return subprocess.run(['git', '-C', str(RAIZ), 'check-ignore', '-q', p]).returncode == 0
        if not (RAIZ / '.git').exists():
            self.skipTest('sem git')
        for p in ('minha-familia/arvore.json', 'minha-familia/notas/a.md', 'exemplo/site/atual.txt', 'x.ged', 'solta.jpg', '.venv/a', 'copias-de-seguranca/a.zip'):
            self.assertTrue(ignorado(p), p)
        for p in ('exemplo/arvore.json', 'exemplo/documentos/batismo-joaquim-1898.jpg', 'modelos/lote.json'):
            self.assertFalse(ignorado(p), p)


if __name__ == '__main__':
    unittest.main()
