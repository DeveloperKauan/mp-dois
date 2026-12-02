"""Integra a ponte B04 no catálogo legado P2, sem acessar relatos ou gerar dados brutos."""
import argparse
from collections import Counter
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path

if __package__:
    from .vagas_grupo import CAT_SHA, FONTE_PDF, IES, PDF_SHA, VERSAO, conferir, id_publico, vincular
else:
    from vagas_grupo import CAT_SHA, FONTE_PDF, IES, PDF_SHA, VERSAO, conferir, id_publico, vincular

PONTE_SHA = "7912305b8984d20be3b8f49e17d99588ba080132b1f8ea4a907960050664c3e6"
ANEXOS = {"USP": "VIII", "UNESP": "IX", "UNICAMP": "X", "FATEC": "XII"}
FONTE_ID = "retificacao_edital_2026"
LISTA = "vagas_por_grupo_verificadas"
COBERTURA = "cobertura_vagas_por_grupo"


def digest(raw):
    return sha256(raw).hexdigest()


def json_bytes(obj, indent=2):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=indent, allow_nan=False)


def catalogo_bytes(obj):
    # Uma linha por alocação: permite comparar os dados por oferta e evita repetir a
    # estrutura visual mais de 900 vezes. Continua sendo um único JSON schema v1.
    campos = []
    for k, v in sorted(obj.items()):
        corpo = json_bytes(v).replace("\n", "\n  ") if k != LISTA else (
            "[\n" + ",\n".join("    " + json_bytes(row, indent=None) for row in v) + "\n  ]"
        )
        campos.append("  " + json_bytes(k) + ": " + corpo)
    return ("{\n" + ",\n".join(campos) + "\n}\n").encode()


def aplicar(cat, escolha, ponte):
    cat = deepcopy(cat)
    oficiais = ponte["oficiais"]
    publicas = {id_publico(r): r for r in escolha["ofertas"]}
    index = {(r["instituicao"],r["codigo"]): r for r in oficiais}
    vinculos = ponte["vinculos"]
    conferir(len(publicas) == len(index) == 925 and vinculos == vincular(escolha["ofertas"], oficiais),
             "O vínculo da ponte não corresponde ao retrato do catálogo.")
    regra = ponte["fontes"]["vagas"]
    conferir(regra["url"] == FONTE_PDF and regra["sha256"] == PDF_SHA, "PDF de origem não confere.")
    periodo = {"edicao_prova": ponte["prova"], "ano_ingresso": ponte["ingresso"], "semestre": ponte["semestre"]}
    conferir(periodo == {k: cat["ofertas"][k] for k in periodo} == {"edicao_prova": 2026, "ano_ingresso": 2027, "semestre": 1},
             "Períodos de provas/ofertas não coincidem.")
    oficial_por_ies, verificado_por_ies, vagas_por_ies, sem_vinculo = Counter(), Counter(), Counter(), Counter()
    for row in oficiais:
        oficial_por_ies[row["instituicao"]] += row["total"]
    alocacoes = []
    for id_, vinculo in sorted(vinculos.items()):
        ies, codigo, status = (vinculo[k] for k in ("instituicao", "codigo", "status"))
        if status != "exato":
            conferir(codigo is None and status in {"ambiguo", "ausente"}, "Vínculo sem evidência recebeu código.")
            sem_vinculo[ies,status] += 1
            continue
        r = index[ies,codigo]
        conferir(r["total"] == publicas[id_]["vagas"], f"Total não reconciliado: {id_}.")
        verificado_por_ies[ies] += 1
        vagas_por_ies[ies] += r["total"]
        alocacoes.append({"oferta_id": id_, "codigo_oficial": codigo, "instituicao_id": ies,
                          **periodo, "total": r["total"], "por_reserva": r["por_reserva"], "fonte_id": FONTE_ID,
                          "referencia_documental": f"Anexo {ANEXOS[ies]}, p. {r['pagina_pdf']} do PDF",
                          "cobertura": "vagas_iniciais"})
    legados = {row["oferta_id"]: {k:v for k,v in row.items() if k != "cobertura"} for row in cat[LISTA]}
    novos = {row["oferta_id"]: {k:v for k,v in row.items() if k != "cobertura"} for row in alocacoes}
    conferir("6a1ee0bdb1bc744f" in legados and legados.items() <= novos.items(), "Alocação legada mudou.")
    conferir(COBERTURA not in cat and len(alocacoes) == 925 and sum(vagas_por_ies.values()) == 10675,
             "Pacote base incorreto ou cobertura diferente do lote B04 validado.")
    cat["identidade"]["reservas_por_instituicao"].update({f"{ies}:2027:1": ["EP", "PPI"] for ies in ANEXOS})
    cat[LISTA] = alocacoes
    cat[COBERTURA] = {
        **periodo, "fonte_id": FONTE_ID, "unidade": "vagas_iniciais", "ofertas_oficiais": 925,
        "ofertas_com_vinculo": len(alocacoes), "ofertas_sem_vinculo": sum(sem_vinculo.values()),
        "vagas_oficiais": sum(oficial_por_ies.values()), "vagas_com_vinculo": sum(vagas_por_ies.values()),
        "vagas_sem_vinculo": sum(oficial_por_ies.values()) - sum(vagas_por_ies.values()),
        "sem_vinculo_nao_equivale_a_zero": True, "procura_por_grupo_ou_reserva": None,
        "instituicoes": {i: {"ofertas_oficiais": n, "vagas_oficiais": oficial_por_ies[i],
                            "ofertas_com_vinculo": verificado_por_ies[i], "vagas_com_vinculo": vagas_por_ies[i],
                            "ofertas_ambiguas": sem_vinculo[i,"ambiguo"], "ofertas_ausentes": sem_vinculo[i,"ausente"]}
                         for i,(n,_) in IES.items()},
    }
    return cat


