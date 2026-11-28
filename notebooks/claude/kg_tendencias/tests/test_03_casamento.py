import pandas as pd
import pytest


def _c(membros, temas):
    return {"membros": frozenset(membros), "temas": list(temas)}


def test_jaccard_e_similaridade(nb):
    f = nb("03_casamento")
    assert f.jaccard({"a", "b"}, {"b", "c"}) == pytest.approx(1 / 3)
    assert f.jaccard([], []) == 0.0
    assert f.community_similarity(_c("abc", "xyz"), _c("abd", "pqr")) == pytest.approx(0.5)   # via membros
    assert f.community_similarity(_c("abc", "xyz"), _c("def", "xyw")) == pytest.approx(0.5)   # via temas


def test_track_community(nb):
    f = nb("03_casamento")
    assert f.track_community(_c("abc", "xyz"), _c("abd", "pqr"), limiar=0.5)
    assert not f.track_community(_c("abc", "xyz"), _c("def", "pqr"), limiar=0.1)


def test_assinatura_respeita_ranking(nb):
    a = nb("03_casamento").assinatura
    # termos genéricos no fim do ranking não vencem por desempate alfabético
    assert set(a([["t1a", "t1b", "geral"], ["t1a", "t1c", "geral2"]], top_k=3)) == {"t1a", "t1b", "t1c"}
    assert a([["x", "y", "z", "q"]], top_k=2) == ["x", "y"]


def test_casar_comunidades(nb):
    linhas = [
        (2010, "A", "abc", "xyz"),
        (2011, "A2", "def", "xyw"),   # temas parecidos com A → mesmo tópico
        (2011, "B", "ghi", "pqr"),    # nada parecido → tópico novo
        (2011, "B2", "jkl", "pqs"),   # parecido com B, aberto na mesma janela
        (2012, "C", "abm", "klm"),    # temas novos; membros só da janela antiga de A → tópico novo
        (2012, "D", "def", "uvt"),    # temas novos, mesmos membros de A2 → tópico de A
    ]
    coms = pd.DataFrame([{"fim": f, "comunidade": c, "tamanho": 3, "membros": frozenset(m), "temas": list(t)}
                         for f, c, m, t in linhas])
    r = nb("03_casamento").casar_comunidades(coms, limiar=0.3, top_k=3).set_index("comunidade")
    assert r.topico["A"] == r.topico["A2"] == r.topico["D"]
    assert r.topico["B"] == r.topico["B2"] != r.topico["A"]
    assert r.topico["C"] not in (r.topico["A"], r.topico["B"])
    assert r.similaridade["B"] == 0.0 and r.similaridade["D"] == 1.0
