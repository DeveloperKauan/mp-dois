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
    return corrigir_itens(form, RODADAS[rodada - 1])


def corrigir_itens(form, questoes):
    marcadas = []
    for i, questao in enumerate(questoes):
        valores = form.getlist(f"item{i}")
        opcoes = tuple(map(str, range(len(questao.alternativas))))
        if len(valores) != 1 or valores[0] not in opcoes:
            return None
        marcadas.append(int(valores[0]))
    revisar = [q for q, escolha in zip(questoes, marcadas) if escolha != q.gabarito]
    return {"acertos": len(questoes) - len(revisar), "marcadas": marcadas, "revisar": revisar}


# O mesmo tema volta com outra pergunta. O primeiro bloco é de aplicação,
# o segundo muda a incógnita ou a interpretação pedida.
REVISAO = (
    (
        Questao("Porcentagem", "matematica",
                "Das 250 vagas de um cursinho, 16% foram reservadas para a noite. Quantas ficaram para os outros turnos?",
                ("40", "210", "234", "84"), 1,
                "Restam 84% das vagas. Multiplique 250 por 0,84 para obter 210. As 40 vagas são as da noite.",
                "Descubra a parte que falta antes de multiplicar."),
        Questao("Leitura de argumentos", "portugues",
                "“O grêmio deve divulgar as atas, já que os estudantes têm o direito de acompanhar suas decisões.” Qual é a função de “já que”?",
                ("Apresentar uma razão.", "Marcar uma data.", "Fazer uma ressalva.", "Indicar uma comparação."), 0,
                "O direito dos estudantes é a justificativa para divulgar as atas. Substituir “já que” por “porque” mantém o sentido.",
                "Separe a proposta e o motivo que a sustenta."),
        Questao("Velocidade média", "fisica",
                "Uma van percorre 24 km em 20 minutos e espera mais 10 minutos antes de voltar. Qual foi a velocidade média escalar desde a partida até o fim da espera?",
                ("12 km/h", "72 km/h", "80 km/h", "48 km/h"), 3,
                "A espera conta no tempo total. Em 30 minutos, ou meia hora, a van percorreu 24 km. Divida 24 por 0,5.",
                "Inclua as paradas e converta minutos em horas."),
        Questao("Escala cartográfica", "geografia",
                "Em uma planta na escala 1 para 2.500, uma quadra mede 4 cm de comprimento. Quantos metros ela mede no terreno?",
                ("10 m", "25 m", "100 m", "1.000 m"), 2,
                "Cada centímetro representa 2.500 cm, ou 25 m. Quatro vezes 25 m resultam em 100 m.",
                "Escreva a escala em metros por centímetro."),
    ),
    (
        Questao("Porcentagem", "matematica",
                "Depois de um desconto de 15%, uma mochila saiu por R$ 102. Qual era o preço antes do desconto?",
                ("R$ 117", "R$ 117,30", "R$ 120", "R$ 125"), 2,
                "Os R$ 102 representam 85% do preço inicial. Divida 102 por 0,85 para encontrar 120. Confira retirando R$ 18 do preço inicial.",
                "Escreva uma equação para o preço original."),
        Questao("Leitura de argumentos", "portugues",
                "“Mesmo que a pintura custe pouco, a escola deve consertar o telhado primeiro, pois as goteiras impedem as aulas.” Qual trecho apresenta uma concessão?",
                ("As goteiras impedem as aulas.", "Mesmo que a pintura custe pouco.", "A escola deve consertar o telhado primeiro.", "O telhado primeiro."), 1,
                "O autor admite um ponto a favor da pintura, mas mantém a prioridade do telhado. “Mesmo que” introduz essa concessão.",
                "Reescreva a concessão usando “embora”."),
        Questao("Velocidade média", "fisica",
                "Uma pessoa precisa percorrer 18 km em 45 minutos. Já percorreu 10 km em 25 minutos. Qual velocidade média deve manter no trecho restante?",
                ("24 km/h", "16 km/h", "20 km/h", "32 km/h"), 0,
                "Faltam 8 km e 20 minutos, ou um terço de hora. Dividir 8 por um terço dá 24 km/h.",
                "Calcule a distância e o tempo que ainda faltam."),
        Questao("Escala cartográfica", "geografia",
                "Um trecho reto de 15 km aparece com 5 cm em um mapa. Qual é a escala numérica desse mapa?",
                ("1 para 3.000", "1 para 30.000", "1 para 75.000", "1 para 300.000"), 3,
                "15 km equivalem a 1.500.000 cm. Cada centímetro no mapa corresponde a 1.500.000 dividido por 5, ou 300.000 cm.",
                "Converta a distância real para a unidade usada no mapa."),
    ),
)


def montar_revisao(form):
    blocos = form.getlist('revisao')
    temas = form.getlist('tema')
    if blocos not in (['1'], ['2']) or not 1 <= len(temas) <= 4 or len(temas) != len(set(temas)):
        return None
    bloco = int(blocos[0])
    questoes = [q for q in REVISAO[bloco-1] if q.disciplina in temas]
    if len(questoes) != len(temas):
        return None
    campos = {'revisao', 'tema'}
    avaliando = 'corrigir' in form
    if avaliando:
        if form.getlist('corrigir') != ['1']:
            return None
        campos.update(['corrigir', *(f'item{i}' for i in range(len(questoes)))])
    if set(form) - campos:
        return None
    resultado = corrigir_itens(form, questoes) if avaliando else None
    return dict(bloco=bloco, questoes=questoes, correcao=resultado,
                incompleto=avaliando and resultado is None,
                roteiro=f"reforco-{bloco}-" + "-".join(q.disciplina for q in questoes))
