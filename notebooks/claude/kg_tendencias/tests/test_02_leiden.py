import networkx as nx
import pandas as pd


def test_leiden_separa_cliques_e_descarta_pequenas(nb):
    G = nx.disjoint_union(nx.complete_graph(5), nx.complete_graph(5))
    G.add_edges_from([(0, 5), (10, 11)])
    cs = nb("02_leiden").leiden(G, seed=0, min_tam=3)
    assert sorted(map(sorted, cs)) == [[0, 1, 2, 3, 4], [5, 6, 7, 8, 9]]
    assert nb("02_leiden").leiden(nx.empty_graph(3)) == []


def test_atribuir_artigos_maioria_e_empate(nb):
    arts = pd.DataFrame({"paper_id": ["p1", "p2", "p3"], "autores": [["a", "b", "c"], ["a", "c"], ["x"]]})
    r = nb("02_leiden").atribuir_artigos(arts, [frozenset("c"), frozenset("ab")])
    assert r == {"p1": 1, "p2": 0}   # p2 empata → menor índice; p3 sai


def test_extract_theme(nb):
    f = nb("02_leiden")
    docs = ["comum grafo grafo grafo rede", "comum rede rede", "comum texto"]
    modelo = f.fit_theme_model(docs)
    assert f.extract_theme({"doc": docs[0]}, modelo, top_k=1) == ["grafo"]
    assert f.extract_theme({"doc": docs[0]}, modelo, top_k=5)[:2] == ["grafo", "rede"]
    assert f.extract_theme({"doc": "palavra inexistente"}, modelo) == []


def test_comunidades_da_janela(nb):
    f01, f02 = nb("01_janelas"), nb("02_leiden")
    arts = pd.DataFrame({"paper_id": [f"p{i}" for i in range(4)], "data_publicacao": ["2010-03-10"] * 4,
                         "autores": [["a", "b", "c"], ["a", "b", "c"], ["d", "e", "f"], ["d", "e", "f"]],
                         "texto": ["alfa beta", "alfa", "gama delta", "gama"]})
    cs = f02.comunidades_da_janela(f01.get_temporal_graph(arts, "2010-01-01", "2010-12-01"), arts, 1.0, 0, 3)
    assert len(cs) == 2 and sum(c["n_artigos"] for c in cs) == 4
    assert all(c["comunidade"].startswith("2010-12-") and c["tamanho"] == 3 for c in cs)
