"""E3 — pipeline completo (01→06) sobre o recorte real; tabelas 5.1, tópicos, 4, casos; figuras (a)(b)(c).

Uso: python e3_reais.py [--anos 2017 2018]   (--anos = teste rápido; saídas ganham sufixo _teste)
"""
import argparse
import pickle

import numpy as np
import pandas as pd

import comum as c

ap = argparse.ArgumentParser()
ap.add_argument("--anos", nargs=2, type=int)
ap.add_argument("--do-pkl", action="store_true", help="refaz tabelas/figuras a partir de artefatos/e3*.pkl")
ap.add_argument("--pkl-base", help="reaproveita comunidades/métricas deste pickle (ex.: e3.pkl) e só refaz a detecção "
                                   "(para variantes que mudam apenas os detectores, como KG_MIN_METRICAS)")
args = ap.parse_args()
SUF = ("_teste" if args.anos else "") + c.SUF_HASH
log = c.Log("e3_reais" + SUF)
log("parâmetros:", c.params_efetivos())

f01, f02, f03, f04, f05, f06 = (c.carregar_funcoes(n) for n in [
    "01_janelas.ipynb", "02_leiden.ipynb", "03_casamento.ipynb", "04_metricas.ipynb",
    "05_deteccao.ipynb", "06_comparacao.ipynb"])

artigos = c.carregar_ufsc(tuple(args.anos) if args.anos else None)
log(f"{len(artigos)} artigos")
if args.do_pkl:
    with open(c.ART / f"e3{SUF}.pkl", "rb") as fh:
        d = pickle.load(fh)
    coms, metricas, estr, cont, resumo, seg_pipeline = (d[k] for k in ["coms", "metricas", "estr", "cont", "resumo", "segundos"])
else:
    if args.pkl_base:
        with open(c.ART / args.pkl_base, "rb") as fh:
            d = pickle.load(fh)
        coms, metricas, resumo0 = d["coms"], d["metricas"], d["resumo"]
        log(f"comunidades e métricas reaproveitadas de {args.pkl_base}; só a detecção é refeita")
    else:
        grafos, coms, metricas = c.rodar_01_04(artigos, f01, f02, f03, f04, log)
    estr, cont = c.detectar(metricas, f05)
    estr.columns = [c.NOME_DET[d] for d in estr.columns]
    cont.columns = [c.NOME_DET[d] for d in cont.columns]
    resumo = resumo0 if args.pkl_base else f01.resumo_janelas(grafos)
    seg_pipeline = round(log.decorrido())
    with open(c.ART / f"e3{SUF}.pkl", "wb") as fh:
        pickle.dump({"coms": coms, "metricas": metricas, "estr": estr, "cont": cont, "resumo": resumo,
                     "segundos": seg_pipeline}, fh)
log(f"pipeline 01→06: {seg_pipeline}s")

# ---------- Tabela 5.1 ----------
res = resumo.set_index("fim")
cob = coms.groupby("fim").n_artigos.sum() / res.artigos
res["comunidades"] = coms.groupby("fim").size()
res["cobertura"] = cob
linhas = [
    ("Artigos", f"{len(artigos):,}".replace(",", "."), "", "", ""),
    ("Autores únicos", f"{artigos.autores.explode().nunique():,}".replace(",", "."), "", "", ""),
    ("Período", f"{artigos.data_publicacao.min():%Y-%m} a {artigos.data_publicacao.max():%Y-%m}", "", "", ""),
    (f"Janelas ({c.JANELA_MESES} meses, passo {c.PASSO_MESES})", str(len(res)), "", "", ""),
]
for col, nome, fmt in [("artigos", "Artigos por janela", "{:.0f}"), ("autores", "Autores (nós) por janela", "{:.0f}"),
                       ("arestas", "Arestas por janela", "{:.0f}"), ("comunidades", "Comunidades por janela", "{:.0f}"),
                       ("cobertura", "Cobertura por janela", "{:.2f}")]:
    s = res[col]
    linhas.append((nome, "", fmt.format(s.median()), fmt.format(s.min()), fmt.format(s.max())))
t51 = pd.DataFrame(linhas, columns=["Estatística", "Valor", "Mediana", "Mín.", "Máx."])
c.salvar_tabela(t51, "tabela_5_1_descritivas", "Tabela 5.1. Estatísticas descritivas do recorte UFSC 10 anos",
                "Cobertura = fração dos artigos da janela atribuídos a alguma comunidade (Leiden, tamanho ≥ 3).", SUF)

