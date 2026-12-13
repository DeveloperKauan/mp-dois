from datetime import datetime
from functools import lru_cache
from hashlib import sha256

from flask import abort, jsonify, make_response, render_template, request, url_for

from analises import (GRUPOS_VAGAS, RESERVAS_VAGAS, analises, chave, estado_view,
                      indice_chamadas, indice_ofertas, ler, op, recorte_vagas, texto)
from retorno import conferir_curso, referencias_boletim, texto_faixa
from dados_planejamento import lote_ativo, referencia_oferta
from metricas_produto import registrar

def identidade(o):
    return tuple(o[k] for k in ("local", "campus", "curso", "turno"))

def curso_completo(o):
    return f'{o["curso"]} · {o["turno"]} · {o["campus"]}'

def identificador(o):
    return sha256("\n".join(identidade(o)).encode()).hexdigest()[:16]

# Nomes oficiais que não aparecem no retrato bruto. IDs ficam estáveis
# e a outra unidade de Barueri não herda o alias. Ver pesquisa/VAGAS-GRUPO.md.
_ALIASES_DE_BUSCA = {
    ("FATEC · Barueri", "Fatec Barueri", "Ciência de Dados e Inteligência em Saúde", "Noite"): "inovasaude inova saude",
    ("FATEC · Barueri", "Fatec Barueri", "Gestão Estratégica de Saúde e Hospitais", "Noite"): "inovasaude inova saude",
}


def texto_busca_oferta(o):
    campos = identidade(o)
    return chave(" ".join((*campos, _ALIASES_DE_BUSCA.get(campos, ""))))


@lru_cache(maxsize=1)
def catalogo():
    return {identificador(o): o for o in ler("ofertas.json")["ofertas"]}

@lru_cache(maxsize=1)
def historicos():
    from dados_planejamento import pacote_p2

    suplemento = pacote_p2()["../chamadas_fuvest.json"]
    vinculos = {identidade(v): v for v in ler("vinculos.json")}
    for v in suplemento["vinculos_verificados"]:
        vinculos.setdefault(identidade(v), dict(
            v, instituicao=suplemento["instituicao"], codigo=v["codigo_historico"],
            semestre=str(suplemento["semestre"]), ingresso=suplemento["ingresso"],
        ))
    return vinculos

analises.add_app_template_filter(identificador, "id_oferta")

@lru_cache(maxsize=1)
def codigo_do_relato():
    return {(o["local"],curso_completo(o)):codigo for codigo,o in catalogo().items()}

def historico_da_oferta(oferta):
    vinculo = historicos().get(identidade(oferta))
    if not vinculo:
        return None, []
    k = (vinculo["semestre"], vinculo["instituicao"], vinculo["codigo"])
    item = indice_chamadas().get(k)
    return vinculo, sorted(item[2].items()) if item else []


def relevancia_curso(nome, termos):
    """Prioriza o curso exato, inclusive quando a busca inclui campus ou cidade."""
    curso = chave(nome).strip()
    palavras = curso.split()
    return (not all(p in termos for p in palavras),
            -sum(t in palavras for t in termos), -sum(t in curso for t in termos))


def buscar_ofertas(busca, ordem="todas", filtros=None):
    termos = tuple(dict.fromkeys(chave(busca).split()))
    restricoes = [(campo, chave(valor)) for campo, valor in (filtros or {}).items()]
    resultados = [o for nome, o in indice_ofertas(ordem)
                  if all(t in nome for t in termos)
                  and all(valor in chave(o[campo]) for campo, valor in restricoes)]
    # Uma faculdade pode ter outro curso no próprio nome. Preservar todos os
    # resultados e a ordem de procura quando o aluno a solicitar explicitamente.
    if termos and ordem == "curso":
        resultados.sort(key=lambda o: relevancia_curso(o["curso"].split(" (")[0], termos))
    return resultados


