"""Retrato editorial B07. O catálogo não faz requisições em tempo de execução.

`endereco` é o destino conferido/candidato; para CTA use `destino_publico`
ou `acao_disponivel`. Uma checagem de convite não promete acesso nem resposta.
Linktree é fonte de proveniência, não substitui os destinos de cada tarefa.
"""
from dataclasses import dataclass
from types import MappingProxyType


DIRETORIO_EQUIPE = "https://linktr.ee/contatomeuprovao"
RETRATO_EDITORIAL = "2026-12-01"
ESTADOS_ACIONAVEIS = frozenset({"disponivel", "convite"})
ESTADOS = ESTADOS_ACIONAVEIS | {
    "em_desenvolvimento", "indisponivel", "vigencia_nao_confirmada", "acesso_nao_confirmado",
}


@dataclass(frozen=True)
class RecursoEditorial:
    id: str
    titulo: str
    tipo: str
    finalidade: str
    observacao: str
    acao: str
    endereco: str | None
    fallback_id: str | None
    estado: str = "disponivel"
    responsavel: str = "Equipe Meu Provão"
    fonte: str = DIRETORIO_EQUIPE
    verificado_em: str = RETRATO_EDITORIAL
    periodo: str | None = None
    autoria: tuple[str, ...] = ()
    disciplina: str | None = None
    edicoes_por_serie: tuple[tuple[int, tuple[int, ...]], ...] = ()

    @property
    def destino_publico(self):
        """Não expõe URL de formulário bloqueado, vencido ou não comprovado."""
        return self.endereco if self.estado in ESTADOS_ACIONAVEIS else None


def _doc(id_google):
    # Nunca armazenar URLs temporárias de redirecionamento de exportação.
    return f"https://docs.google.com/document/d/{id_google}/edit"


def _tema(slug, nome, id_google, autoria, anos, observacao):
    return RecursoEditorial(
        f"temas-{slug}", f"Temas de {nome}", "temas",
        f"Revisar {nome} com exemplos de questões anteriores.", observacao,
        "Abrir temas no Google Docs", _doc(id_google), "provas",
        periodo="Provas de 2023 a 2025", autoria=(autoria,),
        disciplina=slug, edicoes_por_serie=tuple(enumerate(anos, start=1)),
    )


def _checklist(mes, titulo, id_google, autoria):
    return RecursoEditorial(
        f"checklist-{mes}-2026", titulo, "checklist",
        "Organizar assuntos e exercícios para praticar.",
        "Planejamento de 2026. Para marcar progresso, faça uma cópia do documento.",
        "Abrir checklist no Google Docs", _doc(id_google), "provas",
        periodo=f"2026-{mes}", autoria=autoria,
    )


_ANALISE_NAO_OFICIAL = (
    "Leitura da equipe de provas anteriores. Não é previsão da próxima prova."
)
_TODAS_EDICOES = (2023, 2024, 2025)
_TRIO = ("Nicolly Terribile", "Marcela Pereira", "Fabrício Rial")
_NICOLLY_MARCELA = _TRIO[:2]
_MARCELA_FABRICIO = _TRIO[1:]

