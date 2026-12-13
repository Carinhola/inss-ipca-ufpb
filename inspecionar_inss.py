
from pathlib import Path
import csv

pasta = Path(__file__).resolve().parent / "dados_originais"

arquivos = list(pasta.glob("*.CSV")) + list(pasta.glob("*.csv"))

if not arquivos:
    print("Não encontrei o CSV na pasta:", pasta)
else:
    arquivo = arquivos[0]
    print("Arquivo:", arquivo.name)
    print(f"Tamanho: {arquivo.stat().st_size / (1024 * 1024):.2f} MB")

    with open(arquivo, "r", encoding="utf-8-sig", newline="") as f:
        amostra = f.read(10000)
        f.seek(0)

        try:
            delimitador = csv.Sniffer().sniff(
                amostra, delimiters=";,\t|"
            ).delimiter
        except csv.Error:
            delimitador = ";"

        leitor = csv.reader(f, delimiter=delimitador)
        cabecalho = next(leitor, None)

        print("\nSeparador identificado:", repr(delimitador))
        print("\nCOLUNAS:")
        if cabecalho:
            for coluna in cabecalho:
                print("-", coluna)

            print("\nPRIMEIROS 5 REGISTROS:")
            for i, linha in enumerate(leitor):
                print(linha)
                if i == 4:
                    break
        else:
            print("O arquivo parece estar vazio.")
