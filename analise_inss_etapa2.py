
# Importação das bibliotecas utilizadas na análise
import re
import os
import time
import unicodedata
import sys
import zipfile
from pathlib import Path



import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import requests


# Permite exibir tabelas e textos formatados no notebook
if "ipykernel" in sys.modules:
    from IPython.display import display, Markdown
else:
    def display(x):
        print(x.to_string() if hasattr(x, "to_string") else x)

    def Markdown(texto):
        return texto

# Configurações dos gráficos e da apresentação dos números
plt.rcParams.update({
    "font.family": "serif",
    "figure.dpi": 110,
    "axes.spines.top": False,
    "axes.spines.right": False,
})
pd.options.display.float_format = "{:,.2f}".format


# Localiza o arquivo do INSS dentro da pasta de dados
def localizar_csv():
    pasta = Path("dados_originais")
    candidatos = [p for p in pasta.rglob("*")
                  if p.is_file() and p.suffix.lower() in (".csv", ".zip") and "ipca" not in p.name.lower()]
    if not candidatos:
        raise SystemExit("Nenhum CSV do INSS encontrado em 'dados_originais'. Rode o baixar_inss.py antes.")
    csvs = [p for p in candidatos if p.suffix.lower() == ".csv"]
    return max(csvs or candidatos, key=lambda p: p.stat().st_size)


# Procura o arquivo com os dados do IPCA
def localizar_ipca():
    for pasta in (Path("dados_originais"), Path("resultados"), Path(".")):
        if (pasta / "ipca_bcb.csv").exists():
            return str(pasta / "ipca_bcb.csv")
    return "dados_originais/ipca_bcb.csv"


# Definições iniciais da análise
CAMINHO_INSS = localizar_csv()
PASTA_SAIDA = "resultados"
TAMANHO_BLOCO = 500_000
SALARIO_MINIMO = 1621.00
LARGURA_FAIXA = 1.0
VALOR_MAXIMO_HIST = 20_000.0
FRACAO_AMOSTRA = 0.005
SEMENTE = 42
LIMITE_GRUPO = 1_000
DATA_REFERENCIA = pd.Timestamp("2026-07-31")
CONTAR_LINHAS_FISICAS = True
CAMINHO_IPCA = localizar_ipca()
MOSTRAR_GRAFICOS = True
MAPA_MANUAL = {}

# Cria as pastas onde os resultados e gráficos serão salvos
os.makedirs(PASTA_SAIDA, exist_ok=True)
N_FAIXAS = int(VALOR_MAXIMO_HIST / LARGURA_FAIXA) + 1

PASTA_GRAFICOS = os.path.join(PASTA_SAIDA, "graficos")
os.makedirs(PASTA_GRAFICOS, exist_ok=True)
_contador_graficos = 0


# Confere se o arquivo foi localizado
print("Arquivo encontrado:", os.path.exists(CAMINHO_INSS))


# Posições das colunas usadas caso o cabeçalho não seja identificado
SEPARADOR_DADOS = ";"
POSICOES_PADRAO = {"sexo": 1, "clientela": 2, "valor": 9, "especie": 13}


# Abre os primeiros bytes do CSV, inclusive quando ele está compactado
def abrir_bytes(caminho, quantidade):
    if str(caminho).lower().endswith(".zip"):
        with zipfile.ZipFile(caminho) as z:
            nome = [n for n in z.namelist() if n.lower().endswith(".csv")][0]
            with z.open(nome) as f:
                return f.read(quantidade)
    with open(caminho, "rb") as f:
        return f.read(quantidade)


# Identifica a codificação do arquivo para evitar problemas na leitura
def detectar_codificacao(caminho):
    bruto = abrir_bytes(caminho, 5_000_000)[:-4]
    try:
        bruto.decode("utf-8-sig")
        return "utf-8-sig"
    except UnicodeDecodeError:
        return "latin-1"


CODIFICACAO = detectar_codificacao(CAMINHO_INSS)

# Lê o cabeçalho e identifica os nomes das colunas
primeira = abrir_bytes(CAMINHO_INSS, 20_000).decode(CODIFICACAO, errors="replace").splitlines()[0].lstrip("\ufeff")
sep_cab = "," if primeira.count(",") >= primeira.count(";") else ";"
NOMES = [n.strip().strip('"').strip().lower() for n in primeira.split(sep_cab)]
N_CAMPOS = len(NOMES)

print("Codificação:", CODIFICACAO)
print(f"Cabeçalho com {N_CAMPOS} colunas:", NOMES)


# Padroniza os nomes das colunas para facilitar a identificação
def normalizar(txt):
    txt = unicodedata.normalize("NFKD", str(txt)).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "_", txt.lower()).strip("_")


NORM = [normalizar(n) for n in NOMES]


