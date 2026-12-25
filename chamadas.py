"""Listas do ingresso de 2026: quantas pessoas cada curso chamou, lista a lista.

Cada linha é uma convocação, não uma pessoa nem uma matrícula: quem aparece em duas listas conta duas vezes.
As listas 4 a 6 da USP foram publicadas pela Fuvest sem o grupo de vagas.
"""
from collections import Counter
from functools import lru_cache

from flask import request

from analises import chave, indice_chamadas, ler
import disputa
from ofertas import relevancia_curso, termos_de_busca

ESCOLAS = {**disputa.NOMES, "UNIVESP": "Univesp"}
GRUPOS = {"A": "Escola estadual", "C": "Etec", "B": "Outra pública ou EJA"}
LIMITE = 24


@lru_cache(maxsize=1)
def _cursos_ligados():
    """Curso de 2027 ligado a cada código de 2026, quando código, nome e turno batem.

    A Fatec usa o mesmo código e o mesmo nome nos dois semestres, então a ligação vale para os dois.
    """
    return {(curso["escola"], curso["chamados"]["codigo"]): curso
            for curso in disputa.cursos().values() if curso["chamados"]}


@lru_cache(maxsize=1)
def _polos():
    """Na Univesp, os três primeiros dígitos do código são o polo. Um deles, o 307, não está no edital."""
    return ler("polos_univesp.json")


@lru_cache(maxsize=1)
def _indice():
    linhas = []
    for (semestre, escola, codigo), (nome, busca, contagens) in indice_chamadas().items():
        curso = _cursos_ligados().get((escola, codigo))
        if curso:
            nome, onde = curso["rotulo"], f'{curso["onde"]}, {curso["quando"]}'
        elif escola == "UNIVESP":
            nome, onde = nome.replace("Bacharel em ", "").replace("Tecnólogo em ", ""), _polos().get(codigo[:3], f"polo {codigo[:3]}") + ", a distância"
        else:
            onde = ""
        linhas.append(dict(semestre=semestre, escola=escola, codigo=codigo, curso=curso, nome=nome, onde=onde,
                           busca=f"{busca} {chave(nome)} {chave(onde)}", contagens=contagens))
    return sorted(linhas, key=lambda x: (chave(x["nome"]), not x["onde"], x["escola"], chave(x["onde"]), x["semestre"]))


def _passos(contagens):
    """[(lista, novos, total até ali)], incluindo as listas do meio em que o curso não apareceu."""
    ultima, acumulado, passos = max(map(int, contagens)), 0, []
    for numero in range(1, ultima + 1):
        novos = contagens.get(str(numero), 0)
        acumulado += novos
        passos.append(dict(lista=numero, novos=novos, total=acumulado))
    return passos


@lru_cache(maxsize=1)
def panorama():
    """O ingresso de 2026 inteiro, por semestre, e em quantos cursos a lista passou das vagas."""
    soma = {"1": Counter(), "2": Counter()}
    for x in _indice():
        for (lista, _), n in x["contagens"].items():
            soma[x["semestre"]][lista] += n
    ligados = [c for c in disputa.cursos().values() if c["chamados"]]
    return dict(semestres={s: _passos(c) for s, c in soma.items()}, ligados=len(ligados),
                andaram=sum(c["chamados"]["alem"] > 0 for c in ligados),
                destaques=sorted((c for c in ligados if c["chamados"]["vagas"] >= 5),
                                 key=lambda c: (-c["chamados"]["por_vaga"], c["rotulo"]))[:8])


def escala(totais):
    """Quantas pessoas por coluna e quantas colunas cabem na raia mais cheia (uma a mais para a 1ª lista)."""
    total = max(totais, default=0)
    por = 3 if total <= 60 else 5 if total <= 120 else 10
    return dict(por=por, maior=max(total // por + 3, 12))


def pagina_de_chamadas():
    def escolhido(campo, permitidos):
        valor = request.args.get(campo, "")
        return valor if valor in permitidos else ""

    consulta = " ".join(request.args.get("oferta", "")[:160].split())
    semestre, grupo = escolhido("semestre", ("1", "2")), escolhido("grupo", GRUPOS)
    escola, codigo = request.args.get("instituicao", "")[:15].upper(), request.args.get("codigo", "")[:24].strip()
    escola = escola if escola in ESCOLAS else ""
    filtrada = bool(consulta or semestre or grupo or escola or codigo)
    termos, achados = termos_de_busca(consulta), []
    for x in _indice() if filtrada else ():
        if ((semestre and x["semestre"] != semestre) or (escola and x["escola"] != escola)
                or (codigo and x["codigo"] != codigo) or not all(t in x["busca"] for t in termos)):
            continue
        contagens = Counter()
        for (lista, de), n in x["contagens"].items():
            if not grupo or de == grupo:
                contagens[lista] += n
        if contagens:
            passos = _passos(contagens)
            achados.append(dict(x, passos=passos, total=passos[-1]["total"]))
    if termos:
        achados.sort(key=lambda x: relevancia_curso(x["nome"], termos))
    visiveis = achados[:LIMITE]
    geral = panorama()
    return dict(consulta=consulta, semestre=semestre, grupo=grupo, escola_atual=escola, codigo=codigo, grupos=GRUPOS,
                escolas=ESCOLAS, achados=visiveis, total=len(achados), chamados=sum(x["total"] for x in achados),
                panorama=geral, filtrada=filtrada,
                escala=escala([x["total"] for x in visiveis] or [c["chamados"]["total"] for c in geral["destaques"]]),
                sem_grupo_na_fuvest=grupo and semestre != "2" and escola in ("", "USP"))
