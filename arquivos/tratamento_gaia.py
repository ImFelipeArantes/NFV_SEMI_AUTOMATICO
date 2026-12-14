import pandas as pd
from pathlib import Path


df_padrao_colunas = pd.read_excel(Path(__file__).parent / "colunas_padrao.xlsx")

def limpar_textos_df(df):
    df = df.copy()  # Evita alterar o DataFrame original por acidente
    colunas_texto = df.select_dtypes(include=['object', 'string']).columns
    
    for col in colunas_texto:
        df[col] = (
            df[col]
            .str.normalize('NFKD')
            .str.encode('ascii', errors='ignore')
            .str.decode('utf-8')
            .str.upper()
            .str.strip()
        )
    return df



#### LE E PADRONIZA COLUNAS NUVENS
def trata_nuvens(caminho_nuvens):
    try:
        nuvens = pd.read_csv(caminho_nuvens,
                                skiprows=1,
                                sep='\t')
    except:
        nuvens = pd.read_excel(caminho_nuvens)

    

    colunas_nuvens = df_padrao_colunas.COLUNAS_NUVENS.dropna().tolist()
    nuvens.columns = colunas_nuvens
    nuvens = limpar_textos_df(nuvens)
    nuvens.to_excel('nuvens_tratado.xlsx',index=False)

    return nuvens
    
#### LE E PADRONIZA COLUNAS RESTRICAO
def trata_restricao(has_restricao,caminho_restricao=''):
    if has_restricao == "S":

        try:
            restricao = pd.read_csv(caminho_restricao,
            skiprows=1,
            sep='\t'
            )
        except:
            restricao = pd.read_excel(caminho_restricao)

        colunas_restricao = df_padrao_colunas.COLUNAS_RESTRICAO.dropna().tolist()
        restricao.columns = colunas_restricao
        restricao = limpar_textos_df(restricao)

        return restricao
    
    else:
        colunas_restricao = df_padrao_colunas.COLUNAS_RESTRICAO.dropna().tolist()
        restricao = pd.DataFrame(columns=colunas_restricao)
        restricao.to_excel('restricao_tratado.xlsx',index=False)

        return restricao

#### LE E PADRONIZA COLUNAS RESULTADO

def trata_resultado(caminho_resultado):

    try:
        resultado = pd.read_csv(caminho_resultado,
            # skiprows=1,
            sep='\t',
            )
    except:
        resultado = pd.read_excel(caminho_resultado)

    

    colunas_resultado = df_padrao_colunas.COLUNAS_RESULTADO.dropna().tolist()
    resultado.columns = colunas_resultado
    resultado = limpar_textos_df(resultado)
    resultado.to_excel('resultado_tratado.xlsx',index=False)

    return resultado

#### LE E PADRONIZA COLUNAS RESUMOSOE
def trata_resumosoe(caminho_resumosoe):
    try:
        resumosoe = pd.read_csv(caminho_resumosoe,
                            # skiprows=1,
                            sep='\t'
                            )
    except:
        resumosoe = pd.read_excel(caminho_resumosoe)

    colunas_resumosoe = df_padrao_colunas.COLUNAS_RESUMOSOE.dropna().tolist()
    resumosoe.columns = colunas_resumosoe
    resumosoe = limpar_textos_df(resumosoe)
    resumosoe.to_excel('resumosoe_tratado.xlsx',index=False)

    return resumosoe