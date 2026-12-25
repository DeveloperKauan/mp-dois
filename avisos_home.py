"""Avisos verificados para a home. Datas editoriais no fuso de Brasília."""
from dataclasses import dataclass, replace
from datetime import datetime

from edicao import APLICACAO_EXTRA, BRASILIA, EXTRA_PORTOES, PORTAL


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


_UNESP_ENEM = Aviso(
    "enem", "Unesp-Enem 2027",
    "Enem 2025 ou 2026. Inscreva-se até 14 de janeiro.",
    "Ver inscrição da Unesp", "https://www.vunesp.com.br/VNSP2604",
    datetime(2026, 12, 8, tzinfo=BRASILIA),
    datetime(2027, 1, 15, tzinfo=BRASILIA),
)
# Manual do Candidato, p. 3: recurso nos dias 11 e 12/12. O edital não fixa hora final.
_RECURSO_UNESP = replace(
    _UNESP_ENEM,
    texto=_UNESP_ENEM.texto + " Pediu isenção ou desconto em novembro? Confira o resultado em Editais e Documentos. "
    "Se o pedido foi negado, use Recursos em 11 ou 12 de dezembro. Confira o horário na Vunesp.",
    acao="Consultar na Vunesp",
    inicio=datetime(2026, 12, 11, 10, tzinfo=BRASILIA),
    retirar=datetime(2026, 12, 13, tzinfo=BRASILIA),
)


# Use fontes oficiais e retire a chamada no encerramento das inscrições.
# Para gabaritos, o fim é editorial, não um prazo de recurso.
AVISOS = (
    Aviso("provao", "Aplicação extra da 1ª e da 2ª séries",
          f"Só para convocados, em 9 e 10 de dezembro. Os portões fecham às {EXTRA_PORTOES} (Brasília).",
          "Conferir aplicação extra", f"/provao-2026#{APLICACAO_EXTRA.ancora}",
          datetime(2026, 12, 8, tzinfo=BRASILIA),
          datetime(2026, 12, 10, 7, 45, tzinfo=BRASILIA)),
    Aviso("provao", "Provas e gabaritos de 2026, 1ª e 2ª séries",
          "A Vunesp publicou os cadernos e gabaritos das provas principal e extra. "
          "Confira o código e a versão impressos no seu caderno.",
          "Ver provas e gabaritos na Vunesp", PORTAL,
          datetime(2026, 12, 14, 16, 30, tzinfo=BRASILIA),
          datetime(2027, 1, 7, tzinfo=BRASILIA)),
    Aviso("provao", "Provas e gabaritos de 2026, 3ª série",
          "Prova principal e extra de novembro. Confira o código e a versão do seu caderno.",
          "Ver gabaritos na Vunesp", PORTAL,
          datetime(2026, 12, 7, 20, 15, tzinfo=BRASILIA),
          datetime(2027, 1, 7, tzinfo=BRASILIA)),
    # Resolução CoG 9083/2026, arts. 6º e 7º: a vinculação é ao vestibular, não ao Provão.
    Aviso("enem", "ENEM-USP 2027",
          "Enem 2026. Inscreva-se até 8 de janeiro, ao meio-dia. Sem isenção, pague R$ 50 até 11 de janeiro. "
          "Também se inscreveu no vestibular Fuvest 2027? Mantenha os mesmos cursos e a ordem, "
          "exceto se a Fuvest não chamou você para a 2ª fase ou se esses cursos não têm vagas no ENEM-USP.",
          "Ver inscrição na Fuvest", "https://www.fuvest.br/enem-usp/",
          datetime(2026, 12, 8, 12, tzinfo=BRASILIA),
          datetime(2027, 1, 8, 12, tzinfo=BRASILIA)),
    _UNESP_ENEM,
    # Prazo do Apolo para a edição 26001, turma 1 (a nota do ICMC diverge).
    Aviso("estudo", "Curso gratuito de programação na USP",
          "120 vagas online. Para meninas, mulheres e pessoas não binárias que cursam ou já concluíram "
          "o ensino médio ou a EJA, com prioridade para a 3ª série. É preciso ter computador e celular com "
          "internet. Inscrições até 18 de dezembro, às 23h59 (Brasília).",
          "Inscrever-se no Apolo",
          "https://portalservicos.usp.br/apolo/inscricaoPublicaFormTurmaListar"
          "?codcurceu=550400627&codedicurceu=26001&codund=55&numseqofeedi=1&oriins=W",
          datetime(2026, 12, 10, 7, 45, tzinfo=BRASILIA),
          datetime(2026, 12, 19, tzinfo=BRASILIA)),
)


def avisos_ativos(agora=None):
    agora = datetime.now(BRASILIA) if agora is None else agora
    return tuple(
        _RECURSO_UNESP if aviso is _UNESP_ENEM and _RECURSO_UNESP.visivel(agora) else aviso
        for aviso in AVISOS if aviso.visivel(agora)
    )
