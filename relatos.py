import hashlib
import math
from functools import lru_cache

from flask import jsonify, make_response, redirect, render_template, request, url_for

from ofertas import catalogo, curso_completo, historicos, identidade

SEMESTRES = ("1º semestre", "2º semestre")
CHAMADAS = tuple([f"{i}ª chamada" for i in range(1, 7)] + [f"{i}ª lista de espera" for i in range(1, 4)])

def configurar(app, cliente, antigos):
    @lru_cache(maxsize=1)
    def opcoes():
        pares = {}
        for itens in antigos.values():
            for item in itens:
                ies, curso = item.get("Instituição"), item.get("Curso")
                if ies and curso:
                    codigo = hashlib.sha256((ies+"\n"+curso).encode()).hexdigest()[:16]
                    pares["legado-"+codigo] = (ies, curso)
        for codigo, o in catalogo().items():
            pares[codigo] = o["local"], curso_completo(o)
        return pares

    @app.route("/formulario", methods=["GET","POST"])
    def formulario_page():
        disponivel = app.config["PROVAO_RELATOS_DISPONIVEIS"]
        if not disponivel:
            resposta = make_response(render_template("formulario.html", disponivel=False),
                                    503 if request.method == "POST" else 200)
            resposta.cache_control.no_store = True
            return resposta

        f = request.form
        escolha = f.get("oferta") or request.args.get("oferta", "")
        pares = opcoes()
        erro = None
        if request.method == "POST":
            grupo, cota = f.get("grupo"), f.get("cota")
            ano, sem, ch = f.get("ano"), f.get("semestre") or None, f.get("chamada") or None
            nome = f.get("nome", "").strip()
            try:
                nota = float(f.get("nota","").replace(",","."))
            except ValueError:
                nota = math.nan
            if (escolha not in pares or grupo not in ("A","B","C") or cota not in antigos or
                not nome or len(nome)>160 or not 0<=nota<=100 or not f.get("confirmado") or
                ano not in ("2024","2025","2026","2027","") or sem not in (*SEMESTRES,None) or ch not in (*CHAMADAS,None)):
                erro = "Confira a oferta, a nota do boletim e os campos obrigatórios."
            o = catalogo().get(escolha)
            if o and ano and not (ano=="2027" or (ano=="2026" and sem in (None,SEMESTRES[0]) and identidade(o) in historicos())):
                erro = "Essa oferta não tem vínculo confirmado para este período. Procure a opção do catálogo histórico."
            if not erro:
                ies, curso = pares[escolha]
                try:
                    cliente().table("dados_formulario").insert(dict(nome=nome, grupo=grupo,tipo_cota=cota,
                        instituicao=ies,curso=curso,numero_unico=nota,ano_resultado=int(ano) if ano else None,
                        semestre=sem,chamada=ch)).execute()
                except Exception:
                    app.logger.warning("evento=envio_relato resultado=erro")
                    erro = "Não conseguimos confirmar o envio. Procure a equipe do Meu Provão antes de tentar novamente."
                else:
                    app.logger.info("evento=envio_relato resultado=confirmado")
                    return redirect(url_for("formulario_page", enviado="1", oferta=escolha),303)
        resposta = make_response(render_template("formulario.html", pares=pares, cotas=antigos.keys(),
                                                 escolha=escolha, semestres=SEMESTRES, chamadas=CHAMADAS,
                                                 erro=erro, disponivel=True), 400 if erro else 200)
        resposta.cache_control.no_store = True
        return resposta

    @app.get("/api/ofertas/<codigo>/relatos")
    def notas_da_oferta(codigo):
        o = catalogo().get(codigo)
        if o is None:
            return jsonify(error="Oferta não encontrada"),404
        return jsonify(error="A consulta de notas individuais foi desativada.",
                       ficha=url_for("analises.ficha", codigo=codigo, _anchor="notas")), 410
