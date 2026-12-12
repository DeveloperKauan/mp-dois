"""Prática autoral. A correção vive só na resposta do POST."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Questao:
    tema: str
    disciplina: str
    enunciado: str
    alternativas: tuple[str, str, str, str]
    gabarito: int
    explicacao: str
    tarefa: str


RODADAS = (
    (
        Questao("Porcentagem", "matematica",
                "Uma turma tem 40 alunos. Se 30% já fizeram o simulado, quantos ainda precisam fazê-lo?",
                ("12", "28", "30", "36"), 1,
                "30% de 40 são 12. A pergunta pede quem ainda falta, então subtraia 12 de 40.",
                "Refaça a conta usando diretamente os 70% restantes."),
        Questao("Leitura de argumentos", "portugues",
                "“A escola deveria abrir a biblioteca aos sábados, pois muitos alunos trabalham durante a semana.” Qual é a tese?",
                ("Os alunos leem pouco.", "Toda escola fecha aos sábados.", "A biblioteca deveria abrir aos sábados.", "Muitos alunos trabalham durante a semana."), 2,
                "A tese é a proposta defendida. O trecho iniciado por “pois” apresenta a razão que a sustenta.",
                "Escreva outra justificativa para a mesma proposta."),
        Questao("Velocidade média", "fisica",
                "Um ônibus percorre 36 km em 45 minutos, incluindo as paradas. Qual é sua velocidade média no trajeto?",
                ("48 km/h", "27 km/h", "36 km/h", "80 km/h"), 0,
                "45 minutos equivalem a 45/60 de hora. Dividindo 36 km por 0,75 h, você encontra 48 km/h.",
                "Calcule a velocidade no mesmo percurso se o tempo cair para 30 minutos."),
        Questao("Escala cartográfica", "geografia",
                "Num mapa de escala 1 para 50.000, a distância em linha reta entre duas escolas é de 6 cm. Qual é a distância real?",
                ("30 m", "300 m", "30 km", "3 km"), 3,
                "6 × 50.000 = 300.000 cm. Como 1 km tem 100.000 cm, a distância equivale a 3 km.",
                "Desenhe uma barra de escala que represente 1 km nesse mapa."),
    ),
    (
        Questao("Porcentagem", "matematica",
                "Um livro custava R$ 80. Após um aumento de 25%, a loja deu desconto de 20% sobre o novo preço. Quanto custa agora?",
                ("R$ 76", "R$ 84", "R$ 80", "R$ 100"), 2,
                "O aumento leva o preço a 80 × 1,25 = 100 reais. O desconto incide sobre 100, portanto o livro volta a custar 80 reais.",
                "Compare os dois valores que serviram de base para os percentuais."),
        Questao("Leitura de argumentos", "portugues",
                "“Embora o laboratório seja pequeno, devemos mantê-lo aberto, porque é o único espaço de pesquisa do bairro.” Qual trecho sustenta a proposta?",
                ("É o único espaço de pesquisa do bairro.", "O laboratório é pequeno.", "Devemos mantê-lo aberto.", "Embora o laboratório seja pequeno."), 0,
                "A exclusividade do laboratório justifica a proposta. O tamanho é uma ressalva introduzida por “embora”.",
                "Reescreva o trecho começando pela justificativa e terminando com a tese."),
        Questao("Velocidade média", "fisica",
                "Uma ciclista percorre 12 km em 30 minutos, descansa 15 minutos e pedala mais 6 km em 15 minutos. Qual é a velocidade média do percurso completo?",
                ("12 km/h", "24 km/h", "30 km/h", "18 km/h"), 3,
                "O tempo total inclui o descanso. Foram 18 km em 60 minutos, ou seja, 18 km/h.",
                "Compare a média da viagem com a média apenas do tempo em movimento."),
        Questao("Escala cartográfica", "geografia",
                "Duas cidades ficam a 12 km em linha reta. Quanto mede essa distância em um mapa de escala 1 para 200.000?",
                ("2,4 cm", "6 cm", "24 cm", "60 cm"), 1,
                "Cada centímetro representa 200.000 cm, equivalentes a 2 km reais. Divida 12 por 2 para obter 6 cm.",
                "Encontre a escala que faria a mesma distância ocupar 12 cm no mapa."),
    ),
)


def corrigir(form, rodada):
    questoes = RODADAS[rodada - 1]
    marcadas = []
    for i, questao in enumerate(questoes):
        valores = form.getlist(f"item{i}")
        opcoes = tuple(map(str, range(len(questao.alternativas))))
        if len(valores) != 1 or valores[0] not in opcoes:
            return None
        marcadas.append(int(valores[0]))
    revisar = [q for q, escolha in zip(questoes, marcadas) if escolha != q.gabarito]
    return {"acertos": len(questoes) - len(revisar), "marcadas": marcadas, "revisar": revisar}
