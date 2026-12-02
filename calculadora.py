from flask import render_template, request

from analises import analises, ler
from edicao import AREA_ESTUDANTE, EDITAL_2026
from retorno import estado_minimo
from regras_provao import decimal_de_fracao, decimal_valido, parcelas_historicas, regra_informativa_2026


AREAS_ACERTOS = (("ling_iii", "Linguagens", 24), ("mat_iii", "Matemática", 18),
                 ("hum_iii", "Ciências Humanas", 24), ("nat_iii", "Ciências da Natureza", 24))
DISCIPLINAS_III = ("Linguagens", "Matemática", "Ciências Humanas", "Ciências da Natureza", "Redação")


def regras_2026():
    composicoes, areas, piso = regra_informativa_2026()
    regime = request.values.get("regime", "regular")
    if regime not in {*composicoes, "outro"}:
        regime = "outro"
    area = request.values.get("area", "")
    instituicao = request.values.get("instituicao_minimo", "")
    acertos = request.form.get("acertos_iii", "")
    minimo = erro = soma = None
    pontos = numero(acertos, 90, inteiro=True) if acertos else None
    campos = [(chave, nome, maximo, request.form.get(chave, ""))
              for chave, nome, maximo in AREAS_ACERTOS]
    tem_areas = any(valor for _, _, _, valor in campos)
    if acertos and pontos is None:
        erro = "Informe um número inteiro de 0 a 90 para os acertos do Seriado III."
    if not erro and tem_areas:
        parcelas = [numero(valor, maximo, inteiro=True) for _, _, maximo, valor in campos]
        if None in parcelas:
            erro = "Preencha as quatro áreas com acertos inteiros dentro dos limites indicados."
        elif pontos is not None and pontos != sum(parcelas):
            erro = "O total informado difere da soma das áreas. Corrija um deles ou preencha só as áreas."
        else:
            soma = pontos = sum(parcelas)
    if not erro and pontos is not None:
        estado = estado_minimo(instituicao, pontos)
        minimo = estado if estado != "sem_regra" else None
    return dict(regime=regime, composicao=composicoes.get(regime), area=area, areas=areas,
                pesos_area=tuple(zip(DISCIPLINAS_III, areas[area][1])) if area in areas else None,
                minimo=minimo, piso=piso["minimo"], erro=erro, acertos=acertos[:4], instituicao=instituicao,
                soma=soma, campos=[(c,n,m,v[:4]) for c,n,m,v in campos], tem_areas=tem_areas)


def numero(texto, limite, inteiro=False):
    return decimal_valido(texto, limite, inteiro)


def faixa_da_nota(nota, faixas):
    """A fronteira pertence à faixa seguinte; a última inclui 100."""
    for indice, faixa in enumerate(faixas):
        if faixa["de"] <= nota < faixa["ate"] or nota == faixa["ate"] == 100:
            return indice
    return None


def projecao_historica(serie, pontos):
    modelo_serie = ler("previsao.json")[serie]
    faixa = modelo_serie["pontos"].get(str(pontos))
    if not faixa:
        return None
    treino, baixo, mediana, alto, testados, dentro = faixa
    largura = modelo_serie["largura"]
    if largura == "dezenas":
        inicio = pontos // 10 * 10
        fim = min(90, inicio + 9)
    else:
        inicio = max(0, pontos - largura)
        fim = min(90, pontos + largura)
    return dict(
        faixa=dict(n_treino=treino, p10=baixo, mediana=mediana, p90=alto,
                   n_teste=testados, dentro=dentro, cobertura=100 * dentro / testados),
        inicio=inicio, fim=fim, acertos=pontos,
    )


@analises.route("/calculadora", methods=("GET", "POST"))
def calculadora():
    modo = request.values.get("modo", "final" if request.values.get("calcular") else "oficial")
    if modo not in ("final", "proxima", "oficial"):
        modo = "oficial"
    serie = request.values.get("serie", "1")
    modelo = ler("nota_comunidade.json") if modo == "final" else None
    faixas = ler("notas_relatadas_faixas.json") if modo == "final" else None
    resultado = erro = None
    if modo != "oficial" and request.form.get("calcular"):
        if modo == "final":
            limites = (90,90,90,20)
            valores = [numero(request.form.get(k), lim, lim==90)
                       for k,lim in zip(("p1","p2","p3","red"), limites)]
            if None in valores:
                erro = "Preencha as três provas com acertos inteiros de 0 a 90 e a redação com uma nota de 0 a 20."
            else:
                parcelas = parcelas_historicas(valores)
                total = sum(parcelas)
                exibido = round(decimal_de_fracao(total), 1)
                faixas_estimadas = faixas["calculo_estimativas"]["faixas"]
                indice = faixa_da_nota(total, faixas_estimadas)
                faixa = faixas_estimadas[indice] if indice is not None else None
                chave_faixa = f'{faixa["de"]}-{faixa["ate"]}' if faixa else None
                resultado = dict(total=exibido, parcelas=tuple(map(decimal_de_fracao, parcelas)),
                                 acertos=valores[2], indice=indice, chave_faixa=chave_faixa,
                                 faixa_antes_de_arredondar=indice != faixa_da_nota(exibido, faixas_estimadas))
        else:
            pontos = numero(request.form.get("acertos"),90,True)
            if serie not in ("1","2") or pontos is None:
                erro = "Escolha a série e informe quantas questões você acertou, de 0 a 90."
            else:
                resultado = projecao_historica(serie, pontos)
                if resultado is None:
                    erro = "Poucos estudantes tiveram esse total nas duas edições. Ainda não temos uma previsão confiável para essa faixa."
    from ofertas import catalogo
    oferta_origem = request.values.get("oferta_preferida")
    return render_template("calculadora.html", oferta_origem=oferta_origem if oferta_origem in catalogo() else None, modelo=modelo, modo=modo, serie=serie, resultado=resultado,
                           erro=erro, faixas=faixas, oficial=regras_2026() if modo == "oficial" else None, edital=EDITAL_2026, portal=AREA_ESTUDANTE)


@analises.get("/cartilhas")
def cartilhas():
    return render_template("cartilhas.html")
