"""Candidatos por vaga, explicados: posição na disputa, área da prova e quantos foram chamados em 2026.

A procura conta quem marcou o curso como 1ª opção (Aluno ON, 28/11/2026) e as vagas são as do edital.
"""
from collections import Counter, defaultdict
from functools import lru_cache
from statistics import median

from analises import chamadas, chave, ler
from dados_planejamento import pacote_p2
from guia import base
from ofertas import area_da_oferta

NOMES = {"USP": "USP", "UNESP": "Unesp", "UNICAMP": "Unicamp", "FATEC": "Fatec"}
QUANDO = {"Integral": "integral", "Noite": "à noite", "Manhã": "de manhã", "Tarde": "à tarde", "EaD": "a distância"}
# O tamanho de uma sala de aula, para o número caber na cabeça.
SALA = 40


@lru_cache(maxsize=1)
def _historico():
    return ler("historico_ofertas.json")["ofertas"]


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
    return dict(codigo=linha["codigo"], vagas=vagas, total=acumulado, alem=max(0, acumulado - vagas), listas=passos,
                ultima=max((p["lista"] for p in passos if p["novos"]), default=1),
                por_vaga=acumulado / vagas)


@lru_cache(maxsize=1)
def _chamados_por_grupo():
    """Convocações da Vunesp no 1º semestre de 2026, por instituição e código, separadas por grupo."""
    contagem = defaultdict(Counter)
    for r in chamadas():
        if r["semestre"] == "1":
            contagem[r["instituicao"], r["codigo"]][r["grupo"]] += int(r["convocacoes"])
    return contagem


def chamados_por_grupo(oferta):
    """Chamados de 2026 em cada grupo. `parcial` avisa que há listas que não informam o grupo (Fuvest, na USP)."""
    historico = oferta["chamados"]
    grupos = historico and _chamados_por_grupo().get((oferta["escola"], historico["codigo"]))
    if not grupos:
        return None
    return dict(total={g: grupos[g] for g in "ABC"}, parcial=sum(grupos.values()) < historico["total"])


@lru_cache(maxsize=1)
def parte_por_grupo():
    """Estimativa, em %, de quem faz a prova em cada grupo: a rede dos alunos da 3ª série no Provão 2025.

    Vem dos microdados da Seduc e vale para o estado todo. A rede estadual fora da Seduc é onde estão as Etecs.
    EJA e quem já se formou não aparecem, então o grupo B tende a ser maior.
    """
    redes = ler("2025.json")["EM-3ª série"]["redes"]
    total = sum(redes.values())
    return {g: round(100 * redes[rede] / total) for g, rede in
            (("A", "ESTADUAL-SE"), ("C", "ESTADUAL-OUT"), ("B", "MUNICIPAL"))}


def _onde(o):
    """A cidade basta, menos na capital, onde o bairro separa um campus do outro."""
    if o["cidade"] != "São Paulo" or chave(o["cidade"]) in chave(o["campus"]):
        return o["cidade"]
    bairro = o["campus"].split(" (")[0].removeprefix("Fatec ").removeprefix("USP ")
    return "São Paulo, " + ("USP Leste" if bairro == "Leste" else bairro)


def _quando(o):
    if o["periodo"] in QUANDO:
        return QUANDO[o["periodo"]]
    turno = chave(o["turno"])
    if turno.startswith("vespertino/"):
        return "tarde e noite"
    return ("tarde" if "tarde" in turno else "manhã") + ", depois noite"


def _nome_falado(nome):
    """Troca "Pedagogia - Licenciatura" por "Pedagogia, licenciatura"."""
    curso, *resto = nome.replace("/ ", ", ").split(" - ")
    return ", ".join([curso, *(p[0].lower() + p[1:].replace(" e Licenciatura", " e licenciatura") for p in resto)])


def _com_rotulos(ofertas):
    """Nome, lugar e horário do jeito que se fala. O grau só aparece quando separa dois cursos iguais."""
    vestidas = [dict(o, universidade=NOMES[o["escola"]], onde=_onde(o), quando=_quando(o),
                     rotulo=_nome_falado(o["nome"])) for o in ofertas]
    iguais = Counter((o["rotulo"], o["escola"], o["onde"], o["quando"]) for o in vestidas)
    for o in vestidas:
        grau = o["curso"].partition("(")[2].rstrip(")").lower()
        if iguais[o["rotulo"], o["escola"], o["onde"], o["quando"]] > 1 and grau:
            o["rotulo"] += ", " + grau
    return vestidas


@lru_cache(maxsize=1)
def cursos():
    """Todas as ofertas com o que a página de cursos precisa mostrar."""
    ofertas = _com_rotulos(o for o in base().values() if o["taxa"] is not None)
    ordem = sorted(ofertas, key=lambda o: (-o["taxa"], chave(o["nome"]), o["id"]))
    por_escola = defaultdict(int)
    dados = {}
    for posicao, o in enumerate(ordem, 1):
        por_escola[o["escola"]] += 1
        dados[o["id"]] = dict(o, area=area_da_oferta(o["id"]),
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


def frase_da_vaga(taxa):
    """O número contado em salas de aula, que todo mundo conhece."""
    pessoas = round(taxa)
    if taxa < 1:
        return "Tem mais cadeira do que gente que marcou como 1ª opção."
    if pessoas <= 1:
        return "É quase uma pessoa para cada cadeira."
    if pessoas <= SALA * 0.9:
        return f"Em uma sala de {SALA} alunos, {pessoas} querem a mesma cadeira."
    if pessoas < SALA * 1.25:
        return "É uma sala de aula inteira querendo a mesma cadeira."
    # Meia sala só faz diferença quando são poucas.
    cheias, meia = divmod(round(taxa / SALA * 2), 2) if taxa < 10 * SALA else (round(taxa / SALA), 0)
    salas = "uma sala" if cheias == 1 else f"{cheias} salas"
    return (f"{'É' if cheias == 1 else 'São'} {salas}{' e meia' if meia else ''} de {SALA} alunos "
            "querendo a mesma cadeira.")


# Os nomes que todo mundo reconhece, para quem ainda não sabe o que buscar.
CONHECIDOS = ("Psicologia", "Medicina", "Enfermagem", "Direito", "Administração", "Pedagogia")


def em_outros_lugares(oferta, limite=3):
    """O mesmo curso em outras cidades ou horários, do menos ao mais disputado, sem repetir a mesma procura."""
    outros = [o for o in mesmo_curso(oferta) if o["id"] != oferta["id"]]
    if len(outros) > limite:
        passo = (len(outros) - 1) / (limite - 1)
        outros = [outros[round(i * passo)] for i in range(limite)]
    return outros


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
