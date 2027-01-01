"""Testes sem rede, com uma árvore fictícia: python -m unittest discover -s testes"""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ), str(RAIZ / 'app'), str(RAIZ / 'ferramentas')]
import gerar as build  # noqa: E402
import pesquisa  # noqa: E402
import proximos  # noqa: E402
import semlugar  # noqa: E402


def date(y=0, m=0, d=0, mod=0):
    return {'dateval': [d, m, y, False], 'modifier': mod, 'quality': 0, 'text': '', 'sortval': y * 366 + m * 31 + d}


def name(first, surname, cits=()):
    return {'first_name': first, 'suffix': '', 'citation_list': list(cits),
            'surname_list': [{'surname': surname, 'prefix': '', 'connector': ''}]}


def person(i, gender, parents=None, unions=(), events=()):
    return {'handle': f'p{i}', 'gramps_id': f'I{i:04d}', 'gender': gender, 'primary_name': name(f'Pessoa{i}', 'Teste'),
            'alternate_names': [], 'citation_list': [], 'note_list': [], 'media_list': [],
            'parent_family_list': [parents] if parents else [], 'family_list': list(unions),
            'event_ref_list': [{'ref': e, 'role': 'Primary', 'citation_list': []} for e in events]}


def family(h, father, mother, children, cits=(), events=()):
    return {'handle': h, 'gramps_id': h.upper(), 'father_handle': father, 'mother_handle': mother,
            'citation_list': list(cits), 'event_ref_list': [{'ref': e, 'role': 'Family', 'citation_list': []} for e in events],
            'child_ref_list': [{'ref': c, 'citation_list': list(cits)} for c in children]}


def event(h, kind, when, cits=(), place=''):
    return {'handle': h, 'gramps_id': h.upper(), 'type': kind, 'date': when, 'description': '', 'place': place,
            'citation_list': list(cits)}


def fixture():
    """1 tem pais 2 e 3, filhos dos irmãos 4 e 5, filhos de 6 e 7: 6 e 7 aparecem em dois ramos.
    4 tem duas uniões; 6 e 7 não têm pais."""
    return {
        'people': [
            person(1, 1, 'f1', events=['e1', 'e9']), person(2, 1, 'f2', ['f1']), person(3, 0, 'f3', ['f1']),
            person(4, 1, 'f4', ['f2', 'f5']), person(5, 1, 'f4', ['f3']),
            person(6, 1, None, ['f4'], ['e6']), person(7, 0, None, ['f4']),
            person(8, 0, None, ['f2']), person(9, 0, None, ['f3']), person(10, 0, None, ['f5'])],
        'families': [family('f1', 'p2', 'p3', ['p1'], ['c1']), family('f2', 'p4', 'p8', ['p2'], ['c1']),
                     family('f3', 'p5', 'p9', ['p3']), family('f4', 'p6', 'p7', ['p4', 'p5'], ['c1'], ['e4']),
                     family('f5', 'p4', 'p10', [])],
        'events': [event('e1', 'Birth', date(1900, 2, 3), ['c1'], 'l1'), event('e9', '_UPD', date(2012)),
                   event('e6', 'Birth', date(1800, mod=3)), event('e4', 'Marriage', date(1825), ['c2'])],
        'places': [{'handle': 'l1', 'gramps_id': 'P1', 'title': 'Vila Fictícia', 'name': {'value': ''}}],
        'sources': [{'handle': 's1', 'gramps_id': 'S1', 'title': 'Paróquia de Exemplo, registo de batismos',
                     'author': 'Arquivo', 'pubinfo': 'PT/XX/PRQ/YYY/001'}],
        'citations': [
            {'handle': 'c1', 'gramps_id': 'C1', 'source_handle': 's1', 'page': 'PT/XX/PRQ/YYY/001/0001, m0012–m0013 (fileIds 111 e 112)',
             'confidence': 3, 'date': date(1900, 2, 5), 'note_list': ['n1'], 'media_list': [{'ref': 'm1'}, {'ref': 'm2'}]},
            {'handle': 'c2', 'gramps_id': 'C2', 'source_handle': 's1', 'page': '', 'confidence': 1, 'date': date(),
             'note_list': [], 'media_list': []}],
        'notes': [{'handle': 'n1', 'text': {'string': 'Linha 1&amp;lt;br&amp;gt;«Joam» &amp;lt;a href="http://x.invalid"&amp;gt;ver&amp;lt;/a&amp;gt;'}}],
        'media': [{'handle': 'm1', 'gramps_id': 'O1', 'path': 'a.jpg', 'mime': 'image/jpeg', 'checksum': 'aa', 'desc': 'x'},
                  {'handle': 'm2', 'gramps_id': 'O2', 'path': 'https://x.invalid/b', 'mime': 'image/jpeg', 'checksum': '', 'desc': ''}]}


