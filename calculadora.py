from math import ceil, isfinite
from flask import render_template, request

from analises import analises, ler
from edicao import AREA_ESTUDANTE, EDITAL_2026
from retorno import estado_minimo


PESOS_2026 = {
    "regular": (("Seriado I (2024)", 25), ("Seriado II (2025)", 25),
                ("Seriado III, múltipla escolha (2026)", 30), ("Redação (2026)", 20)),
    "eja": (("Seriado III, múltipla escolha (2026)", 80), ("Redação (2026)", 20)),
}
AREAS_2026 = {
    "humanas": ("Humanas e Artes", (2, 1, 2, 1, 2)),
    "exatas": ("Exatas e Tecnológicas", (1, 3, 1, 2, 1)),
    "biologicas": ("Biológicas e Saúde", (2, 1, 1, 3, 1)),
}
AREAS_ACERTOS = (("ling_iii", "Linguagens", 24), ("mat_iii", "Matemática", 18),
                 ("hum_iii", "Ciências Humanas", 24), ("nat_iii", "Ciências da Natureza", 24))
DISCIPLINAS_III = ("Linguagens", "Matemática", "Ciências Humanas", "Ciências da Natureza", "Redação")


def regras_2026():
    regime = request.values.get("regime", "regular")
    if regime not in {*PESOS_2026, "outro"}:
        regime = "outro"
    area = request.values.get("area", "")
    instituicao = request.values.get("instituicao_minimo", "")
    acertos = request.values.get("acertos_iii", "")
    minimo = erro = soma = None
    pontos = numero(acertos, 90, inteiro=True) if acertos else None
    campos = [(chave, nome, maximo, request.values.get(chave, ""))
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
    return dict(regime=regime, composicao=PESOS_2026.get(regime), area=area, areas=AREAS_2026,
                pesos_area=tuple(zip(DISCIPLINAS_III, AREAS_2026[area][1])) if area in AREAS_2026 else None,
                minimo=minimo, erro=erro, acertos=acertos[:4], instituicao=instituicao,
                soma=soma, campos=[(c,n,m,v[:4]) for c,n,m,v in campos], tem_areas=tem_areas)


def numero(texto, limite, inteiro=False):
    try:
        valor = float(texto.strip().replace(",", "."))
    except (ValueError, AttributeError):
        return None
    if not isfinite(valor) or not 0 <= valor <= limite or (inteiro and not valor.is_integer()):
        return None
    return int(valor) if inteiro else valor


def cenarios_meta(meta, valores, pesos):
    """Pares viáveis na fórmula histórica, com redação em décimos de ponto."""
    p1, p2, referencia, _ = valores
    acumulado = (p1 * pesos[0] + p2 * pesos[1]) / 90
    pares = []
    for acertos in range(91):
        falta = meta - acumulado - acertos * pesos[2] / 90
        decimos = max(0, ceil(falta * 200 / pesos[3] - 1e-9))
        if decimos <= 200:
            pares.append((acertos, decimos / 10))
            if decimos == 0:
                break
    if len(pares) < 2:
        return pares
    # Mostra dois caminhos próximos ao cenário do aluno.
    a = min(pares, key=lambda par: abs(par[0] - (referencia - 4)))
    b = min(pares, key=lambda par: abs(par[0] - (referencia + 4)))
    if a == b:
        i = pares.index(a)
        b = pares[i + 1 if i == 0 else i - 1]
    return sorted((a, b))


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
                   n_teste=testados, cobertura=100 * dentro / testados),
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
    meta_raw = request.form.get("meta", "").strip()
    meta = numero(meta_raw, 100) if meta_raw else None
    cenarios = None
    if modo != "oficial" and request.values.get("calcular"):
        if modo == "final":
            limites = (90,90,90,20)
            valores = [numero(request.values.get(k), lim, lim==90)
                       for k,lim in zip(("p1","p2","p3","red"), limites)]
            if None in valores:
                erro = "Preencha as três provas com acertos inteiros de 0 a 90 e a redação com uma nota de 0 a 20."
            elif meta_raw and meta is None:
                erro = "Escolha uma meta de 0 a 100 pontos."
            else:
                if meta is not None:
                    cenarios = cenarios_meta(meta, valores, modelo["pesos"])
                parcelas = [x*p/lim for x,p,lim in zip(valores,modelo["pesos"],limites)]
                total = sum(parcelas)
                indice = faixa_da_nota(round(total, 1), faixas["calculo_estimativas"]["faixas"])
                faixa = faixas["calculo_estimativas"]["faixas"][indice] if indice is not None else None
                chave_faixa = f'{faixa["de"]}-{faixa["ate"]}' if faixa else None
                resultado = dict(total=round(total, 1), parcelas=parcelas, acertos=valores[2],
                                 indice=indice, chave_faixa=chave_faixa)
        else:
            pontos = numero(request.values.get("acertos"),90,True)
            if serie not in ("1","2") or pontos is None:
                erro = "Escolha a série e informe quantas questões você acertou, de 0 a 90."
            else:
                resultado = projecao_historica(serie, pontos)
                if resultado is None:
                    erro = "Poucos estudantes tiveram esse total nas duas edições. Ainda não temos uma previsão confiável para essa faixa."
    return render_template("calculadora.html", modelo=modelo, modo=modo, serie=serie, resultado=resultado,
                           erro=erro, faixas=faixas, meta=meta, cenarios=cenarios, oficial=regras_2026() if modo == "oficial" else None, edital=EDITAL_2026, portal=AREA_ESTUDANTE)


@analises.get("/cartilhas")
def cartilhas():
    return render_template("cartilhas.html")
