"""Gera uma base FICTÍCIA de vendas no formato da aula, com erros plantados e o gabarito deles.

O gabarito permite medir o QC: quantos erros existiam e quantos ele achou.
"""
import csv
import random
from datetime import date, timedelta
from pathlib import Path

PRODUTOS = {"Mouse Precision": ("Acessórios", 159.9), "Headset Cloud": ("Acessórios", 279.9),
            "Teclado Mecânico Pro": ("Acessórios", 349.9), "Webcam Full HD": ("Acessórios", 219.9),
            "Notebook Pulse 14": ("Eletrônicos", 3499.9), "Cadeira Ergo": ("Móveis", 1199.9),
            "Mesa Office": ("Móveis", 899.9), "Luminária Smart": ("Casa Inteligente", 189.9),
            "Smart Speaker Mini": ("Casa Inteligente", 399.9), "Mochila Urban": ("Utilidades", 249.9),
            "Suporte para Notebook": ("Utilidades", 139.9)}
CIDADES = ["São Paulo"] * 5 + ["Rio de Janeiro"] * 3 + ["Belo Horizonte", "Brasília"] * 2 + ["Recife", "Curitiba", "Salvador", "Fortaleza"]
CANAIS = ["site", "marketplace", "aplicativo", "loja física"]
sorte = random.Random(42)
linhas = []
for n in range(1, 601):
    produto = sorte.choice(list(PRODUTOS))
    categoria, preco = PRODUTOS[produto]
    dia = date(2025, 1, 1) + timedelta(days=sorte.randrange(365))
    status = sorte.choices(["concluido", "CONCLUIDO", "Concluido", " concluido", "cancelado", "Cancelado"], [40, 20, 20, 8, 7, 5])[0]
    linhas.append([f"PED-{n:04d}", dia.isoformat(), produto, categoria, f"CLI-{sorte.randint(1, 120):03d}", sorte.choice(CIDADES),
                   sorte.choice(CANAIS), str(sorte.choices([1, 2, 3, 4, 5], [50, 25, 12, 8, 5])[0]),
                   f"{preco * sorte.choice([0.9, 0.95, 1, 1, 1.05]):.2f}", status])

gabarito, livres = [], sorte.sample(range(600), 40)
def plantar(qtd, regra, mexer):
    for _ in range(qtd):
        l = linhas[livres.pop()]
        mexer(l)
        gabarito.append([l[0], regra])
plantar(6, "VEN-01", lambda l: l.__setitem__(1, sorte.choice(["data-invalida", "", "2025-13-40"])))
plantar(5, "VEN-02", lambda l: l.__setitem__(7, sorte.choice(["0", "-2", "dois"])))
plantar(4, "VEN-03", lambda l: l.__setitem__(8, sorte.choice(["0", "-199.90", "grátis"])))
plantar(4, "VEN-04", lambda l: l.__setitem__(9, "em analise"))
plantar(5, "VEN-05", lambda l: l.__setitem__(8, f"{float(l[8]) * 100:.2f}"))
plantar(4, "VEN-07", lambda l: l.__setitem__(3, "Utilidades" if l[3] != "Utilidades" else "Móveis"))
for _ in range(3):  # mesmo pedido, quantidades diferentes
    l = list(linhas[livres.pop()])
    l[7] = str(int(l[7]) + 3)
    linhas.append(l)
    gabarito.append([l[0], "VEN-06"])
for _ in range(8):  # cópias idênticas, que só precisam ser removidas
    l = list(linhas[livres.pop()])
    linhas.append(l)
    gabarito.append([l[0], "DUPLICADA"])
sorte.shuffle(linhas)
aqui = Path(__file__).parent
with (aqui / "sales.csv").open("w", encoding="utf-8", newline="") as f:
    w = csv.writer(f)
    w.writerow("pedido_id data produto categoria cliente_id cidade canal quantidade preco_unitario status".split())
    w.writerows(linhas)
with (aqui / "gabarito.csv").open("w", encoding="utf-8", newline="") as f:
    csv.writer(f).writerows([["pedido_id", "erro_plantado"], *sorted(gabarito)])
print(f"{len(linhas)} linhas, {len(gabarito)} erros plantados")
