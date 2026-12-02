"""Respostas verificáveis, distintas de aprovação ou probabilidade."""

from regras_provao import regra_informativa_2026


def estado_minimo(instituicao, acertos):
    instituicao = instituicao.upper()
    if instituicao == "FATECS":
        instituicao = "FATEC"
    _, _, regra = regra_informativa_2026()
    if instituicao in regra["instituicoes"]:
        return "atinge" if acertos >= regra["minimo"] else "abaixo"
    if instituicao in regra["sem_esse_piso"]:
        return "sem_piso"
    return "sem_regra"


def texto_faixa(faixa):
    if faixa["de"] == 0 and faixa["ate"] == 100:
        return "0 a 100"
    if faixa["de"] == 0:
        return f'Abaixo de {faixa["ate"]}'
    if faixa["ate"] == 100:
        return f'{faixa["de"]} a 100'
    return f'{faixa["de"]} a menos de {faixa["ate"]}'


def referencias_boletim(serie):
    faixas = serie["faixas"]
    if not faixas:
        return {"menores": None, "mediana": None}
    alvos = ((serie["n"] + 1) // 2, serie["n"] // 2 + 1)
    contagem = 0
    centrais = []
    for faixa in faixas:
        for alvo in alvos:
            if contagem < alvo <= contagem + faixa["n"]:
                centrais.append(faixa)
        contagem += faixa["n"]
    mediana = texto_faixa({"de": centrais[0]["de"], "ate": centrais[-1]["ate"]}) if centrais else None
    return {"menores": texto_faixa(faixas[0]), "mediana": mediana}


def conferir_curso(oferta, formulario, faixas):
    # Importação local para usar o mesmo leitor de números da calculadora.
    from calculadora import faixa_da_nota, numero

    tipo = formulario.get("tipo_resultado", "")
    raw = formulario.get("valor_resultado", "")
    dados = {"tipo": tipo, "valor": raw[:12]}
    if tipo == "acertos":
        valor = numero(raw, 90, inteiro=True)
        if valor is None:
            return {**dados, "erro": "Informe um total inteiro de 0 a 90 acertos no Seriado III."}
        inst = oferta["local"].split(" · ", 1)[0].strip().upper()
        estado = estado_minimo(inst, valor)
        return {**dados, "estado": estado, "numero": valor, "piso": regra_informativa_2026()[2]["minimo"]}
    if tipo == "acertos_2025":
        from analises import comparacao, distribuicao, itens_comparaveis

        serie = "EM-3ª série"
        maximo = sum(itens_comparaveis("2025", serie).values())
        valor = numero(raw, maximo, inteiro=True)
        if valor is None:
            return {**dados, "erro": f"Informe um total inteiro de 0 a {maximo} acertos na 3ª série de 2025."}
        _, hist, acumulada, total, quartis = distribuicao("2025", serie)
        posicao = comparacao(valor, hist, acumulada, total)
        if not posicao:
            return {**dados, "erro": "Não há provas suficientes para comparar."}
        return {**dados, "estado": "comparacao", "numero": valor, "total": total,
                "mediana": quartis[1], "posicao": posicao}
    if tipo == "boletim":
        valor = numero(raw, 100)
        if valor is None:
            return {**dados, "erro": "Informe a nota final de 0 a 100 do seu boletim de 2025."}
        serie = faixas["boletim_relatos"]
        indice = faixa_da_nota(valor, serie["faixas"])
        if indice is None:
            return {**dados, "erro": "Não encontramos uma faixa válida para comparar."}
        faixa = serie["faixas"][indice]
        return {**dados, "estado": "faixa", "faixa": texto_faixa(faixa), "relatos": faixa["n"], "total": serie["n"]}
    return {**dados, "erro": "Escolha se você tem acertos ou a nota final do boletim."}