STATUS = f"""# Pontas
{build.pontas.START}
| IDs | Em aberto | Grau | Pais de | O que se sabe | Próximo passo | Achado e validação | Revisto |
|---|---|---|---|---|---|---|---|
| I0006+I0007 | A × B | trisavós | C (I0004) | nada | ler | Encontrado por X. | 2026-01-01 |
{build.pontas.END}
## Elos frágeis
| Elo | Problema | Resolve | Afeta |
|---|---|---|---|
| Mãe de Fulano (I0003) | divergência | batismo | I0009 |
| Livro m0001 | fonte única | outro | I0004+I0005 a I0006+I0007 |

## Fora da linha direta
| Elo solto | x |
"""


class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)
        self.ends, self.links = build.read_status(STATUS)
        self.m = build.model(fixture(), self.ends, self.links, roots=('I0001',))

    def test_status(self):
        self.assertEqual(self.ends[0]['ids'], ['I0006', 'I0007'])
        self.assertEqual(self.links[0]['ids'], ['I0003'])
        self.assertEqual(self.links[1]['ids'], ['I0004', 'I0005', 'I0006', 'I0007'])
        self.assertEqual(len(self.links), 2)

    def test_repeated_ancestor_keeps_both_branches(self):
        kin = self.m['tree']['I0006']['kin']['I0001']
        self.assertEqual((kin['n'], kin['r'], kin['k']), (2, [0, 2], 'bisavô'))

    def test_timeline_and_places(self):
        data = fixture()
        data['places'][0].update(lat='41.3', long='-6.7')
        m = build.model(data, [], [], roots=('I0001',))
        ev = {e['id']: e for e in m['events']}
        self.assertEqual(set(ev), {'E1', 'E4', 'E6'})                       # sem o _UPD
        self.assertEqual([e['a'] for e in m['events']], [1800, 1825, 1900])
        self.assertEqual(sorted(p for p, _ in ev['E4']['p']), ['I0006', 'I0007'])  # casamento uma vez, com os dois
        self.assertEqual(ev['E1']['g'], 'P1')
        self.assertEqual(m['places'], {'P1': {'n': 'Vila Fictícia', 'pos': (41.3, -6.7)}})
        self.assertEqual(m['build']['site']['eventos_no_mapa'], 1)

    def test_fingerprint(self):
        a, b = fixture(), fixture()
        b['people'].reverse()                                               # a ordem da API não conta
        self.assertEqual(build.fingerprint(a, [], []), build.fingerprint(b, [], []))
        self.assertNotEqual(build.fingerprint(a, [], []), build.fingerprint(a, [{'ids': ['I0001']}], []))
        b['people'][0]['private'] = 'mudou'
        self.assertNotEqual(build.fingerprint(a, [], []), build.fingerprint(b, [], []))

    def test_bad_coordinates(self):
        for lat, lon in (('', ''), ('41N', '6W'), ('0', '0'), ('99', '10'), ('nan', '1')):
            self.assertIsNone(build.coordinates({'lat': lat, 'long': lon}), (lat, lon))
        self.assertIsNone(build.coordinates({}))

    def test_kinship(self):
        self.assertEqual([build.kinship(d, 1) for d in (1, 2, 4, 5, 9)], ['pai', 'avô', 'trisavô', 'tetravô', 'octavô'])
        self.assertEqual((build.kinship(6, 0), build.kinship(10, 0)), ('pentavó', 'ascendente de 10º grau'))

    def test_person_without_parents(self):
        self.assertIsNone(self.m['tree']['I0006']['pais'])
        self.assertEqual(self.m['tree']['I0006']['ponta'], ['I0006+I0007'])

    def test_two_unions(self):
        self.assertEqual([u['com'] for u in self.m['people']['I0004']['unioes']], ['I0008', 'I0010'])

    def test_dates(self):
        self.assertEqual(self.m['tree']['I0006']['nasc'], 'c. 1800')
        self.assertEqual(self.m['tree']['I0001']['nasc'], '03/02/1900')
        self.assertEqual(build.show_date(date(1860, mod=1)), 'antes de 1860')
        self.assertEqual(build.show_date(date()), '')

    def test_uncited_link(self):
        self.assertFalse(self.m['tree']['I0003']['pais']['fonte'])
        self.assertEqual(self.m['build']['avisos']['filiacao_sem_citacao'], ['I0003'])

    def test_link_strength(self):
        tree = self.m['tree']
        self.assertEqual((tree['I0001']['pais']['conf'], tree['I0003']['pais']['conf']), (3, None))
        # «Mãe de Fulano (I0003)» e «Livro m0001», que só traz os IDs dos pais (I0004 a I0007)
        self.assertEqual({i: p['pais']['fraco'] for i, p in tree.items() if p['pais']},
                         {'I0001': [], 'I0002': ['pai'], 'I0003': ['pai', 'mae'], 'I0004': ['pai', 'mae'], 'I0005': ['pai', 'mae']})
        # Os avisos de elo frágil na ficha acompanham as pontas reais da ligação (filho e pai/mãe frágil).
        self.assertEqual([e['elo'] for e in self.m['people']['I0009']['elos']], ['Mãe de Fulano (I0003)'])
        self.assertNotIn('Mãe de Fulano (I0003)', [e['elo'] for e in self.m['people']['I0005']['elos']])
        self.assertIn('Livro m0001', [e['elo'] for e in self.m['people']['I0002']['elos']])

    def test_fragile_panel_ignores_identifier_and_falls_back_when_unlinked(self):
        links = [
            {'elo': 'Pessoa2 (I0002), pai de Pessoa1 (I0001), como filho de Pessoa4 (I0004) e Pessoa8 (I0008)',
             'problema': 'p', 'resolve': 'r', 'ids': ['I0001', 'I0002', 'I0004', 'I0008']},
            {'elo': 'Pai de Pessoa6 (I0006)', 'problema': 'p2', 'resolve': 'r2', 'ids': ['I0006']},
        ]
        m = build.model(fixture(), [], links, roots=('I0001',))
        # I0001 só identifica I0002 na redação: não recebe aviso de elo frágil.
        self.assertFalse(m['tree']['I0001']['fragil'])
        self.assertEqual(m['people']['I0001']['elos'], [])
        for i in ('I0002', 'I0004', 'I0008'):
            self.assertTrue(m['tree'][i]['fragil'], i)
            self.assertEqual(len(m['people'][i]['elos']), 1, i)
        # Sem pai na árvore, o aviso continua na ficha de I0006.
        self.assertTrue(m['tree']['I0006']['fragil'])
        self.assertEqual([e['elo'] for e in m['people']['I0006']['elos']], ['Pai de Pessoa6 (I0006)'])

    def test_fragile_links(self):
        parents = {'I0001': {'pai': 'I0002', 'mae': 'I0003'}, 'I0002': {'pai': 'I0004', 'mae': 'I0005'}, 'I0003': {'pai': 'I0006', 'mae': None}}
        for cell, want in (
                ('Fulana (I0002), mãe de Beltrano (I0001), como a filha de X (I0004) e Y (I0005)', {('I0002', 'pai'), ('I0002', 'mae')}),
                ('Beltrano (I0001) como filho de Fulana (I0003)', {('I0001', 'mae')}),
                ('A (I0002) e B (I0003) como filhos dos seus pais', {('I0002', 'pai'), ('I0002', 'mae'), ('I0003', 'pai')}),
                ('Mãe de A (I0002)', {('I0002', 'mae')}), ('Mãe de B (I0003)', set()),
                ('Livro 1: pais de A (I0002)', {('I0002', 'pai'), ('I0002', 'mae')})):
            self.assertEqual(build.fragile_links(cell, build.fragile_ids(cell), parents), want, cell)

    def test_document(self):
        doc = next(x for x in self.m['docs'] if x['id'] == 'C1')
        self.assertEqual(doc['texto'], ['Linha 1\n«Joam» ver'])
        self.assertEqual((doc['cota'], doc['imagem'], doc['fileId']), ('PT/XX/PRQ/YYY/001/0001', 'm0012–m0013', '111 e 112'))
        self.assertEqual((doc['tipo'], doc['lugares']), ('Batismo', ['Exemplo', 'Vila Fictícia']))
        self.assertEqual(doc['img'], ['O1'])
        self.assertIn(['I0001', ['Nascimento', 'Filiação']], [[p, sorted(w, reverse=True)] for p, w in doc['pessoas']])

    def test_skipped_items_are_listed(self):
        b = self.m['build']
        self.assertEqual(b['ignorados']['eventos_upd'], ['E9'])
        self.assertEqual(b['ignorados']['midias_com_endereco_externo'], ['O2'])
        self.assertEqual(build.verify(self.m), [])

    def test_cycle_is_refused(self):
        data = fixture()
        data['people'][5]['parent_family_list'] = ['f1']
        with self.assertRaises(ValueError):
            build.model(data, [], [], roots=('I0001',))


