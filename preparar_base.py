"""
Percentil Data · Portfólio
Custos de obra com SINAPI (RJ) — preparação da base para o Power BI

Entrada (pasta dados_brutos):
  tabela2296.csv                      -> IBGE/SIDRA, custo médio do m² por UF
  SINAPI-AAAA-MM-formato-xlsx.zip     -> Caixa, relatórios mensais (2 meses)
Saída (pasta dados_tratados):
  custo_m2_uf_mensal.csv              -> mês, UF, custo total, mão de obra, materiais
  insumos_rj_comparacao.csv           -> preço de cada insumo no RJ nos dois meses e a variação

Uso:  python preparar_base.py
"""
import csv
import re
import sys
import zipfile
from io import BytesIO
from pathlib import Path

import openpyxl
import pandas as pd

PASTA = Path(__file__).resolve().parent
ENTRADA = PASTA / "dados_brutos"
SAIDA = PASTA / "dados_tratados"
UF_ALVO = "RJ"
MESES = {"janeiro": 1, "fevereiro": 2, "março": 3, "abril": 4, "maio": 5, "junho": 6, "julho": 7,
         "agosto": 8, "setembro": 9, "outubro": 10, "novembro": 11, "dezembro": 12}
SIGLAS = {"Rondônia": "RO", "Acre": "AC", "Amazonas": "AM", "Roraima": "RR", "Pará": "PA", "Amapá": "AP",
          "Tocantins": "TO", "Maranhão": "MA", "Piauí": "PI", "Ceará": "CE", "Rio Grande do Norte": "RN",
          "Paraíba": "PB", "Pernambuco": "PE", "Alagoas": "AL", "Sergipe": "SE", "Bahia": "BA",
          "Minas Gerais": "MG", "Espírito Santo": "ES", "Rio de Janeiro": "RJ", "São Paulo": "SP",
          "Paraná": "PR", "Santa Catarina": "SC", "Rio Grande do Sul": "RS", "Mato Grosso do Sul": "MS",
          "Mato Grosso": "MT", "Goiás": "GO", "Distrito Federal": "DF", "Brasil": "BR"}


def num(txt):
    txt = (txt or "").strip()
    if txt in ("", "-", "...", "X"):
        return None
    return float(txt.replace(".", "").replace(",", "."))


def ler_sidra(arq: Path) -> pd.DataFrame:
    """Lê o CSV da tabela 2296 (vários blocos, um por variável) e devolve formato longo."""
    linhas = list(csv.reader(arq.read_text(encoding="utf-8-sig").splitlines(), delimiter=";"))
    blocos, variavel, cab = [], None, None
    for ln in linhas:
        if not ln:
            continue
        if ln[0].startswith("Variável - "):
            variavel, cab = ln[0].replace("Variável - ", ""), None
        elif ln[0] == "Nível" and len(ln) > 4:
            cab = ln
        elif cab and variavel and ln[0] in ("BR", "UF"):
            for col, val in zip(cab[3:], ln[3:]):
                mes_txt, ano = col.rsplit(" ", 1)
                blocos.append({"variavel": variavel, "local": ln[2], "data": f"{ano}-{MESES[mes_txt]:02d}-01",
                               "valor": num(val)})
    df = pd.DataFrame(blocos)
    if df.empty:
        sys.exit("Não encontrei dados na tabela2296.csv — confira o arquivo.")
    nome = {v: ("custo_total_m2" if "mão-de-obra" not in v and "material" not in v.lower() else
                "mao_de_obra_m2" if "mão-de-obra" in v else "materiais_m2") for v in df.variavel.unique()}
    df["medida"] = df.variavel.map(nome)
    w = df.pivot_table(index=["data", "local"], columns="medida", values="valor").reset_index()
    if "materiais_m2" not in w and {"custo_total_m2", "mao_de_obra_m2"} <= set(w.columns):
        w["materiais_m2"] = w.custo_total_m2 - w.mao_de_obra_m2
    w["uf"] = w.local.map(SIGLAS)
    w["nivel"] = w.uf.eq("BR").map({True: "Brasil", False: "UF"})
    return w[["data", "uf", "local", "nivel", "custo_total_m2", "mao_de_obra_m2", "materiais_m2"]]


def ler_insumos(zip_path: Path, uf: str) -> pd.DataFrame:
    """Extrai, do pacote da Caixa, os preços medianos de insumos (sem desoneração) de uma UF."""
    with zipfile.ZipFile(zip_path) as z:
        nome = next(n for n in z.namelist() if "Refer" in n and n.endswith(".xlsx"))
        wb = openpyxl.load_workbook(BytesIO(z.read(nome)), read_only=True, data_only=True)
    ws = wb["ISD"]
    linhas = ws.iter_rows(values_only=True)
    mes_ref, cab = None, None
    for r in linhas:
        if r and r[0] == "Mês de Referência:":
            mes_ref = r[1]
        if r and r[0] == "Classificação":
            cab = [str(c).replace("\n", " ") if c else "" for c in r]
            break
    i_uf = cab.index(uf)
    dados = [{"classificacao": r[0], "codigo": r[1], "descricao": r[2], "unidade": r[3],
              "origem_preco": r[4], "preco": r[i_uf]}
             for r in linhas if r and r[1] is not None and isinstance(r[1], (int, float))]
    df = pd.DataFrame(dados)
    mm, aaaa = mes_ref.split("/")
    df["data"] = f"{aaaa}-{mm}-01"
    return df


def main():
    SAIDA.mkdir(exist_ok=True)
    m2 = ler_sidra(ENTRADA / "tabela2296.csv")
    m2.to_csv(SAIDA / "custo_m2_uf_mensal.csv", sep=";", decimal=",", index=False, encoding="utf-8-sig")

    zips = sorted(ENTRADA.glob("SINAPI-*-formato-xlsx.zip"))
    if len(zips) < 2:
        sys.exit("Preciso de dois pacotes SINAPI-AAAA-MM-formato-xlsx.zip na pasta dados_brutos.")
    ini, fim = ler_insumos(zips[0], UF_ALVO), ler_insumos(zips[-1], UF_ALVO)
    d_ini, d_fim = ini.data.iloc[0], fim.data.iloc[0]
    comp = ini.merge(fim[["codigo", "preco", "origem_preco"]], on="codigo", suffixes=("_ini", "_fim"))
    comp = comp.dropna(subset=["preco_ini", "preco_fim"])
    comp = comp[comp.preco_ini > 0]
    comp["variacao_pct"] = (comp.preco_fim / comp.preco_ini - 1) * 100
    comp["coletado_nos_dois"] = comp.origem_preco_ini.eq("C") & comp.origem_preco_fim.eq("C")
    comp = comp.rename(columns={"preco_ini": f"preco_{d_ini[:7]}", "preco_fim": f"preco_{d_fim[:7]}"})
    comp.drop(columns=["data"]).to_csv(SAIDA / "insumos_rj_comparacao.csv", sep=";", decimal=",",
                                       index=False, encoding="utf-8-sig")
    print(f"custo_m2_uf_mensal.csv: {len(m2)} linhas | insumos_rj_comparacao.csv: {len(comp)} insumos "
          f"({d_ini[:7]} x {d_fim[:7]})")


if __name__ == "__main__":
    main()
