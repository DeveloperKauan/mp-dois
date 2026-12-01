"""Cálculo e navegação do planejamento seriado."""
from datetime import datetime
from decimal import Decimal, InvalidOperation
from fractions import Fraction
from functools import lru_cache
from zoneinfo import ZoneInfo

from flask import current_app, render_template, request

from analises import ANOS, analises, comparacao, distribuicao, itens_comparaveis, ler
from calculadora import PESOS_2026, projecao_historica
from dados_planejamento import lote_ativo, pacote_p2, referencia_oferta
from edicao import AREA_ESTUDANTE, EDITAL_2026, agenda_edicao
from jornada import SERIES
from ofertas import buscar_ofertas, catalogo, historico_da_oferta, identificador

CENARIOS = {
    "regular_2026": ("Regular · conclusão em 2026", (2024, 2025, 2026), 2027),
    "regular_2027": ("Regular · conclusão em 2027", (2025, 2026, 2027), 2028),
    "regular_2028": ("Regular · conclusão em 2028", (2026, 2027, 2028), 2029),
    "eja_2026": ("EJA · conclusão em 2026", (None, None, 2026), 2027),
    "historico_2025": ("Exercício histórico · prova final de 2025", (2023, 2024, 2025), 2026),
}
EDICOES_BOLETIM = {2027: 2026, 2026: 2025, 2025: 2024}
CAMPOS_ACOMPANHAMENTO = ("ingresso", "semestre", "nota", "grupo", "reserva", "q")
PADRAO = "regular_2026"
ESCALA_HISTORICA = "estimativa_comunitaria_2025_0_100"
CAMPOS_NUMERICOS = {"p1": 90, "p2": 90, "p3": 90, "red": 20, "meta": 100}
CAMPOS_CENARIO = ("coorte", *CAMPOS_NUMERICOS, "origem1", "origem2", "origem3",
                  "origem_red", "referencia", "q", "ordem", "instituicao_filtro",
                  "campus_filtro", "turno_filtro", "grupo_filtro", "reserva_filtro", "ingresso_filtro",
                  "semestre_filtro", "oferta_preferida", "voltou_catalogo")


def decimal_valido(texto, maximo=100, inteiro=False):
    texto = str(texto).strip().replace(",", ".")
    partes = texto.split(".")
    if len(texto) > 16 or len(partes) > 2 or not all(p.isascii() and p.isdigit() for p in partes):
        return None
    try:
        valor = Decimal(texto)
    except InvalidOperation:
        return None
    if not 0 <= valor <= maximo or (inteiro and valor != valor.to_integral_value()):
        return None
    return int(valor) if inteiro else valor


@lru_cache(maxsize=1)
def fatores_historicos():
    regra = next(r for r in pacote_p2()["regras.json"]["regras"]
                 if r["regra_id"] == "comunitaria_historica_2025_v1")
    return tuple(Fraction(e["peso"], e["maximo"]) for e in regra["etapas"])


def nota_historica(p1, p2, p3, redacao):
    return sum(Fraction(v) * fator for v, fator in zip((p1, p2, p3, redacao), fatores_historicos()))


