import pandas as pd
from sqlalchemy import create_engine,bindparam, text
import warnings

warnings.filterwarnings('ignore')

#### IMPORTS PARA BACKBONE

import time

from unidecode import unidecode
from selenium import webdriver
from selenium.webdriver.chrome.service import Service 
from selenium.webdriver.support.ui import Select
import chromedriver_autoinstaller
service = Service(chromedriver_autoinstaller.install())

engine = create_engine('mysql+pymysql://viabilidade:senha_segura123#@10.0.15.243:3306/desenvolvimento_viabilidade')

facilidade_tecnologia = pd.read_excel('arquivos/facilidades_tecnologia_prioridade.xlsx').sort_values('PRIORIDADE',ascending=True)

filtros_terceiros = pd.read_excel('arquivos/filtros_terceiros.xlsx')
df_padrao_colunas = pd.read_excel('arquivos/colunas_padrao.xlsx')


capacity_funil = pd.read_sql('SELECT * FROM capacity_funil', engine)
capacity_fixa = pd.read_sql('SELECT * FROM capacity_fixa', engine)
custos_proprios = pd.read_sql('SELECT * FROM custos_nfv', engine)

def analise_abordado(caminho_04,resumosoe):

    mapa_fixa = (
        capacity_fixa
        .drop_duplicates(subset=['FACILIDADE', 'SIGLA_EMBRATEL'])
        .set_index(['FACILIDADE', 'SIGLA_EMBRATEL'])['TOTAL']
    )

    condicao = resumosoe['FACILIDADE_ABORDADO'].isin(['FO GPON ETH', 'FO EDD ETH'])

    chaves_busca = pd.MultiIndex.from_frame(
        resumosoe.loc[condicao, ['FACILIDADE_ABORDADO', 'ESTACAO_ENTREGA_ABORDADO']]
    )

    resumosoe.loc[condicao, 'BANDA_ABORDADO'] = chaves_busca.map(mapa_fixa)

    df_04 = pd.read_excel(caminho_04).fillna('')

    extraido = df_04["VELOCIDADE"].astype("string").str.strip().str.replace(",", ".", regex=False).str.extract(r"(?i)(\d+(?:\.\d+)?)\s*([KMG])")
    
    valor = pd.to_numeric(extraido[0], errors="coerce")
    unidade = extraido[1].str.upper()

    fator = unidade.map({
            "K": 0.001,   # Kbps -> Mbps
            "M": 1,       # Mbps -> Mbps
            "G": 1000     # Gbps -> Mbps
        })

    df_04["VEL"] = valor * fator

    for index, value in df_04.iterrows():
        if value.SERVICO != 'VPE - VIP BSOD LIGHT':
            facilidade_abordado = next(iter(resumosoe.loc[(resumosoe['SEV'] == value.SEV) & (condicao),'FACILIDADE_ABORDADO']), None)
            banda_abordado = next(iter(resumosoe.loc[(resumosoe['SEV'] == value.SEV) & (condicao),'BANDA_ABORDADO']), None)
            id_abordado = next(iter(resumosoe.loc[(resumosoe['SEV'] == value.SEV) & (condicao),'ID_ACESSO_ABORDADO']), None)
            estacao_abordado = next(iter(resumosoe.loc[(resumosoe['SEV'] == value.SEV) & (condicao),'ESTACAO_ENTREGA_ABORDADO']), None)
            
            if (facilidade_abordado is not None) & (not pd.isna(banda_abordado)):
                if facilidade_abordado == 'FO EDD ETH':
                    vel_max_abordado = next(iter(facilidade_tecnologia.loc[facilidade_tecnologia['TECNOLOGIA'] == 'FO EDD FIXA','VELOCIDADE_MAX']), None)
                else:
                    vel_max_abordado = next(iter(facilidade_tecnologia.loc[facilidade_tecnologia['TECNOLOGIA'] == 'GPON FIXA','VELOCIDADE_MAX']), None)

                if (banda_abordado >= value.VEL) & (value.VEL <= vel_max_abordado):
                    df_04.at[index, 'RESPOSTA_FACILIDADE'] = facilidade_abordado
                    df_04.at[index, 'ESTACAO_DE_ENTREGA'] = estacao_abordado
                    df_04.at[index, 'DESIGNACAO'] = id_abordado
                    df_04.at[index, 'UPGRADE'] = 'X'
                    if facilidade_abordado == 'FO EDD ETH':
                        df_04.at[index, 'TECNOLOGIA_ACESSO_PRINCIPAL'] = 'FO EDD FIXA'
                    else:
                        df_04.at[index, 'TECNOLOGIA_ACESSO_PRINCIPAL'] = 'GPON FIXA'

    df_04.drop(columns=['VEL']).to_excel('04_PADRAO.xlsx',index=False)

