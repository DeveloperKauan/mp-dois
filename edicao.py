from calendar import Calendar, MONDAY
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from flask import Response, render_template, request

from analises import analises
from dados_planejamento import pacote_p2

EDITAL_2026 = ("https://stcdndev.blob.core.windows.net/lib/SEED2602/"
               "Edital-n-10---Provo-Paulista-2026-d8543432b23b459c88a1a77a19a6b83d.pdf")
PORTAL = "https://provaopaulistaseriado.vunesp.com.br/"
AREA_ESTUDANTE = PORTAL + "aluno"
RETIFICACAO_2026 = ("https://stcdndev.blob.core.windows.net/lib/SEED2602/"
                    "SEED2602---RETIFICAO-DO-EDITAL-N-10_2026-de-04-de-agosto-0f622681333c4cacaafe443228b87469.pdf")

BRASILIA = ZoneInfo("America/Sao_Paulo")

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
    fim: date | None
    ingresso: int | None
    semestre: int | None
    horas_recurso: int | None
    url: str
    divulgacao: datetime | None = None
    publicado: bool = False
    prazo_abre: datetime | None = None
    prazo_vence: datetime | None = None
    consulta_ate: date | None = None

    @property
    def horario_divulgacao(self):
        if self.divulgacao is None:
            return ""
        return self.divulgacao.strftime("%Hh%M") if self.divulgacao.minute else self.divulgacao.strftime("%Hh")

    @property
    def data_inicial(self):
        return data_curta(self.inicio)

    @property
    def data_final(self):
        return data_curta(self.fim) if self.fim else ""

    @property
    def separador(self):
        return " e " if self.fim and (self.fim - self.inicio).days == 1 else " a "

    @property
    def ultimo_dia_na_grade(self):
        return self.fim or self.inicio

    def ocorre_em(self, dia):
        return self.inicio <= dia <= self.ultimo_dia_na_grade


TEXTOS = {
    "gabarito": ("Gabarito", "Consulte o gabarito na Vunesp."),
    "recurso-gabarito": ("Recurso contra o gabarito", "Prazo para contestar o gabarito."),
    "resposta-gabarito": ("Resultado dos recursos do gabarito", "Divulgação da resposta aos recursos contra o gabarito."),
    "resultado-vunesp": ("Desempenho no Seriado III", "Consulte seu boletim na área do estudante."),
    "recurso-desempenho": ("Recurso contra o desempenho do Seriado III", "Prazo para contestar o desempenho divulgado."),
    "listas-vunesp": ("Resultado final e 1ª chamada prevista", "Previsão do resultado final do Seriado III e da 1ª chamada para o primeiro semestre."),
    "segunda-chamada": ("2ª chamada prevista", "Previsão da 2ª chamada para o primeiro semestre."),
    "terceira-chamada": ("3ª chamada prevista", "Previsão da 3ª chamada para o primeiro semestre."),
    "lista-de-chamada": ("Escolha para a lista de chamada", "Escolha de uma opção para a lista de chamada, conforme as regras do edital."),
    "escolhas-semestre-2": ("Escolhas", "Previsão de abertura do portal de escolhas para o segundo semestre."),
    "chamada-semestre-2": ("Chamada unificada", "Previsão da chamada unificada para o segundo semestre."),
    "resultado-i-ii": ("Resultado", "Previsão dos resultados do Seriado I e II."),
    "recurso-i-ii": ("Recurso", "Recursos previstos contra o desempenho no Seriado I e II."),
}


@dataclass(frozen=True)
class EventoMensal:
    mes: str
    texto: str
    ingresso: int | None
    semestre: int | None

    @property
    def data_falada(self):
        ano, mes = self.mes.split("-")
        return f"{MESES[int(mes) - 1].capitalize()} de {ano}"


@analises.app_template_global()
def cobertura_vagas_por_grupo():
    return pacote_p2()["catalogo.json"].get("cobertura_vagas_por_grupo")


