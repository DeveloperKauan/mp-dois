from calendar import Calendar, MONDAY
from dataclasses import dataclass
from datetime import date, datetime
from zoneinfo import ZoneInfo

from flask import render_template

from analises import analises

EDITAL_2026 = ("https://stcdndev.blob.core.windows.net/lib/SEED2602/"
               "Edital-n-10---Provo-Paulista-2026-d8543432b23b459c88a1a77a19a6b83d.pdf")
PORTAL = "https://provaopaulistaseriado.vunesp.com.br/"
AREA_ESTUDANTE = PORTAL + "aluno"
RETIFICACAO_2026 = ("https://stcdndev.blob.core.windows.net/lib/SEED2602/"
                    "SEED2602---RETIFICAO-DO-EDITAL-N-10_2026-de-04-de-agosto-0f622681333c4cacaafe443228b87469.pdf")

MESES = ("janeiro", "fevereiro", "março", "abril", "maio", "junho",
         "julho", "agosto", "setembro", "outubro", "novembro", "dezembro")
SEMANA = (("Seg", "segunda-feira"), ("Ter", "terça-feira"), ("Qua", "quarta-feira"),
          ("Qui", "quinta-feira"), ("Sex", "sexta-feira"), ("Sáb", "sábado"), ("Dom", "domingo"))


def data_curta(data):
    return f"{data.day} {MESES[data.month - 1][:3]} {data.year}"


def data_falada(data):
    return f"{data.day} de {MESES[data.month - 1]} de {data.year}"


@dataclass(frozen=True)
class Evento:
    ancora: str
    inicio: date
    titulo: str
    texto: str
    fim: date | None = None

    @property
    def data_inicial(self):
        return data_curta(self.inicio)

    @property
    def data_final(self):
        return data_curta(self.fim) if self.fim else ""

    @property
    def separador(self):
        return " e " if self.fim and (self.fim - self.inicio).days == 1 else " a "

    def ocorre_em(self, dia):
        return self.inicio <= dia <= (self.fim or self.inicio)


DATAS = (
    Evento("gabarito", date(2026, 12, 7), "Gabarito",
           "Gabarito previsto para 7/12 às 20h, horário de Brasília."),
    Evento("recurso-gabarito", date(2026, 12, 7), "Recurso contra o gabarito",
           "Prazo para contestar o gabarito.", date(2026, 12, 8)),
    Evento("resposta-gabarito", date(2026, 12, 14), "Resultado dos recursos do gabarito",
           "Divulgação da resposta aos recursos contra o gabarito."),
    Evento("resultado-vunesp", date(2027, 1, 7), "Desempenho no Seriado III",
           "Divulgação do desempenho. Consulte seu boletim na área do estudante."),
    Evento("recurso-desempenho", date(2027, 1, 7), "Recurso contra o desempenho do Seriado III",
           "Prazo para contestar o desempenho divulgado.", date(2027, 1, 8)),
    Evento("listas-vunesp", date(2027, 1, 18), "Resultado final e 1ª chamada prevista",
           "Previsão do resultado final do Seriado III e da 1ª chamada para o primeiro semestre."),
    Evento("segunda-chamada", date(2027, 1, 26), "2ª chamada prevista",
           "Previsão da 2ª chamada para o primeiro semestre."),
    Evento("terceira-chamada", date(2027, 2, 2), "3ª chamada prevista",
           "Previsão da 3ª chamada para o primeiro semestre."),
    Evento("lista-de-chamada", date(2027, 2, 10), "Escolha para a lista de chamada",
           "Escolha de uma opção para a lista de chamada, conforme as regras do edital.",
           date(2027, 2, 14)),
)

def proxima_data(hoje=None):
    hoje = hoje if hoje is not None else datetime.now(ZoneInfo("America/Sao_Paulo")).date()
    return next((evento for evento in DATAS if (evento.fim or evento.inicio) >= hoje), None)


SEM_DIA = (
    ("2027-03", "Março de 2027", "Previsão de abertura do portal de escolhas para o segundo semestre."),
    ("2027-04", "Abril de 2027", "Previsão da chamada unificada para o segundo semestre."),
    ("2027-05", "Maio de 2027", "Previsão dos resultados do Seriado I e II."),
    ("2027-06", "Junho de 2027", "Recursos previstos contra o desempenho no Seriado I e II."),
)


def calendario_mensal():
    """Mantém a grade cronológica e marca todos os dias de cada intervalo."""
    grupos = sorted({(e.inicio.year, e.inicio.month) for e in DATAS})
    meses = []
    for ano, mes in grupos:
        grade = []
        for semana in Calendar(firstweekday=MONDAY).monthdayscalendar(ano, mes):
            linha = []
            for numero in semana:
                if not numero:
                    linha.append(None)
                    continue
                dia = date(ano, mes, numero)
                eventos = tuple(e for e in DATAS if e.ocorre_em(dia))
                linha.append({"dia": dia, "eventos": eventos, "falada": data_falada(dia),
                              "intervalo": any(e.fim for e in eventos)})
            grade.append(linha)
        meses.append({
            "id": f"mes-{ano}-{mes:02d}",
            "nome": f"{MESES[mes - 1].capitalize()} de {ano}",
            "curto": f"{MESES[mes - 1][:3].capitalize()}/{str(ano)[-2:]}",
            "grade": grade,
            "eventos": tuple(e for e in DATAS if (e.inicio.year, e.inicio.month) == (ano, mes)),
        })
    return meses


@analises.get("/provao-2026")
def edicao_atual():
    return render_template(
        "edicao_atual.html", meses=calendario_mensal(), semana=SEMANA, sem_dia=SEM_DIA,
        destaques=((DATAS[0], "Gabarito"), (DATAS[3], "Desempenho III"),
                   (DATAS[5], "1ª chamada prevista")), edital=EDITAL_2026,
        portal=PORTAL, retificacao=RETIFICACAO_2026, area=AREA_ESTUDANTE,
    )
