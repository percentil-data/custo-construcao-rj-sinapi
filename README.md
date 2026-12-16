# Quanto custa construir no Rio de Janeiro?

**Painel em Power BI com dados do SINAPI** · Percentil Data

![Visão geral do painel](img/sinapi-visao-geral.webp)

## A pergunta

Quanto custa o m² de construção no RJ hoje, como ele se compara com os outros estados e quais insumos mais pesaram na alta?

## Os dados

- **IBGE/SIDRA, tabela 2296** (SINAPI): custo médio do m² por estado, mês a mês, dividido em mão de obra e materiais.
- **Caixa, relatórios mensais do SINAPI:** preço mediano de cada insumo no RJ (sem desoneração), em jan/2025 e nov/2026.

Todos os dados são públicos.

## O método

1. `preparar_base.py` lê a tabela do SIDRA, que vem em blocos (um por variável), e transforma numa base longa: mês, estado, custo total, mão de obra e materiais por m².
2. Do pacote da Caixa, extrai o preço de cada insumo no RJ nos dois meses e calcula a variação. Fica marcado quando o preço foi coletado nos dois meses.
3. O painel em Power BI tem três páginas:
   - **Visão geral:** custo do m² no RJ, variação em 12 meses, peso da mão de obra e comparação com a média do Brasil;
   - **RJ no Brasil:** os 27 estados lado a lado, no custo do m² e na alta de 12 meses;
   - **Insumos:** os materiais que mais subiram, com busca por nome.

## O resultado

| Indicador (nov/2026) | Valor |
|---|---|
| Custo do m² no RJ | **R$ 2.178,79** |
| Posição no custo do m² | **5º** estado mais caro, de 27 |
| Alta em 12 meses | **+5,3%** no RJ, contra 6,8% no Brasil (26º de 27 na alta) |
| Peso da mão de obra no custo | 47,5% |
| Insumos comparados (jan/2025 x nov/2026) | 129: 72 subiram, 48 caíram, mediana de +1,4% |

**Leitura:** o RJ é caro, mas encareceu menos que quase todo o país. A pressão vem mais da mão de obra do que dos materiais.

![O RJ no cenário nacional](img/sinapi-rj-no-brasil.webp)

![Insumos que mais subiram no RJ](img/sinapi-insumos.webp)

## O que tem aqui

| Arquivo | O que faz |
|---|---|
| `preparar_base.py` | prepara as duas bases que alimentam o painel |
| `img/` | as três páginas do painel |

## Como rodar

Precisa de Python 3.10 ou mais novo.

1. Confira a pasta `dados_brutos/`:
   - a tabela 2296 do [SIDRA/IBGE](https://sidra.ibge.gov.br/tabela/2296) já está lá, como `tabela2296.csv` (custo médio por m², mão de obra e materiais, Brasil e estados, dez/2024 a nov/2026). Para outro período, exporte de novo em CSV com o mesmo nome;
   - baixe dois pacotes mensais do SINAPI no site da Caixa, no formato `SINAPI-AAAA-MM-formato-xlsx.zip` (o mais antigo e o mais recente que você quer comparar), e coloque na mesma pasta. Eles não estão no repositório porque têm cerca de 15 MB cada.
2. Rode:

```bash
pip install -r requirements.txt
python preparar_base.py
```

3. O script grava em `dados_tratados/` os arquivos `custo_m2_uf_mensal.csv` e `insumos_rj_comparacao.csv`, que são a origem do painel no Power BI. Os dois já estão no repositório, gerados com os pacotes de jan/2025 e nov/2026.

Para olhar outro estado, troque `UF_ALVO = "RJ"` no começo do script.

## Ferramentas

Power BI · Python (pandas, openpyxl) · dados públicos do IBGE e da Caixa (SINAPI)

---

**Percentil Data** · Dados que geram decisões · [percentil-data.github.io](https://percentil-data.github.io) · Instagram [@percentildata](https://www.instagram.com/percentildata/)
