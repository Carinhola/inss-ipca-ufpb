"""
Gera as sete figuras da etapa 3 do projeto sobre benefícios emitidos pelo INSS
em julho de 2026 e sua relação com o IPCA.

Arquivos lidos, na mesma pasta do script:
- amostra_aleatoria.csv
- indicadores_uf.csv
- indicadores_especie.csv
- ipca_bcb.csv

Arquivos gerados, na pasta "figuras":
1. IPCA mensal
2. IPCA acumulado em 12 meses
3. Histograma dos créditos
4. Boxplot por sexo
5. Boxplot por clientela
6. Dispersão por UF
7. Participação das espécies mais frequentes
- ganho_real.txt, com os indicadores calculados nesta etapa

O script usa apenas pandas, NumPy, Matplotlib e SciPy.
A biblioteca adjustText é opcional e melhora a posição dos rótulos da Figura 6.
"""

from __future__ import annotations

from pathlib import Path
import textwrap

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter, MultipleLocator
from matplotlib.patches import Patch
import numpy as np
import pandas as pd
from scipy.stats import spearmanr

try:
    from adjustText import adjust_text
except Exception:  # pragma: no cover - dependência opcional
    adjust_text = None


# Constantes do projeto
PASTA_BASE = Path(__file__).resolve().parent
PASTA_SAIDA = PASTA_BASE / "figuras"
PASTA_SAIDA.mkdir(exist_ok=True)

ARQUIVO_AMOSTRA = PASTA_BASE / "amostra_aleatoria.csv"
ARQUIVO_UF = PASTA_BASE / "indicadores_uf.csv"
ARQUIVO_ESPECIE = PASTA_BASE / "indicadores_especie.csv"
ARQUIVO_IPCA = PASTA_BASE / "ipca_bcb.csv"

SALARIO_MINIMO_2025 = 1518.00
SALARIO_MINIMO_2026 = 1621.00
COMPETENCIA_INSS = pd.Timestamp("2026-07-01")
DATA_REAJUSTE_MINIMO = pd.Timestamp("2026-01-01")

COLUNAS_AMOSTRA = ["valor", "sexo", "clientela", "especie", "uf"]
COLUNAS_UF = ["uf", "benefícios", "% dos benefícios", "valor total (R$)", "% do valor", "média (R$)"]
COLUNAS_ESPECIE = ["especie", "benefícios", "% dos benefícios", "valor total (R$)", "% do valor", "média (R$)"]
COLUNAS_IPCA = ["data", "ipca_mensal_percentual"]

SIGLAS_UF = {
    "ACRE": "AC",
    "ALAGOAS": "AL",
    "AMAPA": "AP",
    "AMAZONAS": "AM",
    "BAHIA": "BA",
    "CEARA": "CE",
    "DISTRITO FEDERAL": "DF",
    "ESPIRITO SANTO": "ES",
    "GOIAS": "GO",
    "MARANHAO": "MA",
    "MATO GROSSO": "MT",
    "MATO GROSSO DO SUL": "MS",
    "MINAS GERAIS": "MG",
    "PARA": "PA",
    "PARAIBA": "PB",
    "PARANA": "PR",
    "PERNAMBUCO": "PE",
    "PIAUI": "PI",
    "RIO DE JANEIRO": "RJ",
    "RIO GRANDE DO NORTE": "RN",
    "RIO GRANDE DO SUL": "RS",
    "RONDONIA": "RO",
    "RORAIMA": "RR",
    "SANTA CATARINA": "SC",
    "SAO PAULO": "SP",
    "SERGIPE": "SE",
    "TOCANTINS": "TO",
}

ROTULOS_ESPECIES = {
    "APOSENTADORIA POR IDADE": "Aposentadoria por idade",
    "PENSAO POR MORTE PREVIDENCIARIA": "Pensão por morte previdenciária",
    "APOSENTADORIA POR TEMPO DE CONTRIBUICAO": "Aposentadoria por tempo de contribuição",
    "AMPARO SOCIAL PESSOA PORTADORA DEFICIENCIA": "Amparo social à pessoa com deficiência",
    "APOSENTADORIA POR INCAPACIDADE PERMANENTE PREVIDENCIARIA": "Aposentadoria por incapacidade permanente previdenciária",
    "AMPARO SOCIAL AO IDOSO": "Amparo social ao idoso",
    "AUXILIO POR INCAPACIDADE TEMPORARIA PREVIDENCIARIA": "Auxílio por incapacidade temporária previdenciária",
    "AUXILIO-ACIDENTE - ACIDENTE DO TRABALHO": "Auxílio-acidente por acidente do trabalho",
    "APOSENTADORIA ESPECIAL": "Aposentadoria especial",
    "AUXILIO ACIDENTE PREVIDENCIARIO": "Auxílio-acidente previdenciário",
}

