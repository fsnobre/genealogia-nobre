"""Testes sem rede para grafias.py, matricula.py, buscar_texto.py, lugar.py, datas.py, achar_imagem.py e parentesco.py."""
from __future__ import annotations

import contextlib
import datetime
import io
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'ferramentas'))
import achar_imagem  # noqa: E402
import buscar_texto  # noqa: E402
import datas  # noqa: E402
import grafias  # noqa: E402
import lugar  # noqa: E402
import matricula  # noqa: E402
import parentesco  # noqa: E402


class TestGrafias(unittest.TestCase):
    def test_variantes_comuns_pt_br_e_h_inicial(self):
        self.assertIn("souza", grafias.variantes("Sousa"))
        self.assertIn("soisa", grafias.variantes("Sousa"))
        self.assertIn("morais", grafias.variantes("Moraes"))
        self.assertIn("moraens", grafias.variantes("Moraes"))
        self.assertIn("simoens", grafias.variantes("Simões"))
        self.assertIn("assuncao", grafias.variantes("Assumpção"))
        self.assertIn("correa", grafias.variantes("Correia"))
        self.assertIn("elena", grafias.variantes("Helena"))
        self.assertIn("helena", grafias.variantes("Elena"))
        self.assertIn("filipe", grafias.variantes("Philippe", duas=True))

    def test_expressao_casa_grafias_historicas(self):
        pat_sousa = re.compile(r"^" + grafias.expressao("Sousa") + r"$")
        for forma in ("sousa", "souza", "soisa", "sosa"):
            self.assertIsNotNone(pat_sousa.match(forma), forma)

        pat_elena = re.compile(r"^" + grafias.expressao("Elena") + r"$")
        self.assertIsNotNone(pat_elena.match("helena"))
        self.assertIsNotNone(pat_elena.match("elena"))

        pat_ximenes = re.compile(r"^" + grafias.expressao("Ximenes") + r"$")
        for forma in ("ximenes", "ximenez", "gemenes", "jimenez", "gemenis"):
            self.assertIsNotNone(pat_ximenes.match(forma), forma)

    def test_curingas_mantem_tamanho_e_base_minima(self):
        cs = grafias.curingas("Gomes")
        self.assertIn("gom??", cs)
        for c in cs:
            self.assertGreaterEqual(len(re.sub(r"[?*]", "", c)), 3)


class TestMatricula(unittest.TestCase):
    def test_digito_leitura_valida_e_link_cnj(self):
        base = "000000015519351000120340000567"
        dv = matricula.digito(base)
        completa = base + dv
        valido, esperado = matricula.conferir(completa)
        self.assertTrue(valido)
        self.assertEqual(dv, esperado)

        dados = matricula.ler(f"000000 01 55 1935 1 00012 034 0000567 {dv}")
        self.assertEqual(dados["cartorio_cns"], "000000")
        self.assertTrue(dados["ficha_cnj"].endswith("/000000"))
        self.assertEqual(dados["acervo"], "01 (próprio)")
        self.assertEqual(dados["ano_registro"], "1935")
        self.assertEqual(dados["tipo"], "nascimento (livro A)")
        self.assertEqual(dados["livro"], "12")
        self.assertEqual(dados["folha"], "34")
        self.assertEqual(dados["termo"], "567")
        self.assertIn("válido", dados["digito_verificador"])

    def test_acervo_incorporado_e_dv_invalido(self):
        base = "123456025519524000080150001234"
        dv_certo = matricula.digito(base)
        dv_errado = "00" if dv_certo != "00" else "99"
        dados = matricula.ler(base + dv_errado)
        self.assertIn("incorporado", dados["acervo"])
        self.assertEqual(dados["tipo"], "óbito (livro C)")
        self.assertIn("inválido", dados["digito_verificador"])
        self.assertIn(dv_certo, dados["digito_verificador"])

    def test_erros_de_formato(self):
        with self.assertRaises(ValueError):
            matricula.ler("12345")
        with self.assertRaises(ValueError):
            matricula.ler("00000001991935100012034000056700")


