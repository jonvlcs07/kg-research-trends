import numpy as np
import pandas as pd


def _c(membros, pids=("p",)):
    return {"membros": frozenset(membros), "paper_ids": list(pids)}


def test_funcoes_de_metrica(nb):
    f = nb("04_metricas")
    cs = [_c("abcd", ["p1", "p2"]), _c("xyz", ["p3"])]
    assert f.new_authors(cs, {"a", "b", "c"}) == 4
    assert f.n_communities(cs) == 2 and f.n_communities([]) == 0
    assert f.largest_growth(cs, [_c("abc")]) == 4 / 3 - 1
    assert np.isnan(f.largest_growth(cs, [])) and np.isnan(f.largest_growth([], cs))
    assert f.n_articles(cs) == 3


def test_metricas_por_topico(nb):
    coms = pd.DataFrame([
        {"fim": 2010, "topico": 0, "membros": frozenset("abc"), "paper_ids": ["p1"]},
        {"fim": 2011, "topico": 0, "membros": frozenset("abcd"), "paper_ids": ["p2", "p3"]},
        {"fim": 2011, "topico": 0, "membros": frozenset("xyz"), "paper_ids": ["p4"]},
        {"fim": 2012, "topico": 1, "membros": frozenset("klm"), "paper_ids": ["p5"]},
    ])
    m = nb("04_metricas").metricas_por_topico(coms)
    assert len(m) == 6                                           # grade 2 tópicos × 3 janelas
    assert np.isnan(m.loc[(0, 2010), "novos_autores"])           # aquecimento
    assert m.loc[(0, 2011), ["novos_autores", "n_comunidades", "n_artigos"]].tolist() == [4, 2, 3]
    assert m.loc[(0, 2011), "cresc_maior"] == 4 / 3 - 1
    assert m.loc[(0, 2012), "n_comunidades"] == 0 and np.isnan(m.loc[(0, 2012), "cresc_maior"])
    assert m.loc[(1, 2011), "novos_autores"] == 0 and m.loc[(1, 2012), "novos_autores"] == 3   # nascimento