ESPECIES_ASSISTENCIAIS = {
    "AMPARO SOCIAL PESSOA PORTADORA DEFICIENCIA",
    "AMPARO SOCIAL AO IDOSO",
}

VALORES_RELATORIO = {
    "ipca_2025": 4.26,
    "reajuste_nominal": 6.79,
    "ganho_real": 2.42,
    "ipca_12m_jul_2026": 4.44,
    "pct_amostra_igual_sm": 41.78,
}


# Formatação no padrão brasileiro

def formatar_numero(valor: float, casas: int = 2) -> str:
    texto = f"{valor:,.{casas}f}"
    return texto.replace(",", "X").replace(".", ",").replace("X", ".")


def formatar_percentual(valor: float, casas: int = 2) -> str:
    return f"{formatar_numero(valor, casas)}%"


def formatar_moeda_curta(valor: float, _posicao: int | None = None) -> str:
    if abs(valor) >= 1000:
        return formatar_numero(valor, 0)
    if abs(valor) >= 10:
        return formatar_numero(valor, 0)
    return formatar_numero(valor, 1)


def formatar_decimal_eixo(valor: float, _posicao: int | None = None) -> str:
    if float(valor).is_integer():
        return formatar_numero(valor, 0)
    return formatar_numero(valor, 1)


def formatar_data_mes_ano(data: pd.Timestamp) -> str:
    meses = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]
    return f"{meses[data.month - 1]}/{data.year}"


# Leitura e validação

def verificar_arquivo(caminho: Path) -> None:
    if not caminho.is_file():
        raise SystemExit(f"Arquivo de entrada não encontrado: {caminho.name}")


def verificar_colunas(df: pd.DataFrame, colunas_esperadas: list[str], nome_arquivo: str) -> None:
    faltantes = [col for col in colunas_esperadas if col not in df.columns]
    if faltantes:
        raise SystemExit(
            f"O arquivo {nome_arquivo} não contém as colunas esperadas: {', '.join(faltantes)}"
        )


def ler_amostra() -> pd.DataFrame:
    verificar_arquivo(ARQUIVO_AMOSTRA)
    df = pd.read_csv(ARQUIVO_AMOSTRA, sep=";", decimal=",", encoding="utf-8-sig")
    verificar_colunas(df, COLUNAS_AMOSTRA, ARQUIVO_AMOSTRA.name)
    df = df[COLUNAS_AMOSTRA].copy()
    df["valor"] = pd.to_numeric(df["valor"], errors="coerce")
    df = df.loc[df["valor"].notna() & (df["valor"] > 0)].copy()
    return df


def ler_indicadores_uf() -> pd.DataFrame:
    verificar_arquivo(ARQUIVO_UF)
    df = pd.read_csv(ARQUIVO_UF, sep=";", decimal=",", encoding="utf-8-sig")
    verificar_colunas(df, COLUNAS_UF, ARQUIVO_UF.name)
    return df.copy()


def ler_indicadores_especie() -> pd.DataFrame:
    verificar_arquivo(ARQUIVO_ESPECIE)
    df = pd.read_csv(ARQUIVO_ESPECIE, sep=";", decimal=",", encoding="utf-8-sig")
    verificar_colunas(df, COLUNAS_ESPECIE, ARQUIVO_ESPECIE.name)
    return df.copy()


def ler_ipca() -> pd.DataFrame:
    verificar_arquivo(ARQUIVO_IPCA)
    df = pd.read_csv(ARQUIVO_IPCA, sep=";", encoding="utf-8-sig")
    verificar_colunas(df, COLUNAS_IPCA, ARQUIVO_IPCA.name)
    df = df.copy()
    df["ipca_mensal_percentual"] = pd.to_numeric(df["ipca_mensal_percentual"], errors="coerce")
    df["data"] = pd.to_datetime(df["data"], format="%d/%m/%Y", errors="coerce")
    df = df.dropna(subset=["data", "ipca_mensal_percentual"]).sort_values("data").reset_index(drop=True)
    return df


