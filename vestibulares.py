"""Páginas públicas com uma intenção por endereço. Os filtros continuam na busca."""
from collections import defaultdict
from datetime import date
from functools import lru_cache
from statistics import median

from flask import abort, render_template

import disputa
from analises import chave

# O endereço é estável e a lista de cursos é editorial. Nenhuma busca digitada vira página.
INSTITUICOES = {
    "usp": ("USP", "Universidade de São Paulo", "Fuvest", "https://www.fuvest.br/vestibular-da-usp/",
            "Na USP, a Fuvest e o ENEM-USP têm inscrições próprias. Compare a unidade, o período e a cidade antes de escolher a carreira."),
    "unesp": ("UNESP", "Universidade Estadual Paulista", "Vestibular Unesp", "https://vestibular.unesp.br/",
              "O vestibular da Unesp e o processo Unesp-Enem têm listas separadas. Um mesmo curso pode ter horários diferentes na mesma cidade."),
    "unicamp": ("UNICAMP", "Universidade Estadual de Campinas", "Ingresso na Unicamp", "https://www.unicamp.br/estude-na-unicamp/",
                "Confira se a opção reúne mais de uma formação. O Vestibular Unicamp e o Enem-Unicamp têm regras de participação próprias."),
    "fatec": ("FATEC", "Faculdades de Tecnologia do Estado de São Paulo", "Vestibular das Fatecs", "https://vestibular.fatec.sp.gov.br/calendario/",
              "Para escolher um curso de tecnologia, compare a unidade e o turno. A mesma formação pode ter vagas de manhã e à noite. O vestibular das Fatecs tem calendário próprio."),
}
CURSOS = {
    "medicina": "Medicina", "psicologia": "Psicologia", "direito": "Direito", "enfermagem": "Enfermagem",
    "farmacia": "Farmácia", "odontologia": "Odontologia", "administracao": "Administração",
    "pedagogia": "Pedagogia", "engenharia-civil": "Engenharia Civil", "ciencia-de-dados": "Ciência de Dados",
    "ciencia-da-computacao": "Ciência da Computação", "ads": "Análise e Desenvolvimento de Sistemas",
}
POR_NOME = {nome: slug for slug, nome in CURSOS.items()}
POR_NOME.update({"Ciências de Computação": "ciencia-da-computacao", "Ciências da Computação": "ciencia-da-computacao",
                 "Tecnologia em Análise e Desenvolvimento de Sistemas": "ads"})
# Data da conferência das regras e dos links. As ofertas têm data de coleta própria.
REVISAO_GUIAS = date(2026, 12, 25)
REVISAO_PROVAO = date(2026, 12, 29)


def curso_da_oferta(o):
    return POR_NOME.get(o["nome"].split(" - ")[0])


@lru_cache(maxsize=len(INSTITUICOES) + len(CURSOS))
def comparativo(slug):
    instituicao = INSTITUICOES.get(slug)
    ofertas = [o for o in disputa.cursos().values()
               if (o["escola"] == instituicao[0] if instituicao else curso_da_oferta(o) == slug)]
    por_cidade = defaultdict(list)
    for o in sorted(ofertas, key=lambda o: (chave(o["cidade"]), chave(o["rotulo"]), o["onde"], o["quando"])):
        por_cidade[o["cidade"]].append(o)
    # As ofertas já vêm em ordem decrescente de 1ª opção/vaga.
    return dict(slug=slug, instituicao=instituicao, nome=disputa.NOMES[instituicao[0]] if instituicao else CURSOS[slug],
                cidades=dict(por_cidade), ofertas=ofertas, vagas=sum(o["vagas"] for o in ofertas),
                mediana=median(o["taxa"] for o in ofertas), historico=sum(bool(o["chamados"]) for o in ofertas),
                data=date.fromisoformat(disputa.fonte()))


def configurar(app):
    app.jinja_env.globals.update(revisao_guias=REVISAO_GUIAS, instituicoes_guia=INSTITUICOES, cursos_guia=CURSOS, curso_da_oferta=curso_da_oferta)

    @app.get("/cursos-e-vagas/<slug>")
    def comparar_cursos(slug):
        if slug not in INSTITUICOES and slug not in CURSOS:
            abort(404)
        return render_template("comparar_cursos.html", **comparativo(slug))

    @app.get("/provao-paulista")
    def guia_provao():
        from edicao import agenda_edicao, EDITAL_2026, RETIFICACAO_2026, relogio_brasilia
        eventos = {e.ancora: e for e in agenda_edicao()[0]}
        etapas = [(eventos[k], nome) for k, nome in (
            ("resultado-vunesp", "Boletim da 3ª série"), ("recurso-desempenho", "Recurso da nota"),
            ("listas-vunesp", "Resultado final e 1ª chamada"), ("segunda-chamada", "2ª chamada"),
            ("terceira-chamada", "3ª chamada"), ("lista-de-chamada", "Escolha da lista de espera"))]
        hoje = relogio_brasilia().date()
        proxima = next(((e, nome) for e, nome in etapas if e.ultimo_dia_na_grade >= hoje), None)
        return render_template("provao_paulista.html", etapas=etapas, eventos=eventos, proxima=proxima, edital=EDITAL_2026,
                               retificacao=RETIFICACAO_2026, revisao=REVISAO_PROVAO)

    @app.get("/guia-vestibulares")
    def guia_vestibulares():
        return render_template("guia_vestibulares.html")

    @app.get("/provas-anteriores")
    def acervo_vestibulares():
        return render_template("acervo_vestibulares.html")

    @app.get("/calculadora/enem-sisu")
    def media_enem():
        return render_template("media_enem.html", areas_enem=("Linguagens", "Humanas", "Natureza", "Matemática", "Redação"))

    @app.get("/nota-de-corte-provao-paulista")
    def nota_corte():
        from regras_provao import regra_informativa_2026
        medicina = comparativo("medicina")
        bauru = next(o for o in medicina["ofertas"] if o["cidade"] == "Bauru" and o["escola"] == "USP")
        return render_template("nota_corte.html", o=bauru, data=medicina["data"], minimo=regra_informativa_2026()[2]["minimo"])
