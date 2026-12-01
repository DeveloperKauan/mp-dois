"""Gera contrato de dados P2 sem publicar entradas individuais.

Uso: python pesquisa/gerar_pacote_p2.py insumo-restrito.json DIRETORIO
--retrato AAAA-MM-DD --gerado-em ISO8601. O JSON privado deve conter as duas abas de ingresso
2026 com as colunas I:M, em ordem [nota final, I, II, III, redação].
As saídas são reprodutíveis com o mesmo insumo, data e fontes do checkout.
"""
import argparse
import json
from collections import Counter
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from fractions import Fraction
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / "static/pesquisa"
ABAS = ("1º semestre", "2º semestre")
LIMITES = (100, 90, 90, 90, 20)
# Recortes não sobrepostos. A projeção da P1 para I=55 usava 50–60 inclusivo.
BANDAS_I = ((0, 39), (40, 49), (50, 60), (61, 69), (70, 90))
PISO_DESCRICAO = 20
EDITAIS = {
    2024: "https://midiasstoragesec.blob.core.windows.net/001/2024/08/edital-provo-paulista-1_compressed.pdf",
    2025: "https://midiasstoragesec.blob.core.windows.net/001/2025/08/edital-004-provo-paulista-seriado-sum.pdf",
    2026: ("https://stcdndev.blob.core.windows.net/lib/SEED2602/"
           "Edital-n-10---Provo-Paulista-2026-d8543432b23b459c88a1a77a19a6b83d.pdf"),
}
RETIFICACAO_2026 = ("https://stcdndev.blob.core.windows.net/lib/SEED2602/"
                    "SEED2602---RETIFICAO-DO-EDITAL-N-10_2026-de-04-de-agosto-"
                    "0f622681333c4cacaafe443228b87469.pdf")
PORTAL = "https://www.vunesp.com.br/SEED2602"
SEDUC = ("https://dados.educacao.sp.gov.br/dataset/microdados-de-alunos-do-sistema-de-avalia"
         "%C3%A7%C3%A3o-de-rendimento-escolar-do-estado-de-s%C3%A3o-paulo")


def numero(valor, limite, inteiro=False):
    if isinstance(valor, bool) or valor is None:
        return None
    try:
        n = Decimal(str(valor).strip().replace(",", "."))
    except InvalidOperation:
        return None
    if not n.is_finite() or not 0 <= n <= limite or (inteiro and n != n.to_integral_value()):
        return None
    return int(n) if inteiro else n


