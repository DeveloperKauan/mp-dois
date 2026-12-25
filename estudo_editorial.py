"""Os guias por matéria da equipe, com um assunto já cobrado em cada série.

Os exemplos são uma leitura do documento de cada matéria (retrato de 01/12/2026): a questão da prova regular
e o assunto que o guia dá a ela. Um exemplo por série; a ordem não quer dizer frequência.
"""
from recursos_editoriais import listar_recursos

# Matéria: série: (edição, questão, assunto)
EXEMPLOS = {
    "matematica": {1: (2025, 2, "porcentagem"), 2: (2025, 2, "progressão aritmética"), 3: (2025, 1, "área de figuras planas")},
    "fisica": {1: (2025, 25, "cinemática"), 2: (2025, 25, "termometria"), 3: (2025, 27, "trabalho e energia")},
    "filosofia": {1: (2025, 36, "ética"), 2: (2023, 36, "lógica"), 3: (2025, 39, "teoria do conhecimento")},
    "sociologia": {1: (2023, 39, "cultura e identidade"), 2: (2025, 36, "cultura e sociedade"), 3: (2025, 33, "cultura e identidade")},
}
ICONES = {"matematica": "pi", "fisica": "atom", "filosofia": "brain", "sociologia": "users"}


def guias():
    recursos = {r.disciplina: r for r in listar_recursos("temas")}
    return [dict(slug=slug, nome=recursos[slug].titulo.removeprefix("Temas de "), icone=ICONES[slug],
                 autoria=", ".join(recursos[slug].autoria), url=recursos[slug].destino_publico,
                 caiu=[dict(serie=s, ano=ano, questao=q, assunto=assunto) for s, (ano, q, assunto) in exemplos.items()])
            for slug, exemplos in EXEMPLOS.items() if slug in recursos]