_ITENS = (
    RecursoEditorial(
        "provas", "Praticar com provas anteriores", "apoio-local",
        "Treinar com cadernos e gabaritos por série.", "Exercícios no seu ritmo.",
        "Ver provas e gabaritos", "/estudar/provas", None,
        fonte="/estudar/provas", periodo="Provas de 2025",
    ),
    RecursoEditorial(
        "sobre", "Falar com a equipe", "apoio-local",
        "Encontrar os canais do Meu Provão.", "A disponibilidade depende do canal.",
        "Ver equipe e canais", "/sobre#colaborar", None, fonte="/sobre#colaborar",
    ),
    RecursoEditorial(
        "calendario", "Calendário do Provão", "apoio-local",
        "Conferir as datas e abrir a fonte oficial.",
        "Datas previstas podem mudar. Confira a publicação da banca.",
        "Ver calendário", "/provao-2026", None, fonte="/provao-2026",
        periodo="Prova de 2026, ingresso de 2027",
    ),
    RecursoEditorial(
        "duvida", "Formulário de dúvidas", "monitoria",
        "Pedir orientação de estudo sem entrar no grupo.",
        "O formulário de dúvidas não está disponível sem login. Use o grupo para orientação de estudo.",
        "Abrir formulário de dúvidas", None, "whatsapp", estado="indisponivel",
    ),
    RecursoEditorial(
        "whatsapp", "Chat Geral do Meu Provão", "comunidade",
        "Conversar com quem estuda para o Provão e ver avisos do projeto.",
        "O convite pede WhatsApp. Respostas dependem da disponibilidade da equipe.",
        "Entrar no grupo do WhatsApp", "https://chat.whatsapp.com/DKwd9hgYNHGKSSyKP9tJhS", "discord",
        estado="convite", periodo="Convite rotulado 2026",
    ),
    RecursoEditorial(
        "discord", "Servidor Meu Provão no Discord", "comunidade",
        "Participar da conversa da comunidade em outro canal.",
        "O convite é do servidor Meu Provão; participar pode exigir conta.",
        "Abrir convite do Discord", "https://discord.gg/NFmkM5kNPX", "sobre", estado="convite",
    ),
    RecursoEditorial(
        "instagram", "Meu Provão no Instagram", "comunidade",
        "Ver publicações do projeto. Não é canal da banca.",
        "O perfil é público; mensagens podem pedir login.",
        "Abrir Instagram do projeto", "https://www.instagram.com/meuprovao/", "sobre",
    ),
    RecursoEditorial(
        "tiktok", "Meu Provão no TikTok", "comunidade",
        "Ver as publicações no TikTok indicado pela equipe.",
        "O perfil consta no diretório, mas o conteúdo não pôde ser conferido sem conta.",
        "Abrir TikTok do projeto", "https://www.tiktok.com/@meuprovao", "instagram",
        estado="acesso_nao_confirmado",
    ),
    RecursoEditorial(
        "x", "Meu Provão no X", "comunidade",
        "Ver as publicações no perfil indicado pela equipe.",
        "O perfil consta no diretório, mas a leitura sem conta não foi confirmada.",
        "Abrir perfil do projeto no X", "https://x.com/meuprovao", "instagram",
        estado="acesso_nao_confirmado",
    ),
    RecursoEditorial(
        "threads", "Meu Provão no Threads", "comunidade",
        "Ver publicações e atualizações do projeto.",
        "O perfil é público; interagir pode pedir login.",
        "Abrir Threads do projeto", "https://www.threads.com/@meuprovao/", "instagram",
    ),
    RecursoEditorial(
        "voluntariado", "Voluntariado Meu Provão", "colaboracao",
        "Manifestar interesse em colaborar com o projeto.",
        "O formulário disponível é de 2026. O próximo período não foi confirmado.",
        "Abrir inscrição de voluntariado", None, "instagram",
        estado="vigencia_nao_confirmada", periodo="Edição de 2026",
    ),
    RecursoEditorial(
        "banca", "Portal oficial do Provão Paulista", "banca",
        "Conferir nota, chamada, matrícula e avisos oficiais.",
        "O portal é público. A Área do Estudante pode exigir identificação.",
        "Abrir portal oficial", "https://provaopaulistaseriado.vunesp.com.br/", "calendario",
        responsavel="Vunesp e Secretaria da Educação de São Paulo",
        fonte="https://provaopaulistaseriado.vunesp.com.br/",
    ),
    RecursoEditorial(
        "checklist-geral-2026", "Checklist em desenvolvimento", "checklist",
        "Conhecer o roteiro de estudos que a equipe ainda está montando.",
        "A versão geral de 2026 está em desenvolvimento. Use um checklist mensal ou as provas.",
        "Abrir checklist em desenvolvimento", _doc("1jYkXXlT2DIYmNQdDIPHw9KgWAes-Ry9iaZKmenySIsA"),
        "checklist-10-2026", estado="em_desenvolvimento", periodo="2026", autoria=_TRIO,
    ),
    _checklist("03", "Checklist de março", "18dEjcFA6CXMnJ_isXeHnIIwhAGX11b5Egz_nhmUfUjA", _NICOLLY_MARCELA),
    _checklist("04", "Checklist de abril", "1-BPKDhirwkhNsiZo0CXxwrM1K4Q6q7g7zaFPNzVvxMU", _NICOLLY_MARCELA),
    _checklist("05", "Checklist de maio", "1SBmunPlrasB3TJwgw-n27Z67tZU0DqC5EHlZi2JZeGs", _NICOLLY_MARCELA),
    _checklist("06", "Checklist de junho", "1mWPp8gWyYlg199Dj0Hk76Cz-69l7snPYii6Q3pXd3c4", _NICOLLY_MARCELA),
    _checklist("07", "Checklist de julho", "14WVtUd-8hvz1get7rmnysXiV4w5Gyra76LvFLHgT3xI", _TRIO),
    _checklist("08", "Checklist de agosto", "1KBQqsR_3giskrAdEMYEP0YCepBBbxQ2mbyky_ZEKZ9U", _TRIO),
    _checklist("09", "Checklist de setembro", "1SYvDmWGQGTdEo6fHLqKIItNTCjaCGZv-Xa8bkOTbNCc", _MARCELA_FABRICIO),
    _checklist("10", "Checklist de outubro: revisão", "1LpOofy3HEaTQfUPuzjWpBbSXB3GZvPag9daraSmwaak", _MARCELA_FABRICIO),
    _tema("fisica", "Física", "1C7fow5RZniRmYtUlvwNO4YnuxR_YwKHCQAVyLsHE4Rw",
          "@henridahora (IF-USP)", (_TODAS_EDICOES,) * 3, _ANALISE_NAO_OFICIAL),
    _tema("filosofia", "Filosofia", "1rDS2GGEiZGxPNuHMA-O8lsH_swbgGTtp6GlzIQeoUmQ",
          "Fabrício Rial", (_TODAS_EDICOES, (2023,), _TODAS_EDICOES),
          "No material, a 2ª série só tem exemplos de 2023. " + _ANALISE_NAO_OFICIAL),
    _tema("sociologia", "Sociologia", "1O77TOFJM4CNPrKS-UTC4qMxTGV4l_A_ZeTpGEH5PMr0",
          "Fabrício Rial", ((2023,), _TODAS_EDICOES, _TODAS_EDICOES),
          "No material, a 1ª série só tem exemplos de 2023. " + _ANALISE_NAO_OFICIAL),
    _tema("matematica", "Matemática", "1OgQ-hD028G2phdldwC3ZUpZFn3mm00jYnZkOkHek3iI",
          "Lorranny Cristiny", (_TODAS_EDICOES,) * 3, _ANALISE_NAO_OFICIAL),
)
CADASTRO_EDITORIAL = MappingProxyType({item.id: item for item in _ITENS})


