# filepath: app.py
from datetime import date
from flask import Flask, jsonify, make_response, redirect, request, render_template, url_for
from flask_cors import CORS
import json
import os

from avisos_home import avisos_ativos
from canais_editoriais import canais_do_projeto
from recursos_editoriais import CADASTRO_EDITORIAL

app = Flask(__name__)
app.config["PREPARA_URL"] = os.environ.get("PREPARA_URL")
app.config["MONITORIA_WHATSAPP_URL"] = os.environ.get(
    "MONITORIA_WHATSAPP_URL", CADASTRO_EDITORIAL["whatsapp"].destino_publico)
app.config["MONITORIA_CONTATO_URL"] = os.environ.get("MONITORIA_CONTATO_URL")
app.config["PROVAO_LOTE_PUBLICO"] = os.environ.get("PROVAO_LOTE_PUBLICO")
# Desligado por padrão. Para laboratório/release autorizado, configure também
# a captura INFO deste logger; não habilitar access log com query strings.
app.config["PROVAO_CONTAGENS_ATIVAS"] = os.environ.get("PROVAO_CONTAGENS_ATIVAS") == "1"
app.config["PROVAO_VERSAO_CONTAGENS"] = os.environ.get("PROVAO_VERSAO_CONTAGENS", "sem-versao")
CORS(app, origins=[
    "https://provao.onrender.com",
    "https://provao-1.onrender.com",
    "https://lightskyblue-grouse-667245.hostingersite.com",
])

# ── Carregamento do JSON para sugestões ──────────────────────────────────────
JSON_FILE_PATH = os.path.join(app.root_path, 'output_multi_sheet.json')

