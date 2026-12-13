"""
analise_inss.py

Analisa os primeiros 100 registros válidos do CSV de benefícios emitidos do INSS.

Gera, na pasta "resultados":
  - indicadores_inss.csv  (mesmo formato de antes, agora com a mediana)
  - tabelas_inss.tex      (tabelas e contadores prontos para o relatório)

Execute a partir da pasta do projeto, que contém a pasta "dados_originais".
"""

import statistics
from collections import Counter
from pathlib import Path

PASTA_DADOS = Path("dados_originais")
PASTA_SAIDA = Path("resultados")
LIMITE = 100
CAMPOS_ESPERADOS = 14

# Posições usadas se o cabeçalho não puder ser lido
IDX_SEXO, IDX_CLIENTELA, IDX_CREDITO, IDX_ESPECIE_DESC = 1, 2, 9, 13


def localizar_csv():
    candidatos = [p for p in PASTA_DADOS.rglob("*")
                  if p.is_file() and p.suffix.lower() == ".csv"]
    if not candidatos:
        raise SystemExit("Nenhum CSV encontrado em 'dados_originais'.")
    for p in candidatos:
        if "EMITIDOS" in p.name.upper():
            return p
    return candidatos[0]


def limpar(campo):
    return campo.strip().strip('"').strip()


def indices_do_cabecalho(linha):
    """Descobre as colunas pelo cabeçalho (separado por vírgula)."""
    nomes = [limpar(c).lower() for c in linha.lstrip("\ufeff").split(",")]
    try:
        sexo = nomes.index("sexo")
        clientela = nomes.index("clientela")
        credito = nomes.index("credito")
        # há duas colunas "especie": código e descrição; usamos a última
        especie = len(nomes) - 1 - nomes[::-1].index("especie")
        if len(nomes) == CAMPOS_ESPERADOS:
            return sexo, clientela, credito, especie
    except ValueError:
        pass
    return IDX_SEXO, IDX_CLIENTELA, IDX_CREDITO, IDX_ESPECIE_DESC


def ler_linhas(caminho, codificacao):
    with open(caminho, "r", encoding=codificacao, newline="") as f:
        for linha in f:
            yield linha.rstrip("\r\n")


def converter_credito(texto):
    """Converte '1.757,40' em 1757.40. Devolve None se não for possível."""
    limpo = "".join(c for c in texto if c.isdigit() or c in ",.-")
    if not limpo:
        return None
    limpo = limpo.replace(".", "").replace(",", ".")
    try:
        return float(limpo)
    except ValueError:
        return None


def analisar(caminho, codificacao):
    sexo, clientela, especie = Counter(), Counter(), Counter()
    creditos = []
    validos = ignoradas = falhas_credito = 0

    linhas = ler_linhas(caminho, codificacao)
    cabecalho = next(linhas)
    i_sexo, i_cli, i_cred, i_esp = indices_do_cabecalho(cabecalho)

    for linha in linhas:
        if validos >= LIMITE:
            break
        if not linha.strip():
            continue
        campos = [limpar(c) for c in linha.split(";")]
        if len(campos) != CAMPOS_ESPERADOS:
            ignoradas += 1
            continue
        validos += 1
        sexo[campos[i_sexo]] += 1
        clientela[campos[i_cli]] += 1
        especie[campos[i_esp]] += 1
        valor = converter_credito(campos[i_cred])
        if valor is None:
            falhas_credito += 1
        else:
            creditos.append(valor)

    return sexo, clientela, especie, creditos, validos, ignoradas, falhas_credito


# ----------------------------------------------------------------------
# Formatação
# ----------------------------------------------------------------------
def brl(valor):
    """1757.4 -> '1.757,40'"""
    texto = f"{valor:,.2f}"
    return texto.replace(",", "_").replace(".", ",").replace("_", ".")


def pct(parte, total):
    return f"{100 * parte / total:.1f}".replace(".", ",")


def tex(texto):
    for a, b in (("\\", r"\textbackslash{}"), ("&", r"\&"), ("%", r"\%"),
                 ("_", r"\_"), ("#", r"\#"), ("$", r"\$")):
        texto = texto.replace(a, b)
    return texto


def tabela_frequencia(titulo, rotulo, contador, total, rotulo_tex, fonte="small",
                      maiusculas=False, largura=None):
    if largura:
        colunas = r">{\raggedright\arraybackslash}p{%s}rr" % largura
    else:
        colunas = "lrr"
    linhas = []
    for nome, qtd in contador.most_common():
        nome_fmt = tex(nome) if maiusculas else tex(nome.capitalize())
        linhas.append(f"{nome_fmt} & {qtd} & {pct(qtd, total)} \\\\")
    corpo = "\n".join(linhas)
    return (
        "\\begin{table}[H]\n\\centering\n\\" + fonte + "\n"
        "\\caption{" + titulo + "}\n"
        "\\label{" + rotulo_tex + "}\n"
        "\\begin{tabular}{" + colunas + "}\n\\toprule\n"
        "\\textbf{" + rotulo + "} & \\textbf{Registros} & \\textbf{\\%} \\\\\n\\midrule\n"
        + corpo + "\n\\midrule\n"
        "\\textbf{Total} & \\textbf{" + str(total) + "} & \\textbf{100,0} \\\\\n"
        "\\bottomrule\n\\end{tabular}\n\\end{table}"
    )