def primeira_analise(caminho_04,nuvens,resumosoe,restricao,resultado):

    analise_abordado(caminho_04=caminho_04,resumosoe=resumosoe)

    df_04 = pd.read_excel(caminho_04).fillna('')

    extraido = df_04["VELOCIDADE"].astype("string").str.strip().str.replace(",", ".", regex=False).str.extract(r"(?i)(\d+(?:\.\d+)?)\s*([KMG])")

    valor = pd.to_numeric(extraido[0], errors="coerce")
    unidade = extraido[1].str.upper()

    fator = unidade.map({
            "K": 0.001,   # Kbps -> Mbps
            "M": 1,       # Mbps -> Mbps
            "G": 1000     # Gbps -> Mbps
        })

    df_04["VEL"] = valor * fator

    # Garante que não há SEVs duplicadas na df2 (pega a primeira ocorrência) e cria o mapa
    mapa_protocolo = resultado.drop_duplicates('SEV').set_index('SEV')['PROTOCOLO']

    # Preenche a nova coluna na tabela 'df'
    df_04['PROTOCOLO_GAIA'] = df_04['SEV'].map(mapa_protocolo)
    

    ### ANALISE ABORDADO GAIA
    # mapa_fixa = (
    #     capacity_fixa
    #     .drop_duplicates(subset=['FACILIDADE', 'SIGLA_EMBRATEL'])
    #     .set_index(['FACILIDADE', 'SIGLA_EMBRATEL'])['TOTAL']
    # )

    # condicao = resumosoe['FACILIDADE_ABORDADO'].isin(['FO GPON ETH', 'FO EDD ETH'])

    # chaves_busca = pd.MultiIndex.from_frame(
    #     resumosoe.loc[condicao, ['FACILIDADE_ABORDADO', 'ESTACAO_ENTREGA_ABORDADO']]
    # )

    # resumosoe.loc[condicao, 'BANDA_ABORDADO'] = chaves_busca.map(mapa_fixa)

    # for index, value in df_04.iterrows():
    #     if value.SERVICO != 'VPE - VIP BSOD LIGHT':
    #         facilidade_abordado = next(iter(resumosoe.loc[(resumosoe['SEV'] == value.SEV) & (condicao),'FACILIDADE_ABORDADO']), None)
    #         banda_abordado = next(iter(resumosoe.loc[(resumosoe['SEV'] == value.SEV) & (condicao),'BANDA_ABORDADO']), None)
    #         id_abordado = next(iter(resumosoe.loc[(resumosoe['SEV'] == value.SEV) & (condicao),'ID_ACESSO_ABORDADO']), None)
    #         estacao_abordado = next(iter(resumosoe.loc[(resumosoe['SEV'] == value.SEV) & (condicao),'ESTACAO_ENTREGA_ABORDADO']), None)
            
    #         if (facilidade_abordado is not None) & (not pd.isna(banda_abordado)):
    #             if facilidade_abordado == 'FO EDD ETH':
    #                 vel_max_abordado = next(iter(facilidade_tecnologia.loc[facilidade_tecnologia['TECNOLOGIA'] == 'FO EDD FIXA','VELOCIDADE_MAX']), None)
    #             else:
    #                 vel_max_abordado = next(iter(facilidade_tecnologia.loc[facilidade_tecnologia['TECNOLOGIA'] == 'GPON FIXA','VELOCIDADE_MAX']), None)

    #             if (banda_abordado >= value.VEL) & (value.VEL <= vel_max_abordado):
    #                 df_04.at[index, 'RESPOSTA_FACILIDADE'] = facilidade_abordado
    #                 df_04.at[index, 'ESTACAO_DE_ENTREGA'] = estacao_abordado
    #                 df_04.at[index, 'DESIGNACAO'] = id_abordado
    #                 df_04.at[index, 'UPGRADE'] = 'X'
    #                 if facilidade_abordado == 'FO EDD ETH':
    #                     df_04.at[index, 'TECNOLOGIA_ACESSO_PRINCIPAL'] = 'FO EDD FIXA'
    #                 else:
    #                     df_04.at[index, 'TECNOLOGIA_ACESSO_PRINCIPAL'] = 'GPON FIXA'


    ##### ANALISE GAIA NOVO ACESSO

    for index, value in df_04.iterrows():
        if value.SERVICO == 'VPE - VIP BSOD LIGHT':
            for i,t in facilidade_tecnologia[(facilidade_tecnologia.ATENDE_BLC == 'OK') & (facilidade_tecnologia.FACILIDADE != value.FACILIDADE_ACESSO_DISTINTO.replace(' ','_'))].iterrows():
                if df_04.at[index, 'RESPOSTA_FACILIDADE'] == '':
                    possui_restricao = (
                            (restricao['SEV'] == value.SEV) & 
                            (restricao['TECNOLOGIA_IMPACTADA'].str.contains(t.TECNOLOGIA, case=False, na=False))
                            ).any()
                    if possui_restricao:
                        continue
                    else:
                        viabilidade = next(iter(resumosoe.loc[resumosoe['SEV'] == value.SEV, t.FACILIDADE]), None)
                        info = next(iter(resumosoe.loc[resumosoe['SEV'] == value.SEV, f'{t.FACILIDADE}_INFORMACAO']), None)
                        estacao = next(iter(resumosoe.loc[resumosoe['SEV'] == value.SEV, f'{t.FACILIDADE}_ESTACAO_ENTREGA']), None)
                        if viabilidade == 'VIAVEL':
                            df_04.at[index, 'RESPOSTA_FACILIDADE'] = t.FACILIDADE.replace('_', ' ')
                            df_04.at[index, 'ESTACAO_DE_ENTREGA'] = estacao
                            df_04.at[index, 'OBS_FECHAMENTO'] = info
                            df_04.at[index, 'TECNOLOGIA_ACESSO_PRINCIPAL'] = t.TECNOLOGIA
                            break
        else:
            for i,t in facilidade_tecnologia[(facilidade_tecnologia.ATENDE_BLC == 'NOK') & (facilidade_tecnologia.FACILIDADE != value.FACILIDADE_ACESSO_DISTINTO.replace(' ','_'))].iterrows():
                if df_04.at[index, 'RESPOSTA_FACILIDADE'] == '':
                
                    possui_restricao = (
                                        (restricao['SEV'] == value.SEV) & 
                                        (restricao['TECNOLOGIA_IMPACTADA'].str.contains(t.TECNOLOGIA, case=False, na=False))
                                        ).any()
                    if possui_restricao:
                        continue
                    else:
                        if t.TECNOLOGIA != 'TERCEIRO ETH':
                            if t.VELOCIDADE_MAX >= value.VEL:
                                viabilidade = next(iter(resumosoe.loc[resumosoe['SEV'] == value.SEV, t.FACILIDADE]), None)
                                info = next(iter(resumosoe.loc[resumosoe['SEV'] == value.SEV, f'{t.FACILIDADE}_INFORMACAO']), None)
                                estacao = next(iter(resumosoe.loc[resumosoe['SEV'] == value.SEV, f'{t.FACILIDADE}_ESTACAO_ENTREGA']), None)
                                if (viabilidade == 'VIAVEL') | (viabilidade == 'NUVEM AVALIAR CAPACIDADE'):
                                    try:
                                        info = [item.strip() for item in info.removeprefix('NUVEM:').split('/')]
                                    except:
                                        continue
                                    if t.VERIFICA_CAPACITY == 'S':
                                        if t.BASE_CAPACITY == 'FIXA':
                                            for nome_nuvem in info:
                                                estacao_fixa = next(iter(nuvens.loc[(nuvens['SEV'] == value.SEV) & (nuvens['NOME_NUVEM'] == nome_nuvem) & (nuvens['TECNOLOGIA'] == t.TECNOLOGIA),'ESTACAO_ENTREGA']), None)
                                                banda_fixa = next(iter(capacity_fixa.loc[(capacity_fixa['SIGLA_EMBRATEL'] == estacao_fixa) & (capacity_fixa['TECNOLOGIA'] == t.TECNOLOGIA),'TOTAL']), None)
                                                estacao_entrega_fixa = next(iter(capacity_fixa.loc[(capacity_fixa['SIGLA_EMBRATEL'] == estacao_fixa) & (capacity_fixa['TECNOLOGIA'] == t.TECNOLOGIA),'ESTACAO_BB']), None)
                                                if (estacao_fixa is not None) & (banda_fixa is not None):
                                                    if banda_fixa >= value.VEL:
                                                        df_04.at[index, 'RESPOSTA_FACILIDADE'] = t.FACILIDADE.replace('_', ' ')
                                                        df_04.at[index, 'ESTACAO_DE_ENTREGA'] = estacao_entrega_fixa
                                                        df_04.at[index, 'OBS_FECHAMENTO'] = nome_nuvem
                                                        df_04.at[index, 'TECNOLOGIA_ACESSO_PRINCIPAL'] = t.TECNOLOGIA
                                                        break
                                        elif t.BASE_CAPACITY == 'FUNIL':
                                            for nome_nuvem in info:
                                                estacao_movel = next(iter(nuvens.loc[(nuvens['SEV'] == value.SEV) & (nuvens['NOME_NUVEM'] == nome_nuvem) & (nuvens['TECNOLOGIA'] == t.TECNOLOGIA),'SIGLA_ESTACAO_CLARO']), None)
                                                banda_movel = next(iter(capacity_funil.loc[(capacity_funil['SITE'] == estacao_movel),'BANDA']), None)
                                                if (estacao_movel is not None) & (banda_movel is not None):
                                                    if banda_movel >= value.VEL:
                                                        df_04.at[index, 'RESPOSTA_FACILIDADE'] = t.FACILIDADE.replace('_', ' ')
                                                        df_04.at[index, 'ESTACAO_DE_ENTREGA'] = estacao_movel
                                                        df_04.at[index, 'OBS_FECHAMENTO'] = nome_nuvem
                                                        df_04.at[index, 'TECNOLOGIA_ACESSO_PRINCIPAL'] = t.TECNOLOGIA
                                                        break
                                    elif t.VERIFICA_CAPACITY == 'N':
                                        df_04.at[index, 'RESPOSTA_FACILIDADE'] = t.FACILIDADE.replace('_', ' ')
                                        df_04.at[index, 'ESTACAO_DE_ENTREGA'] = estacao
                                        df_04.at[index, 'OBS_FECHAMENTO'] = info
                                        df_04.at[index, 'TECNOLOGIA_ACESSO_PRINCIPAL'] = t.TECNOLOGIA
                                        break
                        elif t.TECNOLOGIA == 'TERCEIRO ETH':
                            viabilidade = next(iter(resumosoe.loc[resumosoe['SEV'] == value.SEV, t.FACILIDADE]), None)
                            info = next(iter(resumosoe.loc[resumosoe['SEV'] == value.SEV, f'{t.FACILIDADE}_INFORMACAO']), None)
                            estacao = next(iter(resumosoe.loc[resumosoe['SEV'] == value.SEV, f'{t.FACILIDADE}_ESTACAO_ENTREGA']), None)
                            if (viabilidade == 'VIAVEL'):

                                info = ' / '.join(
                                    nome.strip() 
                                    for nome in info.partition('PROPRIETARIO NUVEM:')[2].split('/') 
                                    if nome.strip() and nome.strip().upper() != 'MOBWIRE'
                                )
                                if (info != ''):
                                    estacao = estacao.split('/')[0].strip()

                                    df_04.at[index, 'RESPOSTA_FACILIDADE'] = t.FACILIDADE.replace('_', ' ')
                                    df_04.at[index, 'ESTACAO_DE_ENTREGA'] = estacao
                                    df_04.at[index, 'CONCATENADO_PROVEDOR'] = info
                                    df_04.at[index, 'TECNOLOGIA_ACESSO_PRINCIPAL'] = t.TECNOLOGIA
                                    break

    df_04.loc[df_04['RESPOSTA_FACILIDADE'] == '','RESPOSTA_FACILIDADE'] = 'INVIAVEL'

    df_04.drop(columns=['VEL']).to_excel('04_PADRAO.xlsx',index=False)

