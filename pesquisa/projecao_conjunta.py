"""Cenários descritivos de acertos III; nunca de ingresso.

Uso offline: python pesquisa/projecao_conjunta.py 2023_3.zip 2024_5.zip 2025_9.zip
Emite JSON agregado em stdout só depois de conferir os três SHA-256 e a coorte.
"""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

if __package__:
    from .validar_projecoes import carregar
else:
    from validar_projecoes import carregar

ANOS = (2023, 2024, 2025)
NOMES = ('2023_3.zip', '2024_5.zip', '2025_9.zip')
TESTE_MIN, TREINO_MIN = 100, 200
CAMPOS = ['i', 'ii', 'iii']
COORTE = 239521
FONTE = 'https://dados.educacao.sp.gov.br/dataset/microdados-de-alunos-do-sistema-de-avalia%C3%A7%C3%A3o-de-rendimento-escolar-do-estado-de-s%C3%A3o-paulo'


def sha256(arquivo):
    h = hashlib.sha256()
    with open(arquivo, 'rb') as f:
        for bloco in iter(lambda: f.read(1024 * 1024), b''):
            h.update(bloco)
    return h.hexdigest()


def coorte(arquivos):
    assinaturas = {nome: sha for sha, nome in (linha.split() for linha in
                   Path(__file__).with_name('sha256.txt').read_text().splitlines() if linha.strip())}
    for arq, nome in zip(arquivos, NOMES, strict=True):
        if sha256(arq) != assinaturas[nome]:
            raise ValueError(f'SHA-256 divergente: {nome}. Não gerar a referência.')
    partes = []
    for s, (arq, ano, campo) in enumerate(zip(arquivos, ANOS, CAMPOS, strict=True), 1):
        df = carregar(arq, ano)
        partes.append(df.loc[df.SERIE_ANO.eq(f'EM-{s}ª série'), 'total'].rename(campo))
    df = pd.concat(partes, axis=1, join='inner')
    if len(df) != COORTE:
        raise ValueError('Coorte difere dos 239.521 percursos da referência.')
    return df, {n: assinaturas[n] for n in NOMES}


def particao(identificador):
    # Idêntica mesmo após reordenar os CSVs; não expõe o identificador.
    texto = 'mp-ipii-iii-v1:' + str(identificador)
    return int.from_bytes(hashlib.sha256(texto.encode()).digest()[:8], 'big') % 10


def ajustar(t, colunas):
    g = t.groupby(colunas)['iii']
    r = g.quantile([.1, .5, .9], interpolation='nearest').unstack().astype(int)
    r.columns = ['lo', 'centro', 'hi']
    r['n'] = g.size()
    return r


def metricas(b, suf):
    e = b['centro'+suf] - b.iii
    return {'mae_acertos': round(float(abs(e).mean()), 3),
            'vies_acertos': round(float(e.mean()), 3),
            'cobertura_pct': round(float(100*b.iii.between(b['lo'+suf], b['hi'+suf]).mean()), 2),
            'largura_media_acertos': round(float((b['hi'+suf]-b['lo'+suf]).mean()), 2)}


