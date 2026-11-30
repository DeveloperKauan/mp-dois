import hashlib
import math
from functools import lru_cache
from statistics import median

from flask import jsonify, render_template, request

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
                    erro = "Não conseguimos confirmar o envio. Consulte os relatos antes de tentar novamente."
                else:
                    app.logger.info("evento=envio_relato resultado=confirmado")
                    from flask import redirect, url_for
                    return redirect(url_for("formulario_page", enviado="1", oferta=escolha),303)
        return render_template("formulario.html", pares=pares,cotas=antigos.keys(),escolha=escolha,
                               semestres=SEMESTRES,chamadas=CHAMADAS,erro=erro), (400 if erro else 200)

    @app.get("/api/ofertas/<codigo>/relatos")
    def notas_da_oferta(codigo):
        o = catalogo().get(codigo)
        if o is None:
            return jsonify(error="Oferta não encontrada"),404
        try:
            rows=[]
            while True:
                lote=cliente().table("dados_formulario").select("numero_unico,ano_resultado").eq(
                    "instituicao",o["local"]).eq("curso",curso_completo(o)).order("ano_resultado").order("numero_unico").range(len(rows),len(rows)+499).execute().data
                rows.extend(lote)
                if len(lote)<500: break
        except Exception:
            return jsonify(error="Consulta indisponível"),503
        from collections import defaultdict
        grupos=defaultdict(list)
        for r in rows:
            if r.get("numero_unico") is not None:
                grupos[str(r.get("ano_resultado") or "Ano desconhecido")].append(float(r["numero_unico"]))
        partes=[]
        for ano,valores in sorted(grupos.items()):
            med=f"{median(valores):.2f}".replace(".",",")
            partes.append(f"{ano}: 1 relato, nota {med}." if len(valores)==1 else f"{ano}: {len(valores)} relatos, mediana {med}.")
        return jsonify(resumo=" ".join(partes) or "Ainda não há relatos identificados para esta oferta.")
