"""Dados de teste (valores ficticios do plano). Formato: (distancia, comprimento, classe, adc)."""
import random

OBJETOS = {
    "Borracha": (35.0, 5.0, "Pequeno", 245),
    "Caneta": (25.0, 15.0, "Medio", 780),
    "Caderno": (12.0, 28.0, "Grande", 430),
    "Sem objeto": (40.0, 0.0, "Sem objeto", 0),
}


def gerar(nome, ruido=False):
    """Devolve uma leitura simulada; com ruido=True varia levemente os valores."""
    d, l, classe, ir = OBJETOS[nome]
    if ruido and classe != "Sem objeto":
        d += random.uniform(-0.3, 0.3)
        l = 40.0 - d
    return round(d, 2), round(l, 2), classe, ir
