
from pathlib import Path
import requests
import zipfile

pasta = Path(__file__).resolve().parent / "dados_originais"
pasta.mkdir(parents=True, exist_ok=True)

url = (
    "https://armazenamento-dadosabertos.s3.sa-east-1.amazonaws.com/"
    "PDA_2025_2027/Grupos_de_dados/Benef%C3%ADcios+emitidos/"
    "D.DLK.FRM.000.DADOSABERTOS.EMITIDOS_202607.zip"
)

arquivo_zip = pasta / "beneficios_emitidos_202607.zip"

try:
    print("Baixando os dados do INSS...")
    resposta = requests.get(url, timeout=120)
    resposta.raise_for_status()

    arquivo_zip.write_bytes(resposta.content)
    print(f"Download concluído: {arquivo_zip}")
    print(f"Tamanho: {arquivo_zip.stat().st_size / (1024 * 1024):.2f} MB")

    if not zipfile.is_zipfile(arquivo_zip):
        raise ValueError("O arquivo baixado não é um ZIP válido.")

    with zipfile.ZipFile(arquivo_zip, "r") as zip_ref:
        nomes = zip_ref.namelist()
        print("\nArquivos encontrados dentro do ZIP:")
        for nome in nomes:
            print("-", nome)

        zip_ref.extractall(pasta)

    print("\nExtração concluída!")
    print("Pasta dos dados:", pasta)

except Exception as erro:
    print("\nNão foi possível baixar ou extrair os dados.")
    print("Detalhe:", erro)
    