def cartao_publico(o):
    codigo = identificador(o)
    return dict(id=codigo, curso=o["curso"], local=o["local"], campus=o["campus"],
                turno=o["turno"], url=url_for("analises.ficha", codigo=codigo))


@analises.post("/api/catalogo")
def consulta_rapida():
    """Sugestões e restauração de favoritos, sem perfil nem notas no endereço."""
    request.max_content_length = 4096
    if request.mimetype != "application/x-www-form-urlencoded":
        return jsonify(erro="Formato inválido"), 415
    if "id" in request.form:
        codigos = list(dict.fromkeys(request.form.getlist("id")))
        if len(codigos) > 24 or any(len(k) != 16 for k in codigos):
            return jsonify(erro="Lista inválida"), 400
        itens = [catalogo()[k] for k in codigos if k in catalogo()]
        return jsonify(itens=[cartao_publico(o) for o in itens])
    termo = request.form.get("q", "").strip()[:120]
    itens = buscar_ofertas(termo, "curso") if len(termo) >= 2 else []
    return jsonify(total=len(itens), itens=[dict(cartao_publico(o), vagas=o["vagas"], primeira=o["opcoes"][0]) if request.form.get("detalhes")=="vagas" else cartao_publico(o) for o in itens[:5]])


@analises.app_template_global()
def ingresso_futuro_do_cenario(estado):
    """A busca aberta usa o catálogo de 2027/1; não transfira sua regra a outro ano."""
    from planejamento import CENARIOS

    coorte = CENARIOS.get(estado.get("coorte"))
    return coorte[2] if coorte and coorte[2] > 2027 else None


def contexto_da_consulta():
    from jornada import contexto_prova

    privado = contexto_prova()
    chave = request.values.get("faixa_simulada")
    faixa = None
    if chave:
        faixas = ler("notas_relatadas_faixas.json")["calculo_estimativas"]["faixas"]
        faixa = next((f for f in faixas if chave == f'{f["de"]}-{f["ate"]}'), None)
        if faixa is not None:
            privado["faixa_simulada"] = chave
    return privado, faixa


# Os dois quadros têm edições diferentes. O grupo das vagas nunca escolhe
# implicitamente o grupo histórico nem o denominador da procura.
CAMPOS_SEGUNDA = ("segunda", "comparar_grupo", "comparar_reserva", "comparar_grupo_hist", "comparar_reserva_hist")
FILTROS_NOTA = ("ingresso_filtro", "semestre_filtro", "grupo_filtro", "reserva_filtro")
FILTROS_LISTA = ("q", "ordem", "pagina", "item_lista", "grupo_vagas", "reserva_vagas",
                 "instituicao_filtro", "campus_filtro", "turno_filtro", *FILTROS_NOTA)


def opcoes_para_comparar(codigo, oferta, busca):
    if busca:
        opcoes = buscar_ofertas(busca, "curso")
    else:
        nome = chave(oferta["curso"].split(" (")[0])
        opcoes = (o for _, o in indice_ofertas("curso") if chave(o["curso"].split(" (")[0]) == nome)
    ids = [(id_, o) for o in opcoes if (id_ := identificador(o)) != codigo]
    return ids[:10], len(ids)


def quadro_comparacao(codigo, oferta, grupos, grupo, reserva, recorte, lote):
    vinculo, linhas = historico_da_oferta(oferta)
    return dict(codigo=codigo, o=oferta, grupo=grupo, reserva=reserva, recorte=recorte,
                vagas=recorte_vagas(grupos.get(codigo), grupo, reserva),
                referencia=referencia_oferta(lote, codigo, **recorte),
                historico=vinculo, ultima=linhas[-1][0][0] if linhas else None)


