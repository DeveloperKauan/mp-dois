"""Leitura de um lote publicado de agregados, sem acesso às coletas originais."""
import json
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from urllib.parse import urlsplit

from flask import current_app


LOTE_BASE = {"versao": "acervos-publicos-2026-11", "trajetorias": {}, "referencias": {},
             "por_id": {}, "modalidades": {}}


PASTA_P2 = Path(__file__).resolve().parent / "static" / "pesquisa" / "p2"


@lru_cache(maxsize=1)
def pacote_p2():
    manifesto = json.loads((PASTA_P2 / "manifesto.json").read_bytes())
    if manifesto["schema_version"] != 1:
        raise ValueError("Versão de P2 incompatível.")
    documentos = {}
    usados = {"trajetorias.json", "catalogo.json", "regras.json", "eventos.json", "../chamadas_fuvest.json"}
    for nome, esperado in manifesto["arquivos_sha256"].items():
        bruto = (PASTA_P2 / nome).read_bytes()
        if sha256(bruto).hexdigest() != esperado:
            raise ValueError(f"Arquivo de P2 fora do manifesto: {nome}")
        if nome in usados:
            documentos[nome] = json.loads(bruto)
    if documentos.keys() != usados:
        raise ValueError("Pacote P2 incompleto.")
    return dict(documentos, versao=manifesto["dataset_version"])


def decimal_publicavel(valor):
    from planejamento import decimal_valido

    return isinstance(valor, str) and decimal_valido(valor) is not None


@lru_cache(maxsize=4)
def carregar_lote(diretorio):
    pasta = Path(diretorio)
    manifesto = json.loads((pasta / "manifesto.json").read_bytes())
    if manifesto["schema_version"] != 1 or not manifesto["dataset_version"]:
        raise ValueError("Versão de dados inválida.")

    def ler_verificado(nome):
        dados = (pasta / nome).read_bytes()
        if sha256(dados).hexdigest() != manifesto["arquivos"][nome]:
            raise ValueError("Arquivo de dados fora do manifesto.")
        return json.loads(dados)

    fontes = {fonte["fonte_id"]: fonte for fonte in manifesto["fontes"] if fonte.get("publicavel") is True}
    referencias = {}
    por_id = {}
    modalidades = {}
    for item in ler_verificado("referencias_oferta.json"):
        fonte = fontes.get(item["fonte_id"])
        if not fonte or item.get("publicavel") is not True or item["grupo"] not in "ABC" or len(item["grupo"]) != 1:
            continue
        n = item["n_publicavel"]
        if type(n) is not int or n < 1:
            continue
        faixa = item.get("faixa")
        nota = item.get("menor_nota")
        if item["tipo"] == "relato_unico":
            if n != 1 or faixa is not None or not decimal_publicavel(nota) or item.get("autorizacao_individual") is not True:
                continue
        elif item["tipo"] == "faixa":
            if (n < 10 or not isinstance(faixa, dict) or not all(decimal_publicavel(faixa.get(k)) for k in ("de", "ate"))
                    or item.get("estabilidade_validada") is not True):
                continue
            from decimal import Decimal
            if Decimal(faixa["de"]) > Decimal(faixa["ate"]):
                continue
            if nota is not None and (not decimal_publicavel(nota) or item.get("autorizacao_individual") is not True):
                continue
        else:
            continue
        if item["semestre"] not in (1, 2) or type(item["ingresso"]) is not int or not item["modalidade_reserva_id"]:
            continue
        chave = (item["oferta_id"], item["ingresso"], item["semestre"], item["grupo"], item["modalidade_reserva_id"])
        if chave in referencias or item["referencia_id"] in por_id:
            raise ValueError("Referência duplicada.")
        url = fonte.get("url")
        if not isinstance(url, str) or urlsplit(url).scheme != "https":
            url = None
        ref = dict(item, fonte=fonte["rotulo"], fonte_url=url)
        referencias[chave] = ref
        por_id[item["referencia_id"]] = ref
        modalidades[item["modalidade_reserva_id"]] = item["modalidade_rotulo"]

    trajetorias = {}
    for item in ler_verificado("trajetorias.json"):
        fonte = fontes.get(item["fonte_id"])
        if not fonte or item.get("projecao_habilitada") is not True:
            continue
        chaves = tuple(item["observados"])
        etapa, valor = item["etapa"], item["valor"]
        if (len(chaves) != 3 or etapa not in (2, 3) or not any(v is not None for v in chaves)
                or any(v is not None and (type(v) is not int or not 0 <= v <= 90) for v in chaves)
                or any(v is not None for v in chaves[etapa - 1:]) or chaves[0] is None
                or type(valor) is not int or not 0 <= valor <= 90
                or type(item["n"]) is not int or item["n"] < 10):
            continue
        meta = item.get("meta_acertos")
        if meta is not None and (type(meta) is not int or not 0 <= meta <= 90):
            continue
        projecoes = trajetorias.setdefault((item["coorte"], chaves), {})
        if etapa in projecoes:
            raise ValueError("Trajetória duplicada.")
        projecoes[etapa] = dict(item, fonte=fonte["rotulo"])

    return dict(versao=manifesto["dataset_version"], trajetorias=trajetorias,
                referencias=referencias, por_id=por_id, modalidades=modalidades)


def lote_ativo():
    caminho = current_app.config.get("PROVAO_LOTE_PUBLICO")
    if not caminho:
        pacote = pacote_p2()
        return dict(LOTE_BASE, versao=pacote["versao"])
    try:
        return carregar_lote(caminho)
    except (OSError, ValueError, KeyError, TypeError):
        current_app.logger.error("evento=lote_planejamento_indisponivel")
        return LOTE_BASE


def referencia_oferta(lote, codigo, ingresso, semestre, grupo, reserva):
    return lote["referencias"].get((codigo, ingresso, semestre, grupo, reserva))
