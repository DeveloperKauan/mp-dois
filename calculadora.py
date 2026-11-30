from math import isfinite
from flask import render_template, request

from analises import analises, ler
from edicao import AREA_ESTUDANTE, EDITAL_2026


def numero(texto, limite, inteiro=False):
    try:
        valor = float(texto.strip().replace(",", "."))
    except (ValueError, AttributeError):
        return None
    if not isfinite(valor) or not 0 <= valor <= limite or (inteiro and not valor.is_integer()):
        return None
    return int(valor) if inteiro else valor


@analises.get("/calculadora")
def calculadora():
    modo = request.args.get("modo", "final" if request.args.get("calcular") else "oficial")
    if modo not in ("final", "proxima", "oficial"):
        modo = "oficial"
    serie = request.args.get("serie", "1")
    modelo = ler("nota_comunidade.json") if modo == "final" else None
    resultado = erro = None
    if modo != "oficial" and request.args.get("calcular"):
        if modo == "final":
            limites = (90,90,90,20)
            valores = [numero(request.args.get(k), lim, lim==90)
                       for k,lim in zip(("p1","p2","p3","red"), limites)]
            if None in valores:
                erro = "Preencha as três provas com acertos inteiros de 0 a 90 e a redação com uma nota de 0 a 20."
            else:
                parcelas = [x*p/lim for x,p,lim in zip(valores,modelo["pesos"],limites)]
                resultado = dict(total=sum(parcelas), parcelas=parcelas, acertos=valores[2])
        else:
            pontos = numero(request.args.get("acertos"),90,True)
            if serie not in ("1","2") or pontos is None:
                erro = "Escolha a série e informe quantas questões você acertou, de 0 a 90."
            else:
                modelo_serie = ler("previsao.json")[serie]
                faixa = modelo_serie["pontos"].get(str(pontos))
                if faixa:
                    n,baixo,meio,alto,testados,dentro = faixa
                    largura = modelo_serie["largura"]
                    inicio = pontos//10*10 if largura=="dezenas" else max(0,pontos-largura)
                    fim = min(90,inicio+9 if largura=="dezenas" else pontos+largura)
                    resultado = dict(faixa=dict(n_treino=n,p10=baixo,mediana=meio,p90=alto,
                                                n_teste=testados,cobertura=100*dentro/testados),
                                     inicio=inicio,fim=fim, acertos=pontos)
                else:
                    erro = "Poucos estudantes tiveram esse total nas duas edições. Ainda não temos uma previsão confiável para essa faixa."
    return render_template("calculadora.html", modelo=modelo, modo=modo, serie=serie, resultado=resultado,
                           erro=erro, edital=EDITAL_2026, portal=AREA_ESTUDANTE)


@analises.get("/cartilhas")
def cartilhas():
    return render_template("cartilhas.html")
