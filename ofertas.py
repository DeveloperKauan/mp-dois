"""Catálogo de cursos de 2026: identidade de cada oferta, busca e ligação com as chamadas."""
from functools import lru_cache
from hashlib import sha256

from analises import analises, chave, indice_chamadas, indice_ofertas, ler

def identidade(o):
    return tuple(o[k] for k in ("local", "campus", "curso", "turno"))

def curso_completo(o):
    return f'{o["curso"]} · {o["turno"]} · {o["campus"]}'

def identificador(o):
    return sha256("\n".join(identidade(o)).encode()).hexdigest()[:16]

# Nomes oficiais que não aparecem no retrato bruto. IDs ficam estáveis
# e a outra unidade de Barueri não herda o alias. Ver pesquisa/VAGAS-GRUPO.md.
_ALIASES_DE_BUSCA = {
    ("FATEC · Barueri", "Fatec Barueri", "Ciência de Dados e Inteligência em Saúde", "Noite"): "inovasaude inova saude",
    ("FATEC · Barueri", "Fatec Barueri", "Gestão Estratégica de Saúde e Hospitais", "Noite"): "inovasaude inova saude",
}


def texto_busca_oferta(o):
    campos = identidade(o)
    return chave(" ".join((*campos, _ALIASES_DE_BUSCA.get(campos, ""))))


@lru_cache(maxsize=1)
def catalogo():
    return {identificador(o): o for o in ler("ofertas.json")["ofertas"]}

@lru_cache(maxsize=1)
def _areas():
    dados = ler("areas_cursos.json")
    return dados["areas"], frozenset(dados["inferidas"])


def area_da_oferta(codigo):
    """Área do Quadro V que define os pesos do curso; None quando nem o edital nem o nome resolvem."""
    return _areas()[0].get(codigo)


def area_inferida(codigo):
    return codigo in _areas()[1]


@lru_cache(maxsize=1)
def historicos():
    from dados_planejamento import pacote_p2

    suplemento = pacote_p2()["../chamadas_fuvest.json"]
    vinculos = {identidade(v): v for v in ler("vinculos.json")}
    for v in suplemento["vinculos_verificados"]:
        vinculos.setdefault(identidade(v), dict(
            v, instituicao=suplemento["instituicao"], codigo=v["codigo_historico"],
            semestre=str(suplemento["semestre"]), ingresso=suplemento["ingresso"],
        ))
    return vinculos

analises.add_app_template_filter(identificador, "id_oferta")

@lru_cache(maxsize=1)
def codigo_do_relato():
    return {(o["local"],curso_completo(o)):codigo for codigo,o in catalogo().items()}

def historico_da_oferta(oferta):
    vinculo = historicos().get(identidade(oferta))
    if not vinculo:
        return None, []
    k = (vinculo["semestre"], vinculo["instituicao"], vinculo["codigo"])
    item = indice_chamadas().get(k)
    return vinculo, sorted(item[2].items()) if item else []


def relevancia_curso(nome, termos):
    """Prioriza o curso exato, inclusive quando a busca inclui campus ou cidade."""
    curso = chave(nome).strip()
    palavras = curso.split()
    return (not all(p in termos for p in palavras),
            -sum(t in palavras for t in termos), -sum(t in curso for t in termos))


# Jeitos comuns de digitar no celular.
_ATALHOS_DE_BUSCA = {
    "ads": "analise desenvolvimento sistemas", "tads": "analise desenvolvimento sistemas",
    "rh": "recursos humanos", "comex": "comercio exterior", "bcc": "ciencia computacao",
    "sampa": "sao paulo", "sanca": "sao carlos", "sjc": "sao jose campos", "rp": "ribeirao preto",
}


def termos_de_busca(texto):
    palavras = chave(texto).split()
    return tuple(dict.fromkeys(t for p in palavras for t in _ATALHOS_DE_BUSCA.get(p, p).split()))


def buscar_ofertas(busca, ordem="todas", filtros=None):
    termos = termos_de_busca(busca)
    restricoes = [(campo, chave(valor)) for campo, valor in (filtros or {}).items()]
    resultados = [o for nome, o in indice_ofertas(ordem)
                  if all(t in nome for t in termos)
                  and all(valor in chave(o[campo]) for campo, valor in restricoes)]
    # Uma faculdade pode ter outro curso no próprio nome. Preservar todos os
    # resultados e a ordem de procura quando o aluno a solicitar explicitamente.
    if termos and ordem == "curso":
        resultados.sort(key=lambda o: relevancia_curso(o["curso"].split(" (")[0], termos))
    return resultados