def proximo_acesso(caminho_04,nuvens,resumosoe,restricao):    

    df_04 = pd.read_excel(caminho_04).fillna('')

    extraido = df_04["VELOCIDADE"].astype("string").str.strip().str.replace(",", ".", regex=False).str.extract(r"(?i)(\d+(?:\.\d+)?)\s*([KMG])")

    valor = pd.to_numeric(extraido[0], errors="coerce")
    unidade = extraido[1].str.upper()

    fator = unidade.map({
            "K": 0.001,   # Kbps -> Mbps
            "M": 1,       # Mbps -> Mbps
            "G": 1000     # Gbps -> Mbps
        })

    df_04["VEL"] = valor * fator

    for index, value in df_04.loc[df_04['TRAVA_ACESSO'] == ''].iterrows():
        if value.SERVICO == 'VPE - VIP BSOD LIGHT':
            for i,t in facilidade_tecnologia[(facilidade_tecnologia.ATENDE_BLC == 'OK') & (facilidade_tecnologia.FACILIDADE != value.FACILIDADE_ACESSO_DISTINTO.replace(' ','_')) & (facilidade_tecnologia.FACILIDADE != value.RESPOSTA_FACILIDADE.replace(' ','_'))].iterrows():
                possui_restricao = (
                        (restricao['SEV'] == value.SEV) & 
                        (restricao['TECNOLOGIA_IMPACTADA'].str.contains(t.TECNOLOGIA, case=False, na=False))
                        ).any()
                if possui_restricao:
                    continue
                else:
                    # aux_resumosoe = resumosoe[resumosoe['SEV'] == value.SEV]
                    viabilidade = next(iter(resumosoe.loc[resumosoe['SEV'] == value.SEV, t.FACILIDADE]), None)
                    info = next(iter(resumosoe.loc[resumosoe['SEV'] == value.SEV, f'{t.FACILIDADE}_INFORMACAO']), None)
                    estacao = next(iter(resumosoe.loc[resumosoe['SEV'] == value.SEV, f'{t.FACILIDADE}_ESTACAO_ENTREGA']), None)
                    if viabilidade == 'VIAVEL':
                        df_04.at[index, 'RESPOSTA_FACILIDADE'] = t.FACILIDADE.replace('_', ' ')
                        df_04.at[index, 'ESTACAO_DE_ENTREGA'] = estacao
                        df_04.at[index, 'OBS_FECHAMENTO'] = info
                        df_04.at[index, 'TECNOLOGIA_ACESSO_PRINCIPAL'] = t.TECNOLOGIA
                        break
            if df_04.at[index,'RESPOSTA_FACILIDADE'] == value.RESPOSTA_FACILIDADE:
                df_04.at[index, 'RESPOSTA_FACILIDADE'] = 'INVIAVEL'
                df_04.at[index, 'ESTACAO_DE_ENTREGA'] = ''
                df_04.at[index, 'OBS_FECHAMENTO'] = ''
                df_04.at[index, 'TECNOLOGIA_ACESSO_PRINCIPAL'] = ''
                df_04.at[index, 'CONCATENADO_PROVEDOR'] = ''
        else:
            for i,t in facilidade_tecnologia[(facilidade_tecnologia.ATENDE_BLC == 'NOK') & (facilidade_tecnologia.FACILIDADE != value.FACILIDADE_ACESSO_DISTINTO.replace(' ','_')) & (facilidade_tecnologia.FACILIDADE != value.RESPOSTA_FACILIDADE.replace(' ','_'))].iterrows():

                possui_restricao = (
                                    (restricao['SEV'] == value.SEV) & 
                                    (restricao['TECNOLOGIA_IMPACTADA'].str.contains(t.TECNOLOGIA, case=False, na=False))
                                    ).any()
                if possui_restricao:
                    continue
                else:
                    if t.TECNOLOGIA != 'TERCEIRO ETH':
                        if t.VELOCIDADE_MAX >= value.VEL:
                            viabilidade = next(iter(resumosoe.loc[resumosoe['SEV'] == value.SEV, t.FACILIDADE]), None)
                            info = next(iter(resumosoe.loc[resumosoe['SEV'] == value.SEV, f'{t.FACILIDADE}_INFORMACAO']), None)
                            estacao = next(iter(resumosoe.loc[resumosoe['SEV'] == value.SEV, f'{t.FACILIDADE}_ESTACAO_ENTREGA']), None)
                            if (viabilidade == 'VIAVEL') | (viabilidade == 'NUVEM AVALIAR CAPACIDADE'):
                                try:
                                    info = [item.strip() for item in info.removeprefix('NUVEM:').split('/')]
                                except:
                                    continue
                                if t.VERIFICA_CAPACITY == 'S':
                                    if t.BASE_CAPACITY == 'FIXA':
                                        for nome_nuvem in info:
                                            estacao_fixa = next(iter(nuvens.loc[(nuvens['SEV'] == value.SEV) & (nuvens['NOME_NUVEM'] == nome_nuvem) & (nuvens['TECNOLOGIA'] == t.TECNOLOGIA),'ESTACAO_ENTREGA']), None)
                                            banda_fixa = next(iter(capacity_fixa.loc[(capacity_fixa['SIGLA_EMBRATEL'] == estacao_fixa) & (capacity_fixa['TECNOLOGIA'] == t.TECNOLOGIA),'TOTAL']), None)
                                            estacao_entrega_fixa = next(iter(capacity_fixa.loc[(capacity_fixa['SIGLA_EMBRATEL'] == estacao_fixa) & (capacity_fixa['TECNOLOGIA'] == t.TECNOLOGIA),'ESTACAO_BB']), None)
                                            if (estacao_fixa is not None) & (banda_fixa is not None):
                                                if banda_fixa >= value.VEL:
                                                    df_04.at[index, 'RESPOSTA_FACILIDADE'] = t.FACILIDADE.replace('_', ' ')
                                                    df_04.at[index, 'ESTACAO_DE_ENTREGA'] = estacao_entrega_fixa
                                                    df_04.at[index, 'OBS_FECHAMENTO'] = nome_nuvem.strip("[]'\" ")
                                                    df_04.at[index, 'TECNOLOGIA_ACESSO_PRINCIPAL'] = t.TECNOLOGIA
                                                    df_04.at[index, 'CONCATENADO_PROVEDOR'] = ''
                                                    df_04.at[index, 'UPGRADE'] = ''
                                                    df_04.at[index, 'DESIGNACAO'] = ''
                                                    break
                                    elif t.BASE_CAPACITY == 'FUNIL':
                                        for nome_nuvem in info:
                                            estacao_movel = next(iter(nuvens.loc[(nuvens['SEV'] == value.SEV) & (nuvens['NOME_NUVEM'] == nome_nuvem) & (nuvens['TECNOLOGIA'] == t.TECNOLOGIA),'SIGLA_ESTACAO_CLARO']), None)
                                            banda_movel = next(iter(capacity_funil.loc[(capacity_funil['SITE'] == estacao_movel),'BANDA']), None)
                                            if (estacao_movel is not None) & (banda_movel is not None):
                                                if banda_movel >= value.VEL:
                                                    df_04.at[index, 'RESPOSTA_FACILIDADE'] = t.FACILIDADE.replace('_', ' ')
                                                    df_04.at[index, 'ESTACAO_DE_ENTREGA'] = estacao_movel
                                                    df_04.at[index, 'OBS_FECHAMENTO'] = nome_nuvem.strip("[]'\" ")
                                                    df_04.at[index, 'TECNOLOGIA_ACESSO_PRINCIPAL'] = t.TECNOLOGIA
                                                    df_04.at[index, 'CONCATENADO_PROVEDOR'] = ''
                                                    df_04.at[index, 'UPGRADE'] = ''
                                                    df_04.at[index, 'DESIGNACAO'] = ''
                                                    break
                                elif t.VERIFICA_CAPACITY == 'N':
                                    df_04.at[index, 'RESPOSTA_FACILIDADE'] = t.FACILIDADE.replace('_', ' ')
                                    df_04.at[index, 'ESTACAO_DE_ENTREGA'] = estacao
                                    df_04.at[index, 'OBS_FECHAMENTO'] = info[0]
                                    df_04.at[index, 'TECNOLOGIA_ACESSO_PRINCIPAL'] = t.TECNOLOGIA
                                    df_04.at[index, 'CONCATENADO_PROVEDOR'] = ''
                                    df_04.at[index, 'UPGRADE'] = ''
                                    df_04.at[index, 'DESIGNACAO'] = ''
                                    break
                    elif t.TECNOLOGIA == 'TERCEIRO ETH':
                        viabilidade = next(iter(resumosoe.loc[resumosoe['SEV'] == value.SEV, t.FACILIDADE]), None)
                        info = next(iter(resumosoe.loc[resumosoe['SEV'] == value.SEV, f'{t.FACILIDADE}_INFORMACAO']), None)
                        estacao = next(iter(resumosoe.loc[resumosoe['SEV'] == value.SEV, f'{t.FACILIDADE}_ESTACAO_ENTREGA']), None)
                        if (viabilidade == 'VIAVEL'):
                            info = ' / '.join(
                                nome.strip() 
                                for nome in info.partition('PROPRIETARIO NUVEM:')[2].split('/') 
                                if nome.strip() and nome.strip().upper() != 'MOBWIRE'
                            )
                            if (info != ''):
                        
                                estacao = estacao.split('/')[0].strip()

                                df_04.at[index, 'RESPOSTA_FACILIDADE'] = t.FACILIDADE.replace('_', ' ')
                                df_04.at[index, 'ESTACAO_DE_ENTREGA'] = estacao
                                df_04.at[index, 'CONCATENADO_PROVEDOR'] = info
                                df_04.at[index, 'TECNOLOGIA_ACESSO_PRINCIPAL'] = t.TECNOLOGIA
                                df_04.at[index, 'UPGRADE'] = ''
                                df_04.at[index, 'DESIGNACAO'] = ''
                                break
            if df_04.at[index,'RESPOSTA_FACILIDADE'] == value.RESPOSTA_FACILIDADE:
                df_04.at[index, 'RESPOSTA_FACILIDADE'] = 'INVIAVEL'
                df_04.at[index, 'ESTACAO_DE_ENTREGA'] = ''
                df_04.at[index, 'OBS_FECHAMENTO'] = ''
                df_04.at[index, 'TECNOLOGIA_ACESSO_PRINCIPAL'] = ''
                df_04.at[index, 'CONCATENADO_PROVEDOR'] = ''     
                df_04.at[index, 'UPGRADE'] = ''
                df_04.at[index, 'DESIGNACAO'] = ''

    df_04.drop(columns=['VEL']).to_excel('04_PADRAO.xlsx',index=False)


