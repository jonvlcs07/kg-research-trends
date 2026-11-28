import networkx as nx
import numpy as np
import pandas as pd
import pytest

TAB = pd.DataFrame({"paper_id": ["p1", "p2", "p3"], "ano": [2010, 2011, 2011],
                    "data_publicacao": pd.to_datetime(["2010-02-01", "2011-07-15", "2011-11-30"]),
                    "autores": [["a", "b", "c"], ["a", "b"], ["c", "d"]], "texto": ["x", "y", "z"]})


def test_swap_total_anonimiza_sem_mudar_estrutura(nb):
    f, f01 = nb("07_gerador_anomalias"), nb("01_janelas")
    novo, mapa = f.swap_names(TAB, frac=1.0)
    assert set(mapa) == set("abcd") and not set(novo.autores.explode()) & set("abcd")
    assert not set(novo.paper_id) & set(TAB.paper_id) and novo.paper_id.is_unique
    G0, G1 = (f01.get_temporal_graph(t, "2010-01-01", "2011-12-01") for t in (TAB, novo))
    assert nx.is_isomorphic(G0, G1, edge_match=lambda x, y: x["weight"] == y["weight"])
    assert novo.texto.tolist() == TAB.texto.tolist() and novo.ano.tolist() == TAB.ano.tolist()


def test_swap_parcial_e_mapa_reaproveitado(nb):
    f = nb("07_gerador_anomalias")
    zero, _ = f.swap_names(TAB, frac=0.0)
    assert zero.autores.tolist() == TAB.autores.tolist()            # volume: mesmos autores, ids novos
    meio, mapa = f.swap_names(TAB, frac=0.5, seed=1)
    for orig, novo in zip(TAB.autores, meio.autores):
        assert len(set(orig) & set(novo)) == len(orig) - round(0.5 * len(orig))
    _, mapa2 = f.swap_names(TAB, frac=1.0, mapa=dict(mapa), seed=2)
    assert all(mapa2[k] == v for k, v in mapa.items())               # mesmo autor → mesmo nome


def test_select_anomaly_period(nb):
    f = nb("07_gerador_anomalias")
    anos = range(2000, 2021)
    assert f.select_anomaly_period(anos, 3, aquecimento=7, inicio=2010) == (2010, 2012)
    ini, fim = f.select_anomaly_period(anos, 3, aquecimento=7, seed=5)
    assert 2007 <= ini <= 2018 and fim == ini + 2
    with pytest.raises(ValueError):
        f.select_anomaly_period(anos, 3, aquecimento=7, inicio=2005)   # pouco histórico
    with pytest.raises(ValueError):
        f.select_anomaly_period(anos, 3, aquecimento=7, inicio=2019)   # passa do fim


def test_perfil_temporal(nb):
    p = nb("07_gerador_anomalias").perfil_temporal
    assert p("degrau", 3).tolist() == [1, 1, 1]
    assert p("rampa", 4).tolist() == [0.25, 0.5, 0.75, 1]
    assert p("pulso", 3).tolist() == [0.5, 1, 0.5]


def test_inject_pattern(nb):
    f = nb("07_gerador_anomalias")
    pool = pd.DataFrame({"paper_id": [f"q{i}" for i in range(6)], "ano": [2010, 2010, 2011, 2011, 2012, 2012],
                         "autores": [["a", "b"]] * 6, "texto": ["t"] * 6,
                         "data_publicacao": pd.to_datetime([f"{a}-0{m}-10" for a in (2010, 2011, 2012) for m in (3, 8)])})
    tudo, clones = f.inject_pattern(pool, pool, (2015, 2017), "novos_grupos", "rampa", intensidade=3.0)
    assert clones.groupby("ano").size().to_dict() == {2015: 2, 2016: 4, 2017: 6}   # 3 × peso × 2 artigos/ano
    assert len(tudo) == 6 + 12 and not set(clones.autores.explode()) & {"a", "b"}
    assert (clones.data_publicacao.dt.year == clones.ano).all()                      # data acompanha o ano
    assert set(clones.data_publicacao.dt.month) <= {3, 8}                            # mês do original
    assert clones.autores.map(tuple).nunique() == 1                                  # grupo clonado coeso
    _, vol = f.inject_pattern(pool, pool, (2015, 2015), "volume", intensidade=1.0)
    assert vol.autores.tolist() == [["a", "b"]] * 2


def test_rotular_anomalia(nb):
    fins = pd.to_datetime([f"{a}-12-01" for a in range(2010, 2017)])
    idx = pd.MultiIndex.from_product([[0, 1], fins], names=["topico", "fim"])
    m = pd.DataFrame(index=idx)
    coms = pd.DataFrame({"topico": [0, 1], "paper_ids": [["c1", "p"], ["p2"]]})
    rot = nb("07_gerador_anomalias").rotular_anomalia(m, coms, pd.DataFrame({"paper_id": ["c1"]}), (2012, 2013), janela=36)
    assert rot[rot].index.tolist() == [(0, f) for f in fins[2:6]]   # janelas que terminam de dez/2012 a dez/2015


def test_gerar_serie_metrica(nb):
    f, f00, f05 = nb("07_gerador_anomalias"), nb("00_dados"), nb("05_deteccao")
    import config as cfg
    base, _ = f00.gerar_sintetico(eventos=[], seed=0)
    autores_base = set(base.autores.explode())
    m, info = f.gerar_serie_metrica(base, "novos_grupos", duracao=3, intensidade=1.5, seed=0)
    assert m.anomalia.any() and info["periodo"][1] - info["periodo"][0] == 2
    assert set(info["clones"].autores.explode()).isdisjoint(autores_base)
    estr = f05.alerta_estrutural(f05.aplicar_detectores(m, cfg.METRICAS, cfg.PARAMS_DETECTORES, cfg.PISO_STD), 1)
    assert estr[m.anomalia].any().all()                                      # os 3 detectores pegam
    _, info = f.gerar_serie_metrica(base, "volume", duracao=3, intensidade=1.5, seed=0)
    assert set(info["clones"].autores.explode()) <= autores_base             # volume não traz gente nova
