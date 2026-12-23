"""Gera os dados sintéticos de exemplo. Uso: python data/gerar_dados.py

A resposta certa de cada conjunto é definida em GABARITO, antes de gerar as
medidas. A semente fixa torna os arquivos reproduzíveis.

Eixos: x = norte, y = leste, z = para baixo. Ângulos em graus.
"""

from pathlib import Path

import numpy as np

PASTA = Path(__file__).parent
SEMENTE = 2026

GABARITO = {
    "foliacao": {"dip_direction": 120, "dip": 30, "kappa": 50, "n": 50},
    "lineacao": {"trend": 210, "plunge": 25, "kappa": 40, "n": 50},
    "dobra": {"trend": 40, "plunge": 20, "ruido": 4, "n": 60},
    "fraturas": {"strikes": (45, 135), "desvio": 8, "n": 40},
}


def vetor(azimute, mergulho):
    a, m = np.radians(azimute), np.radians(mergulho)
    return np.array([np.cos(a) * np.cos(m), np.sin(a) * np.cos(m), np.sin(m)])


def azimute_mergulho(v):
    """Azimute e mergulho de vetores (n, 3), no hemisfério inferior."""
    v = np.where(v[:, 2:] < 0, -v, v)
    azimute = np.degrees(np.arctan2(v[:, 1], v[:, 0])) % 360
    mergulho = np.degrees(np.arcsin(np.clip(v[:, 2], -1, 1)))
    return azimute, mergulho


def base(eixo):
    """Dois vetores unitários perpendiculares ao eixo e entre si."""
    apoio = np.array([0.0, 0.0, 1.0]) if abs(eixo[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
    u = np.cross(eixo, apoio)
    u /= np.linalg.norm(u)
    return u, np.cross(eixo, u)


def fisher(rng, centro, kappa, n):
    """Amostra da distribuição de Fisher em torno de um vetor (Fisher, 1953)."""
    w = 1 + np.log(1 - rng.random(n) * (1 - np.exp(-2 * kappa))) / kappa
    phi = rng.uniform(0, 2 * np.pi, n)
    r = np.sqrt(1 - w**2)
    u, v = base(centro)
    return w[:, None] * centro + (r * np.cos(phi))[:, None] * u + (r * np.sin(phi))[:, None] * v


def polo_para_plano(polos):
    azimute, mergulho = azimute_mergulho(polos)
    return (azimute + 180) % 360, 90 - mergulho


def gerar():
    """Devolve {nome: (cabeçalho, matriz de medidas)}."""
    rng = np.random.default_rng(SEMENTE)
    dados = {}

    g = GABARITO["foliacao"]
    polo = vetor(g["dip_direction"] + 180, 90 - g["dip"])
    planos = polo_para_plano(fisher(rng, polo, g["kappa"], g["n"]))
    dados["foliacao"] = ("dip_direction,dip", np.column_stack(planos))

    g = GABARITO["lineacao"]
    linhas = fisher(rng, vetor(g["trend"], g["plunge"]), g["kappa"], g["n"])
    dados["lineacao"] = ("trend,plunge", np.column_stack(azimute_mergulho(linhas)))

    # Dobra cilíndrica: os polos se distribuem perpendicularmente ao eixo.
    g = GABARITO["dobra"]
    eixo = vetor(g["trend"], g["plunge"])
    u, v = base(eixo)
    giro = rng.uniform(0, np.pi, g["n"])
    desvio = np.radians(rng.normal(0, g["ruido"], g["n"]))
    no_plano = np.cos(giro)[:, None] * u + np.sin(giro)[:, None] * v
    polos = np.cos(desvio)[:, None] * no_plano + np.sin(desvio)[:, None] * eixo
    dados["dobra"] = ("dip_direction,dip", np.column_stack(polo_para_plano(polos)))

    # Duas famílias de fraturas, medidas só em planta (direção de 0 a 180).
    g = GABARITO["fraturas"]
    familias = [rng.normal(s, g["desvio"], g["n"]) % 180 for s in g["strikes"]]
    dados["fraturas"] = ("strike", np.concatenate(familias)[:, None])
    return dados


if __name__ == "__main__":
    for nome, (cabecalho, medidas) in gerar().items():
        arquivo = PASTA / f"{nome}.csv"
        np.savetxt(arquivo, medidas, fmt="%.1f", delimiter=",", header=cabecalho, comments="")
        print(f"{arquivo.name}: {len(medidas)} medidas")
