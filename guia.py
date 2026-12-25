"""Início, cursos salvos, agenda e fontes. Só dados de cursos e agregados saem do servidor."""
from datetime import date
from functools import lru_cache

from flask import make_response, redirect, render_template, request, url_for

import edicao
from analises import SED, provas_comparadas
from dados_planejamento import pacote_p2
from metricas_produto import registrar
from nota import areas_curso
from ofertas import catalogo, texto_busca_oferta
from prepara_site import configurar as configurar_prepara
from provas_anteriores import FONTE_TEMAS_ANTIGOS
from relatos_de_nota import faixas_de_relatos

ESCOLAS = ("USP", "UNICAMP", "UNESP", "FATEC")
_PERIODOS = {"matutino": "Manhã", "vespertino": "Tarde", "noturno": "Noite", "noite": "Noite", "integral": "Integral",
             "manhã": "Manhã", "tarde": "Tarde", "ead": "EaD"}
LIMITE_SALVOS = 24


# A capa conta o caminho até a vaga nas palavras de quem vai viver cada data: o que acontece e no que o grupo ajuda.
CAMINHO = {
    "resultado-vunesp": ("Seu boletim sai", "Achou um erro na nota? São só 2 dias para contestar.",
                         "entender a nota e ver se vale contestar", "boletim"),
    "recurso-desempenho": ("Último dia para contestar a nota", "Depois de hoje, o pedido não é mais lido.",
                           "conferir a folha de respostas antes de enviar", "contestar a nota"),
    "listas-vunesp": ("Sai a 1ª chamada", "É a primeira lista de quem conseguiu a vaga.",
                      "decidir se aceita ou espera a próxima lista", "1ª chamada"),
    "segunda-chamada": ("Sai a 2ª chamada", "A lista anda. Quem ainda não foi chamado continua na disputa.",
                        "acompanhar a lista e não desistir cedo", "2ª chamada"),
    "terceira-chamada": ("Sai a 3ª chamada", "É a última lista antes da espera.", "entender o que muda depois dela",
                         "3ª chamada"),
    "lista-de-chamada": ("Abre a lista de espera", "Você escolhe um curso só, entre os que já tinha marcado.",
                         "pensar em qual curso colocar", "lista de espera"),
}


def _lista(nome, sai, usp, fatec):
    dia = "{0.day}/{0.month}".format
    return dict(nome=nome, sai=sai, sai_texto=dia(sai), usp=usp, usp_texto=f"{dia(usp[0])} às 8h até {dia(usp[1])} às 12h",
                fatec_texto=f"{dia(fatec[0])} até {dia(fatec[1])}")


# Quando sai cada lista e o prazo para confirmar a vaga: resolução da USP e portaria da Fatec, citadas na agenda.
MATRICULAS = (
    _lista("1ª", date(2027, 1, 18), (date(2027, 1, 20), date(2027, 1, 21)), (date(2027, 1, 19), date(2027, 1, 21))),
    _lista("2ª", date(2027, 1, 26), (date(2027, 1, 28), date(2027, 1, 29)), (date(2027, 1, 27), date(2027, 1, 29))),
    _lista("3ª", date(2027, 2, 2), (date(2027, 2, 4), date(2027, 2, 5)), (date(2027, 2, 3), date(2027, 2, 5))),
)


def matricula_da_vez(hoje):
    """A primeira lista com prazo de matrícula que ainda não acabou. Depois da 3ª, nenhuma."""
    return next((m for m in MATRICULAS if m["usp"][1] >= hoje), None)


def matricula_aberta(hoje):
    """A lista que já saiu e ainda espera a resposta de quem foi chamado."""
    vez = matricula_da_vez(hoje)
    return vez if vez and vez["sai"] <= hoje else None


def caminho_ate_a_vaga(hoje):
    """As datas que ainda vêm, com a contagem de cada uma. Fora do período de resultados, a lista fica vazia."""
    passos = [dict(inicio=e.inicio, fim=e.ultimo_dia_na_grade, titulo=CAMINHO[e.ancora][0],
                   texto=CAMINHO[e.ancora][1], ajuda=CAMINHO[e.ancora][2], curto=CAMINHO[e.ancora][3])
              for e in edicao.agenda_edicao()[0] if e.ancora in CAMINHO and e.ultimo_dia_na_grade >= hoje
              and not (e.ancora == "recurso-desempenho" and hoje <= e.inicio)]
    if passos and (vez := matricula_da_vez(hoje)):
        abre, fecha = vez["usp"]
        passos.append(dict(inicio=abre, fim=fecha, numero="28 horas", titulo="de pré-matrícula na USP",
                           texto=f"Vai de {abre.day} de {edicao.MESES[abre.month - 1]}, às 8h, até o dia {fecha.day}, ao meio-dia. "
                                 "Quem perde o prazo fica sem a vaga.",
                           ajuda="separar os papéis antes de a lista sair" if hoje < vez["sai"] else "conferir os papéis antes de enviar",
                           curto="matrícula na USP"))
    passos.sort(key=lambda p: p["inicio"])
    for p in passos:
        p.update(dia=p["inicio"].day, mes=edicao.MESES[p["inicio"].month - 1][:3])
        faltam = (p["inicio"] - hoje).days
        p["falta"] = (f"Faltam {faltam} dias" if faltam > 1 else "É amanhã" if faltam == 1 else
                      "É hoje" if p["fim"] == hoje else f"Vai até {p['fim'].day} de {edicao.MESES[p['fim'].month - 1]}")
    return passos


