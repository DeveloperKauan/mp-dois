"""Candidatos por vaga, explicados: posição na disputa, área da prova e quantos foram chamados em 2026.

A procura conta quem marcou o curso como 1ª opção (Aluno ON, 28/11/2026) e as vagas são as do edital.
"""
from collections import defaultdict
from functools import lru_cache
import json
from pathlib import Path
from statistics import median

from analises import chave
from dados_planejamento import pacote_p2
from guia import base
from nota import areas_curso

PASTA = Path(__file__).parent / "static" / "pesquisa"
NOMES = {"USP": "USP", "UNICAMP": "Unicamp", "UNESP": "Unesp", "FATEC": "Fatec"}


@lru_cache(maxsize=1)
def _areas():
    dados = json.loads((PASTA / "areas_cursos.json").read_bytes())
    return dados["areas"], frozenset(dados["inferidas"])


@lru_cache(maxsize=1)
def _historico():
    return json.loads((PASTA / "historico_ofertas.json").read_bytes())["ofertas"]


def area_da_oferta(codigo):
    return _areas()[0].get(codigo)


def area_inferida(codigo):
    return codigo in _areas()[1]


def chamados(codigo):
    """Convocações do ingresso de 2026: lista a lista, total e vagas daquele ano."""
    linha = _historico().get(codigo)
    if not linha or not (linha["vagas"] or linha["listas"][0]):
        return None
    vagas = linha["vagas"] or linha["listas"][0]
    acumulado, passos = 0, []
    for numero, quantidade in enumerate(linha["listas"], 1):
        acumulado += quantidade
        passos.append(dict(lista=numero, novos=quantidade, total=acumulado))
    return dict(vagas=vagas, total=acumulado, alem=max(0, acumulado - vagas), listas=passos,
                ultima=max((p["lista"] for p in passos if p["novos"]), default=1),
                por_vaga=acumulado / vagas)


@lru_cache(maxsize=1)
def cursos():
    """Todas as ofertas com o que a página de cursos precisa mostrar."""
    ofertas = [o for o in base().values() if o["taxa"] is not None]
    ordem = sorted(ofertas, key=lambda o: (-o["taxa"], chave(o["nome"]), o["id"]))
    por_escola = defaultdict(int)
    dados = {}
    for posicao, o in enumerate(ordem, 1):
        por_escola[o["escola"]] += 1
        dados[o["id"]] = dict(o, universidade=NOMES[o["escola"]], area=area_da_oferta(o["id"]),
                              posicao=posicao, posicao_escola=por_escola[o["escola"]],
                              chamados=chamados(o["id"]), escolhas=sum(o["opcoes"]))
    return dados


@lru_cache(maxsize=1)
def panorama():
    """Referências para o número fazer sentido: mediana por universidade e até onde a fila andou."""
    grupos = defaultdict(list)
    for o in cursos().values():
        grupos[o["escola"]].append(o)
    escolas = {}
    for escola, itens in grupos.items():
        andou = [o["chamados"]["por_vaga"] for o in itens if o["chamados"]]
        escolas[escola] = dict(nome=NOMES[escola], cursos=len(itens), vagas=sum(o["vagas"] for o in itens),
                               mediana=median(o["taxa"] for o in itens),
                               chamados_por_vaga=median(andou) if andou else None, com_historico=len(andou))
    todas = [o["taxa"] for o in cursos().values()]
    return dict(escolas=escolas, total=len(todas), mediana=median(todas), vagas=sum(o["vagas"] for o in cursos().values()))


@lru_cache(maxsize=1)
def fonte():
    return pacote_p2()["catalogo.json"]["ofertas"]["atualizado_em"][:10]


def mesmo_curso(oferta, limite=None):
    """O mesmo curso em outras cidades e turnos, do menos ao mais disputado."""
    nome = chave(oferta["nome"]).split(" - ")[0]
    iguais = sorted((o for o in cursos().values() if chave(o["nome"]).split(" - ")[0] == nome),
                    key=lambda o: (o["taxa"], o["id"]))
    return iguais[:limite]


def comparacoes(nomes, limite=4):
    """Para a capa: poucos campi por curso, sempre com o menos e o mais disputado."""
    saida = []
    for nome in nomes:
        alvo = chave(nome)
        itens = sorted((o for o in cursos().values() if chave(o["nome"]).split(" - ")[0] == alvo),
                       key=lambda o: o["taxa"])
        vistos, campi = set(), []
        for o in itens:
            local = o["escola"], o["cidade"]
            if local not in vistos:
                vistos.add(local)
                campi.append(o)
        if len(campi) < 2:
            continue
        if len(campi) > limite:
            passo = (len(campi) - 1) / (limite - 1)
            campi = [campi[round(i * passo)] for i in range(limite)]
        saida.append(dict(nome=nome, campi=campi))
    return saida


def areas_disponiveis():
    return areas_curso()
