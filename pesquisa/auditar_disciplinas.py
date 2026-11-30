"""Confere a composição oficial contra os pares agregados acertos/percentual do CSV.

Uso: python pesquisa/auditar_disciplinas.py ANO arquivo.zip
"""
import argparse
import json
from collections import Counter, defaultdict
from zipfile import ZipFile

DISCIPLINAS = "lp li bio fis qui mat geo his fil soc".split()
ACERTOS = ["acertos_" + d for d in DISCIPLINAS]
PERCENTUAIS = ["porc_" + d for d in DISCIPLINAS]
FILTROS = ["SERIE_ANO", "particip_lg_cn", "particip_mat_ch", "status_nota"]


def composicao(ano, serie):
    """Questões previstas no Quadro 51/Sumário 2023 e Anexo IV (2024/25)."""
    if ano == "2023":
        itens = [20, 4, 8, 8, 8, 20, 7, 7, 4, 4]
    elif ano in ("2024", "2025"):
        if serie == "EM-1ª série":
            humanas = [8, 8, 8, 0]
        elif serie == "EM-2ª série":
            humanas = [8, 8, 0, 8]
        elif serie == "EM-3ª série":
            humanas = [7, 7, 5, 5]
        else:
            raise ValueError(f"Série desconhecida: {serie}")
        itens = [18, 6, 8, 8, 8, 18, *humanas]
    else:
        raise ValueError(f"Edição desconhecida: {ano}")
    return dict(zip(DISCIPLINAS, itens, strict=True))


def compatibilidade(dados, previstos):
    # A tolerância de 0,51 ponto percentual admite tanto o arredondamento
    # inteiro quanto uma casa decimal. Zero acerto/zero percentual não
    # distingue dois denominadores.
    pares = [(a, p, n) for (a, p), n in dados.items()]
    respostas = sum(n for _, _, n in pares)
    def fora(divisor):
        return sum(n for a, p, n in pares if a > divisor or abs(100*a/divisor-p) > .51)

    if previstos:
        candidatos = [d for d in range(1, 91) if pares and not fora(d)]
        return dict(pares=respostas, itens_previstos=previstos,
                    desvios_do_previsto=fora(previstos),
                    divisor_compativel=candidatos[0] if len(candidatos) == 1 else None)
    return dict(pares=respostas, itens_previstos=0, desvios_do_previsto=None,
                divisor_compativel=None,
                nao_zeros=sum(n for a, p, n in pares if a != 0 or p != 0))


def auditar(ano, caminho):
    import pandas as pd  # Dependência apenas da preparação offline.

    dados = defaultdict(Counter)
    totais = Counter()
    acertos_nao_aplicados_positivos = Counter()
    with ZipFile(caminho) as z:
        nome, = [nome for nome in z.namelist() if "Ensino Medio PROVAO" in nome]
        with z.open(nome) as arquivo:
            for bloco in pd.read_csv(arquivo, sep="," if ano == "2025" else ";", decimal=",",
                                     usecols=FILTROS + ACERTOS + PERCENTUAIS, chunksize=60_000):
                recorte = bloco.query("particip_lg_cn==1 and particip_mat_ch==1 and status_nota==1")
                for serie, grupo in recorte.groupby("SERIE_ANO"):
                    totais[serie] += len(grupo)
                    previstos = composicao(ano, serie)
                    for d in DISCIPLINAS:
                        acertos = grupo["acertos_" + d]
                        porc = pd.to_numeric(grupo["porc_" + d].astype("string").str.replace(",", "."))
                        if not previstos[d]:
                            acertos_nao_aplicados_positivos[serie, d] += int((acertos > 0).sum())
                        observados = pd.DataFrame(dict(acertos=acertos, percentual=porc)).value_counts()
                        dados[serie, d].update(observados.to_dict())

    relatorio = {}
    for serie, n in sorted(totais.items()):
        disciplinas = {}
        for d, itens in composicao(ano, serie).items():
            medidas = compatibilidade(dados[serie, d], itens)
            if not itens:
                medidas["acertos_positivos"] = acertos_nao_aplicados_positivos[serie, d]
            disciplinas[d] = medidas
        relatorio[serie] = dict(registros=n, disciplinas=disciplinas)
    return dict(ano=ano, series=relatorio)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ano", choices=("2023", "2024", "2025"))
    parser.add_argument("zip")
    args = parser.parse_args()
    print(json.dumps(auditar(args.ano, args.zip), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
