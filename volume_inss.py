from datetime import datetime
from pathlib import Path

# Registra o volume dos dados do INSS: tamanho do ZIP, tamanho do CSV,
# data do download (data de modificação do ZIP) e número de registros.
# Rode este script na pasta do projeto. A contagem pode levar alguns minutos.

pasta = Path("dados_originais")
pasta_saida = Path("resultados")
pasta_saida.mkdir(exist_ok=True)

csvs = sorted(set(pasta.glob("*.CSV")) | set(pasta.glob("*.csv")))
zips = sorted(set(pasta.glob("*.zip")) | set(pasta.glob("*.ZIP")))

if not csvs:
    raise FileNotFoundError("Não encontrei o CSV na pasta dados_originais.")
arquivo_csv = csvs[0]


def numero_br(valor, casas=0):
    texto = f"{valor:,.{casas}f}"
    return texto.replace(",", "X").replace(".", ",").replace("X", ".")


def tamanho_legivel(bytes_):
    if bytes_ >= 1024 ** 3:
        return f"{numero_br(bytes_ / 1024 ** 3, 1)} GB"
    return f"{numero_br(bytes_ / 1024 ** 2, 1)} MB"


linhas_resumo = []
macros = []

# Tamanho do CSV
tam_csv = tamanho_legivel(arquivo_csv.stat().st_size)
linhas_resumo.append(f"CSV: {arquivo_csv.name}")
linhas_resumo.append(f"Tamanho do CSV: {tam_csv}")
macros.append(f"\\renewcommand{{\\tamanhoCsv}}{{{tam_csv}}}")

# ZIP: tamanho e data
if zips:
    arquivo_zip = zips[0]
    info = arquivo_zip.stat()
    tam_zip = tamanho_legivel(info.st_size)
    data_zip = datetime.fromtimestamp(info.st_mtime).strftime("%d/%m/%Y")
    linhas_resumo.append(f"ZIP: {arquivo_zip.name}")
    linhas_resumo.append(f"Tamanho do ZIP: {tam_zip}")
    linhas_resumo.append(f"Data de modificação do ZIP (data do download): {data_zip}")
    macros.append(f"\\renewcommand{{\\tamanhoZip}}{{{tam_zip}}}")
    macros.append(f"\\renewcommand{{\\dataZip}}{{{data_zip}}}")
else:
    linhas_resumo.append("ZIP não encontrado em dados_originais (talvez tenha sido apagado).")

# Contagem de registros (lê o arquivo em pedaços grandes, sem carregar tudo)
print("Contando os registros. Isso pode levar alguns minutos...", flush=True)
quebras = 0
ultimo_byte = b"\n"
with open(arquivo_csv, "rb") as f:
    while True:
        pedaco = f.read(16 * 1024 * 1024)
        if not pedaco:
            break
        quebras += pedaco.count(b"\n")
        ultimo_byte = pedaco[-1:]

linhas_totais = quebras + (0 if ultimo_byte == b"\n" else 1)
registros = max(linhas_totais - 1, 0)  # tira a linha do cabeçalho
linhas_resumo.append(f"Registros (sem o cabeçalho): {numero_br(registros)}")
macros.append(f"\\renewcommand{{\\registrosInss}}{{{numero_br(registros)}}}")

with open(pasta_saida / "volume_inss.txt", "w", encoding="utf-8") as f:
    f.write("\n".join(linhas_resumo) + "\n")

with open(pasta_saida / "dados_volume.tex", "w", encoding="utf-8") as f:
    f.write("% Arquivo gerado por volume_inss.py. Não edite à mão.\n")
    f.write("\n".join(macros) + "\n")

print()
print("\n".join(linhas_resumo))
print()
print("Arquivos gerados: resultados/volume_inss.txt e resultados/dados_volume.tex")