def agenda_edicao():
    registros = {r["evento_id"]: r for r in pacote_p2()["eventos.json"]["eventos"]
                 if r["edicao_prova"] == 2026}
    datas, mensais = [], []
    prazos = {r["prazo_relativo"]["evento"]: r["prazo_relativo"] for r in registros.values()
              if "prazo_relativo" in r}
    for chave, r in registros.items():
        titulo, texto = TEXTOS[chave]
        if r["precisao_inicio"] == "mes":
            mensais.append(EventoMensal(r["inicio"], texto, r["ano_ingresso"], r["semestre"]))
            continue
        inicio = date.fromisoformat(r["inicio"][:10])
        divulgacao = None
        publicado = bool(r.get("publicacao_efetiva"))
        if r["precisao_inicio"] == "hora":
            momento = datetime.fromisoformat(r.get("publicacao_efetiva") or r["inicio"])
            if momento.utcoffset() is None:
                raise ValueError("O horário de divulgação precisa indicar o fuso.")
            horario = divulgacao = momento.astimezone(ZoneInfo(r["fuso"]))
            inicio = horario.date()
            hora = horario.strftime("%Hh%M") if horario.minute else horario.strftime("%Hh")
            situacao = "publicado em" if publicado else "previsto para"
            texto = f"{titulo} {situacao} {inicio.day}/{inicio.month} às {hora}, horário de Brasília."
        fim = date.fromisoformat(r["fim"]) if r["fim"] else None
        prazo = r.get("prazo_relativo")
        abre = vence = consulta_ate = None
        if prazo:
            base = registros[prazo["evento"]]
            publicacao = base.get("publicacao_efetiva")
            if publicacao:
                momento = datetime.fromisoformat(publicacao)
                if momento.utcoffset() is None:
                    raise ValueError("A publicação efetiva precisa indicar o fuso.")
                horario = momento.astimezone(ZoneInfo(base["fuso"]))
                inicio = horario.date()
                abre = horario
                vence = abre + timedelta(hours=prazo["horas"])
                fim = vence.date()
                texto = f"Prazo até {vence:%d/%m às %Hh%M}, horário de Brasília."
            else:
                # Mantém a consulta no resumo nos dias previstos, sem transformar
                # esse intervalo editorial em prazo ou horário de encerramento.
                previsto = datetime.fromisoformat(base["inicio"]).astimezone(ZoneInfo(base["fuso"]))
                consulta_ate = (previsto + timedelta(hours=prazo["horas"])).date()
                texto = "Confirme o prazo na Vunesp."
        orientacao = prazo or prazos.get(chave)
        datas.append(Evento(chave, inicio, titulo, texto, fim,
                            r["ano_ingresso"], r["semestre"],
                            orientacao["horas"] if orientacao else None, r["url"], divulgacao, publicado, abre, vence, consulta_ate))
    return sorted(datas, key=lambda e: (e.inicio, e.ancora.startswith("recurso-"), e.ancora)), sorted(mensais, key=lambda e: e.mes)


def eventos_ingresso(ingresso, semestre, hoje=None):
    """A mesma agenda atual para a ficha e para o acompanhamento."""
    hoje = hoje if hoje is not None else datetime.now(ZoneInfo("America/Sao_Paulo")).date()
    datas, mensais = agenda_edicao()
    comum = {"resultado-vunesp", "recurso-desempenho"}
    proximos = [
        evento for evento in datas if evento.ultimo_dia_na_grade >= hoje and evento.ingresso == ingresso
        and (evento.semestre == semestre or (ingresso == 2027 and evento.ancora in comum))
    ]
    proximos.sort(key=lambda evento: (evento.inicio, evento.ancora != "resultado-vunesp"))
    return proximos, [evento for evento in mensais if (evento.ingresso, evento.semestre) == (ingresso, semestre)
                      and evento.mes >= hoje.strftime("%Y-%m")]


def relogio_brasilia():
    return datetime.now(BRASILIA)