def comparacao_na_ficha(codigo, oferta, grupos, grupo, reserva, recorte, lote):
    """Só a comparação usa estes controles. Não alteram filtros nem a oferta de origem."""
    form = request.form
    acao = form.get("acao_comparacao")
    busca = form.get("comparar_busca", "").strip()[:100]
    previa = form.get("segunda", "") if form.get("oferta_preferida", codigo) == codigo else ""
    selecionada = previa if previa in catalogo() and previa != codigo else ""
    erro = None
    if acao == "remover":
        selecionada, busca = "", ""
    elif acao == "aplicar":
        candidata = form.get("comparar_id", "")
        if candidata in catalogo() and candidata != codigo:
            selecionada = candidata
        else:
            erro = "Escolha outra oferta para comparar. A primeira continua aqui."
    opcoes, total = opcoes_para_comparar(codigo, oferta, busca)
    ids = {k for k, _ in opcoes}
    if selecionada and selecionada not in ids:
        opcoes = [(selecionada, catalogo()[selecionada]), *opcoes]

    def escolha(campo, permitidos, padrao):
        valor = form.get(campo, "=")
        return valor if valor in permitidos else padrao if valor == "=" else ""

    campos = (("comparar_grupo", GRUPOS_VAGAS), ("comparar_reserva", RESERVAS_VAGAS),
              ("comparar_grupo_hist", GRUPOS_VAGAS), ("comparar_reserva_hist", lote["modalidades"]))
    state = {k: form[k] for k, permitidos in campos
             if k in form and form[k] in ("", "=", *permitidos)} if acao != "remover" else {}
    if busca:
        state["comparar_busca"] = busca
    if selecionada:
        state["segunda"] = selecionada
    quadros = []
    if selecionada:
        grupo2 = escolha("comparar_grupo", GRUPOS_VAGAS, grupo)
        reserva2 = escolha("comparar_reserva", RESERVAS_VAGAS, reserva)
        recorte2 = dict(recorte, grupo=escolha("comparar_grupo_hist", GRUPOS_VAGAS, recorte["grupo"]),
                       reserva=escolha("comparar_reserva_hist", lote["modalidades"], recorte["reserva"]))
        quadros = [quadro_comparacao(codigo, oferta, grupos, grupo, reserva, recorte, lote),
                   quadro_comparacao(selecionada, catalogo()[selecionada], grupos, grupo2, reserva2, recorte2, lote)]
    return dict(busca=busca, opcoes=opcoes, total=total, selecionada=selecionada, quadros=quadros,
                erro=erro, aberta=bool(acao or selecionada or busca), editando=acao == "buscar" or bool(erro), estado=state)


