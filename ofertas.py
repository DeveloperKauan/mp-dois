from collections import Counter
from functools import lru_cache
from hashlib import sha256

from flask import abort, render_template, request

from analises import analises, chamadas, ler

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
    contagens = Counter()
    if vinculo:
        for r in chamadas():
            if all(r[k] == vinculo[k] for k in ("instituicao","codigo","semestre")):
                contagens[r["chamada"], r["grupo"]] += int(r["convocacoes"])
    from flask import current_app
    current_app.logger.info("evento=ficha_aberta historico=%s", bool(vinculo))
    return render_template("ficha.html", o=o, codigo=codigo, vinculo=vinculo,
                           linhas=sorted(contagens.items()), fonte=ler("ofertas.json")["fonte"],
                           busca=request.args.get("q",""), ordem=request.args.get("ordem","todas"),
                           pagina=request.args.get("pagina",1,type=int))
