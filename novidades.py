"""Notícias dos vestibulares paulistas.

O texto fica em conteudo/novidades.json e o passo a passo para atualizar, em conteudo/LEIA-ME.md.
Aqui só entram a leitura, a conferência e as contas de data. Rode `python novidades.py` para conferir o arquivo.
"""
import json
import logging
import re
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlsplit

from tempo import BRASILIA, MESES, SEMANA

ARQUIVO = Path(__file__).with_name("conteudo") / "novidades.json"
VESTIBULARES = {"provao": "Provão Paulista", "usp": "USP e Fuvest", "unicamp": "Unicamp", "unesp": "Unesp",
                "fatec": "Fatec", "enem": "Enem e Sisu", "outros": "Outros vestibulares"}
CURTOS = VESTIBULARES | {"provao": "Provão", "usp": "USP", "enem": "Enem", "outros": "Outros"}
# Quem lê decide matrícula por essas datas: só entra notícia com link de quem organiza a seleção.
OFICIAIS = ("gov.br", "vunesp.com.br", "usp.br", "fuvest.br", "unesp.br", "unicamp.br", "univesp.br", "ufscar.br",
            "unifesp.br", "ufabc.edu.br", "ifsp.edu.br", "ebc.com.br", "stcdndev.blob.core.windows.net")
OBRIGATORIOS = {"id", "data", "sobre", "titulo", "resumo", "fonte", "link"}
OPCIONAIS = {"prazo", "datas", "no_site", "sai_em"}


def ler_momento(texto):
    """'2027-01-08' vale o dia todo; '2027-01-08 12:00' tem hora marcada, no horário de Brasília."""
    if not isinstance(texto, str) or not re.fullmatch(r"\d{4}-\d\d-\d\d( \d\d:\d\d)?", texto):
        raise ValueError(f"data {texto!r} fora do formato AAAA-MM-DD ou AAAA-MM-DD HH:MM")
    try:
        momento = datetime.fromisoformat(texto)
    except ValueError:
        raise ValueError(f"data {texto!r} não existe no calendário") from None
    return momento.date(), (momento.time() if len(texto) == 16 else None)


def dia_falado(dia, hoje=None):
    """'8 de janeiro', com o ano só quando ele pode confundir."""
    texto = f"{'1º' if dia.day == 1 else dia.day} de {MESES[dia.month - 1]}"
    return texto if hoje is None or abs((dia - hoje).days) < 300 else f"{texto} de {dia.year}"


def hora_falada(hora):
    if hora is None:
        return ""
    if hora == time(12):
        return "ao meio-dia"
    return f"{'à' if hora.hour == 1 else 'às'} {hora.hour}h" + (f"{hora.minute:02d}" if hora.minute else "")


@dataclass(frozen=True)
class Marco:
    """Um dia que importa: uma lista, um resultado ou um período de inscrição."""
    dia: date
    hora: time | None
    ate: date | None
    o_que: str
    sobre: str
    link: str
    ultimo_dia: bool = False

    @property
    def vestibular(self):
        return CURTOS[self.sobre]

    @property
    def quando(self):
        return ", ".join(p for p in (f"até {dia_falado(self.ate)}" if self.ate else "", hora_falada(self.hora)) if p)


@dataclass(frozen=True)
class Novidade:
    id: str
    data: date
    sobre: str
    titulo: str
    resumo: str
    fonte: str
    link: str
    prazo_dia: date | None = None
    prazo_hora: time | None = None
    prazo_para: str = ""
    datas: tuple = ()
    site_texto: str = ""
    site_link: str = ""
    sai_em: date | None = None

    @property
    def vestibular(self):
        return VESTIBULARES[self.sobre]

    @property
    def mes(self):
        return MESES[self.data.month - 1][:3]

    @property
    def vence(self):
        """O primeiro instante em que já não dá mais tempo."""
        if self.prazo_dia is None:
            return None
        if self.prazo_hora:
            return datetime.combine(self.prazo_dia, self.prazo_hora, BRASILIA)
        return datetime.combine(self.prazo_dia + timedelta(days=1), time(), BRASILIA)

    @property
    def prazo_falado(self):
        return ", ".join(p for p in (dia_falado(self.prazo_dia), hora_falada(self.prazo_hora)) if p)

    def no_ar(self, agora):
        return self.data <= agora.date() and (self.sai_em is None or agora.date() < self.sai_em)

    def aberta(self, agora):
        return self.vence is not None and agora < self.vence

    def faltam(self, agora):
        return (self.prazo_dia - agora.date()).days


