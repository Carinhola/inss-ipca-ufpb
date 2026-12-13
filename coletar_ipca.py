import json
from pathlib import Path
from datetime import date
from urllib.request import urlopen
from urllib.parse import urlencode

params = {
    "formato": "json",
    "dataInicial": "01/01/2023",
    "dataFinal": date.today().strftime("%d/%m/%Y")
}

url = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.433/dados?" + urlencode(params)

print("Consultando a API do Banco Central...", flush=True)

try:
    with urlopen(url, timeout=30) as resposta:
        dados = json.loads(resposta.read().decode("utf-8"))

    pasta = Path("dados_originais")
    pasta.mkdir(exist_ok=True)

    with open(pasta / "ipca_bcb.json", "w", encoding="utf-8") as f:
        json.dump(dados, f, ensure_ascii=False, indent=2)

    with open(pasta / "ipca_bcb.csv", "w", encoding="utf-8", newline="") as f:
        f.write("data;ipca_mensal_percentual\n")
        for item in dados:
            f.write(f"{item['data']};{item['valor']}\n")

    print("Coleta concluída!")
    print("Data da coleta:", date.today().strftime("%d/%m/%Y"))
    print("Registros:", len(dados))
    print("Arquivos salvos em dados_originais")

except Exception as erro:
    print("Erro na coleta:", erro)
