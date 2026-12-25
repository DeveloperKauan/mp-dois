"""Cidade de cada polo da Univesp nas listas do ingresso de 2026.

O código da lista junta o polo (três dígitos) e o curso (um dígito). O anexo XI do edital de 2025
traz o número e o nome de cada polo, em maiúsculas e sem acento; aqui o nome ganha acento.

Uso: python pesquisa/polos_univesp.py [edital.pdf] > static/pesquisa/polos_univesp.json
"""
import json
from pathlib import Path
import re
import sys

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
from pesquisa.areas_cursos import EDITAL, simples  # noqa: E402

MINUSCULAS = {"da", "das", "de", "do", "dos", "e"}
ACENTOS = {simples(p): p for p in """
Aguaí Águas Lindóia Alumínio Álvares Américo Apiaí Araçariguama Araçatuba Araçoiaba Arapeí Arujá Avaré Bálsamo Barão
Esperança Perdões Bragança Braúna Cabreúva Caçapava Jordão Cândido Capão Carapicuíba César Cesário Cubatão Espírito
Flórida Garça Gavião Guaíra Guapiaçu Guará Guaratinguetá Guareí Guarujá Guatapará Ibirá Ibiúna Icém Igaraçu Tietê
Igaratá Iperó Ipeúna Itaberá Itaí Itanhaém Itápolis Itapuí Itararé Jacareí Jaguariúna Jaú José Bonifácio Juquiá Lençóis
Lucélia Antônio Mairiporã Maracaí Marília Matão Mauá Mongaguá Olímpia Paraguaçu Parapuã Paulistânia Penápolis Peruíbe
Pirajuí Poá Pratânia Epitácio Quatá Redenção Ribeirão Rincão Adélia Bárbara d'Oeste Conceição Parnaíba Anastácio André
Aguapeí Embaré Sambódromo São João Inovação Tecnológica Lourenço Água Butantã Carrão Feitiço Inácio Jaçanã Jaguaré Três
Atlântica Curuçá Sebastião Simão Sarapuí Sertãozinho Severínia Sumaré Suzanápolis Tambaú Taquarivaí Tarumã Tatuí Taubaté
Tremembé Tupã Urupês Valparaíso Várzea Inclusão""".split()}
ACENTOS["doeste"] = "d'Oeste"


def com_acento(nome):
    nome = re.sub(r"\s*\(.*", "", " ".join(nome.split())).replace("D OESTE", "DOESTE").replace("D'OESTE", "DOESTE")
    palavras = []
    for palavra in nome.split():
        chave = simples(palavra)
        escrita = ACENTOS.get(chave) or chave.capitalize()
        escrita = re.sub("opolis$", "ópolis", re.sub("landia$", "lândia", escrita))
        palavras.append(chave if chave in MINUSCULAS and palavras else escrita)
    texto = " ".join(palavras).replace(" - ", ", ")
    return re.sub(r"\bdo O$", "do Ó", ", ".join(" ".join(palavras).split(" - ")[:2]))


def polos(caminho=EDITAL):
    import pdfplumber

    achados, dentro = {}, False
    with pdfplumber.open(caminho) as pdf:
        for pagina in pdf.pages:
            texto = simples(pagina.extract_text() or "")
            if "quadro de vagas – univesp" in texto or "quadro de vagas - univesp" in texto:
                dentro = True
            if not dentro:
                continue
            for tabela in pagina.extract_tables():
                for celulas in tabela:
                    valores = [(c or "").strip() for c in celulas]
                    if len(valores) >= 6 and valores[0].isdigit() and valores[-1].isdigit() and len(valores[0]) <= 3:
                        achados[valores[0].zfill(3)] = com_acento(valores[1])
            if achados and "anexo xii" in texto:
                break
    return achados


if __name__ == "__main__":
    caminho = Path(sys.argv[1]) if len(sys.argv) > 1 else EDITAL
    sys.stdout.write(json.dumps(polos(caminho), ensure_ascii=False, separators=(",", ":"), sort_keys=True))
