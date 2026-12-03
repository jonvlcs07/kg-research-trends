"""E4 (exploratório) — poder preditivo das séries estruturais vs. só a contagem de artigos.

Lê artefatos/e3.pkl (saída do E3, UFSC); não roda o pipeline de novo.

Unidade: tópico × janela t (janelas de 12 meses, passo 1). Só usa informação até t.
Alvo: artigos do tópico na janela t+12 (sem sobreposição com t):
  - binário: A[t+12] ≥ 1,5 · A[t]  (cresce ≥ 50% em 12 meses)
  - contínuo: log(1+A[t+12]) − log(1+A[t])
Elegíveis: A[t] ≥ 3 (análise principal) e A[t] ≥ 10 (tópicos maiores); t−12 e t+12 dentro do recorte.
Conjuntos de variáveis: Contagem | Estrutura | Contagem + estrutura (idade do tópico entra nos três).
Validação: origem deslizante — 3 anos de teste (t de out/2022–set/2023, out/2023–set/2024, out/2024–set/2025);
treino com t + 12 < início do teste (nenhum alvo do treino cai no período dos alvos de teste).
Modelos: HistGradientBoosting (classificação e regressão) e regressão logística padronizada.
Incerteza: bootstrap por tópico (resorteia tópicos do teste) da diferença de AUC (C+E − C).

Uso: python e4_preditivo.py
"""
import pickle
import warnings

import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

import comum as c

warnings.filterwarnings("ignore", category=RuntimeWarning)
H, LIMIAR_CRESC, N_BOOT = 12, 1.5, 300
log = c.Log("e4_preditivo")
with open(c.ART / "e3.pkl", "rb") as fh:
    d = pickle.load(fh)
m, coms = d["metricas"], d["coms"]

# ---------- painel tópico × janela ----------
fins = sorted(m.index.get_level_values("fim").unique())
tops = sorted(m.index.get_level_values("topico").unique())
W = len(fins)


A = m.n_artigos.unstack("fim").reindex(index=tops, columns=fins).to_numpy(float)
NOV = m.novos_autores.unstack("fim").reindex(index=tops, columns=fins).fillna(0).to_numpy(float)
NCOM = m.n_comunidades.unstack("fim").reindex(index=tops, columns=fins).to_numpy(float)
CRES = m.cresc_maior.unstack("fim").reindex(index=tops, columns=fins).fillna(0).to_numpy(float)
g = coms.groupby(["topico", "fim"])
AUT = g.membros.agg(lambda ms: len(frozenset().union(*ms))).unstack("fim").reindex(index=tops, columns=fins).fillna(0).to_numpy(float)
MAIOR = g.tamanho.max().unstack("fim").reindex(index=tops, columns=fins).fillna(0).to_numpy(float)
primeira = np.where((A > 0).any(1), (A > 0).argmax(1), W)


def lag(X, k):
    out = np.full_like(X, np.nan)
    out[:, k:] = X[:, :-k] if k else X
    return out


def rolling_sum(X, k):
    cs = np.cumsum(np.nan_to_num(X), axis=1)
    out = cs.copy()
    out[:, k:] = cs[:, k:] - cs[:, :-k]
    return out


la = np.log1p(A)
feats = {
    # contagem
    "c_log_art": la, "c_log_art_l3": lag(la, 3), "c_log_art_l6": lag(la, 6), "c_log_art_l12": lag(la, 12),
    "c_cresc6": la - lag(la, 6), "c_cresc12": la - lag(la, 12),
    # estrutura
    "e_log_novos": np.log1p(NOV), "e_log_novos_12m": np.log1p(rolling_sum(NOV, 12)),
    "e_frac_novos": NOV / np.maximum(AUT, 1),
    "e_ncom": NCOM, "e_dncom12": NCOM - lag(NCOM, 12), "e_cresc_maior_3m": rolling_sum(CRES, 3) / 3,
    "e_log_autores": np.log1p(AUT), "e_dlog_autores12": np.log1p(AUT) - lag(np.log1p(AUT), 12),
    "e_log_maior": np.log1p(MAIOR), "e_frac_maior": MAIOR / np.maximum(AUT, 1),
    "e_aut_por_art": AUT / np.maximum(A, 1),
    # neutra
    "idade": np.arange(W)[None, :] - primeira[:, None],
}
C_COLS = [k for k in feats if k.startswith("c_")] + ["idade"]
E_COLS = [k for k in feats if k.startswith("e_")] + ["idade"]
CONJ = {"Contagem": C_COLS, "Estrutura": E_COLS, "Contagem + estrutura": C_COLS + [k for k in E_COLS if k != "idade"]}

