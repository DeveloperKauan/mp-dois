"""Início, cursos salvos, agenda e fontes. Só dados de cursos e agregados saem do servidor."""
from functools import lru_cache

from flask import make_response, redirect, render_template, request, url_for

import edicao
from analises import SED, provas_comparadas
from avisos_home import avisos_ativos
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


def configurar(app):
    @app.get("/inicio")
    def inicio_page():
        import disputa
        import novidades
        evento, agora = edicao.proxima_data(), edicao.relogio_brasilia()
        hoje = agora.date()
        return render_template("inicio.html", evento=evento, hoje=hoje, agora=agora, conhecidos=disputa.CONHECIDOS,
                               novidades=novidades.principais(agora, 3),
                               dias=max(0, (evento.inicio - hoje).days) if evento else None)

    @app.get("/salvos")
    def salvos():
        cursos = _escolhidos()
        if len(cursos) == 2:
            registrar("comparacao_exibida", "duas_ofertas")
        pagina = render_template("salvos.html", cursos=sorted(cursos, key=lambda o: o["posicao"]), limite=LIMITE_SALVOS,
                                 lista="ids" in request.args, areas=areas_curso(),
                                 maior=max([o["taxa"] for o in cursos] or [0]))
        return sem_guardar(pagina) if "ids" in request.args else pagina

    @app.get("/agenda")
    def agenda():
        registrar("agenda_consultada", "pagina")
        datas, sem_dia = edicao.agenda_edicao()
        hoje = edicao.relogio_brasilia().date()
        proximo = edicao.proxima_data(datas=datas)
        calendario = edicao.calendario_mensal(datas)
        eventos = [e for mes in calendario for e in mes["eventos"]]
        ultimo = f"mes-{hoje:%Y-%m}"
        return render_template("agenda.html", meses_sem_dia=sem_dia, proximo=proximo, hoje=hoje,
                               dias=max(0, (proximo.inicio - hoje).days) if proximo else None, avisos=avisos_ativos(),
                               passadas=[e for e in eventos if e.ultimo_dia_na_grade < hoje],
                               proximas=[e for e in eventos if e.ultimo_dia_na_grade >= hoje],
                               meses=[m for m in calendario if m["id"] >= ultimo] or calendario[-1:],
                               semana=edicao.SEMANA, portal=edicao.PORTAL, area=edicao.AREA_ESTUDANTE)

    @app.get("/monitoria")
    def monitoria():
        return render_template("monitoria.html")

    @app.get("/dados")
    def dados_publicos():
        import disputa
        return render_template("dados.html", relatos=faixas_de_relatos(), panorama=disputa.panorama(), alunos=provas_comparadas(),
                               cobertura=edicao.cobertura_vagas_por_grupo(), sed=SED, fonte_temas=FONTE_TEMAS_ANTIGOS)

    # Páginas que viraram parte de outras.
    for antigo, destino in (("/guias", "analises.jornada"), ("/desempenho", "analises.painel")):
        app.add_url_rule(antigo, "antigo_" + antigo.strip("/"), lambda destino=destino: redirect(url_for(destino), 301 if request.method == "GET" else 303),
                         methods=("GET", "POST") if antigo == "/desempenho" else ("GET",))
    app.add_url_rule("/biblioteca", "antigo_biblioteca",
                     lambda: redirect(url_for("analises.estudar_material", material="provas"), 301))

    configurar_prepara(app)
