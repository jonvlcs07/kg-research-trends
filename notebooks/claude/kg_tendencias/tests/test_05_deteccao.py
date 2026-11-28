import numpy as np
import pandas as pd
import pytest


def test_zscore_valor_piso_e_causalidade(nb):
    f = nb("05_deteccao")
    s = pd.Series([1, 2, 3, 10.0])
    assert f.zscore(s, 3, 3, 0.1).iloc[3] == pytest.approx(8 / np.std([1, 2, 3], ddof=1))
    assert f.zscore(pd.Series([5, 5, 5, 8.0]), 3, 3, piso=1.0).iloc[3] == pytest.approx(3.0)
    a = f.zscore(pd.Series([1, 3, 2, 4, 3, 5.0]), 4, 2, 0.1)
    b = f.zscore(pd.Series([1, 3, 2, 4, 3, 500.0]), 4, 2, 0.1)
    pd.testing.assert_series_equal(a.iloc[:5], b.iloc[:5])     # não olha o futuro


SERIE_PICO = pd.Series([3, 3, 3, 3, 3, 12, 3, 3.0])
SERIE_RAMPA = pd.Series([3, 3, 3, 3, 4.5, 5, 5.5, 6, 6.5, 7.0])   # alta moderada e persistente


def test_detect_zscore(nb):
    f = nb("05_deteccao").detect_zscore(SERIE_PICO, limiar=2.0, hist=4, min_hist=3, piso=1.0)
    assert f.tolist() == [False] * 5 + [True, False, False]


def test_detect_cusum_pega_regime_que_zscore_perde(nb):
    f = nb("05_deteccao")
    kw = dict(hist=4, min_hist=3, piso=1.0)
    assert not f.detect_zscore(SERIE_RAMPA, limiar=2.0, **kw).any()
    assert f.detect_cusum(SERIE_RAMPA, k=0.5, h=2.0, **kw).any()
    assert not f.detect_cusum(pd.Series([3.0] * 10), **kw).any()


def test_detect_kleinberg(nb):
    f = nb("05_deteccao")
    total = pd.Series([100.0] * 10)
    r = pd.Series([10, 10, 9, 11, 10, 35, 40, 38, 10, 10.0])
    est = f.detect_kleinberg(r, total, s_fator=2.0, gamma=1.0)
    assert est.tolist() == [False] * 5 + [True] * 3 + [False] * 2
    assert not f.detect_kleinberg(pd.Series([0.0] * 5), pd.Series([10.0] * 5)).any()


def test_aplicar_detectores_e_alerta(nb):
    f = nb("05_deteccao")
    idx = pd.MultiIndex.from_product([[0, 1], range(8)], names=["topico", "fim"])
    m = pd.DataFrame({"novos_autores": list(SERIE_PICO) + [3.0] * 8,
                      "cresc_maior": [0.0] * 16}, index=idx)
    params = {"zscore": {"limiar": 2.0}, "kleinberg": {}}
    flags = f.aplicar_detectores(m, ["novos_autores", "cresc_maior"], params, {"novos_autores": 1.0, "cresc_maior": 0.1})
    assert ("kleinberg", "cresc_maior") not in flags              # Kleinberg só em contagens
    assert flags[("zscore", "novos_autores")].loc[(0, 5)] and not flags[("zscore", "novos_autores")].loc[1].any()
    alerta = f.alerta_estrutural(flags, 1)
    assert list(alerta.columns) == ["kleinberg", "zscore"] and alerta.loc[(0, 5), "zscore"]
    assert not f.alerta_estrutural(flags, 2)["zscore"].any()
