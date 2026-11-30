from functools import lru_cache
from hashlib import sha256

from flask import abort, current_app, render_template

from analises import analises, estado_view, indice_chamadas, ler, texto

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

@analises.get("/ofertas/2026/<codigo>")
def ficha(codigo):
    o = catalogo().get(codigo)
    if o is None:
        abort(404)
    vinculo = historicos().get(identidade(o))
    item = indice_chamadas().get((vinculo["semestre"], vinculo["instituicao"], vinculo["codigo"])) if vinculo else None
    current_app.logger.info("evento=ficha_aberta historico=%s", bool(item))
    estado = estado_view(codigo=texto("codigo_chamada", 24))
    escolhas_faixa = ler("notas_relatadas_faixas.json")["calculo_estimativas"]["faixas"]
    faixa_id = texto("faixa_simulada", 12)
    faixa_simulada = next((f for f in escolhas_faixa if faixa_id == f'{f["de"]}-{f["ate"]}'), None)
    return render_template("ficha.html", o=o, codigo=codigo, vinculo=vinculo, faixa_simulada=faixa_simulada,
                           linhas=sorted(item[2].items()) if item else [],
                           fonte=ler("ofertas.json")["fonte"], estado=estado,
                           auditoria_notas=ler("relatos_auditoria.json"))
