"""Leituras ficticias: (d1, d2, comprimento, classe)."""
import random

REFERENCIAL = 40.0
OBJETOS = {
    "Borracha": (36.0, 40.0, 4.0, "Pequeno"),
    "Caneta": (32.0, 40.0, 8.0, "Medio"),
    "Caderno": (25.0, 26.0, 15.0, "Grande"),
    "Sem objeto": (40.0, 40.0, 0.0, "Sem objeto"),
}


def gerar(nome, ruido=False):
    d1, d2, comp, classe = OBJETOS[nome]
    if ruido and classe != "Sem objeto":
        d1 += random.uniform(-0.3, 0.3)
        d2 += random.uniform(-0.3, 0.3)
        comp = max(0, REFERENCIAL - min(d1, d2))
    return round(d1, 2), round(d2, 2), round(comp, 2), classe
