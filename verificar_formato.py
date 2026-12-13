
from pathlib import Path

pasta = Path(__file__).resolve().parent / "dados_originais"
arquivo = next(p for p in pasta.iterdir()
               if p.name.endswith(".CSV"))

with open(arquivo, "r", encoding="utf-8-sig", errors="replace") as f:
    for numero in range(3):
        linha = f.readline()
        print(f"\nLINHA {numero + 1}:")
        print(repr(linha[:1000]))
