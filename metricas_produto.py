"""Contagens operacionais opcionais, sem inferir pessoas ou aprovação."""
from datetime import datetime
import logging
import re
from zoneinfo import ZoneInfo

from flask import current_app

ORIGENS_MONITORIA = frozenset({"home", "resultado", "estudar", "capa", "rodape", "curso", "painel"})
MODOS = {
    "treino_corrigido": {"diagnostico", "revisao"},
    "agenda_consultada": {"pagina", "arquivo"},
    "chamadas_consultadas": {"geral"},
    "simulacao_resultado": {"geral"},
    "busca_curso": {"com_resultado", "vazia"},
    "retorno_oferta": {"cenario"},
    "ficha_aberta": {"geral"},
    "comparacao_exibida": {"duas_ofertas"},
    "convite_visto": ORIGENS_MONITORIA,
    "convite_aberto": ORIGENS_MONITORIA,
}
VERSAO = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")
FUSO = ZoneInfo("America/Sao_Paulo")


def registrar(evento, modo):
    """Os únicos valores de log vêm de enums, data e versão de build."""
    if not current_app.config.get("PROVAO_CONTAGENS_ATIVAS"):
        return False
    if not isinstance(evento, str) or not isinstance(modo, str) or modo not in MODOS.get(evento, ()):
        return False
    versao = current_app.config.get("PROVAO_VERSAO_CONTAGENS", "sem-versao")
    if not isinstance(versao, str) or not VERSAO.fullmatch(versao):
        versao = "sem-versao"
    logging.getLogger("meuprovao.contagens").info(
        "mp_contagem dia=%s versao=%s evento=%s modo=%s",
        datetime.now(FUSO).date().isoformat(), versao, evento, modo,
    )
    return True
