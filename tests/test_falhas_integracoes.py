"""Integração legada: manter o contrato JSON sem publicar erros do prestador."""
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock, patch

import app as aplicacao


class FalhasIntegracoes(TestCase):
    def test_filtros_sem_banco_e_com_erro_preservam_resposta_publica(self):
        cliente = aplicacao.app.test_client()
        with patch.object(aplicacao, "supabase_client", None):
            sem_banco = cliente.get("/get_filter_options")
        self.assertEqual(sem_banco.status_code, 503)
        self.assertEqual(sem_banco.json, {"error": "Filtros de relatos indisponíveis."})
        erro_sintetico = "detalhe-interno-que-nao-pode-sair"
        banco = Mock()
        banco.table.side_effect = RuntimeError(erro_sintetico)
        with patch.object(aplicacao, "supabase_client", banco), self.assertLogs(aplicacao.app.logger, "WARNING") as registros:
            resposta = cliente.get("/get_filter_options")
        self.assertEqual(resposta.status_code, 503)
        self.assertEqual(resposta.json, sem_banco.json)
        self.assertEqual(resposta.headers["X-Robots-Tag"], "noindex")
        self.assertNotIn(erro_sintetico, "\n".join(registros.output))
        self.assertEqual(cliente.get("/cursos-e-vagas").status_code, 200)
        self.assertEqual(cliente.get("/estudar").status_code, 200)

    def test_filtros_legados_mantem_contrato_quando_disponiveis(self):
        banco = Mock()
        query = banco.table.return_value.select.return_value.not_.is_.return_value
        query.execute.side_effect = [
            SimpleNamespace(data=[{"ano_resultado": 2025}, {"ano_resultado": 2026}]),
            SimpleNamespace(data=[{"semestre": "2º semestre"}, {"semestre": "1º semestre"}]),
            SimpleNamespace(data=[{"chamada": "1ª chamada"}]),
        ]
        with patch.object(aplicacao, "supabase_client", banco):
            resposta = aplicacao.app.test_client().get("/get_filter_options")
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.json, {"anos": [2026, 2025],
            "semestres": ["1º semestre", "2º semestre"], "chamadas": ["1ª chamada"]})
