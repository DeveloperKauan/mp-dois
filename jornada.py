"""Passagens públicas entre as ferramentas, sem login nem envio de notas."""
from flask import abort, current_app, redirect, render_template, request, url_for

from edicao import AREA_ESTUDANTE, eventos_ingresso

from analises import ANOS, analises, comparacao, distribuicao, itens_comparaveis

SERIES = tuple(f"EM-{n}ª série" for n in (1, 2, 3))
MATERIAIS_ESTUDO = {
    "provas": ("guias-de-estudo", "Provas e gabaritos", "Pratique com os cadernos oficiais de 2025 e consulte a distribuição da sua série.", "cartilhas.html", "estudo-provas.css"),
    "redacao": ("redacao", "Oficina de redação", "Parta de uma proposta, escreva e revise seu rascunho.", "redacoes.html", "estudo-redacao.css"),
    "vestibulares": ("vestibulares", "Qual prova fazer?", "Entenda as diferenças entre Provão, Fuvest e Enem antes da inscrição.", "vestibulares.html", "estudo-orientacao.css"),
    "edital": ("edital", "Edital e regras", "Confira grupos, pesos e documentos da edição de 2026.", "visualizador_pdf.html", "estudo-orientacao.css"),
    "leituras": ("leituras", "Escolhas e chamadas", "Entenda as vagas e o que fazer depois de escolher seus cursos.", "blog.html", "estudo-orientacao.css"),
    "apoio": ("apoio", "Onde tirar dúvidas", "Saiba o que o projeto e os canais oficiais podem resolver.", "links.html", "estudo-orientacao.css"),
}
SECOES_LEGADAS = {"estudos": "provas", **{s: s for s in MATERIAIS_ESTUDO if s != "provas"}}


@analises.app_template_global()
def contexto_prova():
    """Leva os acertos da consulta, não uma nota oficial nem dados de boletim."""
    ano = request.values.get("ano", "")
    serie = request.values.get("serie", "")
    acertos = request.values.get("acertos", type=int)
    if ano in ANOS and serie in SERIES and acertos is not None:
        if 0 <= acertos <= sum(itens_comparaveis(ano, serie).values()):
            return {"ano": ano, "serie": serie, "acertos": acertos}
    return {}


def serie_do_simulado():
    valor = request.args.get("serie")
    return {str(n): n for n in (1, 2, 3)}.get(valor) or (
        SERIES.index(valor) + 1 if valor in SERIES else None
    )


def redirecionar_guia(secao):
    """Sem definir fragmento: o navegador conserva a âncora legada."""
    material = SECOES_LEGADAS[secao]
    estado = {}
    if material == "provas" and (serie := serie_do_simulado()):
        estado["serie"] = serie
    elif material == "redacao":
        vestibular = request.args.get("vestibular")
        ano = request.args.get("ano", "")
        if vestibular in {"provao", "fuvest", "enem"}:
            estado["vestibular"] = vestibular
        if len(ano) == 4 and ano.startswith("20") and ano.isascii() and ano.isdigit():
            estado["ano"] = ano
    elif material == "apoio":
        codigo = request.args.get("correcao", "")
        if len(codigo) == 16 and all(c in "0123456789abcdef" for c in codigo):
            estado["correcao"] = codigo
    return redirect(url_for("analises.estudar_material", material=material, **estado), code=301)


@analises.before_request
def alias_cartilhas():
    if request.endpoint == "analises.cartilhas":
        return redirecionar_guia("estudos")


@analises.get("/guia-do-provao")
def guia_legado():
    secao = request.args.get("secao")
    if secao in SECOES_LEGADAS:
        return redirecionar_guia(secao)
    if "correcao" in request.args:
        return redirecionar_guia("apoio")
    return redirect(url_for("analises.jornada"), code=301)


@analises.get("/estudar")
def jornada():
    datas, meses = eventos_ingresso(2027, 1)
    return render_template("jornada.html", area_estudante=AREA_ESTUDANTE,
                           proximo_ingresso=datas[0] if datas else None,
                           mes_ingresso=meses[0] if not datas and meses else None)