class TestLugarOffline(unittest.TestCase):
    def test_nome_antigo_sem_rede(self):
        achado = lugar.acha("Desterro", "SC")
        self.assertTrue(achado)
        self.assertEqual(lugar.tabela()[achado[0]["codigo"]]["nome"], "Florianópolis")


class TestDatasOffline(unittest.TestCase):
    def test_leitura_por_extenso_e_relativa(self):
        lidas = datas.ler(
            "Aos vinte e dous dias do mez de 8bro de mil setecentos e quarenta e tres baptizei Maria, nascida a cinco do corrente."
        )
        self.assertEqual(len(lidas), 2)
        self.assertEqual(lidas[0]["de"], datetime.date(1743, 10, 22))
        self.assertEqual(lidas[1]["de"], datetime.date(1743, 10, 5))

    def test_calendario_juliano_vs_gregoriano_e_festas(self):
        # 15/10/1582 (gregoriano) foi sexta-feira; 04/10/1582 (juliano) foi quinta-feira.
        self.assertEqual(datas.dia_da_semana(datetime.date(1582, 10, 15)), "sexta-feira")
        self.assertEqual(datas.dia_da_semana(datetime.date(1582, 10, 4)), "quinta-feira")
        fs = datas.festas(1743)
        festa, delta = datas.acha_festa("véspera de São João")
        self.assertEqual(fs[festa] + datetime.timedelta(delta), datetime.date(1743, 6, 23))


    def test_datas_relativas_ao_papel(self):
        papel = datetime.date(1880, 5, 20)
        for texto, esperada in {
            "aos cinco dias do corrente mez": (1880, 5, 5),
            "vinte e dois dias do mez proximo passado": (1880, 4, 22),
            "nasceo a dous de abril do anno proximo passado": (1879, 4, 2),
            "nasceo a dous de abril do anno p. p.": (1879, 4, 2),
            "nasceo a dous de abril do corrente anno": (1880, 4, 2),
            "nasceo a dous de dezembro": (1879, 12, 2),
        }.items():
            with self.subTest(texto):
                lidas = datas.ler(texto, papel)
                self.assertEqual([x["de"] for x in lidas], [datetime.date(*esperada)])
        # O ano escrito antes não vale quando o assento diz «anno proximo passado».
        lidas = datas.ler("Aos vinte de janeiro de 1880 baptizei Maria, que nasceo a trinta de dezembro do anno proximo passado")
        self.assertEqual(lidas[1]["de"], datetime.date(1879, 12, 30))
        # Idade em dias continua sendo idade.
        self.assertEqual(datas.ler("com idade de cinco dias", papel)[0]["como"], "nascimento, pela idade")

    def test_feira_abreviada_e_intervalo(self):
        self.assertEqual(datas.le_semana([x[0] for x in datas.Texto("2.ª fr.ª doze de fevereiro").p]), "segunda-feira")
        self.assertEqual(datas.intervalo(datetime.date(1880, 5, 12), datetime.date(1950, 8, 3)), (70, 2, 22))
        self.assertEqual(datas.intervalo(datetime.date(1880, 1, 31), datetime.date(1880, 2, 29)), (0, 1, 0))