def acesso_anterior(caminho_04,nuvens,resumosoe,restricao):
    ### VOLTAR ACESSO ANTERIOR

    df_04 = pd.read_excel(caminho_04).fillna('')

    extraido = df_04["VELOCIDADE"].astype("string").str.strip().str.replace(",", ".", regex=False).str.extract(r"(?i)(\d+(?:\.\d+)?)\s*([KMG])")

    valor = pd.to_numeric(extraido[0], errors="coerce")
    unidade = extraido[1].str.upper()

    fator = unidade.map({
            "K": 0.001,   # Kbps -> Mbps
            "M": 1,       # Mbps -> Mbps
            "G": 1000     # Gbps -> Mbps
        })

    df_04["VEL"] = valor * fator

    for index, value in df_04.loc[df_04['TRAVA_ACESSO'] == ''].iterrows():
        if value.SERVICO == 'VPE - VIP BSOD LIGHT':
            for i,t in facilidade_tecnologia[(facilidade_tecnologia.ATENDE_BLC == 'OK') & (facilidade_tecnologia.FACILIDADE != value.FACILIDADE_ACESSO_DISTINTO.replace(' ','_')) & (facilidade_tecnologia.FACILIDADE != value.RESPOSTA_FACILIDADE.replace(' ','_'))].sort_values('PRIORIDADE',ascending=False).iterrows():
                possui_restricao = (
                        (restricao['SEV'] == value.SEV) & 
                        (restricao['TECNOLOGIA_IMPACTADA'].str.contains(t.TECNOLOGIA, case=False, na=False))
                        ).any()
                if possui_restricao:
                    continue
                else:
                    # aux_resumosoe = resumosoe[resumosoe['SEV'] == value.SEV]
                    viabilidade = next(iter(resumosoe.loc[resumosoe['SEV'] == value.SEV, t.FACILIDADE]), None)
                    info = next(iter(resumosoe.loc[resumosoe['SEV'] == value.SEV, f'{t.FACILIDADE}_INFORMACAO']), None)
                    estacao = next(iter(resumosoe.loc[resumosoe['SEV'] == value.SEV, f'{t.FACILIDADE}_ESTACAO_ENTREGA']), None)
                    if viabilidade == 'VIAVEL':
                        df_04.at[index, 'RESPOSTA_FACILIDADE'] = t.FACILIDADE.replace('_', ' ')
                        df_04.at[index, 'ESTACAO_DE_ENTREGA'] = estacao
                        df_04.at[index, 'OBS_FECHAMENTO'] = info
                        df_04.at[index, 'TECNOLOGIA_ACESSO_PRINCIPAL'] = t.TECNOLOGIA
                        break
        else:
            for i,t in facilidade_tecnologia[(facilidade_tecnologia.ATENDE_BLC == 'NOK') & (facilidade_tecnologia.FACILIDADE != value.FACILIDADE_ACESSO_DISTINTO.replace(' ','_')) & (facilidade_tecnologia.FACILIDADE != value.RESPOSTA_FACILIDADE.replace(' ','_'))].sort_values('PRIORIDADE',ascending=False).iterrows():

                possui_restricao = (
                                    (restricao['SEV'] == value.SEV) & 
                                    (restricao['TECNOLOGIA_IMPACTADA'].str.contains(t.TECNOLOGIA, case=False, na=False))
                                    ).any()
                if possui_restricao:
                    continue
                else:
                    if t.TECNOLOGIA != 'TERCEIRO ETH':
                        if t.VELOCIDADE_MAX >= value.VEL:
                            viabilidade = next(iter(resumosoe.loc[resumosoe['SEV'] == value.SEV, t.FACILIDADE]), None)
                            info = next(iter(resumosoe.loc[resumosoe['SEV'] == value.SEV, f'{t.FACILIDADE}_INFORMACAO']), None)
                            estacao = next(iter(resumosoe.loc[resumosoe['SEV'] == value.SEV, f'{t.FACILIDADE}_ESTACAO_ENTREGA']), None)
                            if (viabilidade == 'VIAVEL') | (viabilidade == 'NUVEM AVALIAR CAPACIDADE'):
                                try:
                                    info = [item.strip() for item in info.removeprefix('NUVEM:').split('/')]
                                except:
                                    continue
                                if t.VERIFICA_CAPACITY == 'S':
                                    if t.BASE_CAPACITY == 'FIXA':
                                        for nome_nuvem in info:
                                            estacao_fixa = next(iter(nuvens.loc[(nuvens['SEV'] == value.SEV) & (nuvens['NOME_NUVEM'] == nome_nuvem) & (nuvens['TECNOLOGIA'] == t.TECNOLOGIA),'ESTACAO_ENTREGA']), None)
                                            banda_fixa = next(iter(capacity_fixa.loc[(capacity_fixa['SIGLA_EMBRATEL'] == estacao_fixa) & (capacity_fixa['TECNOLOGIA'] == t.TECNOLOGIA),'TOTAL']), None)
                                            estacao_entrega_fixa = next(iter(capacity_fixa.loc[(capacity_fixa['SIGLA_EMBRATEL'] == estacao_fixa) & (capacity_fixa['TECNOLOGIA'] == t.TECNOLOGIA),'ESTACAO_BB']), None)
                                            if (estacao_fixa is not None) & (banda_fixa is not None):
                                                if banda_fixa >= value.VEL:
                                                    df_04.at[index, 'RESPOSTA_FACILIDADE'] = t.FACILIDADE.replace('_', ' ')
                                                    df_04.at[index, 'ESTACAO_DE_ENTREGA'] = estacao_entrega_fixa
                                                    df_04.at[index, 'OBS_FECHAMENTO'] = nome_nuvem.strip("[]'\" ")
                                                    df_04.at[index, 'TECNOLOGIA_ACESSO_PRINCIPAL'] = t.TECNOLOGIA
                                                    df_04.at[index, 'CONCATENADO_PROVEDOR'] = ''
                                                    break
                                    elif t.BASE_CAPACITY == 'FUNIL':
                                        for nome_nuvem in info:
                                            estacao_movel = next(iter(nuvens.loc[(nuvens['SEV'] == value.SEV) & (nuvens['NOME_NUVEM'] == nome_nuvem) & (nuvens['TECNOLOGIA'] == t.TECNOLOGIA),'SIGLA_ESTACAO_CLARO']), None)
                                            banda_movel = next(iter(capacity_funil.loc[(capacity_funil['SITE'] == estacao_movel),'BANDA']), None)
                                            if (estacao_movel is not None) & (banda_movel is not None):
                                                if banda_movel >= value.VEL:
                                                    df_04.at[index, 'RESPOSTA_FACILIDADE'] = t.FACILIDADE.replace('_', ' ')
                                                    df_04.at[index, 'ESTACAO_DE_ENTREGA'] = estacao_movel
                                                    df_04.at[index, 'OBS_FECHAMENTO'] = nome_nuvem.strip("[]'\" ")
                                                    df_04.at[index, 'TECNOLOGIA_ACESSO_PRINCIPAL'] = t.TECNOLOGIA
                                                    df_04.at[index, 'CONCATENADO_PROVEDOR'] = ''
                                                    break
                                elif t.VERIFICA_CAPACITY == 'N':
                                    df_04.at[index, 'RESPOSTA_FACILIDADE'] = t.FACILIDADE.replace('_', ' ')
                                    df_04.at[index, 'ESTACAO_DE_ENTREGA'] = estacao
                                    df_04.at[index, 'OBS_FECHAMENTO'] = info[0]
                                    df_04.at[index, 'TECNOLOGIA_ACESSO_PRINCIPAL'] = t.TECNOLOGIA
                                    df_04.at[index, 'CONCATENADO_PROVEDOR'] = ''
                                    break
                    elif t.TECNOLOGIA == 'TERCEIRO ETH':
                        viabilidade = next(iter(resumosoe.loc[resumosoe['SEV'] == value.SEV, t.FACILIDADE]), None)
                        info = next(iter(resumosoe.loc[resumosoe['SEV'] == value.SEV, f'{t.FACILIDADE}_INFORMACAO']), None)
                        estacao = next(iter(resumosoe.loc[resumosoe['SEV'] == value.SEV, f'{t.FACILIDADE}_ESTACAO_ENTREGA']), None)
                        if (viabilidade == 'VIAVEL'):
                            info = ' / '.join(
                                nome.strip() 
                                for nome in info.partition('PROPRIETARIO NUVEM:')[2].split('/') 
                                if nome.strip() and nome.strip().upper() != 'MOBWIRE'
                            )
                            if (info != ''):
                        
                                estacao = estacao.split('/')[0].strip()

                                df_04.at[index, 'RESPOSTA_FACILIDADE'] = t.FACILIDADE.replace('_', ' ')
                                df_04.at[index, 'ESTACAO_DE_ENTREGA'] = estacao
                                df_04.at[index, 'CONCATENADO_PROVEDOR'] = info
                                df_04.at[index, 'TECNOLOGIA_ACESSO_PRINCIPAL'] = t.TECNOLOGIA
                                break   

    df_04.drop(columns=['VEL']).to_excel('04_PADRAO.xlsx',index=False)