def proxima_data(agora=None, *, datas=None):
    """Prioriza um recurso em curso sem remover seu evento da grade histórica."""
    agora = relogio_brasilia() if agora is None else agora
    agora = (agora.astimezone(BRASILIA) if isinstance(agora, datetime)
             else datetime.combine(agora, datetime.min.time(), tzinfo=BRASILIA))
    hoje = agora.date()
    if datas is None:
        datas, _ = agenda_edicao()
    for evento in datas:
        if evento.prazo_vence and evento.prazo_abre <= agora < evento.prazo_vence:
            return evento
    for evento in datas:
        if evento.prazo_vence:
            # A abertura confirmada é coberta pelo cartão do gabarito até a hora.
            continue
        if evento.consulta_ate and evento.inicio < hoje <= evento.consulta_ate:
            return evento
        if evento.ultimo_dia_na_grade >= hoje:
            return evento
    return None


# Aviso editorial restrito à grade. A agenda P2 alimenta também o ingresso e a home.
EXTRA_PORTOES = "7h45"
EXTRA_INICIO = "8h"
EXTRA_QUEM = ("Atende a convocados por feriado municipal, a estudantes convocados da Fundação CASA "
              "e a casos de problema logístico reconhecidos pela organização.")
EXTRA_AVISO = "Faltar à aplicação principal, por si só, não dá direito à reposição."


APLICACAO_EXTRA = Evento(
    ancora="aplicacao-extra", inicio=date(2026, 12, 9), fim=date(2026, 12, 10),
    titulo="Aplicação extra · convocados da 1ª e 2ª séries",
    texto=f"Portões: {EXTRA_PORTOES}. Prova: {EXTRA_INICIO} (Brasília). {EXTRA_QUEM} {EXTRA_AVISO}",
    ingresso=None, semestre=None, horas_recurso=None,
    url="https://stcdndev.blob.core.windows.net/lib/SEED2602/Resoluo-Seduc-n-58-de-27-de-Maio-de-2026-d434a9b03d9c44f694635a8979286a2d.pdf#page=21",
)


def calendario_mensal(datas=None):
    """Mantém a grade cronológica e marca todos os dias de cada intervalo."""
    if datas is None:
        datas, _ = agenda_edicao()
    datas = sorted([*datas, APLICACAO_EXTRA], key=lambda evento: evento.inicio)
    grupos = set()
    for evento in datas:
        mes = evento.inicio.replace(day=1)
        while mes <= evento.ultimo_dia_na_grade:
            grupos.add((mes.year, mes.month))
            mes = (mes + timedelta(days=32)).replace(day=1)
    meses = []
    for ano, mes in sorted(grupos):
        grade = []
        for semana in Calendar(firstweekday=MONDAY).monthdayscalendar(ano, mes):
            linha = []
            for numero in semana:
                if not numero:
                    linha.append(None)
                    continue
                dia = date(ano, mes, numero)
                eventos = tuple(e for e in datas if e.ocorre_em(dia))
                linha.append({"dia": dia, "eventos": eventos, "falada": data_falada(dia),
                              "intervalo": any(e.ultimo_dia_na_grade > e.inicio for e in eventos)})
            grade.append(linha)
        simultaneos = {}
        for semana in grade:
            for celula in semana:
                if celula and len(celula["eventos"]) > 1 and APLICACAO_EXTRA in celula["eventos"]:
                    primeiro, *outros = celula["eventos"]
                    simultaneos.setdefault(primeiro.ancora, {}).update((e.ancora, e) for e in outros)
        meses.append({
            "simultaneos": simultaneos,
            "id": f"mes-{ano}-{mes:02d}",
            "nome": f"{MESES[mes - 1].capitalize()} de {ano}",
            "curto": f"{MESES[mes - 1][:3].capitalize()}/{str(ano)[-2:]}",
            "grade": grade,
            "eventos": tuple(e for e in datas if (e.inicio.year, e.inicio.month) == (ano, mes)),
        })
    return meses