def _oficial(link):
    u = urlsplit(link)
    return u.scheme == "https" and not u.username and any(
        u.hostname == d or (u.hostname or "").endswith("." + d) for d in OFICIAIS)


def _montar(item):
    """Devolve a novidade pronta ou explica, em português, o que precisa mudar no arquivo."""
    if not isinstance(item, dict):
        raise ValueError("cada notícia precisa ficar entre chaves { }")
    if falta := sorted(OBRIGATORIOS - item.keys()):
        raise ValueError("falta preencher " + ", ".join(falta))
    if sobra := sorted(item.keys() - OBRIGATORIOS - OPCIONAIS):
        raise ValueError("campo que não existe: " + ", ".join(sobra))
    for campo in OBRIGATORIOS:
        if not isinstance(item[campo], str) or not item[campo].strip():
            raise ValueError(f"{campo} precisa ser um texto")
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", item["id"]) or len(item["id"]) > 60:
        raise ValueError("id só pode ter letras minúsculas sem acento, números e hífen")
    if item["sobre"] not in VESTIBULARES:
        raise ValueError("sobre precisa ser um destes: " + ", ".join(VESTIBULARES))
    for campo, limite in (("titulo", 80), ("resumo", 420), ("fonte", 40)):
        if len(item[campo]) > limite:
            raise ValueError(f"{campo} tem {len(item[campo])} letras e o limite é {limite}")
        if achou := re.search(r" [—–·] |→|https?:|<", item[campo]):
            raise ValueError(f"{campo} tem {achou.group().strip()!r}: use só frases, com vírgula ou ponto")
    if item["titulo"].endswith("."):
        raise ValueError("titulo não leva ponto final")
    if not _oficial(item["link"]):
        raise ValueError("link precisa ser https e de um site oficial (lista em novidades.py)")
    data, hora = ler_momento(item["data"])
    if hora:
        raise ValueError("data não leva hora")
    extra = {}
    if prazo := item.get("prazo"):
        if not isinstance(prazo, dict) or prazo.keys() != {"ate", "para"} or not str(prazo["para"]).strip():
            raise ValueError('prazo precisa de "ate" e "para"')
        dia, hora = ler_momento(prazo["ate"])
        if dia < data:
            raise ValueError("prazo termina antes da data da notícia")
        extra.update(prazo_dia=dia, prazo_hora=hora, prazo_para=prazo["para"])
    marcos = []
    for marco in item.get("datas", ()):
        if not isinstance(marco, dict) or not {"dia", "o_que"} <= marco.keys() <= {"dia", "ate", "o_que"}:
            raise ValueError('cada item de datas precisa de "dia" e "o_que", e pode ter "ate"')
        if not 1 <= len(marco["o_que"]) <= 50:
            raise ValueError("o_que precisa ter até 50 letras")
        dia, hora = ler_momento(marco["dia"])
        ate = ler_momento(marco["ate"])[0] if "ate" in marco else None
        if ate and ate <= dia:
            raise ValueError("ate precisa ser depois de dia")
        marcos.append(Marco(dia, hora, ate, marco["o_que"], item["sobre"], f"#{item['id']}"))
    if no_site := item.get("no_site"):
        if not isinstance(no_site, dict) or no_site.keys() != {"texto", "link"} or not re.match(r"/(?!/)", str(no_site["link"])):
            raise ValueError('no_site precisa de "texto" e de "link" começando com /')
        extra.update(site_texto=no_site["texto"], site_link=no_site["link"])
    if "sai_em" in item:
        extra["sai_em"] = ler_momento(item["sai_em"])[0]
    return Novidade(id=item["id"], data=data, datas=tuple(marcos),
                    **{c: item[c].strip() for c in ("sobre", "titulo", "resumo", "fonte", "link")}, **extra)


def conferir(itens):
    """Separa o que pode ir para o site do que precisa de conserto. Um erro nunca derruba as outras notícias."""
    certas, problemas = [], []
    for n, item in enumerate(itens if isinstance(itens, list) else [itens], 1):
        nome = item.get("id") if isinstance(item, dict) else None
        try:
            novidade = _montar(item)
            if any(novidade.id == outra.id for outra in certas):
                raise ValueError("já existe outra notícia com este id")
            certas.append(novidade)
        except (ValueError, TypeError, AttributeError) as erro:
            problemas.append(f"Notícia {n} ({nome or 'sem id'}): {erro}.")
    return tuple(certas), problemas