# Procura uma coluna a partir de seu nome ou de parte dele
def posicao(*padroes, exato=False, ultima=False):
    achados = []
    for i, n in enumerate(NORM):
        for p in padroes:
            if (n == p) if exato else (p in n):
                achados.append(i)
                break
    if not achados:
        return None
    return achados[-1] if ultima else achados[0]


# Relaciona cada informação à sua respectiva coluna
POS = {
    "valor": posicao("credito", exato=True) or posicao("valor_cred", "credito"),
    "sexo": posicao("sexo"),
    "clientela": posicao("clientela"),
    "especie": posicao("especie", exato=True, ultima=True),
    "uf": posicao("uf", exato=True) or posicao("unidade_da_federacao"),
    "nascimento": posicao("nasc"),
    "concessao": posicao("dt_conc", "data_conc", "concessao"),
}

# Usa as posições conhecidas como apoio, se necessário
if N_CAMPOS == 14:
    for k, v in POSICOES_PADRAO.items():
        if POS[k] is None:
            POS[k] = v

POS.update(MAPA_MANUAL)

# Cria nomes internos para trabalhar com as colunas selecionadas
NOMES_INTERNOS = [f"c{i}" for i in range(N_CAMPOS)]
MAPA = {k: (NOMES_INTERNOS[v] if v is not None else None) for k, v in POS.items()}

# Mostra quais colunas foram identificadas
display(pd.DataFrame({
    "campo usado": list(POS.keys()),
    "posição": list(POS.values()),
    "coluna no cabeçalho": [NOMES[v] if v is not None else "(não encontrada)" for v in POS.values()],
}))

if MAPA["valor"] is None:
    raise RuntimeError("A coluna de valor não foi encontrada. Preencha MAPA_MANUAL, por exemplo {'valor': 9}.")

DIMS = [d for d in ("sexo", "clientela", "especie", "uf") if MAPA[d]]
print("Dimensões de análise:", DIMS)


# Configura a leitura dos dados em blocos para reduzir o uso de memória
def abrir_leitor(**extra):
    return pd.read_csv(
        CAMINHO_INSS, sep=SEPARADOR_DADOS, header=None, skiprows=1, names=NOMES_INTERNOS,
        usecols=[c for c in MAPA.values() if c], dtype=str, encoding=CODIFICACAO,
        encoding_errors="replace", on_bad_lines="skip", index_col=False, **extra)


# Faz uma primeira leitura para conferir se os dados estão sendo carregados corretamente
AMOSTRA_INICIAL = abrir_leitor(nrows=2000)
display(AMOSTRA_INICIAL.rename(columns={MAPA[k]: k for k in MAPA if MAPA[k]}).head())


# Padronização das categorias de sexo
MAPA_SEXO = {"M": "Masculino", "MASCULINO": "Masculino", "F": "Feminino", "FEMININO": "Feminino"}

# Verifica se os valores estão no formato brasileiro
VALOR_BR = AMOSTRA_INICIAL[MAPA["valor"]].astype(str).str.contains(",", regex=False).any()
print("Valor em formato brasileiro (vírgula decimal):", VALOR_BR)


# Converte os valores de crédito para formato numérico
def converter_valor(serie):
    if pd.api.types.is_numeric_dtype(serie):
        return pd.to_numeric(serie, errors="coerce")
    t = serie.astype(str).str.strip()
    if VALOR_BR:
        t = t.str.replace(".", "", regex=False).str.replace(",", ".", regex=False)
    return pd.to_numeric(t, errors="coerce")


# Remove espaços desnecessários dos textos
def texto_limpo(serie):
    t = serie.fillna("").astype(str).str.strip().str.replace(r"\s+", " ", regex=True)
    return t


# Padroniza os textos e identifica os campos vazios
def padronizar_texto(serie, titulo=False):
    t = texto_limpo(serie)
    ausentes = int((t == "").sum())
    t = t.replace("", "Não informado")
    if titulo:
        t = t.str.title()
    return t, ausentes


# Padroniza as categorias de sexo
def padronizar_sexo(serie):
    t = texto_limpo(serie)
    ausentes = int((t == "").sum())
    mapeado = t.str.upper().map(MAPA_SEXO)
    saida = mapeado.fillna(t).replace("", "Não informado")
    return saida, ausentes


# Organiza cada bloco e aplica os tratamentos necessários
def montar_bloco(bloco, qualidade):
    t = pd.DataFrame(index=bloco.index)
    t["valor"] = converter_valor(bloco[MAPA["valor"]])
    if "sexo" in DIMS:
        t["sexo"], a = padronizar_sexo(bloco[MAPA["sexo"]]); qualidade["ausente_sexo"] += a
    if "clientela" in DIMS:
        t["clientela"], a = padronizar_texto(bloco[MAPA["clientela"]], titulo=True); qualidade["ausente_clientela"] += a
    if "especie" in DIMS:
        t["especie"], a = padronizar_texto(bloco[MAPA["especie"]]); qualidade["ausente_especie"] += a
    if "uf" in DIMS:
        t["uf"], a = padronizar_texto(bloco[MAPA["uf"]]); qualidade["ausente_uf"] += a
        t["uf"] = t["uf"].str.upper()
    return t