class Pesquisa(unittest.TestCase):
    def warned(self, people, families=(), events=()):
        data = {'people': people, 'families': list(families), 'events': list(events)}
        return {(a['nivel'], a['tipo']) for a in pesquisa.alerts(data, build.person_name)}

    def test_alerts_impossible_dates(self):
        ev = [event('b', 'Birth', date(1800, 5, 1)), event('d', 'Death', date(1790, 1, 1))]
        self.assertIn(('impossível', 'Ordem das datas'), self.warned([person(1, 1, events=['b', 'd'])], events=ev))

    def test_alerts_respect_uncertain_dates(self):
        for mod in (1, 3):   # «antes de» e «cerca de»
            ev = [event('b', 'Birth', date(1800, mod=mod)), event('d', 'Death', date(1795))]
            self.assertEqual(self.warned([person(1, 1, events=['b', 'd'])], events=ev), set())

    def test_alerts_parent_age_and_posthumous_child(self):
        people = [person(1, 1, unions=['f'], events=['fb', 'fd']), person(2, 0, unions=['f'], events=['mb']), person(3, 1, 'f', events=['kb'])]
        ev = [event('fb', 'Birth', date(1770)), event('fd', 'Death', date(1805, 1, 1)), event('mb', 'Birth', date(1795)), event('kb', 'Birth', date(1805, 6, 1))]
        fam = [family('f', 'p1', 'p2', ['p3'])]
        self.assertEqual(self.warned(people, fam, ev), {('improvável', 'Idade dos pais')})   # póstumo até dez meses é possível
        ev[3] = event('kb', 'Birth', date(1807, 6, 1))
        self.assertIn(('impossível', 'Depois da morte'), self.warned(people, fam, ev))

    def test_verdict_is_the_last_word(self):
        v = lambda t: tuple(pesquisa.verdict(t).values())
        self.assertEqual([v('Encontrado por A.'), v('Validado por B.'), v('Validado por B. Contestado por C.'), v('Contestado por C. Validado por B.'), v('Contestado por C. **Comprovado por D**')],
                         [(False, False), (True, False), (False, True), (True, False), (True, False)])

    def test_conditional_baptism_is_not_a_repeat(self):
        ev = [event('a', 'Baptism', date(1765, 8, 22)), event('b', 'Baptism', date(1765, 8, 28))]
        self.assertIn(('conferir', 'Evento repetido'), self.warned([person(1, 0, events=['a', 'b'])], events=ev))
        ev[1]['description'] = 'Batizada sob condição na matriz.'
        self.assertEqual(self.warned([person(1, 0, events=['a', 'b'])], events=ev), set())

    def test_coverage(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d, 'COBERTURA.md')
            f.write_text((RAIZ / 'modelos/COBERTURA.md').read_text(encoding='utf-8')
                         + '| Vila | Livro 3 | Batismos | 1700 | 1710 | 1 a 40 | sim | nada |\n| Vila | Índice | Censo | 1900 | | — | não | x |\n', encoding='utf-8')
            a, b = pesquisa.coverage(f)['linhas']
        self.assertEqual((a['tipo'], a['de'], a['ate'], a['tudo'], a['cota']), ('Batismos', 1700, 1710, True, 'imagens 1 a 40'))
        self.assertEqual((b['tipo'], b['de'], b['ate'], b['tudo'], b['cota']), ('Outros', 1900, 1900, False, ''))

    def test_notes(self):
        with tempfile.TemporaryDirectory() as d:
            for s in ('pesquisas', 'historias'):
                Path(d, s).mkdir()
            Path(d, 'pesquisas', 'x.md').write_text('| Data | Pessoa | Papel | Evento |\n|---|---|---|---|\n| 1/2/1700 | M.el Miz | padrinho | Batismo |\n| 1/2/1700 | Anna | madrinha | Batismo |\n| 3/4/1702 | Manuel Martins | testemunha | Casamento |\n', encoding='utf-8')
            w = pesquisa.witnesses(Path(d))['linhas']
            self.assertEqual([r['tipo'] for r in w], ['padrinho', 'padrinho', 'testemunha'])
            self.assertEqual((w[0]['chave'], w[0]['ato'] == w[1]['ato'], w[0]['ato'] == w[2]['ato']), (w[2]['chave'], True, False))
            Path(d, 'historias', 'a.md').write_bytes('---\r\ntitulo: "Uma"\r\nestado: rascunho\r\n---\r\n# Uma\r\n'.encode())   # Bloco de Notas
            Path(d, 'historias', 'b.md').write_text('sem cabeçalho', encoding='utf-8')
            self.assertEqual([n['titulo'] for n in pesquisa.notes(Path(d, 'historias'))], ['Uma'])

    def test_missing_sources_do_not_break(self):
        data = {k: [] for k in ('people', 'families', 'events', 'places')}
        x = pesquisa.gather(data, STATUS, (build.pontas.START, build.pontas.END), build.person_name, build.coordinates, Path('/nao/existe'), Path('/nao/existe'))
        self.assertEqual((x['pesquisa']['cobertura'], x['pesquisa']['padrinhos'], x['notas']['historias'], len(x['problemas'])), (None, None, None, 6))