# Ajustes visuais

def configurar_estilo() -> None:
    plt.rcParams.update(
        {
            "font.family": "serif",
            "font.size": 11,
            "axes.titlesize": 12,
            "axes.labelsize": 11,
            "xtick.labelsize": 10,
            "ytick.labelsize": 10,
            "legend.fontsize": 9,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.grid": False,
        }
    )


def salvar_figura(figura: plt.Figure, nome_arquivo: str) -> None:
    caminho = PASTA_SAIDA / nome_arquivo
    figura.savefig(caminho, dpi=200, bbox_inches="tight")
    plt.close(figura)


# Cálculos de conferência

def calcular_indicadores(ipca: pd.DataFrame, amostra: pd.DataFrame) -> dict[str, float]:
    ipca_2025 = ipca.loc[ipca["data"].dt.year == 2025, "ipca_mensal_percentual"]
    if len(ipca_2025) != 12:
        raise SystemExit("A série do IPCA não contém os 12 meses de 2025.")

    fator_ipca_2025 = np.prod(1 + ipca_2025.to_numpy() / 100)
    ipca_acumulado_2025 = (fator_ipca_2025 - 1) * 100

    reajuste_nominal = (SALARIO_MINIMO_2026 / SALARIO_MINIMO_2025 - 1) * 100
    fator_reajuste = SALARIO_MINIMO_2026 / SALARIO_MINIMO_2025
    ganho_real = (fator_reajuste / fator_ipca_2025 - 1) * 100

    janela_12m = ipca.loc[ipca["data"].between("2025-08-01", "2026-07-31"), "ipca_mensal_percentual"]
    if len(janela_12m) != 12:
        raise SystemExit("A série do IPCA não contém os 12 meses entre ago/2025 e jul/2026.")
    ipca_12m_jul_2026 = (np.prod(1 + janela_12m.to_numpy() / 100) - 1) * 100

    pct_amostra_igual_sm = (amostra["valor"] == SALARIO_MINIMO_2026).mean() * 100

    resultados = {
        "ipca_2025": ipca_acumulado_2025,
        "reajuste_nominal": reajuste_nominal,
        "ganho_real": ganho_real,
        "ipca_12m_jul_2026": ipca_12m_jul_2026,
        "pct_amostra_igual_sm": pct_amostra_igual_sm,
    }
    return resultados


def imprimir_e_gravar_indicadores(resultados: dict[str, float]) -> None:
    linhas = [
        "Indicadores calculados na etapa 3",
        "",
        f"IPCA acumulado de jan/2025 a dez/2025: {formatar_percentual(resultados['ipca_2025'], 7)}",
        f"Reajuste nominal do salário mínimo (1621 / 1518 - 1): {formatar_percentual(resultados['reajuste_nominal'], 7)}",
        f"Ganho real do salário mínimo: {formatar_percentual(resultados['ganho_real'], 7)}",
        f"IPCA acumulado em 12 meses até jul/2026: {formatar_percentual(resultados['ipca_12m_jul_2026'], 7)}",
        f"Créditos da amostra exatamente iguais a R$ 1.621,00: {formatar_percentual(resultados['pct_amostra_igual_sm'], 7)}",
        "",
        "Conferência com o relatório:",
    ]

    for chave, valor_relatorio in VALORES_RELATORIO.items():
        valor_calculado = resultados[chave]
        diferenca = abs(round(valor_calculado, 2) - valor_relatorio)
        if diferenca > 0.01:
            aviso = "DIVERGE"
        else:
            aviso = "ok"
        linhas.append(
            f"- {chave}: calculado = {formatar_percentual(valor_calculado, 2)} | relatório = {formatar_percentual(valor_relatorio, 2)} | {aviso}"
        )

    texto = "\n".join(linhas)
    print(texto)
    (PASTA_SAIDA / "ganho_real.txt").write_text(texto + "\n", encoding="utf-8")


# Figuras