# Junta os resultados parciais de cada bloco
def combinar(a, b):
    if a is None:
        return b
    idx = a.index.union(b.index)
    a2, b2 = a.reindex(idx), b.reindex(idx)
    r = pd.DataFrame(index=idx)
    for c in ("n", "soma", "soma_q", "ate_1sm"):
        r[c] = a2[c].fillna(0) + b2[c].fillna(0)
    r["minimo"] = np.fmin(a2["minimo"], b2["minimo"])
    r["maximo"] = np.fmax(a2["maximo"], b2["maximo"])
    return r


# Calcula os principais indicadores para cada grupo
def resumir(v, d):
    g = v.groupby(d)
    base = pd.DataFrame({
        "n": g.size(),
        "soma": g["valor"].sum(),
        "soma_q": g["valor2"].sum(),
        "minimo": g["valor"].min(),
        "maximo": g["valor"].max(),
        "ate_1sm": g["ate_1sm"].sum(),
    })
    hist = v.groupby([d, "faixa"]).size().unstack(fill_value=0)
    return base, hist


# Prepara as estruturas que vão guardar os resultados
DIMENSOES_RESUMO = ["todos"] + DIMS
ESTADO = {d: {"base": None, "hist": None} for d in DIMENSOES_RESUMO}

# Registra informações para avaliar a qualidade dos dados
QUALIDADE = {
    "linhas_lidas": 0, "valor_ausente_ou_invalido": 0, "valor_zero_ou_negativo": 0,
    "linhas_validas": 0, "linhas_repetidas_nas_colunas_usadas": 0,
    "ausente_sexo": 0, "ausente_clientela": 0, "ausente_especie": 0, "ausente_uf": 0,
}
partes_amostra = []

# Verifica se a quantidade de linhas já foi registrada anteriormente
LINHAS_FISICAS = None
arquivo_volume = Path("resultados") / "volume_inss.txt"
if arquivo_volume.exists():
    for linha in arquivo_volume.read_text(encoding="utf-8").splitlines():
        if linha.startswith("Registros (sem o cabeçalho):"):
            LINHAS_FISICAS = int(re.sub(r"\D", "", linha.split(":")[1]))
            print(f"Linhas de dados lidas do volume_inss.txt: {LINHAS_FISICAS:,}")

# Se necessário, conta as linhas diretamente no arquivo
if LINHAS_FISICAS is None and CONTAR_LINHAS_FISICAS and not str(CAMINHO_INSS).lower().endswith(".zip"):
    print("Contando as linhas do arquivo (como no volume_inss.py)...")
    quebras, ultimo = 0, b"\n"
    with open(CAMINHO_INSS, "rb") as f:
        while True:
            pedaco = f.read(16 * 1024 * 1024)
            if not pedaco:
                break
            quebras += pedaco.count(b"\n")
            ultimo = pedaco[-1:]
    LINHAS_FISICAS = quebras + (0 if ultimo == b"\n" else 1) - 1
    print(f"Linhas de dados no arquivo: {LINHAS_FISICAS:,}")

# Inicia a leitura e o processamento da base completa
inicio = time.time()
leitor = abrir_leitor(chunksize=TAMANHO_BLOCO)

