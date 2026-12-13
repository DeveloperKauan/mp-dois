"""Navegação pública. Somente dados de ofertas e agregados saem do servidor."""
from collections import Counter
from datetime import datetime
from functools import lru_cache
from math import ceil

from flask import abort, jsonify, make_response, render_template, request, url_for

import edicao
from avisos_home import avisos_ativos
import planejamento
from analises import chave
from dados_planejamento import pacote_p2
from ofertas import catalogo, texto_busca_oferta, historico_da_oferta, relevancia_curso
from metricas_produto import registrar
from treino import RODADAS, REVISAO

ESCOLAS = ('USP', 'UNICAMP', 'UNESP', 'FATEC')
ITENS = sum(RODADAS + REVISAO, ())
ORDENS = ('Mais procurados', 'Menor concorrência', 'Maior concorrência', 'Mais vagas', 'Nome do curso')


@lru_cache(maxsize=1)
def base():
    linhas = pacote_p2()['catalogo.json']['vagas_por_grupo_verificadas']
    grupos = {v['oferta_id']: v for v in linhas}
    dados = {}
    for codigo, o in catalogo().items():
        uni, cidade = o['local'].split(' · ', 1)
        turno = o['turno'].split(' · ')[0]
        tipo = {'matutino':'Manhã', 'vespertino':'Tarde', 'noturno':'Noite',
                'noite':'Noite', 'integral':'Integral', 'manhã':'Manhã',
                'tarde':'Tarde','ead':'EaD'}.get(turno.lower(), 'Misto')
        vagas = o['vagas']
        dados[codigo] = dict(o, id=codigo, escola=uni, cidade=cidade, periodo=tipo,
            nome=o['curso'].split('(')[0].strip(), primeira=o['opcoes'][0],
            taxa=o['opcoes'][0]/vagas if vagas else None, grupo=grupos.get(codigo),
            busca=texto_busca_oferta(o))
    return dados


def detalhes(o):
    ref, linhas = historico_da_oferta(o)
    chamadas = Counter()
    for (lista, _), n in linhas:
        chamadas[lista] += n
    return dict(o, historico=ref, listas=sorted(chamadas.items(), key=lambda x:int(x[0])))


def alternativas(oferta, limite=3):
    """Outras ofertas de mesmo nome e período de ingresso, com denominador válido."""
    if not oferta:
        return []
    nome = chave(oferta['nome'])
    candidatas = (o for o in base().values()
                  if o['id'] != oferta['id'] and chave(o['nome']) == nome and o['taxa'] is not None)
    return sorted(candidatas, key=lambda o: (o['taxa'], -o['vagas'], o['id']))[:limite]


def pagina(aba, **kwargs):
    return render_template('guia.html', aba=aba, portal=edicao.AREA_ESTUDANTE,
                           edital=edicao.RETIFICACAO_2026, **kwargs)


def inicio(**contexto):
    q = request.args.get('q', '')[:90].strip()
    uni = request.args.get('uni', '')
    turno = request.args.get('turno', '')
    ordem = request.args.get('ordem', type=int, default=0)
    ordem = ordem if ordem in range(len(ORDENS)) else 0
    dados = base()
    periodos = sorted({o['periodo'] for o in dados.values()})
    uni = uni if uni in ESCOLAS else ''
    turno = turno if turno in periodos else ''
    termos = chave(q).split()
    lista = [o for o in dados.values() if (not uni or o['escola']==uni)
             and (not turno or turno==o['periodo']) and all(t in o['busca'] for t in termos)]
    def criterio(o):
        return ( -o['primeira'], o['taxa'] if o['taxa'] is not None else float('inf'),
                 -(o['taxa'] or 0), -o['vagas'], chave(o['curso']) )[ordem]
    lista.sort(key=criterio)
    if not ordem and termos:
        lista.sort(key=lambda o: relevancia_curso(o['nome'], termos))
    elif not ordem:
        # Sem busca, mostre uma amostra de cursos diferentes.
        vistos, unicos, outros = set(), [], []
        for o in lista:
            (outros if o['nome'] in vistos else unicos).append(o)
            vistos.add(o['nome'])
        lista = unicos + outros
    paginas = max(1, ceil(len(lista)/12))
    num = min(paginas,max(1,request.args.get('p',1,type=int)))
    filtros = dict(q=q, uni=uni, turno=turno, ordem=ordem, p=num)
    def link(**mudar):
        f = {**filtros, **mudar}
        params = {k:v for k,v in f.items() if v and not (k=='p' and v==1)}
        return url_for('index_page' if params else 'inicio_page', **params, _anchor='cursos')
    atual = dados.get(request.args.get('curso'))
    if atual:
        registrar('ficha_aberta', 'geral')
    elif q or uni or turno:
        registrar('busca_curso', 'com_resultado' if lista else 'vazia')
    data = datetime.fromisoformat(pacote_p2()['catalogo.json']['ofertas']['atualizado_em'])
    return pagina('Cursos', cursos=lista[(num-1)*12:num*12], total=len(lista), paginas=paginas,
                  escolas=ESCOLAS, periodos=periodos, ordens=ORDENS, link=link,
                  alternativas=alternativas(atual), oferta=detalhes(atual) if atual else None, data=data.strftime('%d/%m/%Y'), **filtros, **contexto)