class Proximos(unittest.TestCase):
    def test_who_acts(self):
        for text, who, cost in (
                ('Pedir a certidão de nascimento em inteiro teor no Registro Civil.', 'voce', 'taxa'),
                ('Pedir a revisão independente da conclusão. Procurar o óbito.', 'agente', 'grátis'),
                ('Buscar o batismo de Maria (c. 1724) em Vila Exemplo.', 'agente', 'grátis'),
                ('Usuário conferir a prancha.', 'voce', 'grátis')):
            with self.subTest(text):
                x = proximos.classify(text)
                self.assertEqual((x['quem'], x['custo'].split()[0].strip(';,')), (who, cost))

    def test_stopped(self):
        for text, why in (('Depende de um elo frágil: a noiva. Resolver antes de subir. Depois, ler os óbitos.', 'elo'),
                          ('Sem fonte on-line conhecida em Vila Exemplo. Procurar só com nova pista.', 'fonte')):
            x = proximos.classify(text)
            self.assertEqual((x['quem'], x['motivo']), (None, why))

    def test_order_and_links(self):
        ends, links = build.read_status(STATUS)
        m = build.model(fixture(), ends, links, roots=('I0001',))
        out = build.next_steps(m, ends, links)
        end = next(x for x in out if x['tipo'] == 'ponta')
        # 6 e 7 ocupam duas posições de 1/8 cada um: 4 × 1/8.
        self.assertEqual((end['parte'], end['abre'], end['grau'], bool(end['elo'])), (0.5, 4, 4, True))
        self.assertEqual([x['peso'] for x in out], sorted((x['peso'] for x in out), reverse=True))
        self.assertEqual(len(out), 3)

    def test_same_paper_is_one_step(self):
        m = build.model(fixture(), [], [], roots=('I0001',))
        ends = [{'key': i, 'ids': [i], 'rotulo': i, 'proximo': 'Pedir o inventário 03776.'} for i in ('I0006', 'I0007')]
        out = build.next_steps(m, ends, [])
        self.assertEqual([(x['titulo'], x['abre'], x['parte']) for x in out], [('I0006; I0007', 4, 0.5)])


