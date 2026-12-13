
import csv
from pathlib import Path
from collections import Counter
import matplotlib.pyplot as plt

arquivo = Path("resultados/indicadores_inss.csv")

sexo = Counter()
clientela = Counter()

with open(arquivo, encoding="utf-8-sig", newline="") as f:
    leitor = csv.DictReader(f, delimiter=";")
    for linha in leitor:
        if linha["Indicador"] == "Sexo":
            sexo[linha["Categoria"]] = int(linha["Quantidade"])
        elif linha["Indicador"] == "Clientela":
            clientela[linha["Categoria"]] = int(linha["Quantidade"])

pasta = Path("resultados")
pasta.mkdir(exist_ok=True)

plt.figure()
plt.bar(sexo.keys(), sexo.values())
plt.title("Distribuição por sexo — amostra de 100 registros")
plt.xlabel("Sexo")
plt.ylabel("Quantidade de registros")
plt.tight_layout()
plt.savefig(pasta / "grafico_sexo.png", dpi=150)
plt.close()

plt.figure()
plt.bar(clientela.keys(), clientela.values())
plt.title("Distribuição por clientela — amostra de 100 registros")
plt.xlabel("Clientela")
plt.ylabel("Quantidade de registros")
plt.tight_layout()
plt.savefig(pasta / "grafico_clientela.png", dpi=150)
plt.close()

print("Gráficos criados na pasta resultados!")