linhas = []
for j in range(H, W - H):
    for i in range(len(tops)):
        if A[i, j] < 3:
            continue
        linhas.append((i, j))
idx = np.array(linhas)
X = pd.DataFrame({k: v[idx[:, 0], idx[:, 1]] for k, v in feats.items()})
X["topico"] = np.array(tops)[idx[:, 0]]
X["t"] = np.array(fins)[idx[:, 1]]
a0, a12 = A[idx[:, 0], idx[:, 1]], A[idx[:, 0], idx[:, 1] + H]
X["y_bin"] = (a12 >= LIMIAR_CRESC * a0).astype(int)
X["y_reg"] = np.log1p(a12) - np.log1p(a0)
X["a0"] = a0
log(f"{len(X)} pares elegíveis (A[t] ≥ 3), {X.topico.nunique()} tópicos, t de {X.t.min():%Y-%m} a {X.t.max():%Y-%m}; "
    f"taxa de crescimento ≥ 50%: {X.y_bin.mean():.1%}")

DOBRAS = [pd.Timestamp("2022-10-01"), pd.Timestamp("2023-10-01"), pd.Timestamp("2024-10-01")]
rng = np.random.default_rng(c.cfg.SEED)


def modelos():
    return {"HGB": HistGradientBoostingClassifier(max_iter=300, learning_rate=0.05, max_leaf_nodes=15,
                                                  min_samples_leaf=40, l2_regularization=1.0, random_state=0),
            "Logística": make_pipeline(StandardScaler(), LogisticRegression(max_iter=3000, C=1.0))}


res, boot = [], []
for porte, minimo in [("≥ 3 artigos/janela", 3), ("≥ 10 artigos/janela", 10)]:
    D = X[X.a0 >= minimo]
    for ini in DOBRAS:
        fim_teste = ini + pd.DateOffset(months=11)
        tr = D[D.t + pd.DateOffset(months=H) < ini]
        te = D[(D.t >= ini) & (D.t <= fim_teste)]
        if te.y_bin.nunique() < 2 or tr.y_bin.nunique() < 2:
            continue
        preds = {}
        for nome_conj, cols in CONJ.items():
            Xtr, Xte = tr[cols].fillna(0), te[cols].fillna(0)
            for nome_mod, mod in modelos().items():
                p = mod.fit(Xtr, tr.y_bin).predict_proba(Xte)[:, 1]
                preds[(nome_conj, nome_mod)] = p
                r = {"porte": porte, "teste": f"{ini:%Y-%m}–{fim_teste:%Y-%m}", "variaveis": nome_conj, "modelo": nome_mod,
                     "n_treino": len(tr), "n_teste": len(te), "topicos_teste": te.topico.nunique(),
                     "taxa_base": te.y_bin.mean(), "auc": roc_auc_score(te.y_bin, p),
                     "ap": average_precision_score(te.y_bin, p)}
                if nome_mod == "HGB":
                    reg = HistGradientBoostingRegressor(max_iter=300, learning_rate=0.05, max_leaf_nodes=15,
                                                        min_samples_leaf=40, l2_regularization=1.0, random_state=0)
                    r["spearman"] = spearmanr(reg.fit(Xtr, tr.y_reg).predict(Xte), te.y_reg).statistic
                res.append(r)
        # bootstrap por tópico: ΔAUC (C+E − C), HGB e logística
        tops_te = te.topico.to_numpy()
        uniq = np.unique(tops_te)
        pos = {k: np.flatnonzero(tops_te == k) for k in uniq}
        for nome_mod in ["HGB", "Logística"]:
            pc, pce = preds[("Contagem", nome_mod)], preds[("Contagem + estrutura", nome_mod)]
            y = te.y_bin.to_numpy()
            deltas = []
            for _ in range(N_BOOT):
                ii = np.concatenate([pos[k] for k in rng.choice(uniq, len(uniq))])
                if np.unique(y[ii]).size < 2:
                    continue
                deltas.append(roc_auc_score(y[ii], pce[ii]) - roc_auc_score(y[ii], pc[ii]))
            boot.append({"porte": porte, "teste": f"{ini:%Y-%m}–{fim_teste:%Y-%m}", "modelo": nome_mod,
                         "delta_auc": roc_auc_score(y, pce) - roc_auc_score(y, pc),
                         "ic_inf": np.percentile(deltas, 2.5), "ic_sup": np.percentile(deltas, 97.5)})
        log(f"  {porte} · teste {ini:%Y-%m}: treino {len(tr)}, teste {len(te)} ({te.topico.nunique()} tópicos)")

