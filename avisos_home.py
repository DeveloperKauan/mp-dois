"""Avisos verificados para a home. Datas editoriais no fuso de Brasília."""
from dataclasses import dataclass
from datetime import datetime

from edicao import BRASILIA, PORTAL


@dataclass(frozen=True)
class Aviso:
    tipo: str
    titulo: str
    texto: str
    acao: str
    url: str
    inicio: datetime
    retirar: datetime

    def visivel(self, agora):
        return self.inicio <= agora < self.retirar


# Use fontes oficiais e retire a chamada no encerramento das inscrições.
# Para gabaritos, o fim é editorial, não um prazo de recurso.
AVISOS = (
    Aviso("provao", "Gabaritos da 3ª série · 2026",
          "Prova principal e extra de novembro. Confira o código e a versão do seu caderno.",
          "Ver gabaritos na Vunesp", PORTAL,
          datetime(2026, 12, 7, 20, 15, tzinfo=BRASILIA),
          datetime(2027, 1, 7, tzinfo=BRASILIA)),
    Aviso("enem", "ENEM-USP 2027",
          "Enem 2026. Inscreva-se até 8 de janeiro, ao meio-dia. A isenção da Fuvest 2027 também vale aqui.",
          "Ver inscrição na Fuvest", "https://www.fuvest.br/enem-usp/",
          datetime(2026, 12, 8, 12, tzinfo=BRASILIA),
          datetime(2027, 1, 8, 12, tzinfo=BRASILIA)),
    Aviso("enem", "Unesp-Enem 2027",
          "Enem 2025 ou 2026. Inscreva-se até 14 de janeiro.",
          "Ver inscrição da Unesp", "https://www.vunesp.com.br/VNSP2604",
          datetime(2026, 12, 8, tzinfo=BRASILIA),
          datetime(2027, 1, 15, tzinfo=BRASILIA)),
)


def avisos_ativos(agora=None):
    agora = datetime.now(BRASILIA) if agora is None else agora
    return tuple(aviso for aviso in AVISOS if aviso.visivel(agora))
