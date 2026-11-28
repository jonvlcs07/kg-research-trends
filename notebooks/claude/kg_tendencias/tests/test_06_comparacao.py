import numpy as np
import pandas as pd


def _idx():
    return pd.MultiIndex.from_product([[0, 1], pd.to_datetime(["2010-12-01", "2011-12-01", "2012-12-01"])], names=["topico", "fim"])


ESTR = pd.DataFrame({"zscore": [False, True, True, False, False, False]}, index=_idx())
CONT = pd.DataFrame({"zscore": [False, False, True, False, False, True]}, index=_idx())


def test_primeiro_alerta_e_concordancia(nb):
    f = nb("06_comparacao")
    assert f.primeiro_alerta(ESTR["zscore"]).to_dict() == {0: pd.Timestamp("2011-12-01")}
    desde = pd.Timestamp("2012-01-01")
    assert f.primeiro_alerta(CONT["zscore"], desde=desde).to_dict() == {0: pd.Timestamp("2012-12-01"), 1: pd.Timestamp("2012-12-01")}
    c = f.concordancia(ESTR, CONT).loc["zscore"]
    assert (c["ambos"], c["só estrutura"], c["só contagem"]) == (1, 1, 1)


def test_avaliar_eventos(nb):
    ev = pd.DataFrame([{"tipo": "estrutural", "topico": 7, "ano": 2010}, {"tipo": "x", "topico": 8, "ano": 2010}])
    mapa = pd.DataFrame({"topico_real": [7, 8]}, index=[0, 1])
    r = nb("06_comparacao").avaliar_eventos(ev, mapa, ESTR, CONT)
    assert r.loc[("estrutural", 2010, "zscore")].tolist() == [23, 35]   # meses de jan/2010 a dez/2011 e dez/2012
    assert np.isnan(r.loc[("x", 2010, "zscore"), "estrutura"]) and r.loc[("x", 2010, "zscore"), "contagem"] == 35
    curto = nb("06_comparacao").avaliar_eventos(ev, mapa, ESTR, CONT, horizonte=30)
    assert np.isnan(curto.loc[("estrutural", 2010, "zscore"), "contagem"])   # 35 meses ≥ horizonte