def load_json_data():
    try:
        with open(JSON_FILE_PATH, 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        app.logger.warning(f"Arquivo JSON {JSON_FILE_PATH} não encontrado.")
        return {}
    except Exception as e:
        app.logger.error(f"Erro ao carregar {JSON_FILE_PATH}: {e}")
        return {}

json_data_for_suggestions = load_json_data()

# ── Sugestões de autocomplete ────────────────────────────────────────────────
SUGGESTIONS_JSON_PATH = os.path.join(app.static_folder, 'suggestions_data.json')
suggestions_data = {}
try:
    with open(SUGGESTIONS_JSON_PATH, 'r', encoding='utf-8') as f:
        suggestions_data = json.load(f)
    app.logger.info(f"Sugestões carregadas com sucesso.")
except Exception as e:
    app.logger.warning(f"Erro ao carregar sugestões: {e}")

# ── Supabase ─────────────────────────────────────────────────────────────────
SUPABASE_URL = os.environ.get("SUPABASE_URL")
SUPABASE_KEY = os.environ.get("SUPABASE_ANON_KEY")
supabase_client = None
if SUPABASE_URL and SUPABASE_KEY:
    try:
        from supabase import create_client
        supabase_client = create_client(SUPABASE_URL, SUPABASE_KEY)
    except Exception:
        app.logger.warning("evento=integracao_comunidade_indisponivel")
app.config["PROVAO_RELATOS_DISPONIVEIS"] = False

# ── Páginas ───────────────────────────────────────────────────────────────────
from analises import analises, ler
from ofertas import catalogo, curso_completo
import calculadora
import jornada
import planejamento
from edicao import AREA_ESTUDANTE, proxima_data, relogio_brasilia
from relatos import configurar, CHAMADAS, coleta_disponivel
configurar(app)
import estaticos
estaticos.configurar(app)
app.register_blueprint(analises)
app.add_template_global(planejamento.CAMPOS_CENARIO, 'campos_cenario')

@app.after_request
def cabecalhos(resposta):
    resposta.headers.setdefault("X-Content-Type-Options", "nosniff")
    resposta.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    revisao = os.environ.get("RENDER_GIT_COMMIT", "")
    if len(revisao) == 40 and all(c in "0123456789abcdef" for c in revisao):
        resposta.headers["X-Meu-Provao-Revision"] = revisao[:12]
    return resposta


@app.context_processor
def contexto_canais():
    return {"canais_projeto": canais_do_projeto(app.config)}


def faixas_inicio():
    """Só a distribuição de boletins declarados para a edição indicada na página."""
    try:
        dados = ler("notas_relatadas_faixas.json")
        relatos = dados["boletim_relatos"]
        faixas = relatos["faixas"]
        minimo = max(10, dados["minimo_por_faixa"])
        if (dados["edicao_prova"], dados["ano_ingresso"]) != (2025, 2026):
            return None
        inicio = 0
        linhas = []
        for faixa in faixas:
            de, ate, n = faixa["de"], faixa["ate"], faixa["n"]
            if (not all(type(x) is int for x in (de, ate, n)) or
                    de != inicio or not de < ate <= 100 or n < minimo):
                return None
            linhas.append(dict(de=de, ate=ate, n=n))
            inicio = ate
        if inicio != 100 or sum(f["n"] for f in linhas) != relatos["n"]:
            return None
        return dict(n=relatos["n"], faixas=linhas, pico=max(f["n"] for f in linhas),
                    data=date.fromisoformat(dados["retrato_conferido_em"]).strftime("%d/%m/%Y"))
    except (OSError, ValueError, KeyError, TypeError):
        return None


import guia
guia.configurar(app, faixas_inicio)
import simulacao
simulacao.configurar(app)
import cursos_pagina
import disputa
import nota
from treino import RODADAS


CURSOS_DA_CAPA = ("Psicologia", "Medicina", "Enfermagem", "Direito", "Engenharia Civil", "Ciências Econômicas", "Pedagogia")


@app.route('/')
def index_page():
    # Links antigos de busca, filtro e ficha, inclusive os que circulam nas redes.
    if request.args.keys() & {'explorar', 'q', 'curso', 'turno', 'uni', 'ordem', 'p'}:
        return redirect(cursos_pagina.endereco_antigo(request.args), 302)
    evento, panorama = proxima_data(), disputa.panorama()
    valores = {area: {prova: round(float(v), 4) for prova, v in nota.valor_do_acerto(area).items()}
               for area in nota.areas_curso()}
    return render_template('landing.html', evento=evento, area_estudante=AREA_ESTUDANTE,
                           dias=max(0, (evento.inicio - relogio_brasilia().date()).days) if evento else None,
                           avisos=avisos_ativos(), coleta_aberta=coleta_disponivel(app),
                           total=panorama["total"], unesp=panorama["escolas"]["UNESP"],
                           valores=valores, maior=max(max(v.values()) for v in valores.values()),
                           comparacoes=disputa.comparacoes(CURSOS_DA_CAPA),
                           data=date.fromisoformat(disputa.fonte()).strftime("%d/%m/%Y"),
                           questao=RODADAS[0][0])


@app.get('/inicio')
def inicio_page():
    return guia.inicio(evento=proxima_data(), area_estudante=AREA_ESTUDANTE,
                       coleta_aberta=coleta_disponivel(app))


@app.route('/links')
def links_page():
    return jornada.redirecionar_guia("apoio")

@app.route('/visualizador_pdf')
def visualizador_pdf_page():
    return jornada.redirecionar_guia("edital")

# ── Rotas de sugestões (JSON local) ──────────────────────────────────────────
@app.route('/get_json_categories')
def get_json_categories():
    return jsonify(list(json_data_for_suggestions.keys()))

@app.route('/get_json_institutions')
def get_json_institutions():
    category = request.args.get('category')
    if not category or category not in json_data_for_suggestions:
        return jsonify([]), 400
    category_data = json_data_for_suggestions[category]
    institutions = sorted(list(set(
        item.get('Instituição', '') for item in category_data if item.get('Instituição')
    )))
    return jsonify(institutions)

@app.route('/get_json_courses')
def get_json_courses():
    category = request.args.get('category')
    if not category or category not in json_data_for_suggestions:
        return jsonify([]), 400
    category_data = json_data_for_suggestions[category]
    courses = sorted(list(set(
        item.get('Curso', '') for item in category_data if item.get('Curso')
    )))
    return jsonify(courses)

@app.route('/get_all_institutions')
def get_all_institutions():
    return jsonify(sorted(set(suggestions_data.get('institutions', [])) | {o['local'] for o in catalogo().values()}))

@app.route('/get_all_courses')
def get_all_courses():
    return jsonify(sorted(set(suggestions_data.get('courses', [])) | {curso_completo(o) for o in catalogo().values()}))

# ── Nova rota: valores únicos disponíveis para os filtros ────────────────────
@app.route('/get_filter_options')
def get_filter_options():
    """
    Retorna os valores únicos disponíveis no banco para popular
    os selects de Ano, Semestre e Chamada dinamicamente.
    """
    if supabase_client is None:
        return jsonify(error="Filtros de relatos indisponíveis."), 503
    try:
        resp_anos = (
            supabase_client.table("dados_formulario")
            .select("ano_resultado")
            .not_.is_("ano_resultado", "null")
            .execute()
        )
        anos = sorted(list(set(
            r["ano_resultado"] for r in resp_anos.data if r.get("ano_resultado")
        )), reverse=True)

        resp_sems = (
            supabase_client.table("dados_formulario")
            .select("semestre")
            .not_.is_("semestre", "null")
            .execute()
        )
        semestres_ordem = ["1º semestre", "2º semestre"]
        semestres_brutos = set(r["semestre"] for r in resp_sems.data if r.get("semestre"))
        semestres = [s for s in semestres_ordem if s in semestres_brutos]

        resp_chs = (
            supabase_client.table("dados_formulario")
            .select("chamada")
            .not_.is_("chamada", "null")
            .execute()
        )
        chamadas_ordem = CHAMADAS
        chamadas_brutos = set(r["chamada"] for r in resp_chs.data if r.get("chamada"))
        chamadas = [c for c in chamadas_ordem if c in chamadas_brutos]

        return jsonify({
            "anos": anos,
            "semestres": semestres,
            "chamadas": chamadas,
        })
    except Exception:
        app.logger.warning("evento=filtros_relato_indisponiveis")
        return jsonify(error="Filtros de relatos indisponíveis."), 503

# ── Rota principal de busca no Supabase (atualizada) ─────────────────────────
@app.route('/search_supabase', methods=['POST'])
def search_supabase():
    return jsonify(error="A busca de notas individuais foi desativada.",
                   cursos=url_for("analises.cursos")), 410


@app.route('/redacoes')
def redacoes_page():
    return jornada.redirecionar_guia("redacao")

# ── ROTA: Listar redações públicas (galeria) ──────────────────────────────────
@app.route('/redacao/listar', methods=['GET'])
def redacao_listar():
    try:
        vestibular = request.args.get('vestibular')   # 'enem'|'fuvest'|'provao'
        ano        = request.args.get('ano')
        destaque   = request.args.get('destaque')     # '1' para só destaques

        if vestibular and vestibular not in {"provao", "fuvest", "enem"}:
            return jsonify(error="Vestibular inválido."), 400
        if ano and (not ano.isascii() or not ano.isdigit() or len(ano) != 4):
            return jsonify(error="Ano inválido."), 400
        if supabase_client is None:
            return jsonify(error="Galeria indisponível."), 503

        query = (
            supabase_client.table('redacoes')
            .select('vestibular, ano, tema, nota_total, drive_url, arquivo_url, feedback_geral')
            .eq('publica', True)
            .order('destaque', desc=True)
            .order('nota_total', desc=True)
        )

        if vestibular:
            query = query.eq('vestibular', vestibular)
        if ano:
            query = query.eq('ano', int(ano))
        if destaque == '1':
            query = query.eq('destaque', True)

        resp = query.limit(50).execute()
        return jsonify(resp.data or [])

    except Exception:
        app.logger.warning("Não foi possível carregar a galeria pública.")
        return jsonify(error="Galeria indisponível."), 503

# URLs preservadas para clientes antigos. Não recebem dados até existir uma
# esteira privada com consentimento separado antes da publicação.
@app.post("/redacao/enviar")
@app.post("/redacao/monitor/listar")
@app.post("/redacao/corrigir")
@app.post("/redacao/publicar_seed")
def redacao_fluxo_pausado():
    return jsonify(error="Envio e monitoria de redações estão desativados neste site.",
                   guia=url_for("analises.estudar_material", material="redacao")), 503


# ── Novas páginas — Frente 3 ─────────────────────────────────────────────────
@app.route('/sobre')
def sobre_page():
    return render_template('sobre.html')

@app.route('/vestibulares')
def vestibulares_page():
    return jornada.redirecionar_guia("vestibulares")

@app.route('/blog')
def blog_page():
    return jornada.redirecionar_guia("leituras")

@app.errorhandler(404)
@app.errorhandler(500)
def erro_pagina(erro):
    codigo = erro.code
    # As integrações continuam recebendo JSON, sem detalhes internos.
    if request.path.startswith(("/api/", "/redacao/", "/get_")):
        mensagem = "Recurso não encontrado." if codigo == 404 else "Serviço indisponível."
        return jsonify(error=mensagem), codigo
    resposta = make_response(render_template("erro.html", codigo=codigo), codigo)
    resposta.cache_control.no_store = True
    return resposta


if __name__ == '__main__':
    port = int(os.environ.get("PORT", 10000))
    app.run(debug=False, host='0.0.0.0', port=port)