def listar_recursos(tipo, *, disciplina=None, serie=None, edicao=None, apenas_acionaveis=True):
    """Filtra materiais pelas provas listadas na fonte, não pelo edital atual.

    Sem edição, mostra a cobertura histórica da série. Um filtro de série ou
    edição é estrito: não atribui cobertura por suposição aos itens gerais.
    """
    return tuple(
        recurso for recurso in _ITENS
        if recurso.tipo == tipo
        and (not apenas_acionaveis or recurso.destino_publico)
        and (disciplina is None or disciplina == recurso.disciplina)
        and ((serie is None and edicao is None) or any(
            (serie is None or serie == numero) and (edicao is None or edicao in edicoes)
            for numero, edicoes in recurso.edicoes_por_serie
        ))
    )


def acao_disponivel(id_recurso, *, indisponiveis=()):
    """Escolhe CTA com fallback, sem rede. O item pedido retém a observação.

    `indisponiveis` permite marcar um destino revogado por teste ou decisão
    editorial sem bloquear os demais. A aplicação não monitora convites ao vivo.
    """
    indisponiveis = frozenset(indisponiveis)
    visitados = set()
    while id_recurso in CADASTRO_EDITORIAL and id_recurso not in visitados:
        visitados.add(id_recurso)
        recurso = CADASTRO_EDITORIAL[id_recurso]
        if recurso.destino_publico and recurso.id not in indisponiveis:
            return recurso
        id_recurso = recurso.fallback_id
    return None