def preparar(pasta, entrada):
    ponte_raw = entrada.read_bytes()
    conferir(digest(ponte_raw) == PONTE_SHA, "A ponte não é o lote B04 aprovado para preparar.")
    ponte = json.loads(ponte_raw)
    m = json.loads((pasta / "manifesto.json").read_bytes())
    hashes = m["arquivos_sha256"]
    conferir(m["schema_version"] == 1 and hashes["../ofertas.json"] == CAT_SHA, "Manifesto incompatível com o retrato.")
    conferir("b04_vagas_grupo" not in m["revisao_gerador"] and ponte["versao_gerador"] == VERSAO,
             "É necessário o P2 anterior à integração B04.")
    cat_raw = (pasta / "catalogo.json").read_bytes()
    escolhas_raw = (pasta / "../ofertas.json").read_bytes()
    conferir(digest(cat_raw) == hashes["catalogo.json"] and digest(escolhas_raw) == CAT_SHA,
             "Arquivos base não correspondem aos hashes.")
    fontes = m["fontes"]
    conferir(fontes[FONTE_ID]["url"] == ponte["fontes"]["vagas"]["url"] and
             fontes["alunoon_2026"]["url"] == ponte["fontes"]["escolhas"]["url"],
             "Fontes divergentes do catálogo base.")
    novo = catalogo_bytes(aplicar(json.loads(cat_raw), json.loads(escolhas_raw), ponte))
    anterior = m["dataset_version"]
    retrato, sep, fingerprint = anterior.rpartition("-")
    conferir(sep and retrato.startswith("p2-") and digest(json.dumps(hashes, sort_keys=True).encode())[:16] == fingerprint,
             "Versão base não corresponde à impressão digital do P2.")
    m["revisao_gerador"]["b04_vagas_grupo"] = {
        "metodo": VERSAO, "sha256": digest(Path(__file__).read_bytes()), "sha256_ponte_offline": PONTE_SHA,
        "dataset_version_base": anterior, "sha256_catalogo_base": hashes["catalogo.json"],
    }
    fontes[FONTE_ID].update({"sha256_documento": PDF_SHA, "data_retificacao": ponte["fontes"]["vagas"]["data"]})
    hashes["catalogo.json"] = digest(novo)
    m["dataset_version"] = retrato + "-" + digest(json.dumps(hashes, sort_keys=True).encode())[:16]
    return novo, (json_bytes(m) + "\n").encode()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("p2_base", type=Path)
    p.add_argument("ponte_b04", type=Path)
    p.add_argument("saida", type=Path, help="Novo diretório de trabalho para os dois arquivos candidatos")
    a = p.parse_args()
    cat, manifesto = preparar(a.p2_base, a.ponte_b04)
    a.saida.mkdir()
    (a.saida / "catalogo.json").write_bytes(cat)
    (a.saida / "manifesto.json").write_bytes(manifesto)


if __name__ == "__main__":
    main()
