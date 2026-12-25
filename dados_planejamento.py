"""Adaptadores dos dois formatos v1. A aplicação só lê agregados."""
import json
import re
from decimal import Decimal
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from urllib.parse import urlsplit

from flask import current_app, g, has_request_context


LOTE_BASE = {"versao": "acervos-publicos-2026-11", "trajetorias": {}, "referencias": {},
             "por_id": {}, "modalidades": {}}
PASTA_P2 = Path(__file__).resolve().parent / "static" / "pesquisa" / "p2"
EMBARCADO = "embarcado"
EXTERNOS = {"trajetorias.json", "referencias_oferta.json"}
P2 = EXTERNOS | {"catalogo.json", "regras.json", "eventos.json"} | {
    "../" + nome for nome in (
        "2023.json", "2024.json", "2025.json", "chamadas.csv", "chamadas_fuvest.json",
        "nota_comunidade.json", "notas_relatadas_faixas.json", "ofertas.json", "previsao.json",
        "projecao_conjunta.json", "vinculos.json",
    )
}
DIGEST = re.compile(r"[a-f0-9]{64}")


def exigir(condicao, motivo):
    if not condicao:
        raise ValueError(motivo)


def objeto_unico(pares):
    resultado = dict(pares)
    exigir(len(resultado) == len(pares), "Chave JSON duplicada.")
    return resultado


def ler_json(bruto):
    return json.loads(bruto, object_pairs_hook=objeto_unico, parse_constant=numero_invalido)


def numero_invalido(_):
    raise ValueError("Número JSON não finito.")


def texto(valor):
    return isinstance(valor, str) and bool(valor.strip())


def inteiro(valor, minimo, maximo):
    return type(valor) is int and minimo <= valor <= maximo


def manifesto_v1(pasta):
    m = ler_json((pasta / "manifesto.json").read_bytes())
    exigir(isinstance(m, dict) and inteiro(m.get("schema_version"), 1, 1)
           and texto(m.get("dataset_version")), "Manifesto incompatível.")
    exigir(("arquivos" in m) != ("arquivos_sha256" in m), "Formato de manifesto ambíguo.")
    p2 = "arquivos_sha256" in m
    hashes = m["arquivos_sha256" if p2 else "arquivos"]
    exigir(isinstance(hashes, dict) and hashes.keys() == (P2 if p2 else EXTERNOS)
           and all(isinstance(v, str) and DIGEST.fullmatch(v) for v in hashes.values()),
           "Relação de arquivos incompleta ou não reconhecida.")
    return m, hashes, p2


def arquivos_verificados(pasta, hashes, usados):
    documentos = {}
    for nome, esperado in hashes.items():
        bruto = (pasta / nome).read_bytes()
        exigir(sha256(bruto).hexdigest() == esperado, f"Hash divergente: {nome}")
        if nome in usados:
            documentos[nome] = ler_json(bruto)
    return documentos


@lru_cache(maxsize=1)
def pacote_p2():
    m, hashes, p2 = manifesto_v1(PASTA_P2)
    exigir(p2, "Pacote embarcado não é P2.")
    docs = arquivos_verificados(PASTA_P2, hashes, {
        "trajetorias.json", "catalogo.json", "regras.json", "eventos.json",
        "../chamadas_fuvest.json", "referencias_oferta.json",
    })
    return dict(docs, versao=m["dataset_version"])


def decimal_publicavel(valor):
    # Serialização canônica: sem ponto flutuante, vírgula, arredondamento ou expoente.
    return (isinstance(valor, str) and len(valor) <= 16
            and re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", valor) is not None
            and Decimal(valor) <= 100)


# Ano de cada prova nas trajetórias que um lote de projeções pode citar.
COORTES = {
    "regular_2026": (2024, 2025, 2026),
    "regular_2027": (2025, 2026, 2027),
    "regular_2028": (2026, 2027, 2028),
    "eja_2026": (None, None, 2026),
    "historico_2025": (2023, 2024, 2025),
}


