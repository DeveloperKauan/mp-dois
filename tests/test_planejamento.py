import hashlib
import json
import tempfile
import unittest
from datetime import datetime
from decimal import Decimal
from unittest.mock import patch
from pathlib import Path

from analises import dados, indice_chamadas
from app import app
from dados_planejamento import carregar_lote
from ofertas import catalogo, historico_da_oferta
from planejamento import cenarios_meta, nota_historica


class PlanejamentoTest(unittest.TestCase):
    def setUp(self):
        self.c = app.test_client()
        self.campos = dict(coorte="historico_2025", p1="55", p2="56", meta="75")
        self.codigo = next(k for k, o in catalogo().items() if o["turno"] == "Integral · FMBRU")
        self.rota = f"/ofertas/2026/{self.codigo}"

    def test_meta_com_duas_etapas_e_precisao(self):
        pares = cenarios_meta(55, 56, Decimal("75"), 69)
        self.assertEqual([(a, r) for a, r, _ in pares], [(65, Decimal(20)), (73, Decimal("17.6"))])
        self.assertTrue(all(n >= 75 for _, _, n in pares))
        self.assertLess(nota_historica(55, 56, 73, Decimal("17.5")), 75)
        unico = cenarios_meta(55, 56, Decimal("84.72"))
        self.assertEqual([(a, r) for a, r, _ in unico], [(90, 20)])
        self.assertFalse(cenarios_meta(55, 56, Decimal(85)))
        r = self.c.post("/planejar", data=self.campos)
        self.assertIn("65 acertos", r.text)
        self.assertIn("Combinações para sua meta", r.text)
        self.assertNotIn("Nota estimada no exercício:", r.text)
        self.assertEqual(r.headers["Cache-Control"], "private, no-store")
        self.assertEqual(r.headers["Referrer-Policy"], "no-referrer")

    def test_zero_regras_eja_e_sem_projecao(self):
        r = self.c.post("/planejar", data=dict(self.campos, p3="0", red="0"))
        self.assertIn("0 acertos · resultado informado", r.text)
        self.assertIn("Nota estimada no exercício:", r.text)
        self.assertIn('aria-invalid="true"', self.c.post("/planejar", data=dict(self.campos, red="20,1")).text)
        r = self.c.post("/planejar", data=dict(self.campos, coorte="regular_2026"))
        self.assertIn("projeção conjunta da terceira etapa ainda está indisponível", r.text)
        self.assertNotIn("Combinações para sua meta", r.text)
        r = self.c.post("/planejar", data=dict(self.campos, coorte="eja_2026"))
        self.assertEqual(r.text.count("Não se aplica a esta trajetória."), 2)
        self.assertNotIn('name="p1"', r.text)

    def test_faixas_descritivas_do_pacote_ignoram_projecao_experimental(self):
        for acertos, n in [(40, 41), (49, 41), (55, 52), (60, 52)]:
            r = self.c.post("/planejar", data=dict(self.campos, p1=acertos))
            self.assertIn(f"Entre {n} relatos completos", r.text)
            self.assertIn("projeção conjunta da terceira etapa ainda está indisponível", r.text)
        r = self.c.post("/planejar", data=dict(self.campos, p1=61))
        self.assertNotIn("Leitura exploratória de aprovados", r.text)
        r = self.c.get(self.rota)
        self.assertIn("Vagas por grupo e reserva · 2027", r.text)

    def test_erro_do_boletim_retorna_ao_campo_sem_perder_opcoes(self):
        r = self.c.post("/nota-final", data=dict(ingresso=2027, semestre=1, nota="101",
                        grupo="B", q="Medicina Bauru", oferta=self.codigo, acao="acompanhar"))
        self.assertEqual(r.headers["Cache-Control"], "private, no-store")
        self.assertEqual(r.text.count('id="acompanhamento"'), 1)
        self.assertIn('value="101" id="acompanhamento" autofocus aria-invalid="true" aria-describedby="erro-boletim"', r.text)
        self.assertIn('id="erro-boletim" role="alert"', r.text)
        self.assertIn(f'name="oferta" value="{self.codigo}" checked', r.text)

    def test_contexto_e_nota_final(self):
        r = self.c.post("/cursos-e-vagas", data=dict(self.campos, q="Medicina Bauru"))
        self.assertIn("Voltar ao meu cenário", r.text)
        self.assertIn('name="p1" value="55"', r.text)
        self.assertIn(f'{self.rota}?q=Medicina+Bauru', r.text)
        r = self.c.post(self.rota + "?q=Medicina+Bauru", data=self.campos)
        self.assertIn("Voltar ao meu cenário", r.text)
        self.assertIn("indisponível (N/A)", r.text)
        self.assertIn('name="q" value="Medicina Bauru"', r.text)
        self.assertNotIn("?p1=", r.text)
        r = self.c.post("/nota-final", data=dict(ingresso=2027, nota="0", oferta=self.codigo))
        self.assertIn("Nota informada: <strong>0</strong>", r.text)
        self.assertIn("histórico do ingresso 2026", r.text)
        self.assertIn("Chamadas e datas · ingresso 2027", r.text)

    def test_espera_e_edicao_no_minimo_da_oferta(self):
        for total, esperado in [(21, "Sua expectativa fica abaixo"), (22, "Sua expectativa atinge")]:
            campos = dict(coorte="regular_2026", p3=str(total), origem3="expectativa")
            ficha = self.c.post(self.rota, data=campos)
            self.assertIn(esperado, ficha.text)
            self.assertIn('aria-label="Ocorrências por lista"', ficha.text)
            self.assertIn('private, no-store', ficha.headers['Cache-Control'])
            plano = self.c.post("/planejar", data=campos)
            self.assertIn(f'name="acertos_iii" value="{total}"', plano.text)
            regra = self.c.post("/calculadora", data=dict(acertos_iii=total, origem3="expectativa", instituicao_minimo="usp"))
            self.assertIn("expectativa de acertos", regra.text)
        fatec = next(id for id, o in catalogo().items() if o["local"].upper().startswith("FATEC"))
        self.assertIn("não tem esse piso", self.c.post(f"/ofertas/2026/{fatec}", data=campos).text)
        self.assertNotIn("Sua expectativa atinge", self.c.post(self.rota, data=dict(campos, coorte="historico_2025")).text)

    def test_trajetoria_futura_e_catalogo_de_outra_edicao(self):
        with patch("planejamento.datetime") as relogio:
            relogio.now.return_value = datetime(2026, 11, 30)
            futuro = self.c.post("/planejar", data=dict(coorte="regular_2028", p2="55", origem2="observado"))
        self.assertIn("55 acertos · expectativa sua", futuro.text)
        self.assertNotIn("Referência secundária da Seduc", futuro.text)
        antiga = self.c.post("/nota-final", data=dict(ingresso=2025, semestre=2, nota="72", q="Medicina", oferta=self.codigo))
        self.assertIn("Nota informada: <strong>72", antiga.text)
        self.assertIn("O catálogo disponível reúne ofertas do 1º semestre de 2027", antiga.text)
        self.assertNotIn('name="oferta"', antiga.text)

    def test_chamadas_usp_confirmadas_sem_inferir_grupo(self):
        fonte = json.loads((dados / "chamadas_fuvest.json").read_text())
        self.assertEqual([c["ocorrencias"] for c in fonte["chamadas"]], [288, 102, 35])
        vinculo, _ = historico_da_oferta(catalogo()[self.codigo])
        self.assertEqual(vinculo["codigo"], "24010/0")
        contagens = indice_chamadas()["1", "USP", "24010/0"][2]
        self.assertEqual(contagens["4", ""], 1)
        self.assertEqual(sum(v for (c, g), v in contagens.items() if c == "4" and g), 0)

    def test_lote_separa_publicacao_escala_e_projecao_conjunta(self):
        item = dict(
            referencia_id="fixture_nota", tipo="relato_unico", publicavel=True,
            autorizacao_individual=True, n_publicavel=1, menor_nota="74.832", faixa=None,
            oferta_id=self.codigo, ingresso=2026, semestre=1, grupo="A",
            modalidade_reserva_id="fixture_l1", modalidade_rotulo="Categoria de teste",
            escala_id="estimativa_comunitaria_2025_0_100",
            fonte_id="fixture", uso=["meta_mesma_escala"],
        )
        proj = dict(coorte="historico_2025", etapa=3, n=12, valor=69, observados=[55, 56, None],
                    fonte_id="fixture", projecao_habilitada=True)
        with tempfile.TemporaryDirectory() as pasta:
            arquivos = {"referencias_oferta.json": [
                item, dict(item, referencia_id="restrita", grupo="B", autorizacao_individual=False),
                dict(item, referencia_id="boletim", grupo="C", menor_nota="72.345",
                     escala_id="boletim_2025_0_100", uso=["comparar_mesma_escala"])
            ], "trajetorias.json": [proj, dict(proj, observados=[40, 56, None], valor=60)]}
            hashes = {}
            for nome, payload in arquivos.items():
                bruto = json.dumps(payload).encode()
                (Path(pasta) / nome).write_bytes(bruto)
                hashes[nome] = hashlib.sha256(bruto).hexdigest()
            (Path(pasta) / "manifesto.json").write_text(json.dumps(dict(
                schema_version=1, dataset_version="fixture", arquivos=hashes,
                fontes=[dict(fonte_id="fixture", publicavel=True, rotulo="Fonte fictícia")],
            )))
            anterior = app.config["PROVAO_LOTE_PUBLICO"]
            app.config["PROVAO_LOTE_PUBLICO"] = pasta
            try:
                r = self.c.post("/planejar", data=self.campos)
                self.assertIn("69 acertos projetados", r.text)
                self.assertIn("73 acertos", r.text)
                self.assertIn("60 acertos projetados", self.c.post("/planejar", data=dict(self.campos, p1="40")).text)
                self.assertNotIn("acertos projetados", self.c.post("/planejar", data=dict(self.campos, p1="")).text)
                self.assertIn("72 acertos · expectativa sua", self.c.post(
                    "/planejar", data=dict(self.campos, p3=72, origem3="expectativa")).text)
                recorte = dict(grupo_filtro="A", reserva_filtro="fixture_l1")
                ficha = self.c.post(self.rota, data=dict(self.campos, **recorte))
                self.assertIn("Usar como meta", ficha.text)
                self.assertIn("1 nota relatada", ficha.text)
                meta = self.c.post("/planejar", data=dict(self.campos, usar_referencia="fixture_nota"))
                self.assertIn("74,832", meta.text)
                self.assertNotIn("74,832", self.c.post(self.rota, data=dict(recorte, grupo_filtro="B")).text)
                for valor, esperado in [("72,344", "Abaixo"), ("72,345", "Igual"), ("72,346", "Acima")]:
                    comparar = self.c.post(self.rota, data=dict(recorte, grupo_filtro="C", tipo_resultado="boletim",
                                                               valor_resultado=valor))
                    self.assertIn(f"{esperado} da nota relatada", comparar.text)
            finally:
                app.config["PROVAO_LOTE_PUBLICO"] = anterior
                carregar_lote.cache_clear()
