"""Cálculo e navegação do planejamento seriado."""
from datetime import datetime
from decimal import Decimal
from fractions import Fraction
from zoneinfo import ZoneInfo

from flask import current_app, render_template, request

from analises import ANOS, analises, comparacao, distribuicao, itens_comparaveis, ler
from calculadora import projecao_historica
from dados_planejamento import lote_ativo, pacote_p2, referencia_oferta
from edicao import AREA_ESTUDANTE, EDITAL_2026, eventos_ingresso
from jornada import SERIES
from ofertas import CAMPOS_SEGUNDA, buscar_ofertas, catalogo, historico_da_oferta, identificador
from regras_provao import decimal_de_fracao, decimal_valido, fatores_historicos, parcelas_historicas

CENARIOS = {
    "regular_2026": ("Regular · conclusão em 2026", (2024, 2025, 2026), 2027),
    "regular_2027": ("Regular · conclusão em 2027", (2025, 2026, 2027), 2028),
    "regular_2028": ("Regular · conclusão em 2028", (2026, 2027, 2028), 2029),
    "eja_2026": ("EJA · conclusão em 2026", (None, None, 2026), 2027),
    "historico_2025": ("Exercício histórico · prova final de 2025", (2023, 2024, 2025), 2026),
}
# Sem edição identificada, o plano não entra no cadastro de regras e projeções.
TRAJETORIAS = {**CENARIOS, "manual": ("Não sei a edição ou não encontrei minha trajetória", (None,) * 3, None)}
EDICOES_BOLETIM = {2027: 2026, 2026: 2025, 2025: 2024}
CAMPOS_ACOMPANHAMENTO = ("ingresso", "semestre", "nota", "grupo", "reserva", "q")
PADRAO = "regular_2026"
ESCALA_HISTORICA = "estimativa_comunitaria_2025_0_100"
CAMPOS_NUMERICOS = {"p1": 90, "p2": 90, "p3": 90, "red": 20, "meta": 100}
# Objetivos de treino escolhidos pelo estudante: não são entradas da fórmula.
PRATICAS_REDACAO = {
    "tese": ("Formular minha tese", "Escreva uma frase que responda à pergunta do tema e defenda uma posição."),
    "argumento": ("Explicar um argumento", "Escolha um exemplo e explique por que ele sustenta sua opinião."),
    "reescrita": ("Reescrever um trecho", "Encurte uma frase sem perder a ideia. Compare sua versão com a original."),
}
CAMPOS_CENARIO = ("coorte", *CAMPOS_NUMERICOS, "meta_pessoal_iii", "pratica_redacao", "origem1", "origem2", "origem3",
                  "origem_red", "referencia", "q", "ordem", "instituicao_filtro",
                  "campus_filtro", "turno_filtro", "grupo_filtro", "reserva_filtro", "ingresso_filtro",
                  "semestre_filtro", "grupo_vagas", "reserva_vagas", "pagina", "item_lista",
                  "oferta_preferida", "voltou_catalogo", *CAMPOS_SEGUNDA)


def nota_historica(p1, p2, p3, redacao):
    return sum(parcelas_historicas((p1, p2, p3, redacao)))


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
    # O campo no planejamento recebe um total de 0 a 90 sem distinguir
    # itens que entraram nos percentuais da Seduc. Não transportar uma soma
    # bruta para um recorte menor, mesmo que o número caiba nele.
    if sum(itens_comparaveis(ano, serie).values()) != 90:
        return None
    _, hist, acumulada, n, quartis = distribuicao(ano, serie)
    posicoes = comparacao(acertos, hist, acumulada, n)
    if posicoes:
        return {"abaixo": posicoes[0][2], "mediana": quartis[1], "total": n}


