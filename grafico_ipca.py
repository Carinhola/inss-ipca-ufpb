import csv
from pathlib import Path
from datetime import datetime
import matplotlib.pyplot as plt

arquivo = Path("dados_originais/ipca_bcb.csv")
datas = []
valores = []

with open(arquivo, encoding="utf-8-sig", newline="") as f:
    leitor = csv.DictReader(f, delimiter=";")
    for linha in leitor:
        datas.append(datetime.strptime(linha["data"], "%d/%m/%Y"))
        valores.append(float(linha["ipca_mensal_percentual"].replace(",", ".")))

plt.figure(figsize=(10, 5))
plt.plot(datas, valores, marker="o", linewidth=1)
plt.title("IPCA mensal — série do Banco Central")
plt.xlabel("Data")
plt.ylabel("Variação mensal (%)")
plt.grid(True, alpha=0.3)
plt.tight_layout()
plt.savefig("resultados/grafico_ipca.png", dpi=150)
plt.close()

print("Gráfico do IPCA salvo em resultados/grafico_ipca.png")
print("Meses analisados:", len(valores))
print("Primeiro mês:", datas[0].strftime("%m/%Y"))
print("Último mês:", datas[-1].strftime("%m/%Y"))