def indexar(m, refs, trjs, fontes):
    from ofertas import catalogo

    exigir(isinstance(refs, list) and isinstance(trjs, list), "Coleção inválida.")
    referencias, por_id, modalidades, trajetorias = {}, {}, {}, {}
    for item in refs:
        exigir(isinstance(item, dict) and type(item.get("publicavel")) is bool,
               "Autorização de referência ausente.")
        if not item["publicavel"]:
            continue
        fonte = fontes[item["fonte_id"]]
        if not fonte["publicavel"]:
            continue
        n, nota, faixa = item["n_publicavel"], item.get("menor_nota"), item.get("faixa")
        exigir(type(n) is int and n >= 0, "Quantidade inválida.")
        if n == 0 or 2 <= n <= 9:
            continue
        if n == 1 and item.get("autorizacao_individual") is not True:
            continue
        if n >= 10 and (item.get("estabilidade_validada") is not True
                       or item.get("protecao_validada") is not True):
            continue
        exigir(texto(item.get("referencia_id")) and item.get("oferta_id") in catalogo()
               and item.get("grupo") in ("A", "B", "C") and inteiro(item.get("semestre"), 1, 2)
               and inteiro(item.get("ingresso"), 2000, 2199)
               and texto(item.get("modalidade_reserva_id")) and texto(item.get("modalidade_rotulo")),
               "Vínculo incompleto ou oferta desconhecida.")
        edicao = item.get("edicao_prova", item["ingresso"] - 1)
        exigir(inteiro(edicao, item["ingresso"] - 1, item["ingresso"] - 1),
               "Edição incompatível com o ciclo de ingresso.")
        escala = item.get("escala_id")
        usos = {"boletim_%d_0_100" % edicao: {"comparar_mesma_escala"}}
        if edicao == 2025:
            usos["estimativa_comunitaria_2025_0_100"] = {"meta_mesma_escala"}
        exigir(escala in usos and isinstance(item.get("uso"), list)
               and all(u in usos[escala] for u in item["uso"]), "Escala ou uso incompatível.")
        if n == 1:
            exigir(item["tipo"] == "relato_unico" and faixa is None and decimal_publicavel(nota),
                   "Nota individual inválida.")
        else:
            exigir(item["tipo"] == "faixa" and isinstance(faixa, dict)
                   and set(faixa) == {"de", "ate"} and all(decimal_publicavel(v) for v in faixa.values())
                   and Decimal(faixa["de"]) <= Decimal(faixa["ate"]), "Faixa inválida.")
            if item.get("autorizacao_individual") is not True:
                nota = None
            exigir(nota is None or decimal_publicavel(nota), "Extremo inválido.")
        chave = tuple(item[k] for k in ("oferta_id", "ingresso", "semestre", "grupo", "modalidade_reserva_id"))
        exigir(chave not in referencias and item["referencia_id"] not in por_id, "Referência duplicada.")
        reserva, rotulo = chave[-1], item["modalidade_rotulo"]
        exigir(modalidades.get(reserva, rotulo) == rotulo, "Rótulos conflitantes.")
        modalidades[reserva] = rotulo
        # Não repassar campos extras do insumo aos templates.
        ref = {k: item[k] for k in ("referencia_id", "oferta_id", "ingresso", "semestre", "grupo",
                                    "modalidade_reserva_id", "modalidade_rotulo", "tipo", "escala_id",
                                    "uso", "n_publicavel", "fonte_id")}
        url = fonte.get("url")
        url = urlsplit(url) if isinstance(url, str) else None
        ref.update(edicao_prova=edicao, menor_nota=nota, faixa=faixa, fonte=fonte["rotulo"],
                   fonte_url=url.geturl() if url and url.scheme == "https" and url.hostname
                   and not url.username and not url.password else None)
        referencias[chave] = por_id[item["referencia_id"]] = ref

    for item in trjs:
        exigir(isinstance(item, dict) and type(item.get("projecao_habilitada")) is bool,
               "Habilitação ausente.")
        if not item["projecao_habilitada"]:
            continue
        fonte = fontes[item["fonte_id"]]
        if not fonte["publicavel"]:
            continue
        exigir(type(item.get("n")) is int and item["n"] >= 0, "Quantidade inválida.")
        if item["n"] < 10:
            continue
        obs, etapa, meta = item["observados"], item["etapa"], item.get("meta_acertos")
        exigir(item.get("coorte") in COORTES and item["coorte"] != "eja_2026"
               and isinstance(obs, list) and len(obs) == 3 and inteiro(etapa, 2, 3)
               and obs[0] is not None and not any(v is not None for v in obs[etapa - 1:])
               and all(v is None or inteiro(v, 0, 90) for v in obs)
               and inteiro(item["valor"], 0, 90) and (meta is None or inteiro(meta, 0, 90)),
               "Trajetória incompatível.")
        ano = COORTES[item["coorte"]][etapa - 1]
        exigir(item.get("escala_id", "acertos_objetivos_0_90") == "acertos_objetivos_0_90"
               and inteiro(item.get("edicao_prova", ano), ano, ano),
               "Edição ou unidade da projeção incompatível.")
        proj = trajetorias.setdefault((item["coorte"], tuple(obs)), {})
        exigir(etapa not in proj, "Trajetória duplicada.")
        proj[etapa] = {k: item[k] for k in ("coorte", "observados", "etapa", "valor", "n", "fonte_id")}
        proj[etapa].update(fonte=fonte["rotulo"], meta_acertos=meta)

    return dict(versao=m["dataset_version"], trajetorias=trajetorias,
                referencias=referencias, por_id=por_id, modalidades=modalidades)