def simular(coorte, valores, origens, lote):
    if coorte == "manual":
        etapas = [dict(indice=i, ano=None, futura=False, valor=valor, origem=origem,
                       projecao=None, comparativo=None, base_comparavel=False)
                  for i, (valor, origem) in enumerate(zip(valores[:3], origens), 1)]
        return dict(etapas=etapas, total=None, pares=[], maximo=None, secundaria=None,
                    ingresso=None, meta_acertos=None)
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
        if observado[i] is not None and not any(v is not None for v in valores[i + 1:3]) and anos[i + 1]:
            # Use o dado mais recente, mas só se sua escala conhecida for
            # compatível com o treino de 2023/2024. Não volte à etapa anterior.
            if str(anos[i]) in ANOS and sum(itens_comparaveis(str(anos[i]), SERIES[i]).values()) != 90:
                break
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
    return f"{decimal_de_fracao(valor):.{casas}f}".replace(".", ",")


def estado_cenario(form):
    estado = {campo: form.get(campo, "").strip()[:160] for campo in CAMPOS_CENARIO if form.get(campo)}
    if estado.get("coorte") not in TRAJETORIAS:
        estado["coorte"] = PADRAO
    if estado["coorte"] == "manual":
        for campo in ("referencia", "red", "origem_red"):
            estado.pop(campo, None)
    if estado["coorte"] == "eja_2026":
        for campo in ("p1", "p2", "origem1", "origem2"):
            estado.pop(campo, None)
    if estado["coorte"] != "historico_2025":
        estado.pop("meta", None)
    else:
        estado.pop("meta_pessoal_iii", None)
        estado.pop("pratica_redacao", None)
    if estado.get("pratica_redacao") not in PRATICAS_REDACAO:
        estado.pop("pratica_redacao", None)
    return estado


@analises.app_template_global()
def meta_pessoal_do_cenario(estado):
    """Uma meta manual de acertos não é nota do curso nem projeção de etapa."""
    return decimal_valido(estado.get("meta_pessoal_iii", ""), 90, inteiro=True)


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
    resultado = simular(estado["coorte"], valores, origens, lote)
    meta = estado.get("meta_pessoal_iii", "")
    resultado["meta_pessoal_iii"] = meta_pessoal_do_cenario(estado)
    if meta and resultado["meta_pessoal_iii"] is None:
        erros["meta_pessoal_iii"] = "Escolha uma meta inteira de 0 a 90 acertos."
    return resultado, erros