@analises.route("/estudar/<material>", methods=["GET", "POST"])
def estudar_material(material):
    if material not in MATERIAIS_ESTUDO:
        abort(404)
    if request.method == "POST" and material != "provas":
        abort(405)
    dados = {}
    status = 200
    if material == "provas":
        if request.method == "GET" and "acertos" in request.args:
            return redirect(url_for("analises.estudar_material", material=material, serie=serie_do_simulado() or 3))
        limites = {i: sum(itens_comparaveis("2025", serie).values()) for i, serie in enumerate(SERIES, 1)}
        referencias = {}
        for numero, limite in limites.items():
            if limite != 90:
                _, _, _, n, quartis = distribuicao("2025", SERIES[numero - 1])
                referencias[numero] = (n, quartis)
        selecionada = serie_do_simulado() or 3
        erro = posicao = mediana = total = None
        entrada = ""
        dias = ("", "")
        placar = dia_erro = None
        if request.method == "POST":
            valor = request.form.get("serie")
            serie_enviada = SERIES.index(valor) + 1 if valor in SERIES else None
            selecionada = serie_enviada or selecionada
            usando_dias = any(campo in request.form for campo in ("dia1", "dia2"))
            if usando_dias:
                dias = tuple(request.form.get(campo, "").strip()[:16] for campo in ("dia1", "dia2"))
            if not usando_dias and serie_enviada and limites[serie_enviada] == 90:
                entrada = request.form.get("acertos", "").strip()
            limite = limites[selecionada]
            if not serie_enviada:
                erro = "Escolha a série antes de comparar."
            elif usando_dias:
                for dia, (valor, maximo) in enumerate(zip(dias, (48, 42)), 1):
                    if not (valor and len(valor) <= 2 and valor.isascii() and valor.isdigit() and int(valor) <= maximo):
                        dia_erro = dia
                        erro = f"Informe um total inteiro de 0 a {maximo} para o {dia}º dia."
                        break
                if not erro:
                    primeiro, segundo = map(int, dias)
                    erros_dia = (48 - primeiro, 42 - segundo)
                    placar = dict(total=primeiro + segundo, erros=erros_dia,
                                  revisar=1 if erros_dia[0] > erros_dia[1] else 2 if erros_dia[1] > erros_dia[0] else None)
                    if limite == 90:
                        entrada = str(placar["total"])
            elif entrada and (len(entrada) > 3 or not entrada.isascii() or not entrada.isdigit() or not 0 <= int(entrada) <= limite):
                erro = f"Informe um número inteiro de 0 a {limite} para esta série."
            if not erro and selecionada not in referencias:
                _, hist, acumulada, total, quartis = distribuicao("2025", SERIES[selecionada - 1])
                mediana = quartis[1] if quartis else None
                if entrada:
                    entrada = str(int(entrada))
                    posicao = comparacao(int(entrada), hist, acumulada, total)
                if not total:
                    erro = "A comparação desta série não está disponível."
            if erro:
                status = 400
        dados.update(referencias=referencias, serie_provas=selecionada, limites_simulado=limites, simulado_acertos=entrada[:12],
                     simulado_erro=erro, simulado_posicao=posicao, simulado_mediana=mediana, simulado_total=total,
                     simulado_dias=dias, simulado_placar=placar, simulado_dia_erro=dia_erro)
    elif material == "apoio":
        from ofertas import catalogo
        codigo = request.args.get("correcao", "")
        dados.update(
            correcao=catalogo().get(codigo) if codigo else None,
            codigo_correcao=codigo, area_estudante=AREA_ESTUDANTE,
            relatos_disponiveis=current_app.config.get("PROVAO_RELATOS_DISPONIVEIS", False),
        )
    elif material == "edital":
        from calculadora import PESOS_2026
        dados["pesos_edital"] = PESOS_2026
    return render_template("estudar_material.html", material=material,
                           materiais=MATERIAIS_ESTUDO, item=MATERIAIS_ESTUDO[material], **dados), status


ANOS_JORNADA = (*ANOS, "2026")


@analises.post("/meu-resultado")
def resultado_estudante():
    from analises import comparacao, distribuicao
    from calculadora import projecao_historica

    ano = request.form.get("ano")
    serie = request.form.get("serie")
    pontos = request.form.get("acertos", type=int)
    expectativa_raw = request.form.get("expectativa", "").strip()
    expectativa = request.form.get("expectativa", type=int)
    erro = None
    if ano not in ANOS_JORNADA or serie not in SERIES:
        erro = "Escolha o ano e a série da prova."
    elif pontos is None or not 0 <= pontos <= 90:
        erro = "Informe um total inteiro entre 0 e 90 acertos."
    elif expectativa_raw and (expectativa is None or not 0 <= expectativa <= 90):
        erro = "Informe uma expectativa inteira entre 0 e 90 acertos."
    elif expectativa is not None and serie == SERIES[-1]:
        erro = "A terceira série encerra o seriado. Deixe a expectativa para a próxima prova em branco."

    if erro:
        return render_template("resultado_estudante.html", erro=erro, anos=ANOS_JORNADA,
                               series=SERIES, ano_escolhido=ano, serie_escolhida=serie,
                               acertos=request.form.get("acertos"), expectativa=expectativa_raw), 400

    posicao = projecao = None
    limite = None
    if ano in ANOS:
        _, hist, acumulada, total, _ = distribuicao(ano, serie)
        limite = sum(itens_comparaveis(ano, serie).values())
        if pontos <= limite:
            posicao = comparacao(pontos, hist, acumulada, total)
    if expectativa is None and serie != SERIES[-1]:
        projecao = projecao_historica(str(SERIES.index(serie) + 1), pontos)

    return render_template("resultado_estudante.html", ano=ano, serie=serie, acertos=pontos,
                           expectativa=expectativa, posicao=posicao, projecao=projecao, limite=limite,
                           ultima_serie=serie == SERIES[-1])
