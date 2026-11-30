from flask import render_template

from analises import analises

EDITAL_2026 = ("https://stcdndev.blob.core.windows.net/lib/SEED2602/"
               "Edital-n-10---Provo-Paulista-2026-d8543432b23b459c88a1a77a19a6b83d.pdf")
PORTAL = "https://provaopaulistaseriado.vunesp.com.br/"
AREA_ESTUDANTE = PORTAL + "aluno"
RETIFICACAO_2026 = ("https://stcdndev.blob.core.windows.net/lib/SEED2602/"
                    "SEED2602---RETIFICAO-DO-EDITAL-N-10_2026-de-04-de-agosto-0f622681333c4cacaafe443228b87469.pdf")

DATAS = (
    ("2026-12-07", "7 dez 2026", "Gabarito, a partir das 20h (horário de Brasília)."),
    ("2026-12-07", "7 e 8 dez 2026", "Prazo para contestar o gabarito."),
    ("2026-12-14", "14 dez 2026", "Resposta aos recursos do gabarito."),
    ("2027-01-07", "7 jan 2027", "Divulgação do desempenho no Seriado III. Recursos: 7 e 8 de janeiro."),
    ("2027-01-18", "18 jan 2027", "Previsão do resultado final do Seriado III e da 1ª chamada para o primeiro semestre."),
    ("2027-01-26", "26 jan 2027", "Previsão da 2ª chamada para o primeiro semestre."),
    ("2027-02-02", "2 fev 2027", "Previsão da 3ª chamada para o primeiro semestre."),
    ("2027-02-10", "10 a 14 fev 2027", "Escolha de uma opção para a lista de chamada, conforme as regras do edital."),
    ("2027-03", "março 2027", "Previsão de abertura do portal de escolhas para o segundo semestre."),
    ("2027-04", "abril 2027", "Previsão da chamada unificada para o segundo semestre."),
    ("2027-05", "maio 2027", "Previsão dos resultados do Seriado I e II; recursos previstos para junho."),
)


@analises.get("/provao-2026")
def edicao_atual():
    return render_template("edicao_atual.html", datas=DATAS, edital=EDITAL_2026, portal=PORTAL,
                           retificacao=RETIFICACAO_2026, area=AREA_ESTUDANTE)
