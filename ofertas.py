from functools import lru_cache
from hashlib import sha256

from flask import abort, current_app, make_response, render_template, request, url_for

from analises import analises, estado_view, indice_chamadas, ler, texto
from retorno import conferir_curso, referencias_boletim, texto_faixa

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
    return {identidade(v): v for v in ler("vinculos.json")}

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
    o = catalogo().get(codigo)
    if o is None:
        abort(404)
    vinculo, linhas = historico_da_oferta(o)
    current_app.logger.info("evento=ficha_aberta historico=%s", bool(linhas))
    estado = estado_view(codigo=texto("codigo_chamada", 24))
    notas = ler("notas_relatadas_faixas.json")
    privado, faixa_simulada = contexto_da_consulta()
    devolutiva = conferir_curso(o, request.form, notas) if "tipo_resultado" in request.form else None
    if devolutiva is None and privado.get("serie") == "EM-3ª série" and privado.get("ano") in ("2025", "2026"):
        tipo = "acertos_2025" if privado["ano"] == "2025" else "acertos"
        devolutiva = conferir_curso(o, {"tipo_resultado": tipo, "valor_resultado": str(privado["acertos"])}, notas)
    acao_estado = {k: v for k, v in estado.items() if k not in ("codigo", "acertos", "pontos", "faixa_simulada")}
    if estado.get("codigo"):
        acao_estado["codigo_chamada"] = estado["codigo"]
    acao_retorno = url_for("analises.ficha", codigo=codigo, _anchor="meu-resultado", **acao_estado)
    parcial = request.method == "POST" and request.headers.get("X-Meu-Provao") == "retorno"
    por_chamada = {}
    if parcial:
        for (chamada, _grupo), quantidade in linhas:
            por_chamada[chamada] = por_chamada.get(chamada, 0) + quantidade
    pagina = render_template("retorno_curso.html" if parcial else "ficha.html",
                             o=o, codigo=codigo, privado=privado, vinculo=vinculo, faixa_simulada=faixa_simulada,
                             linhas=linhas, por_chamada=por_chamada,
                             rotulo_simulacao=texto_faixa(faixa_simulada) if faixa_simulada else None,
                             estado=estado, devolutiva=devolutiva, acao_retorno=acao_retorno, parcial=parcial,
                             referencias=referencias_boletim(notas["boletim_relatos"]))
    if request.method == "POST":
        resposta = make_response(pagina)
        resposta.headers["Cache-Control"] = "private, no-store"
        resposta.headers["X-Robots-Tag"] = "noindex"
        return resposta
    return pagina