def privado(resposta):
    r = make_response(resposta)
    r.headers.update({'Cache-Control':'private, no-store','X-Robots-Tag':'noindex'})
    return r


def configurar(app, faixas_boletim):
    @app.get('/guias')
    def guias():
        return pagina('Guias')

    @app.get('/biblioteca')
    def biblioteca():
        return pagina('Biblioteca')

    @app.get('/dados')
    def dados_publicos():
        return pagina('Dados', notas=faixas_boletim())

    @app.get('/salvos')
    def salvos():
        ids = dict.fromkeys(request.args.get('ids','')[:410].split(','))
        cursos = [detalhes(base()[i]) for i in ids if i in base()][:24]
        if len(cursos) == 2:
            registrar('comparacao_exibida', 'duas_ofertas')
        ranking = sorted(cursos, key=lambda o: (o['taxa'] is None, o['taxa']))
        return privado(pagina('Salvos', cursos=cursos, ranking=ranking))

    @app.get('/agenda')
    def agenda():
        registrar('agenda_consultada', 'pagina')
        eventos, meses = edicao.agenda_edicao()
        calendario = edicao.calendario_mensal(eventos)
        hoje = edicao.relogio_brasilia().date()
        mes_ativo = min(max(hoje.strftime('mes-%Y-%m'), calendario[0]['id']), calendario[-1]['id'])
        return pagina('Agenda', eventos=eventos, meses=meses, avisos=avisos_ativos(),
                      proximo=edicao.proxima_data(), hoje=hoje, calendario=calendario,
                      semana=edicao.SEMANA, mes_ativo=mes_ativo)

    @app.route('/desempenho', methods=['GET','POST'])
    def resultado():
        etapa = request.form.get('serie',type=int) if request.method=='POST' else request.args.get('serie',1,type=int)
        if etapa not in (1,2,3):
            abort(400)
        ano = request.form.get('ano',type=int) if request.method=='POST' else request.args.get('ano',2026,type=int)
        n = request.form.get('n',type=int)
        erro = request.method=='POST' and (ano not in range(2023,2027) or n is None or not 0 <= n <= 90)
        dados = faixa = None
        if not erro and n is not None:
            dados = planejamento.comparar_etapa(ano, planejamento.SERIES[etapa-1], n)
            if etapa < 3 and (dados or ano==2026):
                faixa = planejamento.projecao_historica(str(etapa),n)
        filtros = {k:request.args[k][:90] for k in ('curso','q','turno','uni','ordem','p') if k in request.args}
        retorno = url_for('index_page', **filtros, _anchor='cursos')
        coorte = next((k for k, (_, anos, _) in planejamento.CENARIOS.items()
                       if anos[etapa-1] == ano and not k.startswith('eja')), None)
        tela = pagina('Meu resultado', retorno=retorno, coorte=coorte, serie=etapa, ano=ano, n=n, erro=erro,
                              dados=dados, faixa=faixa, oferta=base().get(request.args.get('curso')))
        return privado(tela) if request.method == 'POST' or request.args else tela

    @app.get('/prepara')
    def prepara():
        return pagina('Prepara', itens=[dict(tema=q.tema, texto=q.enunciado, opcoes=q.alternativas,
                                            disciplina=q.disciplina) for q in ITENS])

    @app.post('/prepara/corrigir')
    def corrigir():
        request.max_content_length = 512
        item = request.form.get('item',type=int)
        resposta = request.form.get('resposta',type=int)
        if item not in range(len(ITENS)) or resposta not in range(4):
            return privado((jsonify(erro='Escolha uma alternativa.'),400))
        registrar('treino_corrigido', 'diagnostico' if item < sum(map(len, RODADAS)) else 'revisao')
        q = ITENS[item]
        return privado(jsonify(correta=q.gabarito, explicacao=q.explicacao, tarefa=q.tarefa))