@lru_cache(maxsize=1)
def todas():
    try:
        certas, problemas = conferir(json.loads(ARQUIVO.read_text(encoding="utf-8")))
    except (OSError, ValueError) as erro:
        certas, problemas = (), [f"{ARQUIVO.name}: {erro}"]
    for problema in problemas:
        logging.getLogger(__name__).error("evento=novidade_ignorada %s", problema)
    return certas


def _agora():
    import edicao

    return edicao.relogio_brasilia()


def visiveis(agora=None):
    """Da mais nova para a mais antiga. Notícia com data no futuro espera o dia dela."""
    agora = agora or _agora()
    return sorted((n for n in todas() if n.no_ar(agora)), key=lambda n: n.data, reverse=True)


def abertas(agora=None):
    """O que ainda dá para fazer, do prazo mais curto para o mais longo. O Provão vem antes no empate."""
    agora = agora or _agora()
    return sorted((n for n in visiveis(agora) if n.aberta(agora)), key=lambda n: (n.vence, n.sobre != "provao"))


def principais(agora=None, limite=4):
    """Para as outras telas: uma do Provão na frente, depois os prazos abertos e o que saiu por último."""
    agora = agora or _agora()
    prazos = abertas(agora)
    lista = [n for n in visiveis(agora) if n.vence is None or n in prazos]
    provao = [n for n in prazos if n.sobre == "provao"] or [n for n in lista if n.sobre == "provao"][:1]
    return list(dict.fromkeys([*provao, *prazos, *lista]))[:limite]


def manchete(agora=None):
    """A notícia do jornal: a mais nova do Provão nas últimas duas semanas ou, sem ela, a mais nova de todas."""
    agora = agora or _agora()
    lista = [n for n in visiveis(agora) if n.vence is None or n.aberta(agora)]
    return next((n for n in lista if n.sobre == "provao" and (agora.date() - n.data).days < 15), None) or next(iter(lista), None)


def pela_frente(agora=None):
    """Os próximos dias que importam, juntando o calendário do Provão com o das outras seleções."""
    import edicao

    agora = agora or _agora()
    hoje = agora.date()
    marcos = [Marco(e.inicio, None, e.fim, e.ancora, "provao", f"/agenda#{e.ancora}")
              for e in edicao.agenda_edicao()[0] if e.ingresso == 2027]
    for n in visiveis(agora):
        marcos.extend(n.datas)
        if n.aberta(agora) and n.sobre != "provao":
            marcos.append(Marco(n.prazo_dia, n.prazo_hora, None, n.prazo_para, n.sobre, f"#{n.id}", True))
    dias = {}
    for m in marcos:
        if (m.ate or m.dia) >= hoje:
            dias.setdefault(max(m.dia, hoje), []).append(m)
    return [{"dia": dia, "semana": SEMANA[dia.weekday()][1], "mes": MESES[dia.month - 1], "faltam": (dia - hoje).days,
             "marcos": sorted(dias[dia], key=lambda m: (m.sobre != "provao", m.ultimo_dia, m.hora or time()))}
            for dia in sorted(dias)]


def configurar(app):
    from flask import render_template, request

    import edicao

    @app.context_processor
    def ultima_novidade():
        """O menu usa o código da notícia mais nova para saber se a pessoa já viu."""
        novas = visiveis()
        return {"ultima_novidade": novas[0].id if novas else ""}

    @app.get("/novidades")
    def novidades():
        agora = edicao.relogio_brasilia()
        lista = visiveis(agora)
        filtro = request.args.get("vestibular", "")
        filtro = filtro if filtro in VESTIBULARES else ""
        capa, evento, hoje = manchete(agora), edicao.proxima_data(), agora.date()
        return render_template("novidades.html", agora=agora, hoje=hoje, capa=capa, lista=lista, filtro=filtro,
                               abertas=abertas(agora), dias=pela_frente(agora), evento=evento,
                               dias_para=max(0, (evento.inicio - hoje).days) if evento else None,
                               vestibulares=[(v, nome) for v, nome in VESTIBULARES.items() if any(n.sobre == v for n in lista)],
                               dia_falado=dia_falado)


if __name__ == "__main__":
    import sys

    try:
        certas, problemas = conferir(json.loads(ARQUIVO.read_text(encoding="utf-8")))
    except ValueError as erro:
        sys.exit(f"O arquivo não abre como JSON. Confira vírgulas e aspas: {erro}")
    if problemas:
        sys.exit("\n".join(problemas))
    print(f"{len(certas)} notícias certas.")