def avaliar(dados):
    if not dados.index.is_unique or dados.index.hasnans:
        raise ValueError('É necessário um identificador distinto por trajetória.')
    x = dados[CAMPOS].copy()
    if not (x.notna() & x.ge(0) & x.le(90) & x.mod(1).eq(0)).all().all():
        raise ValueError('Trajetória com acertos ausentes, fracionários ou fora de escala.')
    x = x.astype(int)
    x['b1'], x['b2'] = x.i//5, x.ii//5
    x['parte'] = x.index.map(particao)
    t, v = x[x.parte < 8], x[x.parte >= 8]
    if t.empty or v.empty:
        raise ValueError('Partição sem treino ou sem teste.')
    keys = ['b1', 'b2']
    r = ajustar(t, keys)
    # Estabilidade do centro em metades disjuntas, sem consultar os desfechos do teste.
    for a, metade in enumerate([t[t.parte < 4], t[t.parte >= 4]]):
        r = r.join(ajustar(metade, keys)[['centro','n']].add_suffix(str(a)))
    r = r[(r.n >= TREINO_MIN) & (r.n0 >= TREINO_MIN//4) & (r.n1 >= TREINO_MIN//4)]
    # Congele a regra antes da comparação: suporte definido sem o desfecho.
    nv = v.groupby(keys).size().rename('nv')
    r = r.join(nv)
    r = r[r.nv >= TESTE_MIN]
    base = ajustar(t, ['b2']).add_suffix('_base')
    exato = ajustar(t, ['ii']).add_suffix('_exata')
    exato = exato[exato.n_exata >= TREINO_MIN]
    b = (v.join(r, on=keys, how='inner').join(base, on='b2', how='inner')
         .join(exato, on='ii', how='inner'))
    # Após restringir a II exata, confronte modelos nos mesmos pontos com suporte.
    b = b[b.groupby(keys).iii.transform('size') >= TESTE_MIN]
    out = {'versao': 1, 'fonte': FONTE,
           'habilitado_em_producao': False, 'validacao_temporal_independente': False,
           'uso': 'Exploratório. Não ativar no produto sem verificar compatibilidade das edições e validar o ganho em uma coorte independente.', 'edicoes': dict(zip(CAMPOS, ANOS)),
           'unidade': 'questões corretas na III/2025; não é nota final, aprovação nem previsão validada para outra edição',
           'populacao': 'Mesma pessoa nas três séries consecutivas, dois dias presentes, nota válida, dez acertos preenchidos e ID único entre elegíveis por edição.',
           'metodo': 'Blocos contíguos de cinco acertos por etapa. Percentis empíricos 10, 50 e 90 (nearest). SHA-256 por ID: partes 0–7 treino, 8–9 teste interno; apenas uma coorte, sem teste temporal independente.',
           'criterio': 'Suporte: 200 treino, 100 teste e 50 em cada metade do treino. Exibir apenas se o suporte retiver >= 80% do teste, superar em MAE II exata, repetir II e a mediana global, limite inferior do IC95% normal pareado do ganho global em MAE > 0, ganho em ambas as partes do teste, mediana varia até 2 entre metades do treino e cobertura local >= 70%. Filtros de qualidade são triagem interna, não validação externa.',
           'limitacoes': ['Ganho e IC são internos, condicionados ao ajuste. O IC trata trajetórias como independentes e não corrige dependência por escola ou edição.', 'Não representa quem faltou, repetiu, mudou de trajetória ou não foi pareado. Sem desfecho de ingresso, redação ou grupo de concorrência.', 'P10 e P90 descrevem a distribuição; 80% não é cobertura garantida. Ausência de célula significa que a referência não está habilitada.'],
           'n_coorte': len(x), 'n_treino': len(t), 'n_teste': len(v),
           'n_teste_suporte_comum': len(b), 'n_teste_fora_suporte': len(v)-len(b),
           'suporte_pct': round(100*len(b)/len(v), 2), 'celulas': []}
    if len(b) < 2:
        out['situacao'] = 'sem suporte'
        return out
    ganho = (b.centro_base-b.iii).abs() - (b.centro-b.iii).abs()
    m, se = float(ganho.mean()), float(ganho.std()/np.sqrt(len(b)))
    metades = ganho.groupby(b.parte).mean()
    ref_global = float(t.iii.quantile(.5, interpolation='nearest'))
    mae_global = float((ref_global-b.iii).abs().mean())
    mae_repetir = float((b.ii-b.iii).abs().mean())
    mae_conjunta = float((b.centro-b.iii).abs().mean())
    ok = bool(len(b)/len(v) >= .80 and mae_conjunta < min(mae_global,mae_repetir,float((b.centro_exata-b.iii).abs().mean()))
              and m-1.96*se > 0 and len(metades)==2 and (metades>0).all())
    out.update(ii_apenas=metricas(b,'_base'), ii_apenas_exata=metricas(b,'_exata'), i_mais_ii=metricas(b,''),
               mae_mediana_global=round(mae_global,3), mae_repetir_ii=round(mae_repetir,3),
               ganho_mae=round(m,3), ic95_ganho=[round(m-1.96*se,3),round(m+1.96*se,3)],
               ganho_por_parte_teste=[round(float(i),3) for i in metades], situacao='comparação interna favorável' if ok else 'não recomendado')
    ganho_exato = (b.centro_exata-b.iii).abs() - (b.centro-b.iii).abs()
    mx, sx = float(ganho_exato.mean()), float(ganho_exato.std()/np.sqrt(len(b)))
    out['comparacao_ii_exata'] = dict(ganho_mae=round(mx,3),
        ic95_ganho=[round(mx-1.96*sx,3),round(mx+1.96*sx,3)],
        ganho_por_parte_teste=[round(float(z),3) for z in ganho_exato.groupby(b.parte).mean()])
    for (i,j), g in b.groupby(keys):
        a = g.iloc[0]
        cobertura = int(g.iii.between(a.lo,a.hi).sum())
        if not ok or cobertura/len(g) < .70 or abs(a.centro0-a.centro1)>2:
            continue
        out['celulas'].append({'i':[int(i*5),min(90,int(i*5+4))], 'ii':[int(j*5),min(90,int(j*5+4))],
                              'p10':int(a.lo),'mediana':int(a.centro),'p90':int(a.hi),
                              'n_treino':int(a.n),'n_teste':len(g), 'n_dentro_faixa':cobertura,
                              'medianas_metades_treino':[int(a.centro0),int(a.centro1)],
                              'mediana_apenas_ii':int(a.centro_base)})
    out['n_teste_celulas_exibiveis'] = sum(c['n_teste'] for c in out['celulas'])
    out['exemplos'] = []
    for i in (40, 65):
        c = next((c for c in out['celulas'] if c['i'][0]<=i<=c['i'][1]
                  and c['ii'][0]<=55<=c['ii'][1]), None)
        treino = t[(t.b1 == i//5) & (t.b2 == 55//5)]
        teste = v[(v.b1 == i//5) & (v.b2 == 55//5)]
        motivos = []
        if len(treino)<TREINO_MIN:
            motivos.append('menos de 200 no treino')
        if len(teste)<TESTE_MIN:
            motivos.append('menos de 100 no teste')
        if c is None and not motivos:
            motivos.append('outros critérios de estabilidade, comparabilidade ou qualidade não atendidos')
        out['exemplos'].append({'i':i, 'ii':55,'resultado':c, 'limitacoes_locais':motivos})
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('arquivos',nargs=3)
    dados, hashes = coorte(parser.parse_args().arquivos)
    print(json.dumps(dict(avaliar(dados), sha256=hashes), ensure_ascii=False, indent=2, allow_nan=False))


if __name__ == '__main__':
    main()