class Quadros(unittest.TestCase):
    WEB = RAIZ / 'app' / 'web'

    def test_every_web_file_can_be_served(self):
        import abrir
        licencas = {'.txt'}
        for p in self.WEB.rglob('*'):
            if p.is_file():
                self.assertIn(p.suffix, set(abrir.TIPOS) | licencas, p.name)

    def test_fonts_used_exist(self):
        import re
        for p in [self.WEB / 'style.css', *self.WEB.glob('*-worker.js'), self.WEB / 'quadro.js']:
            for nome in re.findall(r"[a-z-]+\.(?:otf|ttf)", p.read_text(encoding='utf-8')):
                self.assertTrue((self.WEB / 'fontes' / nome).is_file(), (p.name, nome))


class SemLugar(unittest.TestCase):

    def test_review_counts_every_event_and_writes_nothing(self):
        data = fixture()
        before = json.dumps(data, sort_keys=True)
        r = semlugar.review(data, build.show_date, build.LABELS)
        self.assertEqual((r['total'], r['sem_sugestao'], len(r['eventos'])), (2, 2, 0))   # E4 e E6; E1 tem lugar, E9 é _UPD
        self.assertEqual(json.dumps(data, sort_keys=True), before)


class Vivos(unittest.TestCase):
    @unittest.skipUnless(shutil.which('node'), 'precisa do Node')
    def test_unknown_dates_count_as_living_until_ruled_out(self):
        """A mãe sem datas de quem nasceu em 1935 pode ter nascido até 1923; a de 1900, só até 1888."""
        code = (RAIZ / 'app' / 'web' / 'vivos.js').read_text(encoding='utf-8') + """
const p = (an, mae, ao = null) => ({ an, ao, obito: '', pais: mae ? { mae } : null });
const alive = living({ A: p(1935, 'B', 2010), B: p(null), C: p(1900, 'D', 1980), D: p(null), E: p(null), F: p(1990) }, 2027);
console.log(['A', 'B', 'C', 'D', 'E', 'F'].filter(alive).join(''));"""
        r = subprocess.run(['node', '--input-type=module'], input=code, capture_output=True, encoding='utf-8')
        self.assertEqual((r.stdout.strip(), r.stderr), ('BEF', ''))


if __name__ == '__main__':
    unittest.main()
