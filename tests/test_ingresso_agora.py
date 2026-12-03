import unittest
from datetime import date, datetime
from unittest.mock import patch
from werkzeug.datastructures import MultiDict

from dados_planejamento import LOTE_BASE
from edicao import Evento
from ofertas import catalogo
from zoneinfo import ZoneInfo

from app import app


class IngressoAgoraTest(unittest.TestCase):
    def setUp(self):
        self.cliente = app.test_client()

    def destaque(self, resposta):
        return resposta.text.split('<section class="plan-painel plan-agora"', 1)[1].split("</section>", 1)[0]

    def test_2027_mostra_boletim_antes_de_pedir_nota_e_nao_inventa_publicacao(self):
        with patch("planejamento.datetime") as relogio:
            relogio.now.return_value = datetime(2026, 12, 1, tzinfo=ZoneInfo("America/Sao_Paulo"))
            r = self.cliente.get("/nota-final")
            h = self.destaque(r)
            self.assertIn("Desempenho no Seriado III", h)
            self.assertIn('datetime="2027-01-07"', h)
            self.assertIn("sem preencher uma nota", h)
            self.assertLess(r.text.index('id="titulo-agora"'), r.text.index('id="titulo-boletim"'))
            self.assertNotIn("boletim disponível", h)
            r2 = self.cliente.post("/nota-final", data={"ingresso": 2027, "semestre": 2})
            self.assertIn("Desempenho no Seriado III", self.destaque(r2))
            self.assertIn("Março de 2027", r2.text)
            self.assertNotIn("2ª chamada prevista", r2.text)

    def test_faq_usp_restrito_ao_primeiro_semestre_de_2027(self):
        faq = 'href="/provao-2026#pre-matricula-usp-2027"'
        espera = 'href="/provao-2026#lista-de-chamada"'
        matricula = 'href="/provao-2026#matricula-2027"'
        atual = self.cliente.get("/nota-final").text
        self.assertIn(faq, atual)
        self.assertIn(espera, atual)
        self.assertLess(atual.index(matricula), atual.index('id="titulo-boletim"'))
        for ingresso, semestre in ((2027, 2), (2026, 1), (2026, 2)):
            with self.subTest(ingresso=ingresso, semestre=semestre):
                resposta = self.cliente.post("/nota-final", data={"ingresso": ingresso, "semestre": semestre})
                self.assertEqual(resposta.status_code, 200)
                self.assertNotIn(faq, resposta.text)
                self.assertNotIn(espera, resposta.text)
                self.assertNotIn(matricula, resposta.text)

    def test_depois_do_boletim_proxima_chamada_sem_inventar_data_no_semestre_2(self):
        with patch("planejamento.datetime") as relogio:
            relogio.now.return_value = datetime(2027, 1, 9, tzinfo=ZoneInfo("America/Sao_Paulo"))
            h = self.destaque(self.cliente.get("/nota-final"))
            self.assertIn("1ª chamada prevista", h)
            self.assertIn('datetime="2027-01-18"', h)
            self.assertNotIn("Ainda está esperando o boletim?", h)
            h2 = self.destaque(self.cliente.post("/nota-final", data={"ingresso": 2027, "semestre": 2}))
            self.assertIn("Março de 2027", h2)
            self.assertIn("Ainda sem dia definido", h2)
            h3 = self.destaque(self.cliente.post("/nota-final", data={"ingresso": 2026, "semestre": 1}))
            self.assertNotIn("Março de 2027", h3)
            self.assertNotIn("1ª chamada prevista", h3)

    def test_ficha_atual_da_opcao_e_historico_sao_acoes_distintas(self):
        r = self.cliente.post("/nota-final", data={"ingresso": 2027, "nota": "75",
                                                  "oferta": "6a1ee0bdb1bc744f"})
        self.assertIn('formaction="/ofertas/2026/6a1ee0bdb1bc744f" aria-label="Abrir ficha', r.text)
        self.assertIn('formaction="/ofertas/2026/6a1ee0bdb1bc744f#historico" name="abrir_do_acompanhamento" value="1">Ver histórico do ingresso 2026', r.text)
        self.assertIn('name="acompanhar_nota" id="nota-boletim"', r.text)
        self.assertIn('maxlength="16" value="75"', r.text)
        self.assertEqual(r.headers["Cache-Control"], "private, no-store")
        ficha = self.cliente.post("/ofertas/2026/6a1ee0bdb1bc744f", data={
            "acompanhar_ingresso":"2027", "acompanhar_semestre":"1",
            "acompanhar_nota":"75", "acompanhar_oferta":"6a1ee0bdb1bc744f"})
        self.assertIn('Voltar às minhas opções', ficha.text)
        self.assertIn('name="nota" value="75"', ficha.text)
        self.assertEqual(ficha.headers["Cache-Control"], "private, no-store")

    def test_laboratorio_limite_quatro_sem_nota_e_sem_duplicar(self):
        codigos = list(catalogo())[:5]
        campos = [("ingresso", "2027"), ("semestre", "1"), ("acao", "acompanhar")]
        postos = [codigos[0], *codigos]  # o primeiro foi selecionado duas vezes
        r = self.cliente.post("/nota-final", data=MultiDict(campos + [("oferta", id_) for id_ in postos]))
        self.assertEqual(r.status_code, 200)
        self.assertNotIn("Nota informada:", r.text)
        self.assertEqual(r.text.count('class="plan-opcao"'), 4)
        self.assertIn("mais de quatro ofertas", r.text)
        self.assertNotIn(f'id="opcao-{codigos[4]}"', r.text)
        for codigo in codigos[:4]:
            self.assertEqual(r.text.count(f'id="opcao-{codigo}"'), 1)
        segundo = self.cliente.post("/nota-final", data=MultiDict(
            [("ingresso", "2027"), ("semestre", "2"), *[("oferta", id_) for id_ in postos]]))
        self.assertNotIn('class="plan-opcao"', segundo.text)
        self.assertNotIn("mais de quatro ofertas", segundo.text)
        self.assertIn("datas e o portal oficial", segundo.text)
        self.assertNotIn('name="acompanhar_oferta"', segundo.text)

    def test_acoes_atomicas_removem_adicionam_ou_recusam_sem_perder_o_estado(self):
        ids = list(catalogo())[:5]
        def enviar(codigos, **acao):
            base = dict(ingresso="2027", semestre="1", nota="0", grupo="B", q="Medicina Bauru", **acao)
            return self.cliente.post("/nota-final", data=MultiDict(
                [*base.items(), *(("oferta", i) for i in codigos)]))
        cheia = enviar(ids[:4], adicionar=ids[4])
        self.assertIn("mais de quatro ofertas", cheia.text)
        self.assertNotIn(f'id="opcao-{ids[4]}"', cheia.text)
        repetida = enviar(ids[:4], adicionar=ids[0])
        self.assertIn("já está no acompanhamento", repetida.text)
        self.assertNotIn("mais de quatro ofertas", repetida.text)
        removida = enviar(ids[:4], remover=ids[0])
        self.assertIn("Opção removida", removida.text)
        self.assertNotIn(f'id="opcao-{ids[0]}"', removida.text)
        nova = enviar(ids[1:4], adicionar=ids[4])
        self.assertIn("Opção adicionada", nova.text)
        self.assertIn(f'id="opcao-{ids[4]}"', nova.text)
        self.assertIn('value="Medicina Bauru"', nova.text)
        self.assertIn('<option value="B" selected>', nova.text)
        self.assertIn("Nota informada: <strong>0</strong>", nova.text)
        self.assertEqual(nova.headers["Cache-Control"], "private, no-store")
        self.assertEqual(nova.headers["Referrer-Policy"], "no-referrer")
        self.assertEqual(nova.headers["X-Robots-Tag"], "noindex")
        self.assertNotIn('class="ingresso-nota-confirmada"',
                         self.cliente.get("/nota-final?nota=0&adicionar="+ids[0]).text)
        invalida = enviar(ids[:1], adicionar="nao-existe")
        self.assertIn("não está disponível neste catálogo", invalida.text)
        self.assertEqual(invalida.text.count('class="plan-opcao"'), 1)

    def test_temporada_consultada_tem_dados_e_rascunho_separados(self):
        codigo = "6a1ee0bdb1bc744f"
        base = dict(ingresso="2027", semestre="2", nota="75", grupo="B",
                    origem_ingresso="2027", origem_semestre="1", q="medicina", oferta=codigo)
        outro = self.cliente.post("/nota-final", data=dict(base, acao="periodo"))
        self.assertNotIn('class="plan-opcao"', outro.text)
        self.assertNotIn('name="acompanhar_oferta"', outro.text)
        self.assertIn(f'name="oferta_pausada" value="{codigo}"', outro.text)
        self.assertIn("Nota informada: <strong>75</strong>", outro.text)
        volta = self.cliente.post("/nota-final", data=dict(
            ingresso="2027", semestre="2", nota="75", grupo="B", q="medicina",
            origem_ingresso="2027", origem_semestre="2", oferta_pausada=codigo,
            acao="restaurar_periodo",
        ))
        self.assertIn(f'id="opcao-{codigo}"', volta.text)
        self.assertIn("Opções de 2027/1 retomadas", volta.text)
        self.assertIn('value="medicina"', volta.text)
        passado = self.cliente.post("/nota-final", data=dict(base, ingresso="2026", acao="periodo"))
        self.assertIn("A nota da outra edição não foi usada", passado.text)
        self.assertNotIn("Nota informada", passado.text)
        self.assertIn("Ver chamadas anteriores do 2º semestre de 2026", passado.text)

    def test_referencia_exata_e_escala_compativel_sem_prever_convocacao(self):
        codigo = "6a1ee0bdb1bc744f"
        fonte = dict(escala_id="boletim_2026_0_100", ingresso=2027, semestre=1, grupo="B",
                     modalidade_rotulo="Escola pública", uso=["comparar_mesma_escala"],
                     n_publicavel=1, faixa=None, menor_nota="70.25", fonte="Fixture sintética")
        dados = dict(ingresso="2027", semestre="1", nota="70,26", grupo="B", reserva="ep", oferta=codigo)
        for ref, comparacao, digito in (
            (fonte, "Acima da nota relatada", "70.26"),
            (dict(fonte, n_publicavel=10, faixa={"de":"65", "ate":"75"}, menor_nota=None), "Dentro da faixa relatada", "70.26"),
            (dict(fonte, escala_id="boletim_2025_0_100"), None, "70.26"),
        ):
            with self.subTest(ref=ref, digito=digito), patch("planejamento.lote_ativo", return_value=dict(
                LOTE_BASE, modalidades={"ep":"Escola pública"},
                referencias={(codigo, 2027, 1, "B", "ep"):ref},
            )):
                r = self.cliente.post("/nota-final", data=dados)
                if comparacao:
                    self.assertIn(comparacao, r.text)
                    self.assertIn("A comparação não indica convocação", r.text)
                else:
                    self.assertNotIn('class="ingresso-compara"', r.text)
        self.assertNotIn('class="ingresso-compara"', self.cliente.post("/nota-final", data=dados).text)

    def test_publicacao_efetiva_so_quando_marcada_e_sem_dia_sem_inventar_dia(self):
        fuso = ZoneInfo("America/Sao_Paulo")
        evento = Evento("resultado-vunesp", date(2027, 1, 7), "Desempenho no Seriado III",
                       "Boletim publicado às 14h.", None, 2027, 1, None,
                       "https://www.vunesp.com.br/SEED2602", datetime(2027,1,7,14,tzinfo=fuso), True)
        with patch("planejamento.eventos_ingresso",return_value=([evento], [])):
            h = self.destaque(self.cliente.get("/nota-final"))
            self.assertIn("Publicação confirmada na fonte · 14h (Brasília)", h)
            self.assertNotIn("Data prevista", h)
        with patch("planejamento.datetime") as relogio:
            relogio.now.return_value = datetime(2027,3,1,tzinfo=fuso)
            h2 = self.destaque(self.cliente.post("/nota-final", data={"semestre":"2"}))
            self.assertIn('datetime="2027-03"', h2)
            self.assertNotIn('datetime="2027-03-01"', h2)


    def test_busca_do_cenario_de_2028_nao_confunde_com_processo_2027(self):
        cenario = {"coorte": "regular_2027", "p1": "55", "p2": "56", "q": "Medicina Bauru"}
        plano = self.cliente.post("/planejar", data=cenario)
        self.assertIn("O catálogo de 2027 ajuda", plano.text)
        busca = self.cliente.post("/cursos-e-vagas", data=cenario)
        self.assertIn("planejando o ingresso em <strong>2028", busca.text)
        self.assertNotIn("curso-conferir", busca.text)
        url = "/ofertas/2026/6a1ee0bdb1bc744f"
        ficha = self.cliente.post(url, data=cenario)
        self.assertIn("Referência para escolher onde estudar", ficha.text)
        self.assertIn("Esta ficha traz as vagas de 2027, não as do seu ingresso", ficha.text)
        self.assertIn('name="p2" value="56"', ficha.text)
        self.assertEqual(ficha.text.count("Voltar ao meu cenário"), 1)
        self.assertNotIn('id="notas"', ficha.text)
        self.assertEqual(ficha.headers["Cache-Control"], "private, no-store")
        self.assertIn('id="notas"', self.cliente.post(url, data={**cenario, "coorte":"regular_2026"}).text)

    def test_base_de_2026_ausente_nao_parece_erro_do_aluno(self):
        r = self.cliente.post("/planejar", data={"coorte":"regular_2027", "p2":"57"})
        self.assertIn("A base comparável de 2026 ainda não está disponível aqui.", r.text)
        r = self.cliente.post("/planejar", data={"coorte":"regular_2027"})
        self.assertIn("Informe pelo menos um total de acertos", r.text)

    def test_grupo_das_vagas_vai_da_ficha_ao_acompanhamento_e_volta(self):
        codigo = "6a1ee0bdb1bc744f"
        rota = f"/ofertas/2026/{codigo}"
        ficha = self.cliente.get(rota, query_string={"grupo_vagas": "B"})
        self.assertEqual(ficha.text.count('name="grupo" value="B"'), 2)
        nota = self.cliente.post("/nota-final", data=dict(ingresso="2027", semestre="1", oferta=codigo, grupo="B"))
        self.assertIn('<option value="B" selected>Grupo B', nota.text)
        opcao = dict(acompanhar_ingresso="2027", acompanhar_semestre="1",
                     acompanhar_oferta=codigo, acompanhar_grupo="B", abrir_do_acompanhamento="1")
        volta = self.cliente.post(rota, data=opcao)
        self.assertIn("Vagas iniciais do grupo B", volta.text)
        self.assertIn("Abrir listas desta oferta para o grupo B", volta.text)
        for selecao, trecho in (("C", "Vagas iniciais do grupo C"), ("", "Quantas vagas tem no meu grupo?")):
            with self.subTest(selecao=selecao):
                resposta = self.cliente.post(rota, data=dict(opcao, grupo_vagas=selecao))
                self.assertIn(trecho, resposta.text)
        sem_origem = self.cliente.post(rota, data=dict(opcao, abrir_do_acompanhamento=""))
        self.assertIn("Quantas vagas tem no meu grupo?", sem_origem.text)
        invalido = self.cliente.post(rota, data=dict(opcao, acompanhar_grupo="Z"))
        self.assertIn("Quantas vagas tem no meu grupo?", invalido.text)