def situacao_do_dia(hoje):
    """Depois do boletim, a situação que mais gente vive naquele dia já vem aberta."""
    return "errada" if hoje < date(2027, 1, 18) else "chamado" if hoje < date(2027, 1, 26) else "espera"


@lru_cache(maxsize=1)
def base():
    """Cada curso com escola, cidade, turno, procura por vaga e a divisão oficial das vagas por grupo."""
    grupos = {v["oferta_id"]: v for v in pacote_p2()["catalogo.json"]["vagas_por_grupo_verificadas"]}
    dados = {}
    for codigo, o in catalogo().items():
        escola, cidade = o["local"].split(" · ", 1)
        vagas = o["vagas"]
        dados[codigo] = dict(o, id=codigo, escola=escola, cidade=cidade,
                             periodo=_PERIODOS.get(o["turno"].split(" · ")[0].lower(), "Misto"),
                             nome=o["curso"].split("(")[0].strip(), primeira=o["opcoes"][0],
                             taxa=o["opcoes"][0] / vagas if vagas else None, grupo=grupos.get(codigo),
                             busca=texto_busca_oferta(o))
    return dados


def sem_guardar(pagina):
    resposta = make_response(pagina)
    resposta.headers.update({"Cache-Control": "private, no-store", "X-Robots-Tag": "noindex"})
    return resposta


def _escolhidos():
    """Os cursos salvos ficam no navegador. A página pede cada um pelo código público."""
    import disputa
    ids = dict.fromkeys(request.args.get("ids", "")[:LIMITE_SALVOS * 17].split(","))
    return [disputa.cursos()[i] for i in ids if i in disputa.cursos()][:LIMITE_SALVOS]


def quem_somos():
    import disputa
    return render_template("sobre.html", relatos=faixas_de_relatos(), panorama=disputa.panorama(), alunos=provas_comparadas(),
                           cobertura=edicao.cobertura_vagas_por_grupo(), sed=SED, fonte_temas=FONTE_TEMAS_ANTIGOS)


def configurar(app):
    @app.get("/inicio")
    def inicio_page():
        import disputa
        import novidades
        evento, agora = edicao.proxima_data(), edicao.relogio_brasilia()
        hoje = agora.date()
        return render_template("inicio.html", evento=evento, hoje=hoje, agora=agora, conhecidos=disputa.CONHECIDOS,
                               novidades=novidades.principais(agora, 3), limite=LIMITE_SALVOS, aberta=matricula_aberta(hoje),
                               dias=max(0, (evento.inicio - hoje).days) if evento else None)

    @app.get("/salvos")
    def salvos():
        if "ids" not in request.args:
            return redirect(url_for("inicio_page", _anchor="salvos"), 301)
        cursos = _escolhidos()
        if len(cursos) == 2:
            registrar("comparacao_exibida", "duas_ofertas")
        return sem_guardar(render_template("salvos.html", cursos=sorted(cursos, key=lambda o: o["posicao"]), areas=areas_curso(),
                                           maior=max([o["taxa"] for o in cursos] or [0])))

    @app.get("/agenda")
    def agenda():
        from chamadas import panorama
        from novidades import outros_vestibulares
        registrar("agenda_consultada", "pagina")
        p = panorama()
        datas, sem_dia = edicao.agenda_edicao()
        hoje = edicao.relogio_brasilia().date()
        proximo = edicao.proxima_data(datas=datas)
        calendario = edicao.calendario_mensal(datas)
        eventos = [e for mes in calendario for e in mes["eventos"]]
        ultimo = f"mes-{hoje:%Y-%m}"
        return render_template("agenda.html", meses_sem_dia=sem_dia, proximo=proximo, hoje=hoje,
                               dias=max(0, (proximo.inicio - hoje).days) if proximo else None,
                               passadas=[e for e in eventos if e.ultimo_dia_na_grade < hoje],
                               proximas=[e for e in eventos if e.ultimo_dia_na_grade >= hoje],
                               meses=[m for m in calendario if m["id"] >= ultimo] or calendario[-1:],
                               semana=edicao.SEMANA, portal=edicao.PORTAL, area=edicao.AREA_ESTUDANTE,
                               matriculas=MATRICULAS, vez=matricula_da_vez(hoje), aberta=matricula_aberta(hoje),
                               situacao=situacao_do_dia(hoje), outros=outros_vestibulares(), andou=dict(p, cem=round(100 * p["andaram"] / p["ligados"])))

    @app.get("/monitoria")
    def monitoria():
        import disputa
        return render_template("monitoria.html", correcao=disputa.cursos().get(request.args.get("correcao", "")),
                               relatos_disponiveis=app.config.get("PROVAO_RELATOS_DISPONIVEIS", False))

    @app.get("/dados")
    def dados_publicos():
        return redirect(url_for("sobre_page", _anchor="fontes"), 301)

    # Páginas que viraram parte de outras.
    for antigo, destino in (("/guias", "analises.jornada"), ("/desempenho", "analises.painel")):
        app.add_url_rule(antigo, "antigo_" + antigo.strip("/"), lambda destino=destino: redirect(url_for(destino), 301 if request.method == "GET" else 303),
                         methods=("GET", "POST") if antigo == "/desempenho" else ("GET",))
    app.add_url_rule("/biblioteca", "antigo_biblioteca",
                     lambda: redirect(url_for("analises.estudar_material", material="provas"), 301))

    configurar_prepara(app)
