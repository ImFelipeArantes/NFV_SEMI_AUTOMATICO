import pandas as pd
from pathlib import Path


pd.set_option('future.no_silent_downcasting', True)


class TratamentoTeia:

    def __init__(self, sevs_teia, remove_sevs='N'):
        self.df_padrao_colunas = pd.read_excel(Path(__file__).parent / "colunas_padrao.xlsx")



        self.colunas_to_float = [
            "LATITUDE",
            "LONGITUDE"
            ]

        self.colunas_04 = self.df_padrao_colunas.COLUNAS_04.dropna().tolist()

        self.colunas_gaia = self.df_padrao_colunas.COLUNAS_GAIA.dropna().tolist()

        ######### LEITURA ARQUIVO TEIA
        try:
            print('LEITURA TEIA CSV')
            self.df = pd.read_csv(sevs_teia, sep=';')
        except:
            print('LEITURA TEIA XLSX')
            self.df = pd.read_excel(sevs_teia)


        #### TRANSFORMA VELOCIDADE EM NUMERO EX.(20Mbps -> 20)
        extraido = self.df["VELOCIDADE"].astype("string").str.strip().str.replace(",", ".", regex=False).str.extract(r"(?i)(\d+(?:\.\d+)?)\s*([KMG])")

        valor = pd.to_numeric(extraido[0], errors="coerce")
        unidade = extraido[1].str.upper()

        fator = unidade.map({
                "K": 0.001,   # Kbps -> Mbps
                "M": 1,       # Mbps -> Mbps
                "G": 1000     # Gbps -> Mbps
            })

        self.df["VEL"] = valor * fator

        if remove_sevs == 'S':
            df_removidas = self.df[((self.df.SERVICO == "LAN - LAN TO LAN") |
                (self.df.SERVICO == "EIN - E-ACCESS") |
                (self.df.SERVICO == "LAN - LAN EPL") | 
                (self.df.SERVICO == "LAN - LAN EPL MEF") | 
                (self.df.SERVICO == "DTN - PRIMELINK(EX.MEGADATA)") |
                (self.df.CAIXA == "REANÁLISE DE SEV CONTESTAÇÃO") | 
                (self.df.CAIXA == "ANALISE_RADIO") | 
                (self.df.VEL > 1000) | 
                (self.df.ACAO == "Upgrade") | 
                (self.df.PROJETO != "PORTFOLIO"))
                ]
            
            self.df = self.df[~((self.df.SERVICO == "LAN - LAN TO LAN") |
                (self.df.SERVICO == "EIN - E-ACCESS") |
                (self.df.SERVICO == "LAN - LAN EPL") | 
                (self.df.SERVICO == "LAN - LAN EPL MEF") | 
                (self.df.SERVICO == "DTN - PRIMELINK(EX.MEGADATA)") |
                (self.df.CAIXA == "REANÁLISE DE SEV CONTESTAÇÃO") | 
                (self.df.CAIXA == "ANALISE_RADIO") | 
                (self.df.VEL > 1000) | 
                (self.df.ACAO == "Upgrade") | 
                (self.df.PROJETO != "PORTFOLIO"))
                ]
            df_removidas['MOTIVO'] = ''
                
            df_removidas.loc[((df_removidas.SERVICO == "LAN - LAN TO LAN") |
                               (df_removidas.SERVICO == "EIN - E-ACCESS") |
                                (df_removidas.SERVICO == "LAN - LAN EPL") |
                                (df_removidas.SERVICO == "LAN - LAN EPL MEF")) |
                                (df_removidas.SERVICO == "DTN - PRIMELINK(EX.MEGADATA)"), "MOTIVO"] = df_removidas.loc[((df_removidas.SERVICO == "LAN - LAN TO LAN") |
                                                               (df_removidas.SERVICO == "EIN - E-ACCESS") |
                                                                (df_removidas.SERVICO == "LAN - LAN EPL") |
                                                                (df_removidas.SERVICO == "LAN - LAN EPL MEF")) |
                                                                (df_removidas.SERVICO == "DTN - PRIMELINK(EX.MEGADATA)"), "SERVICO"]

            df_removidas.loc[((df_removidas.CAIXA == "REANÁLISE DE SEV CONTESTAÇÃO") |
                              (df_removidas.CAIXA == "ANALISE_RADIO")), "MOTIVO"] = df_removidas.loc[((df_removidas.CAIXA == "REANÁLISE DE SEV CONTESTAÇÃO") |
                                                                                                      (df_removidas.CAIXA == "ANALISE_RADIO")), "CAIXA"]
        
            df_removidas.loc[((df_removidas.VEL >= 1000)), "MOTIVO"] = "ALTAS"
            df_removidas.loc[((df_removidas.ACAO == "Upgrade")), "MOTIVO"] = "Upgrade"
            df_removidas.loc[((df_removidas.PROJETO != "PORTFOLIO")), "MOTIVO"] = df_removidas.loc[((df_removidas.PROJETO != "PORTFOLIO")), "PROJETO"]
            
            df_removidas[['SEV','MOTIVO']].to_excel("SEVS_REMOVIDAS.xlsx",index=False)

        for c in self.colunas_to_float:
            self.df[c] = self.df[c].astype(str).str.strip().str.replace(",", ".", regex=False).astype(float)


        self.df_04 = pd.DataFrame(columns=self.colunas_04)
        self.df_gaia = pd.DataFrame(columns=self.colunas_gaia)

        self.df_04[[
            "SEV_PONTA_A",
            "SEV",
            "CLIENTE",
            "VELOCIDADE",
            "CNL",
            "TIPO_LOGRADOURO",
            "NOME_DO_LOGRADOURO",
            "NUMERO",
            "COMPLEMENTO",
            "BAIRRO",
            "CIDADE",
            "UF",
            "CEP",
            "SERVICO",
            "ID_TEIA",
            "LATITUDE",
            "LONGITUDE"
            ]] = self.df[[
                "PONTA_A",
                "SEV",
                "CLIENTE",
                "VELOCIDADE",
                "CNL",
                "TIPO_LOGRADOURO",
                "NOME_DO_LOGRADOURO",
                "NUMERO",
                "COMPLEMENTO",
                "BAIRRO",
                "CIDADE",
                "UF",
                "CEP",
                "SERVICO",
                "ID_ANALISE",
                "LATITUDE",
                "LONGITUDE"
                ]]

        self.df_gaia[[
            "Sequencial",
            "Tipo",
            "Logradouro",
            "Numero",
            "Complemento",
            "Bairro",
            "Cidade",
            "UF",
            "CEP",
            "Serviço/Produto",
            "Velocidade",
            "Qtd.Circuitos",
            "Latitude",
            "Longitude"

            ]] = self.df [[
                "SEV",
                "TIPO_LOGRADOURO",
                "NOME_DO_LOGRADOURO",
                "NUMERO",
                "COMPLEMENTO",
                "BAIRRO",
                "CIDADE",
                "UF",
                "CEP",
                "SERVICO",
                "VELOCIDADE",
                "QTDE_CIRCUITOS",
                "LATITUDE",
                "LONGITUDE",
                ]]

        self.df_gaia[[
            "Cliente",
            "Necessário Contingência",
            "Distância Abordado",
            "Distância Cabo",
            "Cliente Primesys",
            "Tipo Calculo Distância",
            "Backup3G",
            "Migração PABX",
            "Segmento Mercado",
            "%Disponibilidade Rede Desejável"
            ]] = "CLIENTE","N", 50, 50, "N", "RETA", "N", "N", "CORPORATIVO", "99,650%"

        self.df_gaia["Velocidade"] = (self.df_gaia["Velocidade"]
                        .astype("string")
                        .str.replace(r"(\d)\s*([KMG])", r"\1 \2", regex=True, case=False)
                    )

        self.df_gaia.to_excel('atendimento_gaia.xlsx',index=False)
        self.df_04.to_excel('04_PADRAO.xlsx',index=False)