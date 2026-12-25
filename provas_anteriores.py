"""Prova principal de 2025, versão 1: cadernos, gabaritos e as questões que a equipe comentou.

Tamanhos arredondados em MB, conferidos nos PDFs oficiais. A página da questão comentada é a do arquivo PDF,
não a impressa no rodapé. Respostas conferidas nos seis cadernos e gabaritos.
"""
from dataclasses import dataclass

PAGINA_2025 = "https://www.vunesp.com.br/SEED2503"
_BASE = "https://stcdndev.blob.core.windows.net/lib/SEED2503/ProvasGabaritos/"


def _arquivo(serie, codigo, nome):
    return f"{_BASE}{serie}%C2%BA%20Ano%20EM%20-%20Prova%20Principal_{codigo}_{nome}_1.pdf"


def _dia(serie, dia, codigo, nome, tamanho, aviso=None):
    return dict(dia=dia, prova=_arquivo(serie, codigo, f"{nome}-{serie}%C2%AASerieEM_{'020' if codigo == '151' else '024'}"),
                gabarito=_arquivo(serie, codigo, "Gabarito"), tamanho=tamanho, aviso=aviso)


CADERNOS_2025 = {
    1: (_dia(1, 1, "101", "LT-CNT", "2,6 MB"), _dia(1, 2, "151", "MT-CHSA", "2,3 MB")),
    2: (_dia(2, 1, "201", "LT-CNT", "2,7 MB"),
        _dia(2, 2, "251", "MT-CHSA", "2,3 MB", "As questões 5 e 34 foram anuladas depois dos recursos. O PDF do gabarito não mostra isso.")),
    3: (_dia(3, 1, "301", "LT-CNT-RD", "3,1 MB", "Houve recurso aceito nas questões 42 e 47. O PDF do gabarito não mostra a correção final."),
        _dia(3, 2, "351", "MT-CHSA", "2,6 MB")),
}


@dataclass(frozen=True)
class Comentada:
    serie: int
    dia: int
    numero: int
    pagina: int
    materia: str
    tema: str
    dica: str
    letra: str
    explicacao: str

    @property
    def caderno(self):
        return f'{CADERNOS_2025[self.serie][self.dia - 1]["prova"]}#page={self.pagina}'


COMENTADAS = (
    Comentada(1, 1, 25, 10, "fis", "Velocidade e deslocamento",
              "Num gráfico de velocidade pelo tempo, represente o que fica abaixo do eixo com sinal negativo.", "C",
              "A área acima do eixo cancela a área abaixo. O deslocamento vertical é zero: o helicóptero voltou à altura inicial. Isso não significa que ficou parado."),
    Comentada(1, 2, 38, 16, "fil", "Contrato social",
              "Procure a alternativa que explica de onde vem a autoridade capaz de impedir a guerra de todos contra todos.", "E",
              "Em Hobbes, a saída do estado de natureza depende de conferir poder ao soberano para garantir a paz. A vontade geral como soberania popular remete a Rousseau."),
    Comentada(2, 1, 25, 11, "fis", "Kelvin e Celsius",
              "As duas escalas têm intervalos do mesmo tamanho. Compare o zero Celsius com o ponto de congelamento dado no enunciado.", "D",
              "Pela aproximação da questão, subtraia 273,0 de 9,3. A temperatura é −263,7 °C. Somar 273 faria a conversão no sentido errado."),
    Comentada(2, 2, 25, 13, "his", "Constituição de 1934",
              "Pergunte o que as regras de salário e de jornada têm em comum. Elas tratam do voto ou das condições de trabalho?", "E",
              "Salário mínimo e limite diário de jornada são garantias nas relações de trabalho. O trecho trata da proteção ao trabalhador, não de direitos políticos."),
    Comentada(3, 1, 25, 11, "fis", "Velocidade relativa",
              "Durante uma hora, quanto o ciclista de trás diminui a distância que o separa do outro?", "E",
              "A distância diminui 3 km por hora (8 − 5). Para fechar os 6 km, são necessárias 2 horas. As velocidades seriam somadas se os dois se movessem um em direção ao outro."),
    Comentada(3, 2, 25, 14, "his", "Fim do Estado Novo",
              "Identifique por que a mudança de governo preocupava os trabalhadores. O que eles já tinham conquistado?", "B",
              "Uma motivação do Queremismo era preservar direitos ligados à legislação trabalhista. O enunciado pede o que os trabalhadores temiam perder, não uma explicação de todo o movimento."),
)

# Propostas de redação da 3ª série. As de 2025 e 2026 estão nos cadernos oficiais; as de 2023 e 2024 foram noticiadas
# por https://querobolsa.com.br/revista/temas-de-redacao-do-provao-paulista (consulta em 25/12/2026).
TEMAS_DE_REDACAO = (
    ("2026", "Como evitar que eventos esportivos incentivem o vício em apostas?"),
    ("2026, prova extra", "Como evitar o isolamento dos jovens na era da hiperconectividade?"),
    ("2025", "Como os adolescentes podem usar as redes sociais sem prejudicar a saúde mental?"),
    ("2024", "A gentrificação urbana: entre os benefícios para as áreas urbanas e os malefícios para os moradores"),
    ("2023", "O combate à fome no Brasil: entre a responsabilidade do Estado e a atuação da sociedade civil"),
)
TEMA_DO_SITE = "Como a escola pode ajudar a reconhecer notícias falsas nas redes?"