def validar_lote(diretorio):
    pasta = Path(diretorio)
    m, hashes, p2 = manifesto_v1(pasta)
    docs = arquivos_verificados(pasta, hashes, EXTERNOS)
    if p2:
        # Regras, catálogo e índices legados são da versão da aplicação. Nunca
        # sobrepor só parte deles ou tratar bandas históricas como projeções.
        base, fixos, _ = manifesto_v1(PASTA_P2)
        exigir(all(h == fixos[k] for k, h in hashes.items() if k != "referencias_oferta.json"),
               "Núcleo P2 diferente: promova junto com o build.")
        obj = docs["referencias_oferta.json"]
        exigir(isinstance(obj, dict) and inteiro(obj.get("schema_version"), 1, 1)
               and obj.get("faixas_gerais") == pacote_p2()["referencias_oferta.json"]["faixas_gerais"]
               and obj.get("default") == pacote_p2()["referencias_oferta.json"]["default"],
               "Contrato de ausência P2 incompatível.")
        exigir(isinstance(m.get("fontes"), dict) and all(isinstance(v, dict) for v in m["fontes"].values())
               and all(m["fontes"].get(k) == v for k, v in base["fontes"].items()),
               "As fontes do núcleo devem permanecer identificadas.")
        fontes = [dict(v, fonte_id=k) for k, v in m["fontes"].items() if v.get("publicavel") is True]
        refs, trjs = obj["notas_por_oferta"], []
    else:
        fontes = m["fontes"]
        refs, trjs = docs["referencias_oferta.json"], docs["trajetorias.json"]
    exigir(isinstance(fontes, list), "Catálogo de fontes inválido.")
    por_fonte = {}
    for f in fontes:
        exigir(isinstance(f, dict) and texto(f.get("fonte_id")) and f["fonte_id"] not in por_fonte
               and texto(f.get("rotulo")) and type(f.get("publicavel")) is bool, "Fonte inválida ou duplicada.")
        por_fonte[f["fonte_id"]] = f
    return indexar(m, refs, trjs, por_fonte)


# Somente diretórios de versão imutáveis. A ferramenta offline valida de novo,
# sem cache, antes de trocar o ponteiro; o servidor não escreve no repositório.
carregar_lote = lru_cache(maxsize=4)(validar_lote)


@lru_cache(maxsize=4)
def carregar_versao(raiz, versao):
    pasta = raiz / "versoes" / versao / "lote"
    exigir(sha256((pasta / "manifesto.json").read_bytes()).hexdigest() == versao,
           "Manifesto não corresponde à versão selecionada.")
    return validar_lote(pasta)


def lote_ativo():
    if has_request_context() and hasattr(g, "lote_planejamento"):
        return g.lote_planejamento
    caminho = current_app.config.get("PROVAO_LOTE_PUBLICO")
    lote = None
    if caminho:
        try:
            pasta = Path(caminho)
            if (pasta / "manifesto.json").is_file():
                lote = carregar_lote(pasta)
            else:
                escolha = ler_json((pasta / "ativo.json").read_bytes())
                exigir(isinstance(escolha, dict), "Seletor inválido.")
                for chave in ("atual", "anterior"):
                    versao = escolha.get(chave)
                    if versao == EMBARCADO:
                        break
                    if not isinstance(versao, str) or not DIGEST.fullmatch(versao):
                        continue
                    try:
                        lote = carregar_versao(pasta, versao)
                        break
                    except (OSError, ValueError, KeyError, TypeError):
                        current_app.logger.warning("evento=versao_lote_indisponivel")
        except (OSError, ValueError, KeyError, TypeError):
            current_app.logger.warning("evento=lote_planejamento_indisponivel")
    if lote is None:
        lote = carregar_lote(PASTA_P2)
    if has_request_context():
        g.lote_planejamento = lote
    return lote


def referencia_oferta(lote, codigo, ingresso, semestre, grupo, reserva):
    return lote["referencias"].get((codigo, ingresso, semestre, grupo, reserva))
