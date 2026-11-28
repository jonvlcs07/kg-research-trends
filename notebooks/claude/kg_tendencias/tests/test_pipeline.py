"""Integração: roda os 7 notebooks em sequência (sem Jupyter) sobre dados sintéticos."""
import contextlib
import importlib
import io
import os

import pandas as pd
import pytest

NOTEBOOKS = ["00_dados", "01_janelas", "02_leiden", "03_casamento", "04_metricas", "05_deteccao", "06_comparacao", "07_gerador_anomalias"]


@pytest.fixture(scope="module")
def artefatos(tmp_path_factory):
    pasta = tmp_path_factory.mktemp("art")
    os.environ["KG_ARTEFATOS"] = str(pasta)
    import config, nbfuncs
    importlib.reload(config)
    with contextlib.redirect_stdout(io.StringIO()):
        for n in NOTEBOOKS:
            nbfuncs.rodar_notebook(f"{n}.ipynb")
    yield pasta
    del os.environ["KG_ARTEFATOS"]
    importlib.reload(config)


def test_artefatos_gerados(artefatos):
    for f in ["artigos", "grafos", "comunidades", "comunidades_topicos", "metricas", "flags_estrutura", "alertas_estrutura", "series_anomalas"]:
        assert (artefatos / f"{f}.pkl").exists()


def test_eventos_sinteticos(artefatos, nb):
    alertas = pd.read_pickle(artefatos / "alertas_estrutura.pkl")
    coms = pd.read_pickle(artefatos / "comunidades_topicos.pkl")
    mapa = nb("03_casamento").pureza(coms, pd.read_pickle(artefatos / "artigos.pkl"))
    topicos_de = lambda real: set(mapa.index[mapa.topico_real == real])
    assert mapa.pureza.min() > 0.9
    for d in alertas.columns:
        a = alertas[d][alertas[d]].reset_index()
        assert a[a.topico.isin(topicos_de(1))].fim.between("2016-01-01", "2018-12-01").any(), d   # estrutural detectado
        assert not a.topico.isin(topicos_de(2)).any(), d                           # volume não é estrutural
        assert a[a.topico.isin(topicos_de(5))].fim.min().year in (2019, 2020), d        # nascimento