@analises.route("/planejar", methods=["GET", "POST"])
def planejar():
    lote = lote_ativo()
    estado = estado_cenario(request.form)
    if request.method == "GET" and request.args.get("coorte") in TRAJETORIAS:
        estado["coorte"] = request.args["coorte"]
    coorte_informada = (request.form if request.method == "POST" else request.args).get("coorte")
    escolher = coorte_informada not in TRAJETORIAS and not request.form.get("usar_referencia")
    nova = request.form.get("nova_coorte") if request.form.get("trocar_trajetoria") else None
    trocou = nova in TRAJETORIAS and nova != estado["coorte"]
    if trocou:
        # Nenhum par de trajetórias cadastradas compartilha uma etapa de mesma
        # série, edição e regime. Objetivos pessoais e a consulta não são resultados.
        provas = {*CAMPOS_NUMERICOS, "origem1", "origem2", "origem3", "origem_red", "referencia", "voltou_catalogo"}
        estado = estado_cenario({**{k: v for k, v in estado.items() if k not in provas}, "coorte": nova})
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
    if request.form.get("inicio") == "1" and not erros and not any(estado.get(k) for k in ("p1", "p2", "p3")):
        erros["p1"] = "Informe os acertos de pelo menos uma das provas."
    if request.method == "POST" and not erros and not mensagem and any(
        etapa["valor"] is not None for etapa in resultado["etapas"]
    ) and not request.form.get("voltou_catalogo") and not request.form.get("voltou_oficina"):
        from metricas_produto import registrar

        registrar("simulacao_resultado", "geral")
    primeira = resultado["etapas"][0]
    banda = None
    if estado["coorte"] == "historico_2025" and primeira["valor"] is not None and primeira["origem"] == "observado":
        bandas = pacote_p2()["trajetorias.json"]["aprovados"]["II_e_III_por_I"]
        banda = next((b for b in bandas if b["I_min"] <= primeira["valor"] <= b["I_max"]), None)
    oferta_preferida = catalogo().get(estado.get("oferta_preferida"))
    return render_template("planejar.html", cenarios=TRAJETORIAS, estado=estado, resultado=resultado,
                           oferta_preferida=oferta_preferida, banda=banda,
                           erros=erros, escolher=escolher, praticas_redacao=PRATICAS_REDACAO,
                           trocou=trocou, submetido=request.method == "POST" and not escolher
                           and (not request.form.get("trocar_trajetoria") or (nova in TRAJETORIAS and not trocou)), referencia=ref,
                           mensagem=mensagem, edital=EDITAL_2026,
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
    form = request.form  # Nota e escolhas entram apenas no corpo do POST.
    # O mesmo formulário pode abrir uma ficha. O namespace existente também
    # leva o que acabou de ser digitado, sem depender de salvar antes ou de JS.
    prefixo = "acompanhar_" if "acompanhar_ingresso" in form else ""

    def campo(nome, padrao=""):
        return form.get(prefixo + nome, padrao)

    acao = form.get("acao", "")
    ingresso_raw, semestre_raw = campo("ingresso", "2027"), campo("semestre", "1")
    if acao == "periodo":
        ingresso_raw = form.get("novo_ingresso", ingresso_raw)
        semestre_raw = form.get("novo_semestre", semestre_raw)
    ingresso = next((a for a in EDICOES_BOLETIM if str(a) == ingresso_raw), 2027)
    semestre = 2 if semestre_raw == "2" else 1
    mudou_ano = False
    atual = catalogo()
    limite = 4

    def ids_validos(nome):
        return list(dict.fromkeys(c for c in form.getlist(nome) if c in atual))

    if acao == "restaurar_periodo":
        ingresso, semestre = 2027, 1
    catalogo_compativel = (ingresso, semestre) == (2027, 1)
    ids_originais = ids_validos(prefixo + "oferta")
    pendentes = ids_validos("oferta_pausada")[:limite]
    periodo_original = form.get("origem_ingresso"), form.get("origem_semestre")
    if acao in ("periodo", "restaurar_periodo") and periodo_original[0]:
        mudou_ano = periodo_original[0] != str(ingresso)
    if catalogo_compativel:
        ids = ids_originais if periodo_original in (("2027", "1"), (None, None)) else pendentes
        pendentes = []
    else:
        # Preserva um rascunho de 2027/1 ao olhar outro período. Nunca
        # apresenta as opções como se fossem da edição que está aberta.
        if periodo_original == ("2027", "1"):
            pendentes = ids_originais[:limite]
        ids = []

    lote = lote_ativo()
    texto_nota = campo("nota").strip()
    limpar_nota = acao == "limpar_nota" or mudou_ano
    nota_raw = "" if limpar_nota else texto_nota[:16]
    nota = decimal_valido(texto_nota) if nota_raw else None
    erro = "Informe a nota final do boletim, de 0 a 100, ou deixe em branco." if nota_raw and nota is None else ""
    grupo = campo("grupo")
    grupo = grupo if grupo in ("A", "B", "C") and not mudou_ano else ""
    reserva = campo("reserva").strip()[:64]
    reserva = reserva if reserva in lote["modalidades"] and not mudou_ano else ""
    consulta = campo("q").strip()[:120]
    if acao == "limpar_busca":
        consulta = ""

    adicionar, remover = form.get("adicionar"), form.get("remover")
    excedeu_limite = len(ids) > limite
    ids = ids[:limite]
    mensagem = "Opções de 2027/1 retomadas." if ids and acao == "restaurar_periodo" else ""
    if catalogo_compativel:
        if remover:
            if remover in ids:
                ids.remove(remover)
                mensagem = "Opção removida."
            else:
                mensagem = "Essa opção já não está no acompanhamento."
        elif adicionar:
            if adicionar not in atual:
                mensagem = "Essa oferta não está disponível neste catálogo. Faça outra busca."
            elif adicionar in ids:
                mensagem = "Esta opção já está no acompanhamento."
            elif len(ids) == limite:
                excedeu_limite = True
            else:
                ids.append(adicionar)
                mensagem = "Opção adicionada."

    opcoes = []
    for codigo in ids:
        oferta = atual[codigo]
        vinculo, chamadas = historico_da_oferta(oferta)
        ref = referencia_oferta(lote, codigo, ingresso, semestre, grupo, reserva)
        comparativo = None
        if (nota is not None and ref and ref["escala_id"] == f"boletim_{EDICOES_BOLETIM[ingresso]}_0_100"
                and "comparar_mesma_escala" in ref.get("uso", ())):
            if ref.get("faixa"):
                menor, maior = (Decimal(ref["faixa"][k]) for k in ("de", "ate"))
                comparativo = ("Abaixo da faixa relatada" if nota < menor else
                               "Acima da faixa relatada" if nota > maior else "Dentro da faixa relatada")
            elif ref.get("menor_nota") is not None:
                minimo = Decimal(ref["menor_nota"])
                comparativo = ("Acima da nota relatada" if nota > minimo else
                               "Abaixo da nota relatada" if nota < minimo else "Igual à nota relatada")
        opcoes.append(dict(codigo=codigo, oferta=oferta, vinculo=vinculo, chamadas=chamadas,
                           referencia=ref, comparativo=comparativo))
    hoje = datetime.now(ZoneInfo("America/Sao_Paulo")).date()
    proximos, eventos_sem_dia = eventos_ingresso(ingresso, semestre, hoje)
    boletim_previsto = any(e.ancora == "resultado-vunesp" and not e.publicado for e in proximos)
    proximo = proximos[0] if proximos else None
    proximo_mes = eventos_sem_dia[0] if not proximo and eventos_sem_dia else None
    encontradas = [(identificador(o), o) for o in buscar_ofertas(consulta, "curso")] if consulta and catalogo_compativel else []
    novas = [(codigo, o) for codigo, o in encontradas if codigo not in ids]
    return render_template(
        "nota_final.html", ingresso=ingresso, edicoes=EDICOES_BOLETIM, nota=nota,
        nota_raw=nota_raw, erro=erro, consulta=consulta, grupo=grupo, reserva=reserva,
        semestre=semestre, modalidades=lote["modalidades"], opcoes=opcoes,
        excedeu_limite=excedeu_limite, encontradas=novas[:8], total_busca=len(novas),
        so_escolhidas=bool(encontradas and not novas), catalogo_compativel=catalogo_compativel,
        proximos=proximos, portal=AREA_ESTUDANTE, eventos_sem_dia=eventos_sem_dia,
        boletim_previsto=boletim_previsto, proximo=proximo, proximo_mes=proximo_mes,
        ids_acompanhamento=ids, pendentes=pendentes, limite=limite, mensagem=mensagem,
        acao=acao, aviso_ano=mudou_ano and bool(texto_nota),
        focar_erro=erro and acao == "acompanhar" and not (adicionar or remover),
    )


@analises.post("/eventos/monitoria")
def evento_monitoria():
    from metricas_produto import ORIGENS_MONITORIA, registrar

    evento = request.form.get("evento")
    origem = request.form.get("origem")
    if evento not in ("convite_visto", "grupo_aberto") or origem not in ORIGENS_MONITORIA:
        return "", 400
    registrar("convite_aberto" if evento == "grupo_aberto" else "convite_visto", origem)
    return "", 204