def precificar_sevs(caminho_04):
    df_04 = pd.read_excel(caminho_04).fillna('')

    extraido = df_04["VELOCIDADE"].astype("string").str.strip().str.replace(",", ".", regex=False).str.extract(r"(?i)(\d+(?:\.\d+)?)\s*([KMG])")

    valor = pd.to_numeric(extraido[0], errors="coerce")
    unidade = extraido[1].str.upper()

    fator = unidade.map({
            "K": 0.001,   # Kbps -> Mbps
            "M": 1,       # Mbps -> Mbps
            "G": 1000     # Gbps -> Mbps
        })

    df_04["VEL"] = valor * fator

    if (df_04['RESPOSTA_FACILIDADE'] == 'TERCEIROS ETH').any():
        query = text("""
            SELECT * FROM localidades_terceiros 
            WHERE SERVICO IN :servicos
        """).bindparams(bindparam("servicos", expanding=True))

        filtro_eth = filtros_terceiros[filtros_terceiros.SERVICO_ETH.notna()].SERVICO_ETH.tolist()

        filtro_blc = filtros_terceiros[filtros_terceiros.SERVICO_BLC.notna()].SERVICO_BLC.tolist()

        localidade_terceiros_eth = pd.read_sql(query, engine, params={"servicos":filtro_eth})
        localidade_terceiros_blc = pd.read_sql(query, engine,params={"servicos":filtro_blc})

        valores_terceiros_eth = pd.read_sql("SELECT * FROM valores_terceiros_eth", engine)

        localidades_ig = pd.read_sql("SELECT * FROM localidades_condicao_ignetworks", engine)

        cnls_ig_remover = list(set(localidades_ig.SIGLA_LOC.unique().tolist()) ^ set(localidade_terceiros_eth.loc[localidade_terceiros_eth['PROVEDOR'] == 'IG NETWORKS'].SIGLA_MUNICIPIO.unique().tolist())) 

        localidades_ig = localidades_ig.drop(index=localidades_ig.loc[localidades_ig['SIGLA_LOC'].isin(cnls_ig_remover)].index)

        localidade_terceiros_eth = localidade_terceiros_eth.drop(index=localidade_terceiros_eth.loc[(localidade_terceiros_eth['PROVEDOR'] == 'IG NETWORKS') & (localidade_terceiros_eth['SIGLA_MUNICIPIO'].isin(cnls_ig_remover))].index)

        extraido = valores_terceiros_eth["VELOCIDADE"].astype("string").str.strip().str.replace(",", ".", regex=False).str.extract(r"(?i)(\d+(?:\.\d+)?)\s*([KMG])")

        valor = pd.to_numeric(extraido[0], errors="coerce")
        unidade = extraido[1].str.upper()

        fator = unidade.map({
                "K": 0.001,   # Kbps -> Mbps
                "M": 1,       # Mbps -> Mbps
                "G": 1000     # Gbps -> Mbps
            })

        valores_terceiros_eth["VEL"] = valor * fator

        valores_terceiros_eth['PRAZO'] = (
        valores_terceiros_eth['PRAZO']
        .str.extract('(\d+)')[0] # Pega apenas os dígitos (12, 24, 36, 48, 60...)
        .fillna(12)              # Onde não achou número (---, -, INDETERMINADO), vira 12
        .astype(int)             # Converte o texto extraído em número inteiro para contas
        )
        
        valores_terceiros_eth['MENSALIZADO'] = (valores_terceiros_eth['TAXA_INSTALACAO_SEM_TRIBUTOS'].astype(float) / valores_terceiros_eth['PRAZO']) + valores_terceiros_eth['CUSTO_MENSAL_SEM_TRIBUTOS'].astype(float)

        for index, value in df_04.loc[(df_04['RESPOSTA_FACILIDADE'] == 'TERCEIROS ETH') & (df_04['TRAVA_CUSTO'] == '')].iterrows():
            if value.CONCATENADO_PROVEDOR != '':
                provedores_list = [provedor.strip() for provedor in value.CONCATENADO_PROVEDOR.split('/')]
                aux_localidades = localidade_terceiros_eth.loc[(localidade_terceiros_eth['PROVEDOR'].isin(provedores_list)) & (localidade_terceiros_eth['SIGLA_MUNICIPIO'] == value.CNL)]
                if not aux_localidades.empty:
                    provedores_list = aux_localidades.PROVEDOR.unique().tolist()
                    aux_valores = valores_terceiros_eth.loc[(valores_terceiros_eth['PROVEDOR'].isin(provedores_list)) & (valores_terceiros_eth['VEL'] >= value.VEL) & (valores_terceiros_eth['PRAZO'] <= 24)].sort_values(['MENSALIZADO'])
                    if not aux_valores.empty:
                        melhor_provedor = aux_valores.iloc[0]
                        ####### CONDICAO ESPECIAL IGN
                        if melhor_provedor['PROVEDOR'] == 'IG NETWORKS':
                            regiao_ig = localidades_ig.loc[localidades_ig['SIGLA_LOC'] == value.CNL].iloc[0]
                            melhor_provedor = valores_terceiros_eth.loc[(valores_terceiros_eth['PROVEDOR'] == 'IG NETWORKS') & (valores_terceiros_eth['VEL'] >= value.VEL) & (valores_terceiros_eth['PRAZO'] <= 24) & (valores_terceiros_eth['PRAZO'] <= 24) & (valores_terceiros_eth['CONDICAO'].str.contains(regiao_ig['REG']))].sort_values(['MENSALIZADO']).iloc[0]
                            df_04.at[index,'PROVEDOR_FINAL_TER'] = melhor_provedor['PROVEDOR']
                            df_04.at[index,'INSTALACAO_TER'] = melhor_provedor['TAXA_INSTALACAO_SEM_TRIBUTOS']
                            df_04.at[index,'MENSAL_TER'] = melhor_provedor['CUSTO_MENSAL_SEM_TRIBUTOS']
                        else:
                            df_04.at[index,'PROVEDOR_FINAL_TER'] = melhor_provedor['PROVEDOR']
                            df_04.at[index,'INSTALACAO_TER'] = melhor_provedor['TAXA_INSTALACAO_SEM_TRIBUTOS']
                            df_04.at[index,'MENSAL_TER'] = melhor_provedor['CUSTO_MENSAL_SEM_TRIBUTOS']

        df_04.loc[(df_04['RESPOSTA_FACILIDADE'] == 'TERCEIROS ETH') & (df_04['PROVEDOR_FINAL_TER'] == ''),['RESPOSTA_FACILIDADE', 'TECNOLOGIA_ACESSO_PRINCIPAL']] = ['INVIAVEL', '']

    lista_precificar_proprio = df_04.loc[(~df_04['RESPOSTA_FACILIDADE'].isin(['INVIAVEL', 'TERCEIROS ETH']))].RESPOSTA_FACILIDADE.unique().tolist()

    for f in lista_precificar_proprio:
        custo = custos_proprios.loc[custos_proprios['FACILIDADE'] == f.replace(' ','_')]
        if not custo.empty:
            custo = custo.iloc[0]
            df_04.loc[(df_04['RESPOSTA_FACILIDADE'] == f) & (df_04['VEL'] <= 200) & (df_04['CUSTO_ACESSO_PROPRIO'] == '') & (df_04['TRAVA_CUSTO'] == ''),'CUSTO_ACESSO_PROPRIO'] = custo['NOVO_ACESSO_200M']
            df_04.loc[(df_04['RESPOSTA_FACILIDADE'] == f) & (df_04['VEL'] <= 500) & (df_04['CUSTO_ACESSO_PROPRIO'] == '') & (df_04['TRAVA_CUSTO'] == ''),'CUSTO_ACESSO_PROPRIO'] = custo['NOVO_ACESSO_500M']
            df_04.loc[(df_04['RESPOSTA_FACILIDADE'] == f) & (df_04['VEL'] <= 1000) & (df_04['CUSTO_ACESSO_PROPRIO'] == '') & (df_04['TRAVA_CUSTO'] == ''),'CUSTO_ACESSO_PROPRIO'] = custo['NOVO_ACESSO_1G']
            df_04.loc[(df_04['RESPOSTA_FACILIDADE'] == f) & (df_04['VEL'] <= 1000) & (df_04['UPGRADE'] != '') & (df_04['TRAVA_CUSTO'] == ''),'CUSTO_ACESSO_PROPRIO'] = custo['ACESSO_ABORDADO']

    df_04.drop(columns=['VEL']).to_excel('04_PADRAO.xlsx',index=False)