@analises.get("/provao-2026")
def edicao_atual():
    from metricas_produto import registrar

    if request.method == "GET":
        arquivo = request.args.get("baixar") in {"ingresso.ics", "aplicacao-extra.ics"}
        registrar("agenda_consultada", "arquivo" if arquivo else "pagina")
    if request.args.get("baixar") == "ingresso.ics":
        return calendario_ingresso(agenda_edicao()[0])
    if request.args.get("baixar") == "aplicacao-extra.ics":
        # Evento de dia inteiro: o edital informa a hora inicial, não a hora de término.
        extra = APLICACAO_EXTRA
        linhas = [
            "BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Meu Provao//Calendario//PT-BR",
            "CALSCALE:GREGORIAN", "BEGIN:VEVENT",
            "UID:provao-2026-aplicacao-extra@mp-dois.onrender.com",
            "DTSTAMP:20261130T000000Z",  # revisão editorial das datas no site
            f"DTSTART;VALUE=DATE:{extra.inicio:%Y%m%d}",
            f"DTEND;VALUE=DATE:{extra.ultimo_dia_na_grade + timedelta(days=1):%Y%m%d}",
            "SUMMARY:Provão Paulista: aplicação extra (somente convocados)",
            f"DESCRIPTION:Nos dois dias: portões {EXTRA_PORTOES} e prova {EXTRA_INICIO} (Brasília).",
            "END:VEVENT", "END:VCALENDAR",
        ]
        return Response("\r\n".join(linhas) + "\r\n", content_type="text/calendar; charset=utf-8",
                        headers={"Content-Disposition": 'attachment; filename="provao-aplicacao-extra.ics"',
                                 "X-Robots-Tag": "noindex"})
    datas, mensais = agenda_edicao()
    rotulos = {"gabarito": "Gabarito", "resultado-vunesp": "Desempenho III", "listas-vunesp": "1ª chamada prevista"}
    return render_template(
        "edicao_atual.html", meses=calendario_mensal(datas), semana=SEMANA, sem_dia=mensais,
        proximo=proxima_data(datas=datas), destaques=[(e, rotulos[e.ancora]) for e in datas if e.ancora in rotulos], edital=EDITAL_2026,
        portal=PORTAL, retificacao=RETIFICACAO_2026, area=AREA_ESTUDANTE,
        extra_portoes=EXTRA_PORTOES, extra_inicio=EXTRA_INICIO, extra_quem=EXTRA_QUEM, extra_aviso=EXTRA_AVISO,
    )


def _dobrar(linha):
    """Limite de 75 octetos do iCalendar, sem partir um caractere UTF-8."""
    partes, trecho, tamanho = [], "", 0
    for letra in linha:
        n = len(letra.encode("utf-8"))
        if tamanho + n > 75:
            partes.append(trecho)
            trecho, tamanho = " ", 1
        trecho += letra
        tamanho += n
    return "\r\n".join([*partes, trecho])


def _texto_ics(texto):
    return (texto.replace("\\", "\\\\").replace(",", "\\,").replace(";", "\\;")
            .replace("\r", "").replace("\n", "\\n"))


def calendario_ingresso(datas):
    # Só exportar os dias definidos do ciclo de ingresso. O evento de recurso
    # relativo à divulgação não tem início fixo e não vira lembrete inventado.
    linhas = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Meu Provao//Ingresso//PT-BR",
              "CALSCALE:GREGORIAN", "X-WR-CALNAME:Provão Paulista 2026 - Ingresso"]
    for e in datas:
        if e.ingresso != 2027 or e.horas_recurso:
            continue
        aviso = e.texto + " Datas previstas. Confirme na Vunesp antes de agir."
        linhas.extend([
            "BEGIN:VEVENT", f"UID:provao-2026-{e.ancora}@mp-dois.onrender.com",
            "DTSTAMP:20261212T030000Z", "STATUS:TENTATIVE", "TRANSP:TRANSPARENT",
            f"DTSTART;VALUE=DATE:{e.inicio:%Y%m%d}",
            f"DTEND;VALUE=DATE:{e.ultimo_dia_na_grade + timedelta(days=1):%Y%m%d}",
            "SUMMARY:Provão Paulista · " + _texto_ics(e.titulo),
            "DESCRIPTION:" + _texto_ics(aviso), "URL:" + PORTAL, "END:VEVENT",
        ])
    linhas.append("END:VCALENDAR")
    return Response("\r\n".join(map(_dobrar, linhas)) + "\r\n",
                    content_type="text/calendar; charset=utf-8",
                    headers={"Content-Disposition": 'attachment; filename="provao-ingresso-2027.ics"',
                             "X-Robots-Tag": "noindex"})