def mediana_inteira(valores):
    ordenados = sorted(valores)
    n = len(ordenados)
    return float(Fraction(ordenados[(n - 1) // 2] + ordenados[n // 2], 2))


def descrever_relatos(abas):
    if set(abas) != set(ABAS):
        raise ValueError("Os títulos das abas autorizadas não correspondem ao contrato.")
    total = Counter()
    completos = []
    for aba in ABAS:
        if not isinstance(abas[aba], list):
            raise ValueError("Cada aba deve conter uma lista de linhas.")
        for linha in abas[aba]:
            if not isinstance(linha, list) or len(linha) > len(LIMITES):
                raise ValueError("Use apenas as cinco colunas I:M na ordem indicada.")
            dados = list(linha) + [None] * (len(LIMITES) - len(linha))
            if not any(v is not None and str(v).strip() for v in dados):
                continue
            total["linhas_lidas"] += 1
            r = tuple(numero(valor, maximo, i in (1, 2, 3))
                      for i, (valor, maximo) in enumerate(zip(dados, LIMITES, strict=True)))
            if r[0] is not None:
                total["notas_validas"] += 1
            if None not in r:
                completos.append(r[1:4])
    total["vetores_completos"] = len(completos)
    faixas = []
    liberados = [([a, b], [v for v in completos if a <= v[0] <= b]) for a, b in BANDAS_I]
    # Não liberar a última célula via total menos células visíveis.
    # Se o residual não nulo for pequeno, suprimir também a menor célula visível.
    pequenos = [i for i, (_, v) in enumerate(liberados) if len(v) < PISO_DESCRICAO]
    residual = sum(len(liberados[i][1]) for i in pequenos)
    visiveis = [i for i in range(len(liberados)) if i not in pequenos]
    if 0 < residual < PISO_DESCRICAO and visiveis:
        pequenos.append(min(visiveis, key=lambda i: (len(liberados[i][1]), i)))
    for i, (limites, vetores) in enumerate(liberados):
        if i in pequenos:
            continue
        a, b = limites
        faixas.append({"referencia_id": f"relatos_2025_i_{a}_{b}", "I_min": a, "I_max": b,
                       "n_publicavel": len(vetores), "mediana_II": mediana_inteira([v[1] for v in vetores]),
                       "mediana_III": mediana_inteira([v[2] for v in vetores])})
    return dict(total), faixas


def regras():
    def regra(id_, conclusao, ingresso, traj, anos, pesos, uso, anexo, inicio=None, limites=None):
        etapas = [dict(etapa=nome, edicao_prova=ano, peso=peso, escala_id=escala, resolucao=res,
                       maximo=maximo, aplicavel=ano is not None)
                  for nome, ano, peso, escala, res, maximo in zip(
                      ("I", "II", "III", "redacao"), (*anos, conclusao), pesos,
                      (("acertos_90",)*3 + ("redacao_projeto_0_20",)) if limites else (None,)*4,
                      ("1", "1", "1", "0.1") if limites else (None,)*4,
                      (90, 90, 90, 20) if limites else (None,)*4, strict=True)]
        return dict(regra_id=id_, coorte_inicio=inicio, coorte_conclusao=conclusao,
                    ano_ingresso=ingresso, trajetoria=traj, etapas=etapas, uso=uso,
                    fonte_id=f"edital_{conclusao}" if not limites else "formula_comunitaria",
                    fonte=EDITAIS[conclusao] if not limites else None, referencia_documental=anexo,
                    nota_oficial_por_acertos_brutos=False,
                    escala_saida="estimativa_comunitaria_2025_0_100" if limites else None)
    inf = "informativa"
    historica = regra("comunitaria_historica_2025_v1", 2025, 2026, "regular_3_anos",
                      (2023, 2024, 2025), (15,25,35,25), "estimativa_historica", "Referência do projeto, não edital",
                      2023, True)
    historica["requisitos"] = ["totais_objetivos_em_acertos_90", "redacao_0_20_para_nota_completa"]
    return [
        regra("edital_2024_regular_quadro_i", 2024, 2025, "regular_3_anos",
              (None,2023,2024), (0,30,50,20), inf, "Anexo V, Quadro I"),
        regra("edital_2025_regular_quadro_ii", 2025, 2026, "regular_3_anos",
              (2023,2024,2025), (15,25,40,20), inf, "Anexo V, Quadro II", 2023),
        regra("edital_2025_eja_quadro_ix", 2025, 2026, "eja",
              (None,None,2025), (0,0,80,20), inf, "Anexo V, Quadro IX"),
        regra("edital_2026_regular_quadro_ii", 2026, 2027, "regular_3_anos",
              (2024,2025,2026), (25,25,30,20), inf, "Anexo V, Quadro II", 2024),
        regra("edital_2026_eja_quadro_iv", 2026, 2027, "eja",
              (None,None,2026), (0,0,80,20), inf, "Anexo V, Quadro IV"),
        # Os Quadros I e III referem-se a conclusão prevista em 2028.
        # A fonte é o edital 2026, não uma afirmação sobre futura seleção.
        dict(regra_id="edital_2026_coortes_quadro_i_iii", trajetorias=["regular_3_anos", "regular_4_anos"],
             coorte_inicio=None, coorte_conclusao=2028, ano_ingresso=None, fonte_id="edital_2026",
             fonte=EDITAIS[2026], referencia_documental="Anexo V, Quadros I e III",
             etapas=[dict(etapa=k,edicao_prova=a,peso=p,escala_id=None,resolucao=None)
                     for k,a,p in zip(("I","II","III","redacao"), (2026,2027,2028,2028),(25,25,30,20),strict=True)],
             uso=inf, nota_oficial_por_acertos_brutos=False, escala_saida=None,
             series_escolares={"regular_3_anos":[1,2,3], "regular_4_anos":[2,3,4]}),
        historica,
    ]


# Anexo I do edital 2026: datas programadas, com fonte a confirmar no momento do uso.
EVENTOS = (
    ("gabarito", "gabarito", "2026-12-07", None, "20:00"),
    ("recurso-gabarito", "recurso", "2026-12-07", None, None),
    ("resposta-gabarito", "resultado_recurso", "2026-12-14", None, None),
    ("resultado-vunesp", "desempenho_iii", "2027-01-07", None, None),
    ("recurso-desempenho", "recurso", "2027-01-07", "2027-01-08", None),
    ("listas-vunesp", "resultado_final_e_primeira_chamada_prevista", "2027-01-18", None, None),
    ("segunda-chamada", "chamada_prevista", "2027-01-26", None, None),
    ("terceira-chamada", "chamada_prevista", "2027-02-02", None, None),
    ("lista-de-chamada", "escolha_lista_de_chamada", "2027-02-10", "2027-02-14", None),
)


def eventos():
    return [{
        "evento_id": eid, "tipo": tipo, "edicao_prova": 2026,
        "ano_ingresso": 2027, "semestre": 1 if "chamada" in eid or eid == "listas-vunesp" else None,
        "instituicao": None, "inicio": inicio + "T" + hora + ":00-03:00" if hora else inicio,
        "fim": fim, "precisao_inicio": "hora" if hora else "dia", "fuso": "America/Sao_Paulo",
        "estado_fonte": "previsto", "fonte_id": "edital_2026", "url": PORTAL,
        **({"prazo_relativo": {"evento": "gabarito", "ancora": "divulgacao_efetiva", "horas": 24}}
           if eid == "recurso-gabarito" else {}),
    } for eid,tipo,inicio,fim,hora in EVENTOS] + [
        {"evento_id": eid, "tipo": tipo, "edicao_prova": 2026, "ano_ingresso": ingresso,
         "semestre": semestre, "instituicao": None, "inicio": mes, "fim": None,
         "precisao_inicio": "mes", "fuso": "America/Sao_Paulo",
         "estado_fonte": "previsto", "fonte_id": "edital_2026", "url": PORTAL}
        for eid, tipo, mes, ingresso, semestre in (
            ("escolhas-semestre-2", "escolhas", "2027-03", 2027, 2),
            ("chamada-semestre-2", "chamada_unificada", "2027-04", 2027, 2),
            ("resultado-i-ii", "desempenho_i_ii", "2027-05", None, None),
            ("recurso-i-ii", "recurso", "2027-06", None, None),
        )
    ]


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def escrever(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + "\n",
                    encoding="utf-8")


def gerar(entrada, destino, retrato, gerado_em):
    if gerado_em.utcoffset() is None:
        raise ValueError("Informe gerado_em com fuso explícito.")
    total, faixas = descrever_relatos(json.loads(entrada.read_text(encoding="utf-8")))
    destino.mkdir(parents=True, exist_ok=True)
    extras = {
        "seduc_conjunta": "projecao_conjunta.json",
        "chamadas_fuvest": "chamadas_fuvest.json",
    }
    artefatos = {
        "regras.json": {"regras": regras(), "piso_objetivo_2026": {
            "etapa": "III", "minimo": 22, "instituicoes": ["USP", "UNESP", "UNICAMP"],
            "sem_esse_piso": ["FATEC", "UNIVESP"], "fonte_id": "edital_2026",
            "referencia_documental": "§13.10", "equivale_a_aprovacao": False},
            "pesos_area_2026": {
                "ordem": ["linguagens", "matematica", "humanas", "natureza", "redacao"],
                "humanas_e_artes": [2,1,2,1,2], "exatas_e_tecnologicas": [1,3,1,2,1],
                "biologicas_e_saude": [2,1,1,3,1], "fonte_id": "edital_2026",
                "referencia_documental": "Anexo V, Quadro V", "uso": "informativo"}},

        "trajetorias.json": {
            "aprovados": {"populacao": "relatos_voluntarios_de_aprovados",
                "fonte_id": "relatos_2026_curados", "edicao_prova_final": 2025, "ano_ingresso": 2026,
                "edicoes_por_etapa": None, "trajetoria": None, "escala_id": "acertos_90_relato",
                "tipo": "descritivo_historico", "escopo": "mesmas linhas com I–III, redação e nota válidas",
                "observacao": "Relatos não verificados; as linhas não identificam pessoas únicas.",
                "piso_recorte": PISO_DESCRICAO, "selecionar_por": "banda_disjunta_de_I",
                "II_e_III_por_I": faixas, "III_por_I_e_II": None,
                "estado_conjunta": "sem_suporte"},
            "seduc": {"populacao": "participantes_com_trajetoria_pareada",
                "desfecho_ingresso": False, "fonte_id": "seduc_microdados",
                "univariada": "../previsao.json",
                "conjunta": "../" + extras["seduc_conjunta"] if (BASE / extras["seduc_conjunta"]).is_file() else None,
                "conjunta_estado": "pesquisa_exploratoria",
                "conjunta_habilitada": False},
        },
        "catalogo.json": {
            "identidade": {"alias_publico": "hash_dos_campos_local_campus_curso_turno",
                "chave_historica": ["instituicao_id","codigo_oficial","ano_ingresso","semestre"],
                "dimensoes": ["curso","instituicao","campus","turno","grupo","modalidade_reserva","modalidade_ensino","trajetoria"],
                "grupo_2026": {"A": "Rede estadual SP sob gestão Seduc", "B": "Demais redes elegíveis conforme edital, inclusive EJA",
                                "C": "Etecs do Centro Paula Souza"},
                "reservas_por_instituicao": {"USP:2027:1": ["EP", "PPI"]},
                "motivo_reservas": "Não aplicar um mapa universal de L/EP/PPI sem documentação do ciclo e da instituição."},
            "ofertas": {"artefato": "../ofertas.json", "edicao_prova": 2026, "ano_ingresso": 2027,
                        "semestre": 1, "fonte_id": "alunoon_2026", "atualizado_em": "2026-11-28T14:40:00-03:00",
                        "metricas": ["vagas_totais", "primeiras_opcoes", "escolhas_totais"],
                        "candidatos_unicos": None},
            "vagas_por_grupo_verificadas": [{
                "oferta_id": "6a1ee0bdb1bc744f", "codigo_oficial": "24010/0", "instituicao_id": "USP",
                "edicao_prova": 2026, "ano_ingresso": 2027, "semestre": 1, "total": 9,
                "por_reserva": {"EP": {"A": 3, "B": 1, "C": 1}, "PPI": {"A": 2, "B": 1, "C": 1}},
                "fonte_id": "retificacao_edital_2026", "referencia_documental": "Anexo VIII, p. 6 do PDF",
                "cobertura": "Apenas esta oferta foi transcrita; para as demais o campo é nulo."}],
            "vinculos": "../vinculos.json",
            "chamadas": {"vunesp": "../chamadas.csv", "edicao_prova": 2025,"ano_ingresso": 2026,
                         "usp_vunesp_semestre_1": [1,2,3],
                         "fuvest": "../" + extras["chamadas_fuvest"] if (BASE / extras["chamadas_fuvest"]).is_file() else None,
                         "unidade": "ocorrencias_de_convocacao",
                         "fonte_id_vunesp": "vunesp_chamadas_2025", "fonte_id_fuvest": "fuvest_chamadas_2025"},
        },
        "referencias_oferta.json": {"notas_por_oferta": [], "default": {
            "referencia": None, "menor_nota": None, "faixa": None, "n_publicavel": None,
            "motivo_publico": "sem_referencia_no_recorte"},
            "faixas_gerais": {"artefato": "../notas_relatadas_faixas.json", "fonte_id": "relatos_2026_curados", "edicao_prova": 2025,
                              "ano_ingresso": 2026, "aplica_a_oferta": False}},
        "eventos.json": {"eventos": eventos(), "confirmacao": "Datas previstas no edital; verificar publicação efetiva."},
    }
    for nome, obj in artefatos.items():
        escrever(destino / nome, {"schema_version": 1, **obj})
    origem = {
        "retificacao_edital_2026": {"url": RETIFICACAO_2026, "edicao_prova": 2026},
        "relatos_2026_curados": {"rotulo": "Coleta voluntária de aprovados do Meu Provão",
            "retrato": retrato.isoformat(), "permissao": "somente agregado protegido",
            "unidade": "linhas; não assume pessoa única", "totais": total, "deduplicacao": "nenhuma no retrato descritivo; não misturar com as rotinas de ajuste"},
        "seduc_microdados": {"url": SEDUC, "edicoes": [2023,2024,2025], "unidade": "acertos objetivos"},
        "formula_comunitaria": {"artefato": "../nota_comunidade.json", "unidade": "estimativa 0–100; não é boletim"},
        "alunoon_2026": {"url": "https://alunoon.com.br/provao/", "atribuicao": "Alunoon atribui a Vunesp",
                        "retrato": "2026-11-28T14:40:00-03:00"},
        "vunesp_chamadas_2025": {"fonte": "Editais e listas da Vunesp", "unidade": "ocorrências de convocação"},
        "fuvest_chamadas_2025": {"url": "https://www.fuvest.br/acervo-provao-paulista/", "unidade": "ocorrências de convocação"},
    }
    for ano, url in EDITAIS.items():
        origem[f"edital_{ano}"] = {"url": url, "edicao_prova": ano}
    herdados = ["2023.json", "2024.json", "2025.json", "ofertas.json", "vinculos.json", "chamadas.csv",
                "previsao.json", "nota_comunidade.json", "notas_relatadas_faixas.json"]
    herdados.extend(x for x in extras.values() if (BASE / x).is_file())
    checks = {nome: digest(destino / nome) for nome in artefatos}
    checks.update({f"../{nome}": digest(BASE / nome) for nome in herdados})
    fingerprint = sha256(json.dumps(checks, sort_keys=True).encode()).hexdigest()[:16]
    escrever(destino / "manifesto.json", {
        "schema_version": 1, "dataset_version": f"p2-{retrato.isoformat()}-{fingerprint}",
        "gerado_em": gerado_em.isoformat(timespec="seconds"),
        "revisao_gerador": {"sha256": digest(Path(__file__)), "metodo_relatos": "bandas-I-v1"},
        "arquivos_sha256": checks, "fontes": origem,
        "limites": ["Sem notas individuais", "Sem aprovação prevista", "Datas da Vunesp indicadas como previstas"],
        "unidades": {"nota_comunitaria":"0–100", "redacao_comunitaria":"0–20", "redacao_microdados":"0–10",
                     "acertos_comunitarios":"0–90; escala comparável Seduc é específica da edição/série",
                     "chamadas":"ocorrências, não pessoas únicas ou matrículas"},
    })
    return total


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("insumo_restrito", type=Path)
    p.add_argument("destino", type=Path)
    p.add_argument("--retrato", required=True, type=date.fromisoformat)
    p.add_argument("--gerado-em", required=True, type=datetime.fromisoformat)
    a = p.parse_args()
    gerar(a.insumo_restrito, a.destino, a.retrato, a.gerado_em)
