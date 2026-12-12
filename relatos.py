from functools import lru_cache
from urllib.parse import urlsplit

from flask import jsonify, make_response, render_template, request, url_for

from dados_planejamento import pacote_p2
from ofertas import catalogo, chave, curso_completo
from relatos_operacoes import CHAVE, CONSENTIMENTO, enviar, nova_operacao

CHAMADAS = tuple([f"{i}ª chamada" for i in range(1, 7)] + [f"{i}ª lista de espera" for i in range(1, 4)])
RESERVAS = {"EP": "Escola pública (EP)", "PPI": "Pretos, pardos e indígenas (PPI)"}
INGRESSO = 2027
SEMESTRE = 1
POR_PAGINA = 8
CAMPOS = ("operacao", "oferta", "grupo", "cota", "nota", "confirmado")
ERROS = {
    "operacao": "Esta tentativa não tem uma chave válida. Abra um novo relato antes de enviar.",
    "oferta": "Não confirmamos essa oferta para o período da coleta. Volte à busca ou fale com a equipe.",
    "grupo": "Escolha o grupo que consta no seu boletim.",
    "cota": "Escolha a modalidade do seu boletim. Se não encontrar a combinação do seu grupo e modalidade, fale com a equipe.",
    "nota": "Informe a nota final do boletim, de 0 a 100. Use vírgula ou ponto para as casas decimais.",
    "confirmado": "Confirme que você conferiu o boletim e aceita contribuir com a pesquisa.",
}


@lru_cache(maxsize=1)
def ofertas_para_relato():
    # A lista comercial, sozinha, não comprova oferta, período e vagas por reserva.
    ofertas = catalogo()
    return {v["oferta_id"]: (ofertas[v["oferta_id"]], v["por_reserva"])
            for v in pacote_p2()["catalogo.json"]["vagas_por_grupo_verificadas"]
            if (v["ano_ingresso"], v["semestre"]) == (INGRESSO, SEMESTRE) and v["oferta_id"] in ofertas}


def origem_aceita():
    if request.headers.get("Sec-Fetch-Site") == "cross-site":
        return False
    try:
        origem = request.headers.get("Origin")
        if not origem:
            return True
        url = urlsplit(origem)
        return url.scheme in ("http", "https") and url.netloc == request.host
    except ValueError:
        return False


def coleta_disponivel(app):
    """Uma credencial legada por si só não habilita o envio de notas."""
    segredo = app.config.get("PROVAO_RELATOS_SEGREDO")
    return (app.extensions.get("relatos_armazenamento_verificado") is not None
            and isinstance(segredo, bytes) and len(segredo) >= 32)


def configurar(app):
    @app.route("/formulario", methods=["GET", "POST"])
    def formulario_page():
        # Injeção explícita, não por presença de credenciais Supabase legadas.
        adapter = app.extensions.get("relatos_armazenamento_verificado")
        segredo = app.config.get("PROVAO_RELATOS_SEGREDO")
        disponivel = coleta_disponivel(app)
        post = request.method == "POST"
        dados, erros, ofertas, pagina, ultima, busca = {}, {}, [], 1, 1, ""
        estado, recibo, status, escolhido, reservas = None, None, 200, None, ()
        if post:
            request.max_content_length = 4096
        if post and (not origem_aceita() or (request.content_length or 0) > 4096):
            estado, status = "origem", 400
        elif not disponivel:
            estado, status = "desligado", 503 if post else 200
        elif post and (request.files or set(request.form) - set(CAMPOS)
                       or any(len(request.form.getlist(k)) > 1 for k in CAMPOS)):
            estado, status = "origem", 400
        else:
            tabela = ofertas_para_relato()
            if post:
                dados = {campo: request.form.get(campo, "")[:161] for campo in CAMPOS}
                escolha = tabela.get(dados["oferta"])
                if escolha:
                    escolhido, reservas = escolha
                else:
                    reservas = {}
                op = dados["operacao"]
                resultado = enviar(
                    op, dict(dados, ano=str(INGRESSO), semestre="1º semestre"),
                    armazenamento=adapter, segredo=segredo,
                    oferta_valida=lambda id_, ano, sem: id_ in tabela and (ano, sem) == (INGRESSO, SEMESTRE),
                    reserva_valida=lambda grupo, reserva: reserva in RESERVAS
                    and grupo in reservas.get(reserva, {}),  # vagas iniciais não excluem remanejamento
                )
                estado, recibo = resultado.estado, resultado.recibo
                erros = {campo: ERROS[campo] for campo in resultado.campos}
                status = {"confirmado": 200, "invalido": 400, "conflito": 409, "indisponivel": 503, "incerto": 503}[estado]
            else:
                oferta = request.args.get("oferta", "")[:64]
                pedido_periodo = (request.args.get("ano", str(INGRESSO)), request.args.get("semestre", str(SEMESTRE)))
                historico = pedido_periodo != (str(INGRESSO), str(SEMESTRE)) or oferta.startswith("legado-")
                escolha = tabela.get(oferta) if not historico else None
                if escolha:
                    escolhido, reservas = escolha
                    dados = {"oferta": oferta, "operacao": nova_operacao()}
                elif not historico:
                    busca = request.args.get("q", "").strip()[:100]
                    termos = chave(busca).split()
                    if termos:
                        achados = [(id_, o) for id_, (o, _) in tabela.items()
                                   if all(t in chave(o["local"] + " " + curso_completo(o)) for t in termos)]
                        achados.sort(key=lambda item: chave(item[1]["curso"] + " " + item[1]["local"]))
                        ultima = max(1, (len(achados) + POR_PAGINA - 1) // POR_PAGINA)
                        pagina = max(1, min(ultima, request.args.get("pagina", 1, type=int)))
                        ofertas = achados[(pagina - 1) * POR_PAGINA:pagina * POR_PAGINA]
                if oferta and not escolha:
                    erros["oferta"] = ERROS["oferta"]
        resposta = make_response(render_template(
            "formulario.html", estado=estado, recibo=recibo, dados=dados, erros=erros, ofertas=ofertas,
            pagina=pagina, ultima=ultima, busca=busca, escolhido=escolhido,
            reservas={k: v for k, v in RESERVAS.items() if k in reservas},
            operacao_valida=bool(CHAVE.fullmatch(dados.get("operacao", ""))),
            consentimento=CONSENTIMENTO, ingresso=INGRESSO,
        ), status)
        resposta.headers["Cache-Control"] = "private, no-store"
        resposta.headers["X-Robots-Tag"] = "noindex"
        # Com no-referrer, Chromium pode enviar Origin: null neste POST.
        # Não afrouxar a validação de origem: same-origin corta terceiros e
        # nota, operação e recibo nunca estão no endereço.
        resposta.headers["Referrer-Policy"] = "same-origin"
        return resposta

    @app.get("/api/ofertas/<codigo>/relatos")
    def notas_da_oferta(codigo):
        o = catalogo().get(codigo)
        if o is None:
            return jsonify(error="Oferta não encontrada"),404
        return jsonify(error="A consulta de notas individuais foi desativada.",
                       ficha=url_for("analises.ficha", codigo=codigo, _anchor="notas")), 410