def gerar_tex(sexo, clientela, especie, creditos, validos, ignoradas, falhas):
    def renovar(nome, conteudo):
        return "\\renewcommand{\\" + nome + "}{%\n" + conteudo + "}\n"

    if creditos:
        med = brl(statistics.median(creditos))
        media = brl(statistics.mean(creditos))
        mn = brl(min(creditos))
        mx = brl(max(creditos))
    else:
        med = media = mn = mx = "--"

    tabela_credito = (
        "\\begin{table}[H]\n\\centering\n\\small\n"
        "\\caption{Estatísticas descritivas do valor do crédito (R\\$)}\n"
        "\\label{tab:credito}\n\\begin{tabular}{lr}\n\\toprule\n"
        "\\textbf{Medida} & \\textbf{Valor (R\\$)} \\\\\n\\midrule\n"
        f"Média & {media} \\\\\nMediana & {med} \\\\\n"
        f"Mínimo & {mn} \\\\\nMáximo & {mx} \\\\\n"
        "\\bottomrule\n\\end{tabular}\n\\end{table}"
    )

    partes = [
        "% Arquivo gerado por analise_inss.py. Não edite à mão.\n",
        "\\renewcommand{\\registrosAnalisados}{" + str(validos) + "}\n",
        "\\renewcommand{\\linhasIgnoradas}{" + str(ignoradas) + "}\n",
        "\\renewcommand{\\falhasCredito}{" + str(falhas) + "}\n",
        renovar("tabelaSexo", tabela_frequencia(
            "Distribuição dos registros por sexo", "Sexo", sexo, validos, "tab:sexo")),
        renovar("tabelaClientela", tabela_frequencia(
            "Distribuição dos registros por clientela", "Clientela", clientela,
            validos, "tab:clientela")),
        renovar("tabelaEspecies", tabela_frequencia(
            "Distribuição dos registros por espécie de benefício", "Espécie",
            especie, validos, "tab:especies", fonte="footnotesize",
            maiusculas=True, largura="9.5cm")),
        renovar("tabelaCredito", tabela_credito),
    ]
    return "".join(partes)


def gravar_csv(sexo, clientela, especie, creditos):
    linhas = ["Indicador;Categoria;Quantidade;Valor"]
    for nome, qtd in sorted(sexo.items()):
        linhas.append(f"Sexo;{nome};{qtd};")
    for nome, qtd in sorted(clientela.items()):
        linhas.append(f"Clientela;{nome};{qtd};")
    for nome, qtd in especie.most_common():
        linhas.append(f"Espécie;{nome};{qtd};")
    if creditos:
        linhas.append(f"Crédito;Média;;{round(statistics.mean(creditos), 2)}")
        linhas.append(f"Crédito;Mediana;;{round(statistics.median(creditos), 2)}")
        linhas.append(f"Crédito;Mínimo;;{round(min(creditos), 2)}")
        linhas.append(f"Crédito;Máximo;;{round(max(creditos), 2)}")
    caminho = PASTA_SAIDA / "indicadores_inss.csv"
    with open(caminho, "w", encoding="utf-8-sig", newline="") as f:
        f.write("\r\n".join(linhas) + "\r\n")


def main():
    caminho = localizar_csv()
    print(f"Arquivo: {caminho.name}")
    print(f"Lendo os primeiros {LIMITE} registros válidos...")

    try:
        resultado = analisar(caminho, "utf-8-sig")
    except UnicodeDecodeError:
        resultado = analisar(caminho, "latin-1")

    sexo, clientela, especie, creditos, validos, ignoradas, falhas = resultado

    PASTA_SAIDA.mkdir(exist_ok=True)
    gravar_csv(sexo, clientela, especie, creditos)
    with open(PASTA_SAIDA / "tabelas_inss.tex", "w", encoding="utf-8", newline="\n") as f:
        f.write(gerar_tex(*resultado))

    print(f"Registros analisados: {validos}")
    print(f"Linhas ignoradas (não tinham {CAMPOS_ESPERADOS} campos): {ignoradas}")
    print(f"Créditos que não viraram número: {falhas}")
    if creditos:
        print(f"Média dos créditos:    R$ {brl(statistics.mean(creditos))}")
        print(f"Mediana dos créditos:  R$ {brl(statistics.median(creditos))}")
        print(f"Mínimo dos créditos:   R$ {brl(min(creditos))}")
        print(f"Máximo dos créditos:   R$ {brl(max(creditos))}")
    print("Arquivos gerados: resultados/indicadores_inss.csv e resultados/tabelas_inss.tex")
    print("Análise concluída!")


if __name__ == "__main__":
    main()