# ---------- Tabela de tópicos ----------
vida = coms.groupby("topico").fim.nunique()
sim = coms.similaridade[coms.similaridade > 0]
dist = vida.describe(percentiles=[.25, .5, .75, .9])
tt = pd.DataFrame([
    ("Comunidades (todas as janelas)", f"{len(coms):,}".replace(",", ".")),
    ("Tópicos (linhagens) formados", f"{len(vida):,}".replace(",", ".")),
    ("Vida útil (janelas): mín / p25 / mediana / p75 / p90 / máx",
     " / ".join(f"{dist[k]:.0f}" for k in ["min", "25%", "50%", "75%", "90%", "max"])),
    ("Vida útil média (janelas)", f"{dist['mean']:.1f}"),
    ("Tópicos com 1 janela", f"{(vida == 1).sum()} ({(vida == 1).mean():.0%})"),
    (f"Tópicos com ≥ {12 // c.PASSO_MESES} janelas (≥ 1 ano)", f"{(vida >= 12 // c.PASSO_MESES).sum()} ({(vida >= 12 // c.PASSO_MESES).mean():.0%})"),
    (f"Tópicos presentes em todas as {len(res)} janelas", f"{(vida == len(res)).sum()}"),
    ("Casamentos (comunidade continuou um tópico)", f"{len(sim):,}".replace(",", ".")),
    ("Similaridade média dos casamentos (desvio)", f"{sim.mean():.2f} ({sim.std():.2f})"),
    ("Similaridade mediana dos casamentos", f"{sim.median():.2f}"),
], columns=["Medida", "Valor"])
c.salvar_tabela(tt, "tabela_topicos_reais", "Tabela T. Linhagens temáticas (tópicos) no recorte UFSC 10 anos",
                f"Similaridade = max(Jaccard dos temas, Jaccard dos membros) com o perfil do tópico; limiar {c.cfg.JACCARD_LIMIAR}.", SUF)

# ---------- Tabela 4 ----------
conc = f06.concordancia(estr, cont)
t4 = conc.reset_index().rename(columns={"index": "Detector", "ambos": "Ambos", "só estrutura": "Só estrutura",
                                        "só contagem": "Só contagem"})
c.salvar_tabela(t4, "tabela_4_concordancia", "Tabela 4. Concordância entre alertas estruturais e de contagem (pares tópico × janela)",
                f"Total de pares tópico × janela: {len(estr):,}".replace(",", ".") + ".", SUF)

# ---------- Tabela de casos ----------
so_estr = estr.any(axis=1) & ~cont.any(axis=1)          # algum detector estrutural e nenhum de contagem
cont_any = cont.any(axis=1)
top5 = so_estr.groupby(level="topico").sum().sort_values(ascending=False, kind="stable")
top5 = top5[top5 > 0].head(5)


def faixas(datas):
    """Lista de meses → 'AAAA-MM–AAAA-MM' por trechos consecutivos."""
    datas = sorted(datas)
    out, ini, ant = [], None, None
    for d in datas:
        if ant is not None and f01.meses_entre(ant, d) == c.PASSO_MESES:
            ant = d; continue
        if ini is not None:
            out.append(f"{ini:%Y-%m}" if ini == ant else f"{ini:%Y-%m}–{ant:%Y-%m}")
        ini = ant = d
    if ini is not None:
        out.append(f"{ini:%Y-%m}" if ini == ant else f"{ini:%Y-%m}–{ant:%Y-%m}")
    return "; ".join(out)


casos = []
for k, n in top5.items():
    jan = so_estr.loc[k][so_estr.loc[k]].index
    depois = cont_any.loc[k][cont_any.loc[k] & (cont_any.loc[k].index > jan.min())].index
    temas = f03.assinatura(list(coms[coms.topico == k].temas), 6)
    casos.append({
        "Tópico": k, "Temas dominantes (top 6)": " ".join(temas),
        "Vida (janelas)": int(vida[k]), "Artigos/janela (mediana)": float(metricas.loc[k, "n_artigos"][metricas.loc[k, "n_artigos"] > 0].median()),
        "Janelas só estrutura": int(n),
        "Janelas em alerta só estrutural": faixas(jan),
        "Contagem alertou depois?": (f"sim, {depois.min():%Y-%m} (+{f01.meses_entre(jan.min(), depois.min())} meses)"
                                     if len(depois) else "não"),
    })
tc = pd.DataFrame(casos)
c.salvar_tabela(tc, "tabela_casos_reais", "Tabela C. Os 5 tópicos com mais janelas em alerta só estrutural",
                "Só estrutural = ao menos um detector com alerta estrutural e nenhum detector com alerta de contagem na janela. "
                "Atraso da contagem medido a partir da 1ª janela só estrutural.", SUF)
log(tc.to_string())

# ---------- Figuras ----------
plt = c.estilo()
dets = list(estr.columns)
n_alert = estr.sum(axis=1).groupby(level="topico").sum() + cont.sum(axis=1).groupby(level="topico").sum()
com_alerta = n_alert[n_alert > 0].sort_values(ascending=False, kind="stable")
tops = list(com_alerta.index[:20])
log(f"tópicos com algum alerta: {len(com_alerta)} (figura mostra {len(tops)})")
fins = sorted(metricas.index.get_level_values("fim").unique())

# (a) linha do tempo
fig, axs = plt.subplots(len(tops), 1, figsize=(c.LARGURA, (0.9 * len(tops) + 1.8) * c.CM),
                        sharex=True, squeeze=False)
