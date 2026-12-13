
import requests

url = "https://dadosabertos.inss.gov.br/api/3/action/package_search"

parametros = {
    "q": "benefícios emitidos",
    "rows": 20
}

try:
    resposta = requests.get(url, params=parametros, timeout=30)
    resposta.raise_for_status()
    dados = resposta.json()

    if not dados.get("success"):
        print("A API não conseguiu realizar a consulta.")
    else:
        conjuntos = dados["result"]["results"]

        for conjunto in conjuntos:
            titulo = conjunto.get("title", "")

            if "emitidos" not in titulo.lower():
                continue

            print("\nBASE:", titulo)
            print("ID:", conjunto.get("name"))

            for recurso in conjunto.get("resources", []):
                formato = recurso.get("format", "")
                nome = recurso.get("name", "")
                link = recurso.get("url", "")

                if "csv" in formato.lower() or "csv" in nome.lower():
                    print("\nArquivo:", nome)
                    print("Formato:", formato)
                    print("URL:", link)

except Exception as erro:
    print("Não foi possível consultar a API.")
    print("Detalhe do erro:", erro)

