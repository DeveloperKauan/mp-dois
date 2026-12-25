# Como atualizar as novidades

A aba `/novidades` do site lê um arquivo só: `conteudo/novidades.json`. Para publicar, corrigir ou tirar uma notícia, mude esse arquivo e confira:

```
python novidades.py
```

Se estiver tudo certo, ele responde "19 notícias certas.". Se não, diz em português qual notícia tem problema e o que mudar. O site usa a mesma conferência: uma notícia com erro fica de fora e as outras continuam no ar.

## Quem publica o quê

- **Notícias:** o Duet pode publicar sozinho, mudando só o `conteudo/novidades.json`.
- **Todo o resto do site** (telas, textos, cálculos, outros dados): só entra depois que o Kauan validar.

## Uma notícia

```json
{
  "id": "enem-usp-2027",
  "data": "2026-12-08",
  "sobre": "usp",
  "titulo": "USP tem 1.500 vagas para quem fez o Enem 2026",
  "resumo": "O ENEM-USP é separado do Provão e só usa a nota do Enem 2026. Sem isenção, a taxa é de R$ 50 e pode ser paga até 11 de janeiro. Também se inscreveu na Fuvest 2027? Mantenha os mesmos cursos e a ordem, exceto se você não foi chamado para a 2ª fase ou se esses cursos não têm vagas no ENEM-USP.",
  "fonte": "Fuvest",
  "link": "https://www.fuvest.br/enem-usp/",
  "prazo": {"ate": "2027-01-08 12:00", "para": "se inscrever no ENEM-USP"},
  "datas": [{"dia": "2027-01-11", "o_que": "Último dia para pagar a taxa do ENEM-USP"}],
  "no_site": {"texto": "Ver os cursos da USP", "link": "/cursos-e-vagas"},
  "sai_em": "2027-02-01"
}
```

| Campo | Precisa? | O que é |
| --- | --- | --- |
| `id` | sim | Nome curto da notícia, em minúsculas, sem acento, com hífen. Vira o link `/novidades#id`. Depois de publicado, não mude. |
| `data` | sim | O dia em que a notícia vale. Uma data no futuro deixa a notícia agendada: ela aparece sozinha nesse dia. |
| `sobre` | sim | `provao`, `usp`, `unicamp`, `unesp`, `fatec`, `enem` ou `outros`. |
| `titulo` | sim | Até 80 letras, sem ponto final. |
| `resumo` | sim | Até 420 letras. Duas ou três frases. |
| `fonte` | sim | Quem publicou: "Vunesp", "Fuvest", "Comvest". |
| `link` | sim | A página oficial em que está tudo o que o resumo diz. |
| `prazo` | não | Só para inscrição ou prazo aberto. `ate` aceita hora (`2027-01-08 12:00`). A notícia entra em "Ainda dá tempo" e sai de lá quando vence. |
| `datas` | não | Dias que entram em "E os outros vestibulares?", na página de datas. `o_que` tem até 50 letras. Para um período, use também `ate`. |
| `no_site` | não | Um botão para uma página do Meu Provão que ajuda com o assunto. O link começa com `/`. |
| `sai_em` | não | Dia em que a notícia deixa de aparecer. |

A ordem no arquivo não importa: o site mostra a mais nova primeiro. O jornal do topo mostra a mais nova do Provão nas últimas duas semanas ou, se não houver, a mais nova de todas.

As datas do próprio Provão (boletim, chamadas, lista de espera) já vêm do calendário do site. Não precisa repetir em `datas`.

## Antes de publicar

1. **Só entra o que está na página oficial.** Abra o link e confira cada data, número e regra do resumo. Postagem de rede social, cursinho e portal de notícia servem para descobrir, não para citar.
2. **Escreva para quem está terminando a escola e para a família dessa pessoa.** Frases curtas, sem sigla solta e sem termo de edital. Diga o que muda e o que fazer.
3. **Uma notícia por assunto.** Se a data mudou, corrija a notícia que já existe em vez de publicar outra.
4. **Sem travessão, seta ou emoji** no título e no resumo. A conferência barra.
5. **Nunca** coloque nome, nota, telefone ou foto de estudante.

O link precisa ser de um site oficial (`gov.br`, `vunesp.com.br`, `usp.br`, `fuvest.br`, `unesp.br`, `unicamp.br` e outros). A lista completa está em `OFICIAIS`, no arquivo `novidades.py`, e incluir um site novo é mudança no site: precisa da validação do Kauan.
