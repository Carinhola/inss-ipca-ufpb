# Benefícios previdenciários do INSS e inflação

Trabalho da disciplina Manipulação de Dados Atuariais e Financeiros, do curso de Ciências Atuariais da Universidade Federal da Paraíba (UFPB). Professor: Filipe Duarte.

Autoras: Maria Letícia Leal de Oliveira, Ana Caroline da Silva Nascimento, Maria Luísa Pereira da Silva e Suenia Marques da Silva.

## Sobre o projeto

O projeto analisa os benefícios emitidos pelo INSS na competência de julho de 2026 (42.303.692 registros) e usa o IPCA para avaliar o reajuste do salário mínimo, que passou de R$ 1.518,00 para R$ 1.621,00. O trabalho foi feito em três etapas:

1. Análise dos 100 primeiros registros válidos da base.
2. Análise da base completa, com indicadores gerais e por sexo, clientela, UF e espécie, e um registro de qualidade dos dados.
3. Análise exploratória com uma amostra aleatória de 211.518 registros (0,5% da base, semente 42), sete figuras e o cálculo do ganho real do salário mínimo.

## Principais resultados

- 74,81% dos benefícios estão em até um salário mínimo. A média é de R$ 1.885,06 e a mediana estimada, de R$ 1.621,41.
- O IPCA acumulado em 2025 foi de 4,26% e o salário mínimo subiu 6,79%. O ganho real foi de 2,42%.
- Na clientela rural, 99,05% dos créditos estão em até um salário mínimo. Na urbana, são 66,65%.

## Estrutura do repositório

| Arquivo | Para que serve |
| --- | --- |
| `baixar_inss.py` | Baixa e descompacta o arquivo de benefícios emitidos de julho de 2026 na pasta `dados_originais` |
| `coletar_ipca.py` | Coleta o IPCA mensal na API do Banco Central e grava `dados_originais/ipca_bcb.csv` |
| `analise_inss_etapa2.py` | Lê o CSV do INSS e grava na pasta `resultados` os indicadores, o registro de qualidade e a amostra aleatória |
| `analise_final.py` | Gera as sete figuras da etapa 3 e calcula o ganho real do salário mínimo |
| `requirements.txt` | Bibliotecas necessárias |
| `amostra_aleatoria.csv` | Amostra aleatória de 0,5% dos registros |
| `indicadores_*.csv` | Indicadores gerais e por sexo, clientela, UF e espécie |
| `registro_qualidade.csv` | Linhas lidas, valores ausentes e linhas repetidas |
| `ipca_bcb.csv` | IPCA mensal de janeiro de 2023 a setembro de 2026 |
| `analise_inss.py`, `grafico_*.py`, `inspecionar_inss.py`, `localizar_inss.py`, `verificar_formato.py`, `volume_inss.py` | Scripts da primeira etapa e de apoio |

O CSV bruto do INSS tem 7,8 GB e não está no repositório.

## Como reproduzir

Instale as bibliotecas (Python 3):

```
pip install -r requirements.txt
```

Para refazer as figuras da etapa 3 sem baixar os 7,8 GB, mantenha na mesma pasta do `analise_final.py` os arquivos `amostra_aleatoria.csv`, `indicadores_uf.csv`, `indicadores_especie.csv` e `ipca_bcb.csv`, que já estão no repositório, e rode:

```
python analise_final.py
```

As figuras são gravadas na pasta `figuras` e o cálculo do ganho real, em `figuras/ganho_real.txt`.

Para refazer tudo desde os dados brutos, rode os scripts nesta ordem:

```
python baixar_inss.py
python coletar_ipca.py
python analise_inss_etapa2.py
python analise_final.py
```

Os dois primeiros gravam em `dados_originais` e o terceiro, em `resultados`. Antes do último, copie para a pasta do `analise_final.py` os arquivos `ipca_bcb.csv`, `amostra_aleatoria.csv`, `indicadores_uf.csv` e `indicadores_especie.csv`. O `coletar_ipca.py` busca a série até a data da execução, então uma coleta feita depois de setembro de 2026 terá meses a mais do que o relatório usa.

## Fontes dos dados

- Benefícios emitidos, competência de julho de 2026: dados abertos do INSS, https://www.gov.br/inss/pt-br/acesso-a-informacao/dados-abertos/dados-abertos. O endereço direto do arquivo está em `baixar_inss.py`. Coleta em 20 de outubro de 2026.
- IPCA mensal: série 433 do Sistema Gerenciador de Séries Temporais do Banco Central, https://api.bcb.gov.br/dados/serie/bcdata.sgs.433/dados?formato=json. Coleta em 20 de outubro de 2026.

## Limitações

- Cada registro é um benefício emitido, e não uma pessoa distinta.
- Os dados do INSS são de um único mês, então não mostram a evolução dos benefícios no tempo.
- Medianas e quartis foram estimados por faixas de valores.
- O IPCA é usado como aproximação. O índice oficial de reajuste dos benefícios acima do salário mínimo é o INPC, que não foi analisado.