def cenarios_meta(p1, p2, meta, ancora=None):
    """Fronteira de pares viáveis em décimos de redação, sem arredondar a nota."""
    pares = []
    meta = Fraction(meta)
    redacao_anterior = 201
    for p3 in range(91):
        falta = (meta - nota_historica(p1, p2, p3, 0)) * 10 / fatores_historicos()[3]
        decimos = max(0, -(-falta.numerator // falta.denominator))
        if decimos < redacao_anterior:
            redacao = Decimal(decimos) / 10
            pares.append((p3, redacao, nota_historica(p1, p2, p3, redacao)))
            redacao_anterior = decimos
        if decimos == 0:
            break
    if len(pares) <= 1:
        return pares
    if ancora is None:
        return [pares[0], pares[-1]]
    esquerda = min(range(len(pares)), key=lambda i: abs(pares[i][0] - (ancora - 4)))
    direita = min(range(len(pares)), key=lambda i: abs(pares[i][0] - (ancora + 4)))
    if esquerda == direita:
        direita = direita + 1 if direita == 0 else direita - 1
    return [pares[i] for i in sorted((esquerda, direita))]


def comparar_etapa(ano, serie, acertos):
    if str(ano) not in ANOS or acertos is None:
        return None
    ano = str(ano)
    if acertos > sum(itens_comparaveis(ano, serie).values()):
        return None
    _, hist, acumulada, n, quartis = distribuicao(ano, serie)
    posicoes = comparacao(acertos, hist, acumulada, n)
    if posicoes:
        return {"abaixo": posicoes[0][2], "mediana": quartis[1], "total": n}


def simular(coorte, valores, origens, lote):
    _, anos, ingresso = CENARIOS[coorte]
    ano_atual = datetime.now(ZoneInfo("America/Sao_Paulo")).year
    origens = ["expectativa" if ano and ano > ano_atual else origem for ano, origem in zip(anos, origens)]
    observado = tuple(v if origem == "observado" else None for v, origem in zip(valores[:3], origens))
    projecoes = lote["trajetorias"].get((coorte, observado), {}) if any(v is not None for v in observado) else {}
    etapas = []
    for indice, (ano, valor, origem) in enumerate(zip(anos, valores, origens), 1):
        projecao = projecoes.get(indice)
        comparativo = comparar_etapa(ano, SERIES[indice - 1], valor) if origem == "observado" else None
        etapas.append(dict(indice=indice, ano=ano, futura=bool(ano and ano > ano_atual), valor=valor, origem=origem, projecao=projecao, comparativo=comparativo,
                           base_comparavel=str(ano) in ANOS))
    secundaria = None
    for i in (1, 0):
        if observado[i] is not None and valores[i + 1] is None and anos[i + 1]:
            secundaria = projecao_historica(str(i + 1), observado[i])
            if secundaria:
                secundaria["etapa"] = i + 2
                secundaria["ano"] = anos[i]
            break

    p1, p2, p3, redacao, meta = valores
    total = maximo = None
    pares = []
    if coorte == "historico_2025" and p1 is not None and p2 is not None:
        maximo = nota_historica(p1, p2, 90, 20)
        if p3 is None and 3 in projecoes:
            p3 = projecoes[3]["valor"]
        if p3 is not None and redacao is not None:
            total = nota_historica(p1, p2, p3, redacao)
        if meta is not None:
            pares = cenarios_meta(p1, p2, meta, p3)
    media_meta = next((dict(etapa=i, valor=p["meta_acertos"], fonte=p["fonte"])
                       for i, p in sorted(projecoes.items())
                       if valores[i - 1] is None and p.get("meta_acertos") is not None), None)
    return dict(etapas=etapas, total=total, pares=pares, maximo=maximo, secundaria=secundaria,
                ingresso=ingresso, meta_acertos=media_meta)


@analises.app_template_filter("pontos_planejamento")
def pontos_planejamento(valor, casas=2):
    if isinstance(valor, Fraction):
        # Conversão somente para a apresentação, depois de verificar viabilidade.
        valor = Decimal(valor.numerator) / Decimal(valor.denominator)
    return f"{valor:.{casas}f}".replace(".", ",")


def estado_cenario(form):
    estado = {campo: form.get(campo, "").strip()[:160] for campo in CAMPOS_CENARIO if form.get(campo)}
    if estado.get("coorte") not in CENARIOS:
        estado["coorte"] = PADRAO
    if estado["coorte"] == "eja_2026":
        for campo in ("p1", "p2", "origem1", "origem2"):
            estado.pop(campo, None)
    if estado["coorte"] != "historico_2025":
        estado.pop("meta", None)
    return estado


def dados_cenario(estado, lote):
    erros = {}
    valores = []
    for campo, maximo in CAMPOS_NUMERICOS.items():
        bruto = estado.get(campo, "")
        valor = decimal_valido(bruto, maximo, inteiro=campo in ("p1", "p2", "p3")) if bruto else None
        if bruto and valor is None:
            unidade = "acertos inteiros" if campo in ("p1", "p2", "p3") else "pontos"
            erros[campo] = f"Informe {unidade} de 0 a {maximo}."
        valores.append(valor)
    origens = ["expectativa" if estado.get(f"origem{i}") == "expectativa" else "observado"
               for i in (1, 2, 3)]
    return simular(estado["coorte"], valores, origens, lote), erros


@analises.route("/planejar", methods=["GET", "POST"])
def planejar():
    lote = lote_ativo()
    estado = estado_cenario(request.form)
    if request.method == "GET" and request.args.get("coorte") in CENARIOS:
        estado["coorte"] = request.args["coorte"]
    ref = None
    mensagem = ""
    if request.form.get("usar_referencia"):
        ref = lote["por_id"].get(request.form["usar_referencia"])
        if ref and estado["coorte"] == "historico_2025" and ref["ingresso"] == 2026 and ref["escala_id"] == ESCALA_HISTORICA and ref.get("menor_nota") is not None and "meta_mesma_escala" in ref.get("uso", ()):
            estado.update(meta=ref["menor_nota"], referencia=ref["referencia_id"])
        else:
            mensagem = "Essa referência está em outra escala ou deixou de estar disponível."
    ref = lote["por_id"].get(estado.get("referencia"))
    if estado.get("referencia") and (not ref or estado.get("meta") != ref.get("menor_nota")
                                   or estado["coorte"] != "historico_2025"):
        ref = None
        estado.pop("referencia", None)
    resultado, erros = dados_cenario(estado, lote)
    if request.method == "POST" and not erros and not mensagem and any(
        etapa["valor"] is not None for etapa in resultado["etapas"]
    ) and not request.form.get("voltou_catalogo"):
        current_app.logger.info("evento=simulacao_concluida")
    primeira = resultado["etapas"][0]
    banda = None
    if estado["coorte"] == "historico_2025" and primeira["valor"] is not None and primeira["origem"] == "observado":
        bandas = pacote_p2()["trajetorias.json"]["aprovados"]["II_e_III_por_I"]
        banda = next((b for b in bandas if b["I_min"] <= primeira["valor"] <= b["I_max"]), None)
    oferta_preferida = catalogo().get(estado.get("oferta_preferida"))
    return render_template("planejar.html", cenarios=CENARIOS, estado=estado, resultado=resultado,
                           oferta_preferida=oferta_preferida, banda=banda,
                           erros=erros, submetido=request.method == "POST", referencia=ref,
                           mensagem=mensagem, pesos=PESOS_2026, edital=EDITAL_2026,
                           versao_dados=lote["versao"],
                           estimativas_n=ler("notas_relatadas_faixas.json")["calculo_estimativas"]["n"])


def origem_acompanhamento(form, codigo):
    """Contexto recebido da página de ingresso, enviado só no POST de retorno."""
    codigos = list(dict.fromkeys(x for x in form.getlist("acompanhar_oferta")[:4] if x in catalogo()))
    if codigo not in codigos or form.get("acompanhar_ingresso") != "2027" or form.get("acompanhar_semestre") != "1":
        return None, []
    limites = {"nota": 16, "grupo": 1, "reserva": 64, "q": 120}
    estado = {k: form.get("acompanhar_" + k, "").strip()[:limites.get(k, 4)] for k in CAMPOS_ACOMPANHAMENTO}
    return estado, codigos


@analises.route("/nota-final", methods=["GET", "POST"])
def nota_final():
    try:
        ingresso = int(request.form.get("ingresso", 2027))
    except ValueError:
        ingresso = 2027
    if ingresso not in EDICOES_BOLETIM:
        ingresso = 2027
    nota_raw = request.form.get("nota", "").strip()[:16]
    nota = decimal_valido(nota_raw) if nota_raw else None
    erro = "Informe sua nota de boletim de 0 a 100." if nota_raw and nota is None else ""
    grupo = request.form.get("grupo", "")
    grupo = grupo if grupo in ("A", "B", "C") else ""
    reserva = request.form.get("reserva", "").strip()[:64]
    semestre = 2 if request.form.get("semestre") == "2" else 1
    consulta = request.form.get("q", "").strip()[:120]
    lote = lote_ativo()
    opcoes = []
    catalogo_compativel = (ingresso, semestre) == (2027, 1)
    ids = list(dict.fromkeys(c for c in request.form.getlist("oferta") if c in catalogo())) if catalogo_compativel else []
    for codigo in ids[:4]:
        oferta = catalogo().get(codigo)
        if oferta is None:
            continue
        vinculo, chamadas = historico_da_oferta(oferta)
        ref = referencia_oferta(lote, codigo, ingresso, semestre, grupo, reserva)
        comparativo = None
        if (nota is not None and ref and ref["escala_id"] == f"boletim_{EDICOES_BOLETIM[ingresso]}_0_100"
                and ref.get("menor_nota") is not None and "comparar_mesma_escala" in ref.get("uso", ())):
            minimo = Decimal(ref["menor_nota"])
            comparativo = "Acima" if nota > minimo else "Abaixo" if nota < minimo else "Igual"
        opcoes.append(dict(codigo=codigo, oferta=oferta, vinculo=vinculo, chamadas=chamadas,
                           referencia=ref, comparativo=comparativo))
    hoje = datetime.now(ZoneInfo("America/Sao_Paulo")).date()
    datas, mensais = agenda_edicao()
    proximos = [e for e in datas if (e.ingresso, e.semestre) == (ingresso, semestre)
                and e.ultimo_dia_na_grade >= hoje]
    eventos_sem_dia = [e for e in mensais if (e.ingresso, e.semestre) == (ingresso, semestre)
                       and e.mes >= hoje.strftime("%Y-%m")]
    comum = {"resultado-vunesp", "recurso-desempenho"}
    if ingresso == 2027:
        proximos.extend(e for e in datas if e.ingresso == ingresso and e.ancora in comum
                        and e.ultimo_dia_na_grade >= hoje)
        proximos.sort(key=lambda e: (e.inicio, e.ancora != "resultado-vunesp"))
    boletim_previsto = next((e for e in proximos if e.ancora == "resultado-vunesp" and e.inicio > hoje), None)
    proximo = proximos[0] if proximos else None
    proximo_mes = eventos_sem_dia[0] if not proximo and eventos_sem_dia else None
    encontradas = [(identificador(o), o) for o in buscar_ofertas(consulta)[:12]] if consulta and catalogo_compativel else []
    return render_template("nota_final.html", ingresso=ingresso, edicoes=EDICOES_BOLETIM,
                           nota=nota, nota_raw=nota_raw, erro=erro, consulta=consulta,
                           grupo=grupo, reserva=reserva, semestre=semestre, modalidades=lote["modalidades"], opcoes=opcoes,
                           excedeu_limite=len(ids) > 4, encontradas=encontradas, catalogo_compativel=catalogo_compativel, proximos=proximos, portal=AREA_ESTUDANTE,
                           eventos_sem_dia=eventos_sem_dia, boletim_previsto=boletim_previsto,
                           proximo=proximo, proximo_mes=proximo_mes,
                           estado_acompanhamento=dict(ingresso=ingresso, semestre=semestre,
                                                      nota=nota_raw, grupo=grupo, reserva=reserva, q=consulta),
                           ids_acompanhamento=ids[:4])



@analises.post("/eventos/monitoria")
def evento_monitoria():
    evento = request.form.get("evento")
    origem = request.form.get("origem")
    if evento not in ("convite_visto", "grupo_aberto") or origem not in ("home", "resultado", "estudar"):
        return "", 400
    current_app.logger.info("evento=monitoria_%s origem=%s", evento, origem)
    return "", 204
