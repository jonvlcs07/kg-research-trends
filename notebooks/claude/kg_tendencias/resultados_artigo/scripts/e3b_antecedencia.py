"""E3b — análise complementar da QP3 sobre os resultados do E3 (lê artefatos/e3.pkl; não roda o pipeline).

Para cada tópico e detector, cada INÍCIO de alerta estrutural (janela em alerta cuja anterior não estava) é
pareado ao início de alerta de contagem mais próximo dentro de ±12 meses:
  estrutura antes (contagem começa depois), simultâneo (mesma janela), contagem antes, estrutura sozinha
  (nenhum início de contagem em ±12 meses). Inícios de contagem sem início estrutural em ±12 meses = contagem sozinha.
Os tópicos são separados por porte (mediana de artigos por janela em que aparecem): <3, 3–9, ≥10.

Uso: python e3b_antecedencia.py
"""
import pickle

import numpy as np
import pandas as pd

import comum as c

HORIZ_MESES = 12
HORIZ = max(1, HORIZ_MESES // c.PASSO_MESES)   # em nº de janelas
SUF = c.SUF_VAR
log = c.Log("e3b_antecedencia" + SUF)
f01, f03 = c.carregar_funcoes("01_janelas.ipynb"), c.carregar_funcoes("03_casamento.ipynb")
with open(c.ART / f"e3{SUF}.pkl", "rb") as fh:
    d = pickle.load(fh)
coms, m, estr, cont = d["coms"], d["metricas"], d["estr"], d["cont"]
tam = m.n_artigos[m.n_artigos > 0].groupby(level="topico").median()
porte = pd.cut(tam, [0, 2.9, 9.9, np.inf], labels=["< 3 artigos/janela", "3–9 artigos/janela", "≥ 10 artigos/janela"])
fins = sorted(m.index.get_level_values("fim").unique())
pos = {t: i for i, t in enumerate(fins)}   # passo 1 → posição = meses


def inicios(s: pd.Series) -> np.ndarray:
    v = s.to_numpy(bool)
    return np.flatnonzero(v & ~np.r_[False, v[:-1]])


eps = []
for d_ in estr.columns:
    for k in tam.index:
        ie, ic = inicios(estr.loc[k, d_]), inicios(cont.loc[k, d_])
        for t in ie:
            viz = ic[np.abs(ic - t) <= HORIZ]
            if len(viz) == 0:
                cls, lag = "estrutura sozinha", np.nan
            else:
                tc = viz[np.argmin(np.abs(viz - t) + (viz < t) * 0.1)]   # mais próximo; empate → o posterior
                lag = int(tc - t) * c.PASSO_MESES   # em meses
                cls = "estrutura antes" if lag > 0 else ("simultâneo" if lag == 0 else "contagem antes")
            eps.append({"detector": d_, "topico": k, "porte": porte[k], "fim": fins[t], "classe": cls, "lag": lag})
        for t in ic:
            if not (np.abs(ie - t) <= HORIZ).any():
                eps.append({"detector": d_, "topico": k, "porte": porte[k], "fim": fins[t], "classe": "contagem sozinha", "lag": np.nan})
eps = pd.DataFrame(eps)
eps.to_csv(c._pasta(c.TAB, SUF) / f"e3b_episodios_bruto{SUF}.csv", index=False)

ORD = ["z-score", "CUSUM", "Kleinberg"]
linhas = []
for p in porte.cat.categories:
    for d_ in ORD:
        g = eps[(eps.porte == p) & (eps.detector == d_)]
        n_est = (g.classe != "contagem sozinha").sum()
        cnt = g.classe.value_counts()
        ant = g[g.classe == "estrutura antes"].lag
        pct = lambda x: f"{cnt.get(x, 0)} ({cnt.get(x, 0) / n_est:.0%})" if n_est else "0"
        linhas.append({"Porte do tópico": f"{p} ({(porte == p).sum()} tópicos)", "Detector": d_,
                       "Inícios estruturais": int(n_est),
                       "Estrutura antes": pct("estrutura antes"),
                       "Antecedência mediana (meses)": float(ant.median()) if len(ant) else np.nan,
                       "Simultâneo": pct("simultâneo"), "Contagem antes": pct("contagem antes"),
                       "Estrutura sozinha": pct("estrutura sozinha"),
                       "Contagem sozinha": int(cnt.get("contagem sozinha", 0))})
t4b = pd.DataFrame(linhas)
c.salvar_tabela(t4b, "tabela_4b_antecedencia",
                "Tabela 4b. Antecedência entre inícios de alerta estrutural e de contagem, por porte do tópico",
                f"Episódio = início de um trecho de alerta. Cada início estrutural é pareado ao início de contagem mais próximo "
                f"em ±{HORIZ_MESES} meses (percentuais sobre os inícios estruturais). Contagem sozinha = inícios de contagem sem início "
                f"estrutural em ±{HORIZ_MESES} meses. Porte = mediana de artigos por janela nas janelas em que o tópico aparece.", SUF)
log(t4b.to_string())

# ---------- casos entre tópicos com ≥ 10 artigos/janela ----------
grandes = porte[porte == porte.cat.categories[-1]].index
ea = eps[(eps.classe == "estrutura antes") & eps.topico.isin(grandes)]
rank = ea.groupby("topico").agg(episodios=("lag", "size"), detectores=("detector", "nunique"), lag_med=("lag", "median"))
rank = rank.sort_values(["detectores", "episodios", "lag_med"], ascending=False).head(5)
vida = coms.groupby("topico").fim.nunique()
casos = []
for k, r in rank.iterrows():
    g = ea[ea.topico == k].sort_values("fim")
    casos.append({"Tópico": k, "Temas dominantes (top 6)": " ".join(f03.assinatura(list(coms[coms.topico == k].temas), 6)),
                  "Vida (janelas)": int(vida[k]), "Artigos/janela (mediana)": float(tam[k]),
                  "Episódios estrutura antes": int(r.episodios),
                  "Detectores": ", ".join(sorted(g.detector.unique(), key=ORD.index)),
                  "Inícios estruturais (antecedência em meses)": "; ".join(
                      f"{t:%Y-%m} ({c.NOME_DET.get(dd, dd)[0]}, +{int(l)})" for t, dd, l in zip(g.fim, g.detector, g.lag))})
tc2 = pd.DataFrame(casos)
c.salvar_tabela(tc2, "tabela_casos_reais_grandes",
                "Tabela C2. Tópicos com ≥ 10 artigos/janela em que o alerta estrutural mais vezes antecedeu o de contagem",
                "Ordenados por nº de detectores e de episódios em que a estrutura começou a alertar antes da contagem (até 12 meses). "
                "Letra = detector (z = z-score, C = CUSUM, K = Kleinberg); +n = meses até o início do alerta de contagem.", SUF)
log(tc2.to_string())

# ---------- figura (c2) ----------
plt = c.estilo()
from matplotlib.lines import Line2D
tops = list(rank.index[:2])   # 2 tópicos: com 3 a figura fica ilegível
cols = ["novos_autores", "n_comunidades", "cresc_maior", "n_artigos"]
rot = {"novos_autores": "novos autores", "n_comunidades": "comunidades", "cresc_maior": "cresc. maior", "n_artigos": "artigos"}
fig, axs = plt.subplots(len(cols), 1, figsize=(c.LARGURA, 13 * c.CM), sharex=True)
ea_any = estr.any(axis=1)
ca_any = cont.any(axis=1)
for ax, col in zip(axs, cols):
    for j, k in enumerate(tops):
        s = m.loc[k, col]
        ax.plot(s.index, s.values, ls=c.LINHAS[j], color=c.CINZAS[j], lw=1.0, label=f"tópico {k}")
        e = ea_any.loc[k]
        ax.plot(e[e].index, s[e[e].index].values, ls="", marker="^", ms=3.2, color=c.CINZAS[j])
        q = ca_any.loc[k]
        ax.plot(q[q].index, s[q[q].index].values, ls="", marker="o", ms=5.5, mfc="none", mec=c.CINZAS[j], mew=0.7)
    ax.set_ylabel(rot[col])
h, l = axs[0].get_legend_handles_labels()
h += [Line2D([], [], marker="^", ls="", color="0.2", ms=4), Line2D([], [], marker="o", ls="", mfc="none", mec="0.2", ms=5.5)]
l += ["alerta estrutural", "alerta de contagem"]
axs[0].legend(h, l, ncol=3, frameon=False, loc="lower left", bbox_to_anchor=(0, 1.0), fontsize=7)
axs[-1].set_xlabel("fim da janela")
fig.align_ylabels(axs)
fig.tight_layout()
c.salvar_figura(fig, "fig_e3d_series_casos_grandes", SUF); plt.close(fig)
c.salvar_meta("e3b", {"horizonte_meses": HORIZ_MESES, "topicos_figura": tops,
                      "portes": porte.value_counts().to_dict(), "segundos": round(log.decorrido())}, SUF)
log(f"E3b concluído em {log.decorrido():.0f}s")
