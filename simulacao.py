"""Simulador de estudo. A nota oficial é informada pelo estudante."""
from fractions import Fraction
from math import ceil

from flask import request, render_template
from dados_planejamento import lote_ativo
from edicao import AREA_ESTUDANTE, EDITAL_2026, proxima_data
from guia import base, detalhes, alternativas, privado
from ofertas import buscar_ofertas, identificador
from regras_provao import decimal_valido, fatores_historicos, regra_informativa_2026
from retorno import estado_minimo

MODOS = {
    'regular': '3ª série · prova de 2026',
    'meta': 'Planejar a 3ª série · pesos de 2026',
    'eja': 'EJA · prova de 2026',
    'historico': 'Simulação da comunidade · 2025',
    'boletim': 'Já tenho a nota do boletim',
}


def fatores(modo):
    if modo == 'historico':
        return fatores_historicos()
    etapas = regra_informativa_2026()[0][modo]
    pesos = [0] * (4 - len(etapas)) + [peso for _, peso in etapas]
    return tuple(Fraction(p, m) for p, m in zip(pesos, (90, 90, 90, 20)))


def calcular(modo, valores, piso=0):
    if modo == 'boletim':
        nota = decimal_valido(valores.get('nota', ''))
        if nota is None:
            raise ValueError('Confira a nota do boletim. Use um valor de 0 a 100.')
        return dict(total=Fraction(nota), partes=[], cenarios=[])
    planejamento = modo == 'meta'
    pesos = fatores('regular' if planejamento else modo)
    partes = []
    for i, peso in enumerate(pesos):
        if not peso or (planejamento and i >= 2):
            continue
        nome = 'Redação' if i == 3 else f'{i + 1}ª série'
        limite = 20 if i == 3 else 90
        valor = decimal_valido(valores.get(('p1','p2','p3','red')[i], ''), limite, i != 3)
        if valor is None:
            raise ValueError(f'{nome} · preencha um valor de 0 a {limite}.')
        partes.append((nome, Fraction(valor) * peso, limite * peso))
    anteriores = sum(p[1] for p in (partes if planejamento else partes[:-2]))
    total = None if planejamento else sum(p[1] for p in partes)
    cenarios = []
    redacao_atual = None if planejamento else partes[-1][1] / pesos[-1]
    if planejamento or valores.get('meta', '').strip():
        meta = decimal_valido(valores.get('meta', ''))
        if meta is None:
            raise ValueError('Use uma meta de 0 a 100.')
        falta = Fraction(meta) - anteriores
        notas = {10, 12, 14, 16, 18, 20}
        if not planejamento:
            notas.add(redacao_atual)
        for redacao in sorted(notas):
            minimo = max(piso, ceil((falta - redacao * pesos[-1]) / pesos[-2]))
            cenarios.append((redacao, minimo if minimo <= 90 else None))
    # No planejamento, ilustre com 16 ou a próxima redação que viabiliza a meta.
    exemplo = next(((r, n) for r, n in cenarios if r >= 16 and n is not None), None)
    return dict(total=total, partes=partes, cenarios=cenarios, exemplo=exemplo,
                redacao=redacao_atual, necessarios=dict(cenarios).get(redacao_atual),
                teto=anteriores + 90 * pesos[-2] + 20 * pesos[-1])


def configurar(app):
    @app.route('/simular', methods=['GET', 'POST'])
    def simular():
        request.max_content_length = 8192
        form = request.form
        modo = form.get('modo', request.args.get('modo'))
        if modo not in MODOS:
            modo = 'regular'
        origem = form if request.method == 'POST' else request.args
        codigo = origem.get('curso', '')
        consulta = form.get('q', '').strip()[:90]
        grupo = form.get('grupo', '')
        grupo = grupo if grupo in ('A', 'B', 'C') else ''
        dados = base()
        opcoes = []
        resultado = erro = curso = piso = None
        referencias = []
        minimo = regra_informativa_2026()[2]['minimo']
        buscando = form.get('acao') == 'buscar' or 'pagina' in form
        if buscando:
            codigo = ''
        if codigo in dados:
            curso = detalhes(dados[codigo])
        exige_minimo = (curso and modo in ('regular', 'eja', 'meta')
                         and estado_minimo(curso['escola'], 0) == 'abaixo')
        acertos = decimal_valido(form.get('p3', ''), 90, True)
        if request.method == 'POST' and form.get('acao') != 'editar':
            try:
                valores = form
                if modo != 'meta' and form.get('meta', '').strip() and decimal_valido(form['meta']) is None:
                    erro = 'Use uma meta de 0 a 100.'
                    valores = form.copy()
                    valores.pop('meta')
                resultado = calcular(modo, valores, minimo if exige_minimo else 0)
            except ValueError as exc:
                erro = str(exc)
        if resultado and buscando and len(consulta) >= 2:
            opcoes = buscar_ofertas(consulta, 'curso')
        paginas = max(1, ceil(len(opcoes) / 12))
        pagina = min(paginas, max(1, form.get('pagina', 1, type=int)))
        exibidas = [dados[identificador(o)] for o in opcoes[(pagina - 1) * 12:pagina * 12]]
        if curso:
            if modo in ('regular', 'eja') and resultado:
                piso = estado_minimo(curso['escola'], acertos)
            referencias = [r for chave, r in lote_ativo()['referencias'].items()
                           if chave[0] == codigo and chave[2] == 1 and (not grupo or chave[3] == grupo)]
        meta = decimal_valido(form.get('meta', ''))
        diferenca = None
        if resultado and resultado['total'] is not None and meta is not None:
            diferenca = resultado['total'] - Fraction(meta)
        vagas_grupo = None
        if curso and grupo and curso['grupo']:
            vagas_grupo = sum(v[grupo] for k, v in curso['grupo']['por_reserva'].items()
                              if k == 'EP' or curso['escola'] != 'FATEC')
        return privado(render_template('simular.html', modos=MODOS, modo=modo, form=form,
            curso=curso, opcoes=exibidas, total=len(opcoes),
            buscando=buscando, pagina=pagina, paginas=paginas, consulta=consulta,
            grupo=grupo, resultado=resultado,
            erro=erro, referencias=referencias, outras=alternativas(curso), piso=piso,
            minimo=minimo, acertos=acertos, diferenca=diferenca, meta=meta,
            exige_minimo=exige_minimo, vagas_grupo=vagas_grupo,
            evento=proxima_data(), edital=EDITAL_2026, portal=AREA_ESTUDANTE))
