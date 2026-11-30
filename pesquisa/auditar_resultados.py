"""Gera uma auditoria pequena usando apenas os agregados já publicados.

Uso: python pesquisa/auditar_resultados.py > static/pesquisa/auditoria.json
"""
import json
from fractions import Fraction
from pathlib import Path

DADOS = Path(__file__).resolve().parents[1] / "static" / "pesquisa"


def ler(nome):
    return json.loads((DADOS / nome).read_text(encoding="utf-8"))


def por_acertos(grupo, acertos):
    hist = {int(k): n for k, n in grupo["hist"].items()}
    total = sum(hist.values())
    if not 0 < total == grupo["completos"] <= grupo["registros"]:
        raise ValueError("Distribuição e denominador incompatíveis")
    abaixo = sum(n for k, n in hist.items() if k < acertos)
    empates = hist.get(acertos, 0)
    soma = 0
    for pontos, n in sorted(hist.items()):
        soma += n
        if soma * 2 >= total:
            break
    return dict(acertos=acertos, mediana=pontos, total=total, fora=grupo["registros"] - total,
                abaixo=abaixo, empatados=empates, acima=total-abaixo-empates)


def ranking(valores):
    posicoes = {}
    for posicao, valor in enumerate(sorted(valores, reverse=True), 1):
        posicoes.setdefault(valor, posicao)
    return [posicoes[v] for v in valores]


def preferencias(ofertas, minimo):
    selecionadas = [o for o in ofertas if o["vagas"] >= minimo]
    todas = [Fraction(sum(o["opcoes"]), o["vagas"]) for o in selecionadas]
    primeira = [Fraction(o["opcoes"][0], o["vagas"]) for o in selecionadas]
    linhas = []
    for o, t, p, rt, rp in zip(selecionadas, todas, primeira, ranking(todas), ranking(primeira)):
        linhas.append(dict(curso=o["curso"], local=o["local"], campus=o["campus"], turno=o["turno"],
                           vagas=o["vagas"], todas=sum(o["opcoes"]), primeiras=o["opcoes"][0],
                           todas_por_vaga=round(float(t), 2), primeiras_por_vaga=round(float(p), 2),
                           pos_todas=rt, pos_primeiras=rp, variacao=rt-rp))
    chave = lambda o: (o["local"], o["campus"], o["curso"], o["turno"])
    return dict(
        universo=len(linhas),
        sobem=sorted((o for o in linhas if o["variacao"] > 0), key=lambda o: (-o["variacao"], chave(o)))[:3],
        descem=sorted((o for o in linhas if o["variacao"] < 0), key=lambda o: (o["variacao"], chave(o)))[:3],
    )


def projecoes(faixas, todas):
    pontos = sorted((int(p), v) for p, v in faixas["pontos"].items())
    n = sum(l[4] for _, l in pontos)
    dentro = sum(l[5] for _, l in pontos)
    if not 0 < n <= todas:
        raise ValueError("O teste precisa contar apenas pares elegíveis")
    return dict(pares_publicados=n, pares_totais=todas, dentro=dentro,
                cobertura_percentual=round(100*dentro/n, 2), menor_ponto=pontos[0][0],
                maior_ponto=pontos[-1][0], cobertura_min=round(100*min(l[5]/l[4] for _,l in pontos), 2),
                cobertura_max=round(100*max(l[5]/l[4] for _,l in pontos), 2))


def relatorio():
    referencia = ler("ofertas.json")
    transicoes = ler("transicoes.json")
    previsoes = ler("previsao.json")
    return dict(
        desempenho_2025_3=por_acertos(ler("2025.json")["EM-3ª série"], 30),
        preferencias={minimo: preferencias(referencia["ofertas"], minimo) for minimo in (1, 5, 10)},
        projecoes={s: projecoes(faixas, transicoes[s]["pares_teste"]) for s, faixas in previsoes.items()},
    )


if __name__ == "__main__":
    print(json.dumps(relatorio(), ensure_ascii=False, separators=(",", ":")))