for ax, k in zip(axs[:, 0], tops):
    for i, d in enumerate(dets):
        e, q = estr.loc[k, d], cont.loc[k, d]
        ax.scatter(e[e].index, [i] * e.sum(), marker="^", color="0.1", s=9, linewidths=0, zorder=3)
        ax.scatter(q[q].index, [i] * q.sum(), marker="o", facecolors="none", edgecolors="0.45", s=22, linewidths=0.7, zorder=2)
    ax.set_yticks(range(len(dets)), ["z", "C", "K"], fontsize=6)
    ax.set_ylim(-0.7, len(dets) - 0.3)
    ax.set_ylabel(f"{k}", rotation=0, ha="right", va="center", fontsize=7)
    ax.grid(axis="y", visible=False)
axs[-1, 0].set_xlim(pd.Timestamp(fins[0]) - pd.Timedelta(days=20), pd.Timestamp(fins[-1]) + pd.Timedelta(days=20))
axs[-1, 0].set_xlabel("fim da janela")
fig.text(0.0, 0.5, "tópico", rotation=90, va="center", fontsize=9)
from matplotlib.lines import Line2D
fig.legend([Line2D([], [], marker="^", ls="", color="0.1"), Line2D([], [], marker="o", ls="", mfc="none", mec="0.45")],
           ["alerta estrutural", "alerta de contagem"], loc="upper center", ncol=2, frameon=False, bbox_to_anchor=(0.55, 1.0))
fig.tight_layout(rect=(0.02, 0, 1, 0.97), h_pad=0.1)
c.salvar_figura(fig, "fig_e3a_linha_do_tempo", SUF); plt.close(fig)

# (b) heatmap
mapa = estr.sum(axis=1).unstack("fim").loc[list(com_alerta.index[:40])]
fig, ax = plt.subplots(figsize=(c.LARGURA, (0.3 * len(mapa) + 2.2) * c.CM))
from matplotlib.colors import BoundaryNorm, ListedColormap
cmap = ListedColormap(["white", "0.75", "0.45", "0.0"])
im = ax.imshow(mapa.to_numpy(float), cmap=cmap, norm=BoundaryNorm([-.5, .5, 1.5, 2.5, 3.5], 4), aspect="auto",
               interpolation="nearest")
anos_tick = [i for i, t in enumerate(mapa.columns) if t.month == 1] or list(range(mapa.shape[1]))
ax.set_xticks(anos_tick, [f"{mapa.columns[i]:%Y}" for i in anos_tick])
ax.set_yticks(range(len(mapa)), mapa.index, fontsize=6)
ax.set_xlabel("fim da janela"); ax.set_ylabel("tópico"); ax.grid(False)
cb = fig.colorbar(im, ax=ax, ticks=[0, 1, 2, 3], fraction=0.03, pad=0.01)
cb.set_label("detectores em alerta estrutural")
fig.tight_layout()
c.salvar_figura(fig, "fig_e3b_heatmap", SUF); plt.close(fig)

# (c) séries de 2–3 tópicos de caso
caso_tops = list(top5.index[:3])
ROT_CURTO = {"novos_autores": "novos autores", "n_comunidades": "comunidades", "cresc_maior": "cresc. maior", "n_artigos": "artigos"}
cols = ["novos_autores", "n_comunidades", "cresc_maior", "n_artigos"]
fig, axs = plt.subplots(len(cols), 1, figsize=(c.LARGURA, 13 * c.CM), sharex=True)
for ax, col in zip(axs, cols):
    for j, k in enumerate(caso_tops):
        s = metricas.loc[k, col]
        ax.plot(s.index, s.values, ls=c.LINHAS[j], color=c.CINZAS[j], marker=c.MARCADORES[j], markevery=6,
                label=f"tópico {k}")
        al = so_estr.loc[k]
        ax.plot(al[al].index, s[al[al].index].values, ls="", marker="o", ms=7, mfc="none", mec="0.0", mew=0.8)
    ax.set_ylabel(ROT_CURTO[col])
h, l = axs[0].get_legend_handles_labels()
h.append(Line2D([], [], marker="o", ls="", ms=7, mfc="none", mec="0.0")); l.append("janela só estrutural")
axs[0].legend(h, l, ncol=4, frameon=False, loc="lower left", bbox_to_anchor=(0, 1.0))
axs[-1].set_xlabel("fim da janela")
fig.align_ylabels(axs)
fig.tight_layout()
c.salvar_figura(fig, "fig_e3c_series_casos", SUF); plt.close(fig)

c.salvar_meta("e3", {"params": c.params_efetivos(), "recorte": c.RECORTE, "texto_tfidf": c.TEXTO_TFIDF,
                     "n_artigos": len(artigos), "anos": args.anos, "segundos_pipeline": seg_pipeline,
                     "topicos_com_alerta": len(com_alerta), "topicos_figura_a": tops, "topicos_caso_c": caso_tops}, SUF)
log(f"E3 concluído em {log.decorrido():.0f}s")
