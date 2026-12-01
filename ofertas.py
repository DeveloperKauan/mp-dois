from functools import lru_cache
from hashlib import sha256

from flask import abort, current_app, make_response, render_template, request, url_for

from analises import analises, chave, estado_view, indice_chamadas, indice_ofertas, ler, texto
from retorno import conferir_curso, referencias_boletim, texto_faixa
from dados_planejamento import lote_ativo, referencia_oferta

def identidade(o):
    return tuple(o[k] for k in ("local", "campus", "curso", "turno"))

def curso_completo(o):
    return f'{o["curso"]} · {o["turno"]} · {o["campus"]}'

def identificador(o):
    return sha256("\n".join(identidade(o)).encode()).hexdigest()[:16]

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


def buscar_ofertas(busca, ordem="todas", filtros=None):
    termos = chave(busca).split()
    filtros = filtros or {}
    return [o for nome, o in indice_ofertas(ordem)
            if all(t in nome for t in termos)
            and all(chave(valor) in chave(o[campo]) for campo, valor in filtros.items())]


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


@analises.route("/ofertas/2026/<codigo>", methods=("GET", "POST"))
def ficha(codigo):
    from dados_planejamento import pacote_p2
    from edicao import eventos_ingresso

    o = catalogo().get(codigo)
    if o is None:
        abort(404)
    vinculo, linhas = historico_da_oferta(o)
    current_app.logger.info("evento=ficha_aberta historico=%s", bool(linhas))
    estado = estado_view(codigo=texto("codigo_chamada", 24))
    from planejamento import ESCALA_HISTORICA, estado_cenario, origem_acompanhamento
    acompanhar, acompanhar_ids = origem_acompanhamento(request.form, codigo)
    lote = lote_ativo()
    cenario = estado_cenario(request.form) if request.form.get("coorte") else {}
    if cenario:
        cenario.update({k: v for k, v in estado.items() if k in ("q", "ordem")})
        cenario["oferta_preferida"] = codigo
        cenario["voltou_catalogo"] = "1"
    recorte = dict(
        ingresso=request.values.get("ingresso_filtro", 2026, type=int),
        semestre=request.values.get("semestre_filtro", 1, type=int),
        grupo=texto("grupo_filtro", 1), reserva=texto("reserva_filtro", 64),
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
    devolutiva = conferir_curso(o, request.form, notas) if "tipo_resultado" in request.form else None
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
    acao_retorno = url_for("analises.ficha", codigo=codigo, _anchor="meu-resultado", **acao_estado)
    acao_referencia = url_for("analises.ficha", codigo=codigo, _anchor="referencia-oferta", **{
        chave: valor for chave, valor in acao_estado.items()
        if chave not in ("ingresso_filtro", "semestre_filtro", "grupo_filtro", "reserva_filtro")
    })
    parcial = request.method == "POST" and request.headers.get("X-Meu-Provao") == "retorno"
    por_chamada = {}
    for (chamada, _grupo), quantidade in linhas:
        por_chamada[chamada] = por_chamada.get(chamada, 0) + quantidade
    vagas_grupo = next((v for v in pacote_p2()["catalogo.json"]["vagas_por_grupo_verificadas"]
                        if v["oferta_id"] == codigo), None)
    proximos, _ = eventos_ingresso(2027, 1) if not parcial else ((), ())
    pagina = render_template("retorno_curso.html" if parcial else "ficha.html",
                             o=o, codigo=codigo, privado=privado, vinculo=vinculo, faixa_simulada=faixa_simulada,
                             linhas=linhas, por_chamada=por_chamada, vagas_grupo=vagas_grupo,
                             rotulo_simulacao=texto_faixa(faixa_simulada) if faixa_simulada else None,
                             estado=estado, devolutiva=devolutiva, acao_retorno=acao_retorno, acao_referencia=acao_referencia, parcial=parcial,
                             referencias=referencias_boletim(notas["boletim_relatos"]), cenario=cenario,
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
