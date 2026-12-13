# Benefícios previdenciários do INSS e inflação

Trabalho da disciplina Manipulação de Dados Atuariais e Financeiros, do curso de Ciências Atuariais da Universidade Federal da Paraíba (UFPB). Professor: Filipe Duarte.

Autoras: Maria Letícia Leal de Oliveira, Ana Caroline da Silva Nascimento, Maria Luísa Pereira da Silva e Suenia Marques da Silva.

## O que o projeto faz

O projeto analisa os benefícios emitidos pelo INSS na competência de julho de 2026 e usa a série do IPCA para avaliar o reajuste do salário mínimo (R$ 1.621,00 em 2026). O trabalho tem três etapas:

1. Análise dos 100 primeiros registros válidos da base do INSS.
2. Análise dos 42.303.692 registros da competência, com indicadores gerais e por sexo, clientela, UF e espécie de benefício, além de um registro de qualidade da base.
3. Análise exploratória com uma amostra aleatória de 211.518 registros (0,5% da base, semente 42), gráficos e o cálculo do ganho real do salário mínimo.

## Principais resultados

- 74,81% dos benefícios estão em até um salário mínimo. A média é de R$ 1.885,06 e a mediana estimada, de R$ 1.621,41.
- O IPCA acumulado em 2025 foi de 4,26%. O salário mínimo subiu 6,79% (de R$ 1.518,00 para R$ 1.621,00), o que dá um ganho real de 2,42%.
- Na clientela rural, 99,05% dos créditos estão em até um salário mínimo. Na urbana, são 66,65%.

## Arquivos

| Arquivo | Conteúdo |
| --- | --- |
| `analise_inss_etapa2.py` | Lê o CSV bruto do INSS em blocos e gera os indicadores e o registro de qualidade da etapa 2 |
| `analise_final.py` | Gera os gráficos e os cálculos da etapa 3 a partir dos indicadores, da amostra e do IPCA |
| `indicadores_*.csv` | Indicadores gerais e por sexo, clientela, UF e espécie |
| `registro_qualidade.csv` | Contagem de linhas lidas, valores ausentes e linhas repetidas |
| `amostra_aleatoria.csv` | Amostra aleatória de 0,5% dos registros |
| `ipca_bcb.csv` | IPCA mensal de janeiro de 2023 a setembro de 2026 |

## Dados

- Benefícios emitidos, competência de julho de 2026: página de dados abertos do INSS, https://www.gov.br/inss/pt-br/acesso-a-informacao/dados-abertos/dados-abertos. Os conjuntos também estão no Portal Brasileiro de Dados Abertos: https://dados.gov.br/dados/organizacoes/visualizar/instituto-nacional-do-seguro-social. Coleta em 20 de outubro de 2026.
- IPCA mensal: série 433 do Sistema Gerenciador de Séries Temporais do Banco Central, https://api.bcb.gov.br/dados/serie/bcdata.sgs.433/dados?formato=json. Coleta em 20 de outubro de 2026.

O CSV bruto do INSS tem 7,8 GB e não está neste repositório.

## Como executar

O código usa Python 3 com pandas, NumPy e Matplotlib:

```
pip install pandas numpy matplotlib
```

Para refazer os gráficos e o cálculo do ganho real, basta rodar o script da etapa 3, porque os arquivos de indicadores, a amostra e o IPCA estão no repositório:

```
python analise_final.py
```

Para refazer os indicadores da etapa 2, baixe o CSV bruto na página do INSS, ajuste o caminho do arquivo no início do script e rode:

```
python analise_inss_etapa2.py
```

## Limitações

- Cada registro é um benefício emitido, e não uma pessoa distinta.
- Os dados do INSS são de um único mês, então não mostram a evolução dos benefícios ao longo do tempo.
- Medianas e quartis foram estimados por faixas de valores.
- O IPCA é usado como aproximação. O índice oficial de reajuste dos benefícios acima do salário mínimo é o INPC, que não foi analisado.