@analises.route("/ofertas/2026/<codigo>", methods=("GET", "POST"))
def ficha(codigo):
    from dados_planejamento import pacote_p2
    from edicao import eventos_ingresso

    o = catalogo().get(codigo)
    if o is None:
        abort(404)
    vinculo, linhas = historico_da_oferta(o)
    estado = estado_view(codigo=texto("codigo_chamada", 24))
    from planejamento import ESCALA_HISTORICA, estado_cenario, origem_acompanhamento
    acompanhar, acompanhar_ids = origem_acompanhamento(request.form, codigo)
    grupo = op("grupo_vagas", GRUPOS_VAGAS)
    # Só a entrada pelo Acompanhar herda seu grupo. Filtros já escolhidos
    # na ficha, inclusive "Não escolher", não devem ser sobrescritos.
    if (acompanhar and request.form.get("abrir_do_acompanhamento") == "1"
            and "grupo_vagas" not in request.values and acompanhar["grupo"] in GRUPOS_VAGAS):
        grupo = estado["grupo_vagas"] = acompanhar["grupo"]
    lote = lote_ativo()
    cenario = estado_cenario(request.form) if request.form.get("coorte") else {}
    if cenario:
        for campo in FILTROS_LISTA:
            if campo in estado:
                cenario[campo] = estado[campo]
            else:
                cenario.pop(campo, None)
        cenario["oferta_preferida"] = codigo
        cenario["voltou_catalogo"] = "1"
    recorte = dict(
        ingresso=int(op("ingresso_filtro", ("2025", "2026", "2027"), "2026")),
        semestre=int(op("semestre_filtro", ("1", "2"), "1")),
        grupo=op("grupo_filtro", GRUPOS_VAGAS), reserva=texto("reserva_filtro", 64),
    )
    ref = referencia_oferta(lote, codigo, *recorte.values())
    alternativas = []
    if ref is None and recorte["grupo"] and recorte["reserva"]:
        for outro_id, outro in catalogo().items():
            if outro_id == codigo or chave(outro["curso"].split(" (")[0]) != chave(o["curso"].split(" (")[0]):
                continue
            if referencia_oferta(lote, outro_id, *recorte.values()):
                alternativas.append((outro_id, outro))
    usar_meta = (ref and recorte["ingresso"] == 2026 and ref["escala_id"] == ESCALA_HISTORICA
                 and ref.get("menor_nota") is not None and "meta_mesma_escala" in ref.get("uso", ())
                 and (not cenario or cenario.get("coorte") == "historico_2025"))
    notas = ler("notas_relatadas_faixas.json")
    privado, faixa_simulada = contexto_da_consulta()
    parcial = request.method == "POST" and request.headers.get("X-Meu-Provao") == "retorno"
    permite_conferencia = cenario.get("coorte") != "manual" and not ingresso_futuro_do_cenario(cenario)
    devolutiva = None
    if permite_conferencia and "tipo_resultado" in request.form:
        devolutiva = conferir_curso(o, request.form, notas)
    elif not permite_conferencia:
        privado.pop("faixa_simulada", None)
        faixa_simulada = None
        if parcial:
            devolutiva = {"erro": "Esta conferência não se aplica à edição do seu cenário."}
    trouxe_iii = cenario.get("coorte") in ("regular_2026", "eja_2026") and cenario.get("p3")
    if trouxe_iii and devolutiva is None:
        devolutiva = conferir_curso(o, {"tipo_resultado": "acertos", "valor_resultado": cenario["p3"]}, notas)
    if trouxe_iii and devolutiva and devolutiva["tipo"] == "acertos" and devolutiva["valor"] == cenario["p3"]:
        devolutiva["expectativa"] = cenario.get("origem3") == "expectativa"
    comparacao_ref = None
    if (ref and ref["escala_id"] == "boletim_2025_0_100" and "comparar_mesma_escala" in ref.get("uso", ())
            and devolutiva and devolutiva.get("estado") == "faixa"):
        from planejamento import decimal_valido
        valor = decimal_valido(request.form.get("valor_resultado", ""))
        if valor is not None and ref.get("menor_nota") is not None:
            minimo = decimal_valido(ref["menor_nota"])
            comparacao_ref = "↑ Acima" if valor > minimo else "↓ Abaixo" if valor < minimo else "= Igual"
    privado.update(cenario)
    acao_estado = {k: v for k, v in estado.items() if k not in ("codigo", "acertos", "pontos", "faixa_simulada")}
    if estado.get("codigo"):
        acao_estado["codigo_chamada"] = estado["codigo"]

    def acao_ficha(ancora, sem=()):
        return url_for("analises.ficha", codigo=codigo, _anchor=ancora,
                       **{k: v for k, v in acao_estado.items() if k not in sem})

    destino_listas = None
    if vinculo:
        filtros_catalogo = {k: v for k, v in estado.items() if k in FILTROS_LISTA}
        destino_listas = url_for("analises.cursos", aba="chamadas", origem_ficha=codigo,
                                 instituicao=vinculo["instituicao"], codigo=vinculo["codigo"],
                                 semestre=vinculo["semestre"], grupo=grupo or None,
                                 _anchor="resultado-chamadas", **filtros_catalogo)

    acao_retorno = acao_ficha("meu-resultado")
    acao_referencia = acao_ficha("referencia-oferta", FILTROS_NOTA)
    por_chamada = {}
    for (chamada, _grupo), quantidade in linhas:
        por_chamada[chamada] = por_chamada.get(chamada, 0) + quantidade
    p2 = pacote_p2()["catalogo.json"]
    grupos = {v["oferta_id"]: v for v in p2["vagas_por_grupo_verificadas"]}
    reserva = op("reserva_vagas", RESERVAS_VAGAS)
    vagas_grupo = grupos.get(codigo)
    vagas_recorte = recorte_vagas(vagas_grupo, grupo, reserva)
    comparar = comparacao_na_ficha(codigo, o, grupos, grupo, reserva, recorte, lote) if not parcial else None
    if not parcial:
        registrar("ficha_aberta", "geral")
        if cenario and request.form.get("oferta_preferida") == codigo:
            registrar("retorno_oferta", "cenario")
        if comparar and len(comparar["quadros"]) == 2:
            registrar("comparacao_exibida", "duas_ofertas")
    inicio_cenario = {k: v for k, v in estado.items() if k in FILTROS_LISTA}
    inicio_cenario["oferta_preferida"] = codigo
    for k in CAMPOS_SEGUNDA:
        cenario.pop(k, None)
        privado.pop(k, None)
    if comparar and comparar["selecionada"]:
        par = {k: v for k, v in comparar["estado"].items() if k in CAMPOS_SEGUNDA}
        inicio_cenario.update(par)
        if cenario:
            cenario.update(par)
            privado.update(par)
    # Indicar zero somente nas listas completas e com identidade comprovada. Na
    # USP, 2026/1: Vunesp 1–3 (com grupo); Fuvest 4–6 (sem informação de grupo).
    cobertura_usp = bool(vinculo and vinculo["instituicao"] == "USP" and str(vinculo["semestre"]) == "1")
    if cobertura_usp:
        por_chamada = {str(i): por_chamada.get(str(i), 0) for i in range(1, 7)}
    retrato = datetime.fromisoformat(p2["ofertas"]["atualizado_em"]).strftime("%d/%m/%Y às %Hh%M")
    proximos, _ = eventos_ingresso(2027, 1) if not parcial else ((), ())
    pagina = render_template("retorno_curso.html" if parcial else "ficha.html",
                             o=o, codigo=codigo, privado=privado, vinculo=vinculo, destino_listas=destino_listas, faixa_simulada=faixa_simulada,
                             linhas=linhas, por_chamada=por_chamada, vagas_grupo=vagas_grupo,
                             referencias=referencias_boletim(notas["boletim_relatos"]),
                             n_boletins=notas["boletim_relatos"]["n"], rotulo_simulacao=texto_faixa(faixa_simulada) if faixa_simulada else None,
                             estado=estado, devolutiva=devolutiva, acao_retorno=acao_retorno, acao_referencia=acao_referencia, parcial=parcial,
                             cenario=cenario, comparar=comparar, vagas_recorte=vagas_recorte, grupo_vagas=grupo,
                             reserva_vagas=reserva, retrato=retrato, cobertura_usp=cobertura_usp,
                             inicio_cenario=inicio_cenario, acao_ficha=acao_ficha, filtros_lista=FILTROS_LISTA,
                             campos_segunda=CAMPOS_SEGUNDA,
                             recorte=recorte, referencia=ref, usar_meta=usar_meta, comparacao_ref=comparacao_ref,
                             modalidades=lote["modalidades"], alternativas=alternativas[:5],
                             acompanhar=acompanhar, acompanhar_ids=acompanhar_ids,
                             proximo_ingresso=proximos[0] if proximos else None)
    if request.method == "POST":
        resposta = make_response(pagina)
        resposta.headers["Cache-Control"] = "private, no-store"
        resposta.headers["X-Robots-Tag"] = "noindex"
        return resposta
    return pagina