def rodar_backbone(caminho_04):

    bb_municipio_estacao = pd.read_excel('arquivos/bb_municipio_estacao.xlsx')
    estacoes_entregas = pd.read_excel('arquivos/estacoes_entregas.xlsx')
    municipios = pd.read_excel('./arquivos/cidades_bbip.xlsx')


    df_04 = pd.read_excel(caminho_04).fillna('')

    extraido = df_04["VELOCIDADE"].astype("string").str.strip().str.replace(",", ".", regex=False).str.extract(r"(?i)(\d+(?:\.\d+)?)\s*([KMG])")

    valor = pd.to_numeric(extraido[0], errors="coerce")
    unidade = extraido[1].str.upper()

    fator = unidade.map({
            "K": 0.001,   # Kbps -> Mbps
            "M": 1,       # Mbps -> Mbps
            "G": 1000     # Gbps -> Mbps
        })

    df_04["VEL"] = valor * fator

    facilidades_bbip = facilidade_tecnologia.loc[facilidade_tecnologia['VELOCIDADE_BBIP'] < 1000]

    bb_map = (
        bb_municipio_estacao
        .drop_duplicates('ESTACAO')
        .assign(BBIP=lambda x: x['MUNICIPIO'].astype(str) + '|' + x['ESTACAO'].astype(str))
        .set_index('ESTACAO')['BBIP']
    )

    # 2. Cria o mapa secundário (fallback) por UF
    uf_map = (
        estacoes_entregas
        .drop_duplicates('UF')
        .assign(BBIP=lambda x: x['MUNICIPIO'].astype(str) + '|' + x['ESTACAO'].astype(str))
        .set_index('UF')['BBIP']
    )

    # 1. Cria um mapa com a velocidade mínima exigida para cada tecnologia
    mapa_vel_min = facilidades_bbip.drop_duplicates('TECNOLOGIA').set_index('TECNOLOGIA')['VELOCIDADE_BBIP']

    # 2. Traz o limite correspondente para cada linha da df_04 (retorna NaN se a tecnologia não estiver na lista)
    vel_min_linha = df_04['TECNOLOGIA_ACESSO_PRINCIPAL'].map(mapa_vel_min)

    # 3. Monta a condição completa (se a tecnologia não existir no mapa, vel_min_linha é NaN e dá False automático)
    condicao = (
        (df_04['SERVICO'] != 'VPE - VIP BSOD LIGHT') &
        (df_04['SINALIZADOR_SIMETRICO'].fillna('') == '') &
        (df_04['BBIP'].fillna('') == '') &
        (df_04['VEL'] > vel_min_linha)  # Use >= se for "a partir de"
    )

    # 4. Preenche apenas nas linhas que passaram em todas as regras
    df_04.loc[condicao, 'BBIP'] = (
        df_04.loc[condicao, 'ESTACAO_DE_ENTREGA'].map(bb_map)
        .fillna(df_04.loc[condicao, 'UF'].map(uf_map))
    )

    navegador = webdriver.Chrome(service=service)
    navegador.implicitly_wait(5)
    navegador.get('http://10.100.1.30/admredes/admredes/RPVB_BLD_Cadastrar_2.asp')
    time.sleep(25)


    for index, value in df_04[(df_04.BBIP != '')].iterrows():
        try:
                navegador.get('http://10.100.1.30/admredes/admredes/RPVB_BLD_Cadastrar_2.asp')
                time.sleep(1)
                if (value.BBIP != None) & (value.BBIP != 'BBIP') & ("ID" not in str(value.BBIP)):
                    navegador.find_element('name','cliente').send_keys(value.CLIENTE)
                    navegador.find_element('name','sev').send_keys(value.SEV)
                    municipio, estacao = value.BBIP.split('|')
                    municipio = unidecode(municipio).upper()
                    id_municipio = str(municipios[municipios.CIDADE == municipio].ID.values[0])
                    Select(navegador.find_element('id', 'combo1')).select_by_value(id_municipio)
                    Select(navegador.find_element('id', 'combo2')).select_by_visible_text(estacao)
                    if 'E-ACCESS' in value.SERVICO or 'EPL' in value.SERVICO:
                        Select(navegador.find_element('name', 'servico')).select_by_value('EPL')
                    else:
                        Select(navegador.find_element('name', 'servico')).select_by_value('Internet')
                    navegador.find_element('name', 'velocidade').send_keys(int(value.VEL))
                    navegador.find_element('xpath', '/html/body/div[6]/font/form/div/table[1]/tbody/tr[2]/td/table[5]/tbody/tr/td/input').click()
                    time.sleep(4)
                    id_bbip = navegador.find_element('xpath','/html/body/div[6]/font/form/div/table[1]/tbody/tr[2]/td/table[1]/tbody/tr[1]/td').text[:-4]
                    status_bbip = navegador.find_element('xpath','/html/body/div[6]/font/form/div/table[1]/tbody/tr[2]/td/table[4]/tbody/tr/td[2]/font/b').text
                    df_04.at[index,'BBIP'] = f'{id_bbip} / {status_bbip}'
        except:
            continue

    navegador.close()

    df_04.drop(columns=['VEL']).to_excel('04_PADRAO.xlsx',index=False)

    print('RODOU BACKBONE!')