for i, bloco in enumerate(leitor):
    QUALIDADE["linhas_lidas"] += len(bloco)
    QUALIDADE["linhas_repetidas_nas_colunas_usadas"] += int(bloco.duplicated().sum())

    # Aplica os tratamentos e separa os créditos válidos
    t = montar_bloco(bloco, QUALIDADE)
    QUALIDADE["valor_ausente_ou_invalido"] += int(t["valor"].isna().sum())
    QUALIDADE["valor_zero_ou_negativo"] += int((t["valor"] <= 0).sum())

    v = t[t["valor"] > 0].copy()
    QUALIDADE["linhas_validas"] += len(v)
    if v.empty:
        continue

    # Cria variáveis que serão usadas nos cálculos
    v["valor2"] = v["valor"] ** 2
    v["ate_1sm"] = (v["valor"] <= SALARIO_MINIMO + 0.005).astype(int)
    v["faixa"] = np.minimum((v["valor"] // LARGURA_FAIXA).astype(int), N_FAIXAS - 1)
    v["todos"] = "Todos"

    # Calcula os resultados gerais e por dimensão
    for d in DIMENSOES_RESUMO:
        b, h = resumir(v, d)
        ESTADO[d]["base"] = combinar(ESTADO[d]["base"], b)
        ESTADO[d]["hist"] = h if ESTADO[d]["hist"] is None else ESTADO[d]["hist"].add(h, fill_value=0)

    # Seleciona uma pequena amostra para os gráficos e correlações
    s = v.sample(frac=FRACAO_AMOSTRA, random_state=SEMENTE + i)
    s = s[["valor"] + DIMS].copy()
    if MAPA["nascimento"]:
        s["nascimento"] = pd.to_datetime(bloco.loc[s.index, MAPA["nascimento"]], dayfirst=True, errors="coerce")
    if MAPA["concessao"]:
        s["concessao"] = pd.to_datetime(bloco.loc[s.index, MAPA["concessao"]], dayfirst=True, errors="coerce")
    partes_amostra.append(s)

    if (i + 1) % 10 == 0:
        print(f"bloco {i + 1}: {QUALIDADE['linhas_lidas']:,} linhas lidas, {time.time() - inicio:,.0f} s")

# Junta as partes da amostra e apresenta o tempo de processamento
AMOSTRA = pd.concat(partes_amostra, ignore_index=True)
print(f"Leitura concluída: {QUALIDADE['linhas_lidas']:,} linhas em {time.time() - inicio:,.0f} s.")
print(f"Amostra aleatória: {len(AMOSTRA):,} linhas (semente {SEMENTE}).")

if LINHAS_FISICAS is not None:
    QUALIDADE["linhas_puladas_pelo_leitor"] = LINHAS_FISICAS - QUALIDADE["linhas_lidas"]
    print(f"Diferença entre as linhas do arquivo e as linhas lidas: {QUALIDADE['linhas_puladas_pelo_leitor']:,}")


# Organiza os dados usados na verificação da qualidade
reg = pd.Series(QUALIDADE, name="quantidade").to_frame()
reg["percentual_das_linhas_lidas"] = reg["quantidade"] / QUALIDADE["linhas_lidas"] * 100
display(reg)

# Confere se os registros válidos e descartados correspondem ao total lido
descartadas = QUALIDADE["valor_ausente_ou_invalido"] + (QUALIDADE["valor_zero_ou_negativo"])
assert QUALIDADE["linhas_lidas"] == QUALIDADE["linhas_validas"] + descartadas, "As linhas não fecham."

# Confere se os totais das dimensões estão consistentes
for d in DIMENSOES_RESUMO:
    assert int(ESTADO[d]["base"]["n"].sum()) == QUALIDADE["linhas_validas"], f"Dimensão {d} não fecha."
    assert abs(ESTADO[d]["base"]["soma"].sum() - ESTADO["todos"]["base"]["soma"].sum()) < 1.0, f"Soma de {d} não fecha."

N_TOTAL = int(ESTADO["todos"]["base"]["n"].iloc[0])
SOMA_TOTAL = float(ESTADO["todos"]["base"]["soma"].iloc[0])
print("Testes de consistência aprovados.")
print(f"Benefícios válidos: {N_TOTAL:,} | valor total creditado: R$ {SOMA_TOTAL:,.2f}")


# Estima os quantis a partir das faixas de valores
def quantil_hist(contagens, q):
    c = contagens.sort_index()
    acumulado = c.cumsum().values
    alvo = q * acumulado[-1]
    pos = int(np.searchsorted(acumulado, alvo))
    antes = acumulado[pos - 1] if pos > 0 else 0
    dentro = c.values[pos]
    fracao = (alvo - antes) / dentro if dentro > 0 else 0
    return (c.index[pos] + fracao) * LARGURA_FAIXA


# Calcula os indicadores gerais e de cada grupo
def construir_indicadores(d):
    t = ESTADO[d]["base"].copy()
    h = ESTADO[d]["hist"]
    n = t["n"].where(t["n"] > 0)
    t["pct_beneficios"] = t["n"] / N_TOTAL * 100
    t["valor_total"] = t["soma"]
    t["pct_valor"] = t["soma"] / SOMA_TOTAL * 100
    t["media"] = t["soma"] / n
    variancia = (t["soma_q"] - t["soma"] ** 2 / n) / (t["n"] - 1).where(t["n"] > 1)
    t["desvio"] = np.sqrt(variancia.clip(lower=0))
    t["cv"] = t["desvio"] / t["media"].where(t["media"] > 0)
    t["p25"] = [quantil_hist(h.loc[g], 0.25) for g in t.index]
    t["mediana"] = [quantil_hist(h.loc[g], 0.50) for g in t.index]
    t["p75"] = [quantil_hist(h.loc[g], 0.75) for g in t.index]
    t["media_sobre_mediana"] = t["media"] / t["mediana"].where(t["mediana"] > 0)
    t["media_em_sm"] = t["media"] / SALARIO_MINIMO
    t["pct_ate_1sm"] = t["ate_1sm"] / n * 100
    colunas = ["n", "pct_beneficios", "valor_total", "pct_valor", "media", "mediana", "p25", "p75",
               "desvio", "cv", "media_sobre_mediana", "media_em_sm", "pct_ate_1sm", "minimo", "maximo"]
    return t[colunas].sort_values("n", ascending=False)


# Nomes mais claros para apresentar os indicadores
ROTULOS = {
    "n": "benefícios", "pct_beneficios": "% dos benefícios", "valor_total": "valor total (R$)",
    "pct_valor": "% do valor", "media": "média (R$)", "mediana": "mediana (R$)", "p25": "1º quartil (R$)",
    "p75": "3º quartil (R$)", "desvio": "desvio-padrão (R$)", "cv": "coef. de variação",
    "media_sobre_mediana": "média/mediana", "media_em_sm": "média em SM", "pct_ate_1sm": "% até 1 SM",
    "minimo": "mínimo (R$)", "maximo": "máximo (R$)",
}

# Guarda as tabelas de indicadores para cada dimensão
TAB = {d: construir_indicadores(d) for d in DIMENSOES_RESUMO}


# Exibe a tabela de acordo com a dimensão escolhida
def mostrar(d, limite=None):
    t = TAB[d].rename(columns=ROTULOS)
    t["benefícios"] = t["benefícios"].astype(int)
    display(t.head(limite) if limite else t)


# Apresenta os resultados gerais e as comparações entre grupos
mostrar("todos")

if "sexo" in DIMS:
    mostrar("sexo")
else:
    print("Coluna de sexo não encontrada.")

if "clientela" in DIMS:
    mostrar("clientela")
else:
    print("Coluna de clientela não encontrada.")

if "especie" in DIMS:
    print(f"Número de espécies na base: {len(TAB['especie'])}")
    mostrar("especie", limite=15)
else:
    print("Coluna de espécie não encontrada.")

if "uf" in DIMS:
    mostrar("uf")
else:
    print("Coluna de unidade da Federação não encontrada.")

# Salva e exibe os gráficos
def fechar_grafico():
    global _contador_graficos
    _contador_graficos += 1

    fig = plt.gcf()
    caminho = os.path.join(
        PASTA_GRAFICOS,
        f"grafico_{_contador_graficos:02d}.png"
    )

    fig.savefig(caminho, dpi=150, bbox_inches="tight")
    plt.show()
    plt.close(fig)

# Define cores para facilitar a leitura dos gráficos
COR_SEXO = {"Masculino": "#4C72B0", "Feminino": "#E58AA6"}
COR_CLIENTELA = {"Urbana": "#4C72B0", "Rural": "#E08A2B"}
CINZA = "#8c8c8c"


# Função para comparar as médias entre os grupos
def barras_media(ax, tabela, cores, titulo):
    t = tabela[tabela["n"] >= LIMITE_GRUPO]
    ax.bar(t.index, t["media"], color=[cores.get(g, CINZA) for g in t.index])
    for x, (g, linha) in enumerate(t.iterrows()):
        ax.text(x, linha["media"], f"R$ {linha['media']:,.0f}", ha="center", va="bottom", fontsize=9)
    ax.axhline(SALARIO_MINIMO, color="black", linestyle="--", linewidth=1)
    ax.text(len(t) - 0.5, SALARIO_MINIMO, " 1 SM", va="bottom", ha="right", fontsize=8)
    ax.set_title(titulo)
    ax.set_ylabel("Valor médio do crédito (R$)")


# Compara as médias por sexo e tipo de clientela
if "sexo" in DIMS and "clientela" in DIMS:
    fig, eixos = plt.subplots(1, 2, figsize=(10, 4), sharey=True)
    barras_media(eixos[0], TAB["sexo"], COR_SEXO, "Por sexo")
    barras_media(eixos[1], TAB["clientela"], COR_CLIENTELA, "Por clientela")
    fig.suptitle("Valor médio do crédito, jul/2026")
    fig.tight_layout()
    fechar_grafico()

# Compara a participação na quantidade de benefícios e no valor pago
for d, cores in (("sexo", COR_SEXO), ("clientela", COR_CLIENTELA)):
    if d in DIMS:
        t = TAB[d][TAB[d]["n"] >= LIMITE_GRUPO]
        pos = np.arange(len(t))
        fig, ax = plt.subplots(figsize=(6, 3.8))
        ax.bar(pos - 0.2, t["pct_beneficios"], width=0.4, label="% dos benefícios", color="#4C72B0")
        ax.bar(pos + 0.2, t["pct_valor"], width=0.4, label="% do valor pago", color="#E08A2B")
        ax.set_xticks(pos)
        ax.set_xticklabels(t.index)
        ax.set_ylabel("%")
        ax.set_title(f"Participação na quantidade e no valor, por {d}")
        ax.legend()
        fig.tight_layout()
        fechar_grafico()

# Mostra as espécies com maior quantidade de benefícios
if "especie" in DIMS:
    t = TAB["especie"].head(10).iloc[::-1]
    nomes = [e if len(e) <= 45 else e[:42] + "..." for e in t.index]
    pos = np.arange(len(t))
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.barh(pos + 0.2, t["media"], height=0.4, label="média", color="#4C72B0")
    ax.barh(pos - 0.2, t["mediana"], height=0.4, label="mediana", color="#E08A2B")
    ax.axvline(SALARIO_MINIMO, color="black", linestyle="--", linewidth=1)
    ax.set_yticks(pos)
    ax.set_yticklabels(nomes, fontsize=8)
    ax.set_xlabel("Crédito (R$)")
    ax.set_title("As 10 espécies com mais benefícios: média e mediana")
    ax.legend()
    fig.tight_layout()
    fechar_grafico()

# Apresenta a distribuição dos valores de crédito
h = ESTADO["todos"]["hist"].loc["Todos"].sort_index()
limites = h.index.values * LARGURA_FAIXA
agrup = (limites // 100).astype(int)
dist = h.groupby(agrup).sum()
fig, ax = plt.subplots(figsize=(9, 4))
ax.bar(dist.index * 100, dist.values, width=95, color="#4C72B0")
ax.axvline(SALARIO_MINIMO, color="black", linestyle="--", linewidth=1)
ax.set_yscale("log")
ax.set_xlabel("Valor do crédito (R$), faixas de R$ 100")
ax.set_ylabel("Número de benefícios (escala log)")
ax.set_title("Distribuição dos créditos, toda a base")
fig.tight_layout()
fechar_grafico()

# Utiliza a amostra para observar a distribuição dos valores por grupo
for d, cores in (("sexo", COR_SEXO), ("clientela", COR_CLIENTELA)):
    if d in DIMS:
        grupos = [g for g in TAB[d].index if TAB[d].loc[g, "n"] >= LIMITE_GRUPO]
        dados = [AMOSTRA.loc[AMOSTRA[d] == g, "valor"] for g in grupos]
        fig, ax = plt.subplots(figsize=(6, 4))
        bp = ax.boxplot(dados, patch_artist=True, showfliers=False)
        for caixa, g in zip(bp["boxes"], grupos):
            caixa.set_facecolor(cores.get(g, CINZA))
        ax.set_xticklabels(grupos)
        ax.axhline(SALARIO_MINIMO, color="black", linestyle="--", linewidth=1)
        ax.set_ylabel("Crédito (R$)")
        ax.set_title(f"Distribuição dos créditos por {d} (amostra aleatória)")
        fig.tight_layout()
        fechar_grafico()

# Compara o valor médio dos benefícios entre as unidades da Federação
if "uf" in DIMS:
    t = TAB["uf"][TAB["uf"]["n"] >= LIMITE_GRUPO].sort_values("media")
    fig, ax = plt.subplots(figsize=(7, 7))
    ax.barh(t.index, t["media"], color="#4C72B0")
    ax.axvline(SALARIO_MINIMO, color="black", linestyle="--", linewidth=1)
    ax.set_xlabel("Valor médio do crédito (R$)")
    ax.set_title("Valor médio do crédito por unidade da Federação")
    fig.tight_layout()
    fechar_grafico()


# Calcula idades e tempo desde a concessão, quando essas datas estão disponíveis
num = AMOSTRA[["valor"]].copy()
if "nascimento" in AMOSTRA:
    num["idade_anos"] = (DATA_REFERENCIA - AMOSTRA["nascimento"]).dt.days / 365.25
if "concessao" in AMOSTRA:
    num["anos_desde_concessao"] = (DATA_REFERENCIA - AMOSTRA["concessao"]).dt.days / 365.25

# Trata possíveis datas inconsistentes
if "idade_anos" in num:
    invalidas = int(((num["idade_anos"] < 0) | (num["idade_anos"] > 120)).sum())
    num.loc[(num["idade_anos"] < 0) | (num["idade_anos"] > 120), "idade_anos"] = np.nan
    print("Idades fora de 0 a 120 anos na amostra (ignoradas):", invalidas)

if "anos_desde_concessao" in num:
    invalidas = int((num["anos_desde_concessao"] < 0).sum())
    num.loc[num["anos_desde_concessao"] < 0, "anos_desde_concessao"] = np.nan
    print("Concessões posteriores à referência na amostra (ignoradas):", invalidas)

# Calcula a correlação entre o valor do crédito e as variáveis disponíveis
if num.shape[1] > 1:
    CORR = num.corr(method="spearman")["valor"].drop("valor")
    display(CORR.to_frame("correlação de Spearman com o valor do crédito"))
else:
    CORR = pd.Series(dtype=float)
    print("A base não tem colunas de data para esta análise.")


# Busca os dados de inflação diretamente na API do Banco Central
def baixar_sgs(codigo, inicio="01/01/2023", fim="30/09/2026"):
    url = (f"https://api.bcb.gov.br/dados/serie/bcdata.sgs.{codigo}/dados"
           f"?formato=json&dataInicial={inicio}&dataFinal={fim}")
    r = requests.get(url, timeout=30)
    r.raise_for_status()
    d = pd.DataFrame(r.json())
    d["data"] = pd.to_datetime(d["data"], format="%d/%m/%Y")
    d["valor"] = d["valor"].astype(float)
    return d


# Lê os dados de inflação de um arquivo CSV, se necessário
def ler_ipca_csv(caminho):
    d = pd.read_csv(caminho, sep=";")
    d.columns = ["data", "valor"]
    d["data"] = pd.to_datetime(d["data"], format="%d/%m/%Y")
    d["valor"] = pd.to_numeric(d["valor"], errors="coerce")
    return d


# Calcula a inflação acumulada no período selecionado
def acumulado(d, de, ate):
    janela = d[(d["data"] >= de) & (d["data"] <= ate)]
    return janela, (np.prod(1 + janela["valor"] / 100) - 1) * 100


# Busca as séries do IPCA e do INPC
SERIES = {}
for nome, codigo in (("IPCA", 433), ("INPC", 188)):
    try:
        SERIES[nome] = (baixar_sgs(codigo), "API do Banco Central")
    except Exception as erro:
        if nome == "IPCA" and os.path.exists(CAMINHO_IPCA):
            SERIES[nome] = (ler_ipca_csv(CAMINHO_IPCA), "arquivo ipca_bcb.csv")
        else:
            print(f"{nome}: série indisponível ({type(erro).__name__}). O restante do notebook funciona sem ela.")

# Calcula os índices acumulados nos 12 meses anteriores à competência analisada
INFLACAO = {}
for nome, (serie, origem) in SERIES.items():
    janela, acum = acumulado(serie, "2025-08-01", "2026-07-31")
    INFLACAO[nome] = {"meses": len(janela), "acumulada": acum}
    print(f"{nome} ({origem}): {len(janela)} meses, acumulado de ago/2025 a jul/2026 = {acum:.2f}%")
    if len(janela) != 12:
        print(f"  Atenção: esperados 12 meses e vieram {len(janela)}. Confira a série.")

# Organiza os rótulos dos meses para o gráfico de inflação
MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]

if "IPCA" in SERIES:
    s_ipca = SERIES["IPCA"][0]
    rotulos = [f"{MESES[d.month - 1]}/{d.year}" for d in s_ipca["data"]]
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.plot(range(len(s_ipca)), s_ipca["valor"], marker="o", markersize=4, color="#4C72B0")
    ax.axhline(0, color="black", linewidth=0.8)
    pos_jul = [i for i, d in enumerate(s_ipca["data"]) if d == pd.Timestamp("2026-07-01")]
    if pos_jul:
        ax.axvline(pos_jul[0], color="#E08A2B", linestyle="--", linewidth=1)
        ax.text(pos_jul[0], ax.get_ylim()[1], " competência do INSS", va="top", fontsize=8, color="#E08A2B")
    passo = max(1, len(s_ipca) // 12)
    ax.set_xticks(range(0, len(s_ipca), passo))
    ax.set_xticklabels(rotulos[::passo], rotation=45, ha="right", fontsize=8)
    ax.set_ylabel("Variação mensal (%)")
    ax.set_title("IPCA mensal")
    fig.tight_layout()
    fechar_grafico()

# Compara o reajuste do salário mínimo entre 2025 e 2026
print("Reajuste do salário mínimo de 2025 para 2026:", f"{(1621 / 1518 - 1) * 100:.2f}%")


# Funções para formatar os resultados no padrão brasileiro
def brl(x):
    return "R$ " + f"{x:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def pct(x, casas=1):
    return f"{x:.{casas}f}".replace(".", ",") + "%"


def inteiro(x):
    return f"{int(x):,}".replace(",", ".")


def dec(x, casas=2):
    return f"{x:.{casas}f}".replace(".", ",")


# Identifica categorias sem informação suficiente
SEM_INFO = {"IGNORADO", "NAO INFORMADO"}


def e_sem_info(nome):
    return str(nome).upper().replace("Ã", "A") in SEM_INFO


# Cria um texto com os principais resultados de cada dimensão
def interpretar(d, nome):
    t = TAB[d]
    if len(t) < 2:
        return ""
    grande = t[(t["n"] >= LIMITE_GRUPO) & np.array([not e_sem_info(g) for g in t.index])]
    maior_n = t["n"].idxmax()
    top = grande["media"].idxmax()
    base = grande["media"].idxmin()
    dif = (grande.loc[top, "media"] / grande.loc[base, "media"] - 1) * 100
    texto = (
        f"Por {nome}, o grupo com mais benefícios é {maior_n}, com {inteiro(t.loc[maior_n, 'n'])} registros "
        f"({pct(t.loc[maior_n, 'pct_beneficios'])} do total) e {pct(t.loc[maior_n, 'pct_valor'])} do valor pago. "
        f"O maior valor médio é o de {top} ({brl(grande.loc[top, 'media'])}, mediana de {brl(grande.loc[top, 'mediana'])}) "
        f"e o menor é o de {base} ({brl(grande.loc[base, 'media'])}, mediana de {brl(grande.loc[base, 'mediana'])}), "
        f"uma diferença de {pct(dif)} na média. "
        f"A parcela de benefícios até um salário mínimo vai de {pct(grande['pct_ate_1sm'].min())} "
        f"({grande['pct_ate_1sm'].idxmin()}) a {pct(grande['pct_ate_1sm'].max())} ({grande['pct_ate_1sm'].idxmax()}). "
        f"O coeficiente de variação é maior em {grande['cv'].idxmax()} ({dec(grande['cv'].max())}) "
        f"e menor em {grande['cv'].idxmin()} ({dec(grande['cv'].min())})."
    )
    return texto


# Monta o resumo geral dos resultados
g = TAB["todos"].iloc[0]
TEXTO_GERAL = (
    f"Em julho de 2026 há {inteiro(g['n'])} benefícios com crédito válido, que somam {brl(g['valor_total'])}. "
    f"A média é de {brl(g['media'])} ({dec(g['media_em_sm'])} salário mínimo) e a mediana é de {brl(g['mediana'])}. "
    f"A razão média/mediana é {dec(g['media_sobre_mediana'])}, e {pct(g['pct_ate_1sm'])} dos benefícios estão no piso de "
    f"{brl(SALARIO_MINIMO)} ou abaixo dele. O desvio-padrão é de {brl(g['desvio'])}."
)

# Guarda os textos de interpretação de cada dimensão
TEXTOS = {"geral": TEXTO_GERAL}
for d, nome in (("sexo", "sexo"), ("clientela", "clientela"), ("especie", "espécie do benefício"), ("uf", "unidade da Federação")):
    if d in DIMS:
        TEXTOS[d] = interpretar(d, nome)

# Exibe as interpretações no notebook
for texto in TEXTOS.values():
    display(Markdown(texto))

if len(CORR):
    partes = [f"{k.replace('_', ' ')}: {dec(v)}" for k, v in CORR.items()]
    display(Markdown("Correlação de Spearman com o valor do crédito (amostra): " + "; ".join(partes) + "."))


# Salva as tabelas e a amostra em arquivos CSV
def salvar(df, nome):
    caminho = os.path.join(PASTA_SAIDA, nome)
    df.to_csv(caminho, sep=";", decimal=",", encoding="utf-8-sig", index_label="grupo" if df.index.name is None else None)
    print("gravado:", caminho)


# Exporta os indicadores de cada dimensão
for d in DIMENSOES_RESUMO:
    nome = "geral" if d == "todos" else d
    salvar(TAB[d].rename(columns=ROTULOS), f"indicadores_{nome}.csv")

# Salva a amostra aleatória utilizada nos gráficos e correlações
amostra_saida = AMOSTRA.copy()
amostra_saida.to_csv(os.path.join(PASTA_SAIDA, "amostra_aleatoria.csv"), sep=";", decimal=",",
                     encoding="utf-8-sig", index=False)
print("gravado:", os.path.join(PASTA_SAIDA, "amostra_aleatoria.csv"))

# Salva o registro de qualidade dos dados
salvar(reg, "registro_qualidade.csv")


# Reúne as principais conclusões em um único texto
partes = [
    "Resposta à pergunta norteadora. " + TEXTO_GERAL,
]
for d in ("sexo", "clientela", "especie"):
    if d in TEXTOS:
        partes.append(TEXTOS[d])
if "uf" in TEXTOS:
    partes.append(TEXTOS["uf"])

# Acrescenta a comparação com os índices de inflação, quando disponíveis
if "IPCA" in INFLACAO and "INPC" in INFLACAO:
    partes.append(
        f"Como referência de preços, o IPCA acumulou {pct(INFLACAO['IPCA']['acumulada'], 2)} e o INPC, "
        f"{pct(INFLACAO['INPC']['acumulada'], 2)} nos 12 meses até julho de 2026. O salário mínimo subiu 6,79% em janeiro de 2026."
    )

# Apresenta a conclusão reunida
display(Markdown("\n\n".join(partes)))
