import pandas as pd
import pytest

T = pd.Timestamp


def test_janelas_completas(nb):
    f = nb("01_janelas")
    assert f.janelas_deslizantes("2010-01-20", "2012-12-05", 36, 12) == [(T("2010-01-01"), T("2012-12-01"))]
    assert f.janelas_deslizantes("2010-01-01", "2010-06-30", 3, passo=2) == [
        (T("2010-01-01"), T("2010-03-01")), (T("2010-03-01"), T("2010-05-01"))]
    assert f.janelas_deslizantes("2010-11-01", "2011-01-15", 3) == [(T("2010-11-01"), T("2011-01-01"))]  # vira o ano
    assert f.janelas_deslizantes("2010-01-01", "2010-02-01", 3) == []


def test_meses_entre(nb):
    f = nb("01_janelas")
    assert f.meses_entre(T("2016-01-01"), T("2016-12-01")) == 11
    assert f.meses_entre(T("2016-11-01"), T("2018-02-01")) == 15


def test_get_temporal_graph(nb):
    tab = pd.DataFrame({"paper_id": ["p1", "p2", "p3", "p4"],
                        "data_publicacao": ["2010-01-05", "2011-06-30", "2011-12-31", "2012-01-01"],
                        "autores": [["a", "b", "c"], ["a", "b"], ["d"], ["a", "z"]]})
    G = nb("01_janelas").get_temporal_graph(tab, "2010-01-01", "2011-12-01")
    assert G["a"]["b"]["weight"] == 2 and G["a"]["c"]["weight"] == 1
    assert "d" in G and G.degree("d") == 0          # autor solo
    assert "z" not in G                              # fora da janela
    assert G.graph == {"inicio": T("2010-01-01"), "fim": T("2011-12-01"), "paper_ids": ["p1", "p2", "p3"]}


def test_get_temporal_graph_por_mes(nb):
    f = nb("01_janelas")
    tab = pd.DataFrame({"id": ["p1", "p2", "p3", "p4"],
                        "data_publicacao": ["2022-02-28", "2022-03-01", "2022-09-30", "2022-10-01"],
                        "autores": [["a", "b"], ["a", "b"], ["b", "c"], ["c", "d"]]})
    G = f.get_temporal_graph(tab, "2022-03-01", "2022-09-01", col_id="id")
    assert G.graph["paper_ids"] == ["p2", "p3"]                                   # meses incluídos
    assert G["a"]["b"]["weight"] == 1 and "d" not in G
    with pytest.raises(ValueError):
        f.get_temporal_graph(tab, "2022-03-15", "2022-09-01", col_id="id")