def fechar_sevs(caminho_04,caminho_teia):

    sevs_tratar = pd.read_excel(caminho_04).fillna('')

    fechamento_teia = pd.DataFrame(columns=df_padrao_colunas.COLUNAS_FECHAMENTO.dropna().tolist())
    id_tecnologia_facilidade = pd.read_excel('./arquivos/id_tecnologia_facilidades.xlsx').fillna('')
    id_provedores = pd.read_excel('./arquivos/id_provedores.xlsx').fillna('')
    estacoes_newteia = pd.read_excel('./arquivos/lista_estacoes_newteia.xlsx').fillna('')
    estacoes_entregas = pd.read_excel('./arquivos/estacoes_entregas.xlsx')


    for i,v in id_tecnologia_facilidade.iterrows():
        try:
            id_tecnologia_facilidade.at[i,'ID_EMPRESA'] = str(v.ID_EMPRESA).split('.')[0]
        except:
            pass

    tipo_fechamento = 'NFV FASE 2'

    for index, value in sevs_tratar.iterrows():

        if value.RESPOSTA_FACILIDADE != 'INVIAVEL':
            if 'Indeferido' not in value.BBIP:
                if len(fechamento_teia) == 0:
                    fechamento_teia.at[0,'sequencial'] = value.SEV
                    fechamento_teia.at[0,'latitude'] = str(value.LATITUDE).replace('.',',')
                    fechamento_teia.at[0,'longitude'] = str(value.LONGITUDE).replace('.',',')
                    fechamento_teia.at[0,'uf'] = value.UF
                    fechamento_teia.at[0,'cnl'] = value.CNL
                    fechamento_teia.at[0,'facilidade'] = value.RESPOSTA_FACILIDADE

                    aux_id_facilidade = id_tecnologia_facilidade[id_tecnologia_facilidade.FACILIDADE_FECHAMENTO == value.RESPOSTA_FACILIDADE]

                    fechamento_teia.at[0,'id_facilidade'] = aux_id_facilidade.ID.values[0]
                    if value.RESPOSTA_FACILIDADE != 'TERCEIROS ETH':
                        fechamento_teia.at[0,'provedor'] = aux_id_facilidade.EMPRESA.values[0]
                        fechamento_teia.at[0,'id_provedor'] = aux_id_facilidade.ID_EMPRESA.values[0]
                    else:
                        if value.SERVICO == 'VPE - VIP BSOD LIGHT':
                            if value.PROVEDOR_FINAL_TER == 'GENERICO - BANDA LARGA':
                                aux_provedores = id_provedores[id_provedores.PROVEDOR_TEIA == 'GENERICO - BANDA LARGA']
                            else:
                                aux_provedores = id_provedores[id_provedores.PROVEDOR_TEIA.str.contains('BANDA LARGA')]
                                aux_provedores = aux_provedores[aux_provedores.PROVEDOR_TEIA.str.contains(value.PROVEDOR_FINAL_TER)]
                                aux_provedores = aux_provedores[aux_provedores.UF == value.UF]
                            
                            try:
                                fechamento_teia.at[0,'provedor'] = aux_provedores.PROVEDOR_TEIA.values[0]
                                fechamento_teia.at[0,'id_provedor'] = aux_provedores.ID.values[0]
                            except:
                                print(f'SEV {value.SEV} PROVEDOR NAO ENCONTRADO NA BASE')
                                fechamento_teia.at[0,'provedor'] = 'NAO ENCONTRADO'
                                fechamento_teia.at[0,'id_provedor'] = 'NAO ENCONTRADO'
                        else:
                            if value.SINALIZADOR_SIMETRICO == '':
                                aux_provedores = id_provedores[~id_provedores.PROVEDOR_TEIA.str.contains('BANDA LARGA')]
                                aux_provedores = aux_provedores[~aux_provedores.PROVEDOR_TEIA.str.contains('SIMETRICO')]
                                aux_provedores = aux_provedores[aux_provedores.PROVEDOR_TEIA.str.contains(value.PROVEDOR_FINAL_TER)]
                                aux_provedores = aux_provedores[aux_provedores.UF == value.UF]
                                if len(aux_provedores) == 0:
                                    aux_provedores = id_provedores[~id_provedores.PROVEDOR_TEIA.str.contains('BANDA LARGA')]
                                    aux_provedores = aux_provedores[~aux_provedores.PROVEDOR_TEIA.str.contains('SIMETRICO')]
                                    aux_provedores = aux_provedores[aux_provedores.PROVEDOR_TEIA.str.contains(value.PROVEDOR_FINAL_TER)]
                                try:
                                    fechamento_teia.at[0,'provedor'] = aux_provedores.PROVEDOR_TEIA.values[0]
                                    fechamento_teia.at[0,'id_provedor'] = aux_provedores.ID.values[0]
                                except:
                                    print(f'SEV {value.SEV} PROVEDOR NAO ENCONTRADO NA BASE')
                                    fechamento_teia.at[0,'provedor'] = 'NAO ENCONTRADO'
                                    fechamento_teia.at[0,'id_provedor'] = 'NAO ENCONTRADO'
                            else:
                                aux_provedores = id_provedores[id_provedores.PROVEDOR_TEIA.str.contains('SIMETRICO')]
                                aux_provedores = aux_provedores[aux_provedores.PROVEDOR_TEIA.str.contains(value.PROVEDOR_FINAL_TER)]
                                aux_provedores = aux_provedores[aux_provedores.UF == value.UF]
                                try:
                                    fechamento_teia.at[0,'provedor'] = aux_provedores.PROVEDOR_TEIA.values[0]
                                    fechamento_teia.at[0,'id_provedor'] = aux_provedores.ID.values[0]
                                except:
                                    print(f'SEV {value.SEV} PROVEDOR NAO ENCONTRADO NA BASE')
                                    fechamento_teia.at[0,'provedor'] = 'NAO ENCONTRADO'
                                    fechamento_teia.at[0,'id_provedor'] = 'NAO ENCONTRADO'
                    if value.ESTACAO_DE_ENTREGA == '':
                        aux_estacao = estacoes_entregas[estacoes_entregas.UF == value.UF]
                        fechamento_teia.at[0,'entrega'] = aux_estacao.ESTACAO.values[0]
                    else:
                        aux_estacao = estacoes_newteia[estacoes_newteia.estacao == value.ESTACAO_DE_ENTREGA]
                        if len(aux_estacao) > 0:
                            fechamento_teia.at[0,'entrega'] = value.ESTACAO_DE_ENTREGA
                        else:
                            aux_estacao = estacoes_entregas[estacoes_entregas.UF == value.UF]
                            fechamento_teia.at[0,'entrega'] = aux_estacao.ESTACAO.values[0]

                    fechamento_teia.at[0,'id_da_sev'] = value.ID_TEIA
                    fechamento_teia.at[0,'prazo'] = ''
                    fechamento_teia.at[0,'codigo_spe'] = value.COD_SPE
                    fechamento_teia.at[0,'sinalizacao_sip'] = ''
                    fechamento_teia.at[0,'protocolo_gaia'] = value.PROTOCOLO_GAIA
                    fechamento_teia.at[0,'status'] = '1'

                    try:
                        if value.DESIGNACAO != '':
                            fechamento_teia.at[0,'abordado'] = 'SIM'
                            fechamento_teia.at[0,'obs'] = f'{value.OBS_FECHAMENTO}/ESTACAO ENTREGA {value.ESTACAO_DE_ENTREGA}/DESIG ABORDADO {value.DESIGNACAO}'
                        else:
                            fechamento_teia.at[0,'abordado'] = 'NAO'
                            fechamento_teia.at[0,'obs'] = f'{value.OBS_FECHAMENTO}/ESTACAO ENTREGA {value.ESTACAO_DE_ENTREGA}'
                    except:
                        fechamento_teia.at[0,'abordado'] = 'NAO'
                        fechamento_teia.at[0,'obs'] = f'{value.OBS_FECHAMENTO}/ESTACAO ENTREGA {value.ESTACAO_DE_ENTREGA}'

                    if value.RESPOSTA_FACILIDADE != 'TERCEIROS ETH':
                        fechamento_teia.at[0,'custo_de_acesso_proprio'] = str(value.CUSTO_ACESSO_PROPRIO).replace('.',',')
                        fechamento_teia.at[0,'obs'] = f'ESTACAO ENTREGA {value.ESTACAO_DE_ENTREGA}/{value.OBS_FECHAMENTO}'
                    else:
                        fechamento_teia.at[0,'instalacao_terceiros'] = str(value.INSTALACAO_TER).replace('.',',')
                        fechamento_teia.at[0,'mensalidade_terceiros'] = str(value.MENSAL_TER).replace('.',',')
                        fechamento_teia.at[0,'tipo_terceiros'] = '3'
                        fechamento_teia.at[0,'justificativa'] = 'FORA DE REDE'
                        fechamento_teia.at[0,'ID Justificativa'] = '1'
                        if value.TERCEIRO_COTACAO == '':
                            fechamento_teia.at[len(fechamento_teia) - 1,'obs'] += '/PRECO PADRAO'
                        else:
                            fechamento_teia.at[len(fechamento_teia) - 1,'obs'] += '/PRECO COTACAO'

                    if value.BBIP != '':
                        fechamento_teia.at[0,'bb_ip'] = value.BBIP.split(' / ')[0].split(': ')[-1]

                    if value.HP_GED != '':
                        fechamento_teia.at[0,'hp_bsod'] = str(value.HP_GED).replace('.0','')
                    fechamento_teia.at[0,'tecnologia'] = value.TECNOLOGIA_ACESSO_PRINCIPAL

                    ###### DESKTOP
                    if value.RESPOSTA_FACILIDADE == 'TERCEIROS DESKTOP':
                        fechamento_teia.at[0,'obs'] = 'VIAVEL - NUVEM GPON DESKTOP'
                        fechamento_teia.at[0,'tecnologia'] = 'GPON RES RESID'

                else:
                    fechamento_teia.at[len(fechamento_teia),'sequencial'] = value.SEV
                    fechamento_teia.at[len(fechamento_teia) - 1,'latitude'] = str(value.LATITUDE).replace('.',',')
                    fechamento_teia.at[len(fechamento_teia) - 1,'longitude'] = str(value.LONGITUDE).replace('.',',')
                    fechamento_teia.at[len(fechamento_teia) - 1,'uf'] = value.UF
                    fechamento_teia.at[len(fechamento_teia) - 1,'cnl'] = value.CNL
                    fechamento_teia.at[len(fechamento_teia) - 1,'facilidade'] = value.RESPOSTA_FACILIDADE
                    
                    aux_id_facilidade = id_tecnologia_facilidade[id_tecnologia_facilidade.FACILIDADE_FECHAMENTO == value.RESPOSTA_FACILIDADE]
                    fechamento_teia.at[len(fechamento_teia) - 1,'id_facilidade'] = aux_id_facilidade.ID.values[0]
                    if value.RESPOSTA_FACILIDADE != 'TERCEIROS ETH':
                        fechamento_teia.at[len(fechamento_teia) - 1,'provedor'] = aux_id_facilidade.EMPRESA.values[0]
                        fechamento_teia.at[len(fechamento_teia) - 1,'id_provedor'] = aux_id_facilidade.ID_EMPRESA.values[0]
                    else:
                        if value.SERVICO == 'VPE - VIP BSOD LIGHT':
                            aux_provedores = id_provedores[id_provedores.PROVEDOR_TEIA.str.contains('BANDA LARGA')]
                            aux_provedores = aux_provedores[aux_provedores.PROVEDOR_TEIA.str.contains(value.PROVEDOR_FINAL_TER)]
                            aux_provedores = aux_provedores[aux_provedores.UF == value.UF]
                            try:
                                fechamento_teia.at[len(fechamento_teia) - 1,'provedor'] = aux_provedores.PROVEDOR_TEIA.values[0]
                                fechamento_teia.at[len(fechamento_teia) - 1,'id_provedor'] = aux_provedores.ID.values[0]
                            except:
                                print(f'SEV {value.SEV} PROVEDOR NAO ENCONTRADO NA BASE')
                                fechamento_teia.at[len(fechamento_teia) - 1,'provedor'] = 'NAO ENCONTRADO'
                                fechamento_teia.at[len(fechamento_teia) - 1,'id_provedor'] = 'NAO ENCONTRADO'
                        else:
                            if value.SINALIZADOR_SIMETRICO == '':
                                aux_provedores = id_provedores[~id_provedores.PROVEDOR_TEIA.str.contains('BANDA LARGA')]
                                aux_provedores = aux_provedores[~aux_provedores.PROVEDOR_TEIA.str.contains('SIMETRICO')]
                                aux_provedores = aux_provedores[aux_provedores.PROVEDOR_TEIA.str.contains(value.PROVEDOR_FINAL_TER)]
                                aux_provedores = aux_provedores[aux_provedores.UF == value.UF]
                                if len(aux_provedores) == 0:
                                    aux_provedores = id_provedores[~id_provedores.PROVEDOR_TEIA.str.contains('BANDA LARGA')]
                                    aux_provedores = aux_provedores[~aux_provedores.PROVEDOR_TEIA.str.contains('SIMETRICO')]
                                    aux_provedores = aux_provedores[aux_provedores.PROVEDOR_TEIA == value.PROVEDOR_FINAL_TER]
                                try:
                                    fechamento_teia.at[len(fechamento_teia) - 1,'provedor'] = aux_provedores.PROVEDOR_TEIA.values[0]
                                    fechamento_teia.at[len(fechamento_teia) - 1,'id_provedor'] = aux_provedores.ID.values[0]
                                except:
                                    print(f'SEV {value.SEV} PROVEDOR NAO ENCONTRADO NA BASE')
                                    fechamento_teia.at[len(fechamento_teia) - 1,'provedor'] = 'NAO ENCONTRADO'
                                    fechamento_teia.at[len(fechamento_teia) - 1,'id_provedor'] = 'NAO ENCONTRADO'
                            else:
                                aux_provedores = id_provedores[id_provedores.PROVEDOR_TEIA.str.contains('SIMETRICO')]
                                aux_provedores = aux_provedores[aux_provedores.PROVEDOR_TEIA.str.contains(value.PROVEDOR_FINAL_TER)]
                                aux_provedores = aux_provedores[aux_provedores.UF == value.UF]
                                try:
                                    fechamento_teia.at[len(fechamento_teia) - 1,'provedor'] = aux_provedores.PROVEDOR_TEIA.values[0]
                                    fechamento_teia.at[len(fechamento_teia) - 1,'id_provedor'] = aux_provedores.ID.values[0]
                                except:
                                    # print(f'SEV {value.SEV} PROVEDOR NAO ENCONTRADO NA BASE')
                                    # fechamento_teia.at[len(fechamento_teia) - 1,'provedor'] = 'NAO ENCONTRADO'
                                    # fechamento_teia.at[len(fechamento_teia) - 1,'id_provedor'] = 'NAO ENCONTRADO'
                                    aux_provedores = aux_provedores[aux_provedores.PROVEDOR_TEIA == value.PROVEDOR_FINAL_TER]
                                    try:
                                        fechamento_teia.at[len(fechamento_teia) - 1,'provedor'] = aux_provedores.PROVEDOR_TEIA.values[0]
                                        fechamento_teia.at[len(fechamento_teia) - 1,'id_provedor'] = aux_provedores.ID.values[0]
                                    except:
                                        print(f'SEV {value.SEV} PROVEDOR NAO ENCONTRADO NA BASE')
                                        fechamento_teia.at[len(fechamento_teia) - 1,'provedor'] = 'NAO ENCONTRADO'
                                        fechamento_teia.at[len(fechamento_teia) - 1,'id_provedor'] = 'NAO ENCONTRADO'
                    if value.ESTACAO_DE_ENTREGA == '':
                        aux_estacao = estacoes_entregas[estacoes_entregas.UF == value.UF]
                        fechamento_teia.at[len(fechamento_teia) - 1,'entrega'] = aux_estacao.ESTACAO.values[0]
                    else:
                        aux_estacao = estacoes_newteia[estacoes_newteia.estacao == value.ESTACAO_DE_ENTREGA]
                        if len(aux_estacao) > 0:
                            fechamento_teia.at[len(fechamento_teia) - 1,'entrega'] = value.ESTACAO_DE_ENTREGA
                        else:
                            aux_estacao = estacoes_entregas[estacoes_entregas.UF == value.UF]
                            fechamento_teia.at[len(fechamento_teia) - 1,'entrega'] = aux_estacao.ESTACAO.values[0]

                    fechamento_teia.at[len(fechamento_teia) - 1,'id_da_sev'] = value.ID_TEIA
                    fechamento_teia.at[len(fechamento_teia) - 1,'prazo'] = ''
                    fechamento_teia.at[len(fechamento_teia) - 1,'codigo_spe'] = value.COD_SPE
                    fechamento_teia.at[len(fechamento_teia) - 1,'sinalizacao_sip'] = ''
                    fechamento_teia.at[len(fechamento_teia) - 1,'protocolo_gaia'] = value.PROTOCOLO_GAIA
                    fechamento_teia.at[len(fechamento_teia) - 1,'status'] = '1'

                    try:
                        if value.DESIGNACAO != '':
                            
                            fechamento_teia.at[len(fechamento_teia) - 1,'abordado'] = 'SIM'
                            fechamento_teia.at[len(fechamento_teia) - 1,'obs'] = f'{value.OBS_FECHAMENTO}/ ESTACAO ENTREGA {value.ESTACAO_DE_ENTREGA}/DESIG ABORDADO {value.DESIGNACAO}'
                        else:
                            fechamento_teia.at[len(fechamento_teia) - 1,'abordado'] = 'NAO'
                            fechamento_teia.at[len(fechamento_teia) - 1,'obs'] = f'{value.OBS_FECHAMENTO}/ESTACAO ENTREGA {value.ESTACAO_DE_ENTREGA}'
                    except:
                        fechamento_teia.at[len(fechamento_teia) - 1,'abordado'] = 'NAO'
                        fechamento_teia.at[len(fechamento_teia) - 1,'obs'] = f'{value.OBS_FECHAMENTO}/ESTACAO ENTREGA {value.ESTACAO_DE_ENTREGA}'

                    if value.RESPOSTA_FACILIDADE != 'TERCEIROS ETH':
                        fechamento_teia.at[len(fechamento_teia) - 1,'custo_de_acesso_proprio'] = str(value.CUSTO_ACESSO_PROPRIO).replace('.',',')

                    else:
                        fechamento_teia.at[len(fechamento_teia) - 1,'instalacao_terceiros'] = str(value.INSTALACAO_TER).replace('.',',')
                        fechamento_teia.at[len(fechamento_teia) - 1,'mensalidade_terceiros'] = str(value.MENSAL_TER).replace('.',',')
                        fechamento_teia.at[len(fechamento_teia) - 1,'tipo_terceiros'] = '3'
                        fechamento_teia.at[len(fechamento_teia) - 1,'justificativa'] = 'FORA DE REDE'
                        fechamento_teia.at[len(fechamento_teia) - 1,'ID Justificativa'] = '1'
                        if value.TERCEIRO_COTACAO == '':
                            fechamento_teia.at[len(fechamento_teia) - 1,'obs'] += '/PRECO PADRAO'
                        else:
                            fechamento_teia.at[len(fechamento_teia) - 1,'obs'] += '/PRECO COTACAO'
                    if value.BBIP != '':
                        fechamento_teia.at[len(fechamento_teia) - 1,'bb_ip'] = value.BBIP.split(' / ')[0].split(': ')[-1]

                    if value.HP_GED != '':
                        fechamento_teia.at[len(fechamento_teia) - 1,'hp_bsod'] = str(value.HP_GED).replace('.0','')
                    fechamento_teia.at[len(fechamento_teia) - 1,'tecnologia'] = value.TECNOLOGIA_ACESSO_PRINCIPAL

                    if value.RESPOSTA_FACILIDADE == 'TERCEIROS DESKTOP':
                        fechamento_teia.at[len(fechamento_teia) - 1,'obs'] = 'VIAVEL - NUVEM GPON DESKTOP'
                        fechamento_teia.at[len(fechamento_teia) - 1,'tecnologia'] = 'GPON RES RESID'

    try:
        print(caminho_teia)
        sevs_teia = pd.read_csv(caminho_teia,sep=';')
        sevs_teia = sevs_teia.loc[~sevs_teia['SEV'].isin(fechamento_teia.sequencial.tolist())]
        sevs_teia.to_excel('fechamento_nfv_lote_manual.xlsx',index=False)
    except Exception as e:
        print(e)
        pass

    fechamento_teia.fillna('').to_csv('fechamento_lote_nfv.csv',sep=';',index=False)

    print('ARQUIVO FECHAMENTO GERADO!')