def figura_1_ipca_mensal(ipca: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(9.5, 4.8))
    ax.plot(ipca["data"], ipca["ipca_mensal_percentual"], marker="o", linewidth=1.4, markersize=3.6)
    ax.axhline(0, color="0.45", linewidth=0.9)
    ax.axvline(COMPETENCIA_INSS, color="0.25", linestyle="--", linewidth=1.1)
    ax.text(COMPETENCIA_INSS, ax.get_ylim()[1], " competência do INSS", va="top", ha="left", fontsize=9)

    ax.set_title("IPCA mensal, de jan/2023 a set/2026")
    ax.set_xlabel("Data")
    ax.set_ylabel("Variação mensal (%)")
    ax.yaxis.set_major_formatter(FuncFormatter(formatar_decimal_eixo))
    ax.grid(alpha=0.22)

    passo = max(1, len(ipca) // 10)
    posicoes = ipca["data"].iloc[::passo]
    ax.set_xticks(posicoes)
    ax.set_xticklabels([formatar_data_mes_ano(data) for data in posicoes], rotation=45, ha="right")

    salvar_figura(fig, "01_ipca_mensal.png")


def figura_2_ipca_acumulado_12m(ipca: pd.DataFrame, resultados: dict[str, float]) -> None:
    serie = ipca.copy()
    serie["ipca_acumulado_12m"] = (
        (1 + serie["ipca_mensal_percentual"] / 100)
        .rolling(12, min_periods=12)
        .apply(np.prod, raw=True)
        .sub(1)
        .mul(100)
    )
    serie = serie.dropna(subset=["ipca_acumulado_12m"]).copy()

    fig, ax = plt.subplots(figsize=(9.5, 4.8))
    ax.plot(serie["data"], serie["ipca_acumulado_12m"], marker="o", linewidth=1.4, markersize=3.6)
    ax.axvline(DATA_REAJUSTE_MINIMO, color="0.25", linestyle="--", linewidth=1.1)
    ax.text(DATA_REAJUSTE_MINIMO, ax.get_ylim()[1], " reajuste do salário mínimo", va="top", ha="left", fontsize=9)

    data_dez_2025 = pd.Timestamp("2025-12-01")
    valor_dez_2025 = resultados["ipca_2025"]
    ax.scatter([data_dez_2025], [valor_dez_2025], color="black", s=22, zorder=4)
    ax.annotate(
        f"{formatar_percentual(valor_dez_2025, 2)} (dez/2025)",
        xy=(data_dez_2025, valor_dez_2025),
        xytext=(12, 10),
        textcoords="offset points",
        fontsize=9,
    )

    ax.set_title("IPCA acumulado em 12 meses")
    ax.set_xlabel("Data")
    ax.set_ylabel("Acumulado em 12 meses (%)")
    ax.yaxis.set_major_formatter(FuncFormatter(formatar_decimal_eixo))
    ax.grid(alpha=0.22)

    passo = max(1, len(serie) // 8)
    posicoes = serie["data"].iloc[::passo]
    ax.set_xticks(posicoes)
    ax.set_xticklabels([formatar_data_mes_ano(data) for data in posicoes], rotation=45, ha="right")

    salvar_figura(fig, "02_ipca_acumulado_12m.png")


def figura_3_histograma_creditos(amostra: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(9.6, 4.8))
    valor_maximo = int(np.ceil(amostra["valor"].max() / 200) * 200)
    bins = np.arange(0, valor_maximo + 200, 200)

    ax.hist(amostra["valor"], bins=bins, edgecolor="white", linewidth=0.35)
    ax.axvline(SALARIO_MINIMO_2026, color="0.25", linestyle="--", linewidth=1.1, label="Salário mínimo de 2026")
    ax.set_yscale("log")
    ax.set_title("Distribuição dos créditos da amostra")
    ax.set_xlabel(r"Crédito (R\$), classes de R\$ 200")
    ax.set_ylabel("Número de registros")
    ax.xaxis.set_major_formatter(FuncFormatter(formatar_moeda_curta))
    ax.legend(frameon=False)
    ax.grid(alpha=0.18)

    salvar_figura(fig, "03_histograma_creditos.png")


def figura_4_boxplot_sexo(amostra: pd.DataFrame) -> None:
    grupos = ["Feminino", "Masculino"]
    dados = [amostra.loc[amostra["sexo"] == grupo, "valor"] for grupo in grupos]

    fig, ax = plt.subplots(figsize=(7.5, 4.8))
    ax.boxplot(dados, tick_labels=grupos, whis=1.5, showfliers=True, flierprops={"markersize": 1.4, "alpha": 0.20})
    ax.axhline(SALARIO_MINIMO_2026, color="0.25", linestyle="--", linewidth=1.1, label="Salário mínimo de 2026")
    ax.set_yscale("log")
    ax.set_title("Distribuição dos créditos por sexo")
    ax.set_xlabel("Sexo")
    ax.set_ylabel("Crédito (R$)")
    ax.yaxis.set_major_formatter(FuncFormatter(formatar_moeda_curta))
    ax.legend(frameon=False)
    ax.grid(alpha=0.18)

    salvar_figura(fig, "04_boxplot_sexo.png")


def figura_5_boxplot_clientela(amostra: pd.DataFrame) -> None:
    grupos = ["Rural", "Urbana"]
    dados = [amostra.loc[amostra["clientela"] == grupo, "valor"] for grupo in grupos]

    fig, ax = plt.subplots(figsize=(7.5, 4.8))
    ax.boxplot(dados, tick_labels=grupos, whis=1.5, showfliers=True, flierprops={"markersize": 1.4, "alpha": 0.20})
    ax.axhline(SALARIO_MINIMO_2026, color="0.25", linestyle="--", linewidth=1.1, label="Salário mínimo de 2026")
    ax.set_yscale("log")
    ax.set_title("Distribuição dos créditos por clientela")
    ax.set_xlabel("Clientela")
    ax.set_ylabel("Crédito (R$)")
    ax.yaxis.set_major_formatter(FuncFormatter(formatar_moeda_curta))
    ax.legend(frameon=False)
    ax.grid(alpha=0.18)

    salvar_figura(fig, "05_boxplot_clientela.png")


def aplicar_rotulos_uf(ax: plt.Axes, x_milhoes: pd.Series, y_media: pd.Series, siglas: list[str]) -> None:
    textos = []
    for x, y, sigla in zip(x_milhoes, y_media, siglas):
        textos.append(ax.text(x, y, sigla, fontsize=8.5, ha="center", va="center"))

    if adjust_text is not None:
        adjust_text(
            textos,
            ax=ax,
            expand_points=(1.15, 1.25),
            expand_text=(1.10, 1.20),
            arrowprops=dict(arrowstyle="-", color="0.45", lw=0.5),
        )
        return

    # Ajuste manual simples, para o caso em que adjustText não estiver instalado.
    deslocamentos = [
        (8, 8), (-8, 8), (8, -8), (-8, -8),
        (12, 0), (-12, 0), (0, 12), (0, -12),
    ]
    for i, texto in enumerate(textos):
        dx, dy = deslocamentos[i % len(deslocamentos)]
        texto.set_position((x_milhoes.iloc[i], y_media.iloc[i]))
        texto.set_transform(ax.transData)
        texto.set_x(x_milhoes.iloc[i])
        texto.set_y(y_media.iloc[i])
        texto.set_visible(False)
        ax.annotate(
            siglas[i],
            xy=(x_milhoes.iloc[i], y_media.iloc[i]),
            xytext=(dx, dy),
            textcoords="offset points",
            fontsize=8.5,
            ha="center",
            va="center",
            arrowprops=dict(arrowstyle="-", color="0.45", lw=0.5),
        )



def figura_6_dispersao_uf(indicadores_uf: pd.DataFrame) -> float:
    df = indicadores_uf.copy()
    df["sigla"] = df["uf"].str.strip().str.upper().map(SIGLAS_UF)
    if df["sigla"].isna().any():
        faltantes = df.loc[df["sigla"].isna(), "uf"].tolist()
        raise SystemExit(f"Não foi possível identificar as siglas das UFs: {', '.join(faltantes)}")

    x_milhoes = df["benefícios"] / 1_000_000
    y_media = df["média (R$)"]

    fig, ax = plt.subplots(figsize=(9.8, 5.6))
    ax.scatter(x_milhoes, y_media, s=34)
    ax.axhline(SALARIO_MINIMO_2026, color="0.25", linestyle="--", linewidth=1.1)
    ax.set_xscale("log")
    ax.set_title("Quantidade de benefícios e crédito médio por UF")
    ax.set_xlabel("Quantidade de benefícios (milhões, escala logarítmica)")
    ax.set_ylabel("Crédito médio (R$)")
    ax.yaxis.set_major_formatter(FuncFormatter(formatar_moeda_curta))
    ax.xaxis.set_major_formatter(FuncFormatter(formatar_decimal_eixo))
    ax.grid(alpha=0.18)

    aplicar_rotulos_uf(ax, x_milhoes.reset_index(drop=True), y_media.reset_index(drop=True), df["sigla"].tolist())

    salvar_figura(fig, "06_dispersao_uf.png")

    correlacao, _pvalor = spearmanr(df["benefícios"], df["média (R$)"])
    return float(correlacao)



def limpar_nome_especie(nome: str) -> str:
    nome_limpo = ROTULOS_ESPECIES.get(nome.strip().upper())
    if nome_limpo:
        return nome_limpo
    texto = nome.strip().lower().capitalize()
    return texto



def figura_7_especies(indicadores_especie: pd.DataFrame) -> float:
    top10 = indicadores_especie.nlargest(10, "benefícios").sort_values("benefícios", ascending=True).copy()
    top10["rotulo"] = top10["especie"].apply(limpar_nome_especie)
    top10["rotulo"] = top10["rotulo"].apply(lambda x: textwrap.fill(x, width=38))

    posicoes = np.arange(len(top10))
    fig, ax = plt.subplots(figsize=(11.0, 6.4))

    barras_registros = ax.barh(posicoes - 0.18, top10["% dos benefícios"], height=0.34, label="% dos registros")
    barras_valor = ax.barh(posicoes + 0.18, top10["% do valor"], height=0.34, label="% do montante")

    for especie, barra1, barra2 in zip(top10["especie"], barras_registros, barras_valor):
        if especie in ESPECIES_ASSISTENCIAIS:
            for barra in (barra1, barra2):
                barra.set_hatch("///")
                barra.set_edgecolor("0.2")
                barra.set_linewidth(0.6)

    ax.set_yticks(posicoes)
    ax.set_yticklabels(top10["rotulo"])
    ax.set_title("Participação das dez espécies mais frequentes")
    ax.set_xlabel("Participação no total (%)")
    ax.set_ylabel("Espécie")
    ax.xaxis.set_major_locator(MultipleLocator(5))
    ax.xaxis.set_major_formatter(FuncFormatter(formatar_decimal_eixo))
    ax.grid(alpha=0.18, axis="x")

    legenda_extra = [
        Patch(facecolor="white", edgecolor="0.2", hatch="///", label="Benefício assistencial (BPC)"),
        Patch(facecolor="white", edgecolor="0.2", label="Sem hachura: previdenciário"),
    ]
    handles, labels = ax.get_legend_handles_labels()
    ax.legend(handles + legenda_extra, labels + [item.get_label() for item in legenda_extra], loc="lower right", frameon=False)

    salvar_figura(fig, "07_especies.png")

    assistenciais = indicadores_especie.loc[
        indicadores_especie["especie"].isin(ESPECIES_ASSISTENCIAIS), "% dos benefícios"
    ].sum()
    return float(assistenciais)


# Fluxo principal

def main() -> None:
    configurar_estilo()

    amostra = ler_amostra()
    indicadores_uf = ler_indicadores_uf()
    indicadores_especie = ler_indicadores_especie()
    ipca = ler_ipca()

    resultados = calcular_indicadores(ipca, amostra)
    imprimir_e_gravar_indicadores(resultados)

    figura_1_ipca_mensal(ipca)
    figura_2_ipca_acumulado_12m(ipca, resultados)
    figura_3_histograma_creditos(amostra)
    figura_4_boxplot_sexo(amostra)
    figura_5_boxplot_clientela(amostra)
    correlacao = figura_6_dispersao_uf(indicadores_uf)
    pct_assistenciais = figura_7_especies(indicadores_especie)

    print(f"Correlação de Spearman entre quantidade de benefícios e crédito médio por UF: {formatar_numero(correlacao, 3)}")
    print(f"Participação dos dois amparos sociais nos registros: {formatar_percentual(pct_assistenciais, 2)}")
    print(f"Figuras geradas em: {PASTA_SAIDA}")


if __name__ == "__main__":
    main()
