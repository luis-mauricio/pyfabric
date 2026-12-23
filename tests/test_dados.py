"""Confere se os dados sintéticos recuperam a resposta certa definida no gabarito."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

DATA = Path(__file__).parents[1] / "data"
sys.path.insert(0, str(DATA))

from gerar_dados import GABARITO, gerar, vetor  # noqa: E402


def vetores(azimute, mergulho):
    return np.array([vetor(a, m) for a, m in zip(azimute, mergulho)])


def autovetores(v):
    """Autovetores do tensor de orientação, do menor para o maior autovalor."""
    return np.linalg.eigh(v.T @ v)[1].T


def angulo(a, b):
    """Ângulo entre dois eixos, em graus."""
    return np.degrees(np.arccos(np.clip(abs(a @ b), 0, 1)))


@pytest.mark.parametrize("nome", GABARITO)
def test_arquivos_iguais_ao_gerador(nome):
    cabecalho, medidas = gerar()[nome]
    tabela = pd.read_csv(DATA / f"{nome}.csv")
    assert ",".join(tabela.columns) == cabecalho
    np.testing.assert_allclose(tabela.to_numpy(), medidas, atol=0.0501)


def test_foliacao():
    t, g = pd.read_csv(DATA / "foliacao.csv"), GABARITO["foliacao"]
    polos = vetores(t.dip_direction + 180, 90 - t.dip)
    esperado = vetor(g["dip_direction"] + 180, 90 - g["dip"])
    assert angulo(autovetores(polos)[-1], esperado) < 4


def test_lineacao():
    t, g = pd.read_csv(DATA / "lineacao.csv"), GABARITO["lineacao"]
    linhas = vetores(t.trend, t.plunge)
    assert angulo(autovetores(linhas)[-1], vetor(g["trend"], g["plunge"])) < 4


def test_dobra():
    t, g = pd.read_csv(DATA / "dobra.csv"), GABARITO["dobra"]
    polos = vetores(t.dip_direction + 180, 90 - t.dip)
    assert angulo(autovetores(polos)[0], vetor(g["trend"], g["plunge"])) < 3


def test_fraturas():
    t, g = pd.read_csv(DATA / "fraturas.csv"), GABARITO["fraturas"]
    for i, direcao in enumerate(g["strikes"]):
        familia = t.strike[i * g["n"] : (i + 1) * g["n"]]
        assert abs(familia.mean() - direcao) < 4