class TestAcharImagem(unittest.TestCase):
    def roda(self, *args):
        saida, erro = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(saida), contextlib.redirect_stderr(erro):
            codigo = achar_imagem.main([str(a) for a in args])
        return codigo, saida.getvalue() + erro.getvalue()

    def test_interpola_e_aceita_nome_do_cache(self):
        for a, b in (("5", "290"), ("m0005", "m0290")):
            codigo, s = self.roda("12/11/1899", "--imagens", 312, f"{a}=03/02/1895", f"{b}=20/07/1903")
            self.assertEqual(codigo, 0)
            self.assertIn("abra a imagem 166", s)

    def test_converge_em_livro_irregular(self):
        livro = {n: datetime.date(1690, 1, 1) + datetime.timedelta(7 * n + (300 if n > 120 else 0)) for n in range(1, 301)}
        lidas = {1: livro[1], 300: livro[300]}
        for alvo in (30, 119, 121, 173, 290):
            lidas = {1: livro[1], 300: livro[300]}
            for _ in range(10):
                _, s = self.roda(f"{livro[alvo]:%d/%m/%Y}", "--imagens", 300, *[f"{n}={d:%d/%m/%Y}" for n, d in lidas.items()])
                n = int(re.search(r"imagem (\d+)", s)[1])
                if abs(n - alvo) <= 1:
                    break
                self.assertNotIn(n, lidas)
                lidas[n] = livro[n]
            self.assertLessEqual(abs(n - alvo), 1)

    def test_avisa_desordem_limites_e_pedido_invalido(self):
        self.assertIn("é mais antiga que a 100", self.roda("12/11/1899", "5=03/02/1895", "100=20/07/1903", "150=18/09/1899")[1])
        self.assertIn("antes da primeira imagem", self.roda("12/11/1890", "5=03/02/1895", "150=18/09/1899")[1])
        self.assertIn("da imagem 114 à 166", self.roda("1899", "140=01/07/1899", "141=08/07/1899")[1])
        for ruim in (["ontem", "5=1895"], ["1899", "5"], ["1899", "--imagens", "3", "5=1895"]):
            self.assertEqual(self.roda(*ruim)[0], 1)


class TestParentescoOffline(unittest.TestCase):
    def test_dispensa_graus_canonicos(self):
        itens = parentesco.le_graus("dispensados no 3.º gráo de consanguinidade attingente ao 2.º")
        self.assertEqual(len(itens), 1)
        self.assertEqual(itens[0]["tipo"], "sangue")
        self.assertEqual(itens[0]["graus"], (3, 2))
        linhas = "\n".join(parentesco.explica(itens[0]))
        self.assertIn("terceiro grau atingente ao segundo", linhas.lower())
        self.assertIn("quinto grau", linhas.lower())

    def test_conferencia_arvore_json_offline(self):
        arvore_dados = {
            "people": [
                {"id": "I1", "nome": "Ancestral Comum", "sexo": "M", "pai": None, "mae": None},
                {"id": "I2", "nome": "Filho A", "sexo": "M", "pai": "I1", "mae": None},
                {"id": "I3", "nome": "Filha B", "sexo": "F", "pai": "I1", "mae": None},
                {"id": "I4", "nome": "Neto A", "sexo": "M", "pai": "I2", "mae": None},
                {"id": "I5", "nome": "Neta B", "sexo": "F", "pai": "I3", "mae": None},
            ],
            "couples": [["I4", "I5"]],
        }
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "arvore.json"
            p.write_text(json.dumps(arvore_dados), encoding="utf-8")
            arv = parentesco.Arvore.de_json(p)
            lacos = arv.lacos("I4", "I5")
            self.assertEqual(len(lacos), 1)
            self.assertEqual(lacos[0][:3], (2, 2, ["I1"]))


class TestBuscarTexto(unittest.TestCase):
    def test_junta_hifen_letras_espacadas_e_usa_grafias(self):
        texto = (
            "=== p1\n"
            "336 António Perei-\nra Serralva — Fazenda Exemplo\n"
            "=== p2\n"
            "M A R I A  Benta de Souza, moradora no Exemplo.\n"
        )
        padroes = buscar_texto.compilar_padroes(
            ["Antonio Pereira Serralva", "Maria Benta Sousa"],
            usar_grafias=True,
        )
        achados = buscar_texto.procurar(texto, padroes)
        self.assertEqual(len(achados["Antonio Pereira Serralva"]), 1)
        self.assertEqual(achados["Antonio Pereira Serralva"][0][0], 1)
        self.assertEqual(len(achados["Maria Benta Sousa"]), 1)
        self.assertEqual(achados["Maria Benta Sousa"][0][0], 2)


if __name__ == "__main__":
    unittest.main()