R = pd.DataFrame(res)
B = pd.DataFrame(boot)
R.to_csv(c.TAB / "e4_preditivo_por_dobra.csv", index=False)
B.to_csv(c.TAB / "e4_delta_auc_bootstrap.csv", index=False)

# ---------- Tabela 6: média das 3 dobras ----------
agg = R.groupby(["porte", "variaveis", "modelo"], sort=False).agg(
    auc=("auc", "mean"), auc_min=("auc", "min"), auc_max=("auc", "max"), ap=("ap", "mean"),
    taxa=("taxa_base", "mean"), sp=("spearman", "mean"), n=("n_teste", "sum")).reset_index()
t6 = pd.DataFrame({
    "Porte": agg.porte, "Variáveis": agg.variaveis, "Modelo": agg.modelo,
    "AUC (média; mín–máx)": [f"{a:.3f} ({lo:.3f}–{hi:.3f})" for a, lo, hi in zip(agg.auc, agg.auc_min, agg.auc_max)],
    "AP (taxa base)": [f"{a:.3f} ({t:.3f})" for a, t in zip(agg.ap, agg.taxa)],
    "Spearman do crescimento": [("" if pd.isna(s) else f"{s:.3f}") for s in agg.sp],
    "Pares de teste": agg.n})
c.salvar_tabela(t6, "tabela_6_preditivo",
                "Tabela 6. Poder preditivo do crescimento de artigos em 12 meses: contagem × estrutura (UFSC)",
                f"Alvo: o tópico ter ≥ {LIMIAR_CRESC:g}× os artigos da janela t na janela t+12 (sem sobreposição). Pares tópico × janela "
                "com ≥ 3 (ou ≥ 10) artigos na janela t. Validação temporal com 3 anos de teste (t de out/2022 a set/2025), "
                "treino só com t + 12 meses anterior ao teste. AUC e AP = média das 3 dobras; Spearman = correlação entre o "
                "log-crescimento previsto (regressor HGB) e o observado. HGB = HistGradientBoosting.")
tb = pd.DataFrame({"Porte": B.porte, "Teste (t)": B.teste, "Modelo": B.modelo,
                   "ΔAUC (C+E − C)": B.delta_auc.map("{:+.3f}".format),
                   "IC 95% (bootstrap por tópico)": [f"[{a:+.3f}; {b:+.3f}]" for a, b in zip(B.ic_inf, B.ic_sup)]})
c.salvar_tabela(tb, "tabela_6b_delta_auc",
                "Tabela 6b. Ganho de AUC ao acrescentar as variáveis estruturais à contagem, por ano de teste",
                f"IC por bootstrap ({N_BOOT} reamostras dos tópicos do teste). Intervalo contendo 0 = sem ganho detectável.")
log(t6.to_string()); log(tb.to_string())

# ---------- figura ----------
plt = c.estilo()
fig, axs = plt.subplots(1, 2, figsize=(c.LARGURA, 6.5 * c.CM), sharey=True)
estilos = {"Contagem": ("o", "0.0", "-"), "Estrutura": ("s", "0.55", ":"), "Contagem + estrutura": ("^", "0.3", "--")}
for ax, porte in zip(axs, ["≥ 3 artigos/janela", "≥ 10 artigos/janela"]):
    r = R[(R.porte == porte) & (R.modelo == "HGB")]
    for v, (mk, cor, ls) in estilos.items():
        s = r[r.variaveis == v]
        ax.plot(range(len(s)), s.auc, marker=mk, color=cor, ls=ls, label=v, ms=5)
    ax.set_xticks(range(len(DOBRAS)), [f"{x:%Y}/{(x + pd.DateOffset(years=1)):%y}" for x in DOBRAS])
    ax.set_xlabel("ano de teste (t)")
    ax.set_title(porte, fontsize=8)
    ax.axhline(0.5, color="0.7", lw=0.8)
axs[0].set_ylabel("AUC (HGB)")
h, l = axs[0].get_legend_handles_labels()
fig.legend(h, l, frameon=False, loc="upper center", ncol=3, bbox_to_anchor=(0.5, 1.02))
fig.tight_layout(rect=(0, 0, 1, 0.9))
c.salvar_figura(fig, "fig_e4_auc_preditivo"); plt.close(fig)
c.salvar_meta("e4", {"H": H, "limiar": LIMIAR_CRESC, "pares": len(X), "taxa_crescimento": float(X.y_bin.mean()),
                     "segundos": round(log.decorrido())})
log(f"E4 concluído em {log.decorrido():.0f}s")
