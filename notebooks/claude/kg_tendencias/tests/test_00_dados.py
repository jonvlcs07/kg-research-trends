import pandas as pd


def test_esquema_e_determinismo(nb):
    f = nb("00_dados")
    a1, ev = f.gerar_sintetico(seed=1)
    a2, _ = f.gerar_sintetico(seed=1)
    assert {"paper_id", "ano", "autores", "texto", "topico_real", "data_publicacao"} <= set(a1.columns)
    assert (a1.data_publicacao.dt.year == a1.ano).all() and a1.data_publicacao.dt.month.nunique() == 12
    assert a1.paper_id.is_unique and (a1.autores.map(len) >= 2).all()
    pd.testing.assert_frame_equal(a1, a2)
    assert set(ev.tipo) == {"estrutural", "volume", "nascimento"}


def test_eventos_aparecem_nos_dados(nb):
    a, _ = nb("00_dados").gerar_sintetico(seed=3)
    autores = lambda k, anos: set(a[(a.topico_real == k) & a.ano.isin(anos)].autores.explode())
    assert len(autores(1, [2017, 2018])) > 1.5 * len(autores(1, [2013, 2014]))      # estrutural: gente nova
    n = a[a.topico_real == 2].groupby("ano").size()
    assert n.loc[2015:2018].mean() > 2 * n.loc[2010:2014].mean()                     # volume
    assert a[a.topico_real == 5].ano.min() == 2019                                   # nascimento


def test_carregar_csv(nb, tmp_path):
    p = tmp_path / "x.csv"
    p.write_text("paper_id,ano,autores,texto\np1,2020,b; a ;,foo bar\np2,2021,,sem autor\n")
    df = nb("00_dados").carregar_csv(p)
    assert len(df) == 1 and df.autores[0] == ["a", "b"]
    assert df.data_publicacao[0] == pd.Timestamp("2020-01-01")                       # só ano → 1º de janeiro
    p.write_text("paper_id,data_publicacao,autores,texto\np1,2021-05-17,a;b,foo\n")
    df = nb("00_dados").carregar_csv(p)
    assert df.ano[0] == 2021 and df.data_publicacao[0] == pd.Timestamp("2021-05-17")
