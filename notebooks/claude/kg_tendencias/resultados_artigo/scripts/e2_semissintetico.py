"""E2 — benchmark semissintético (funções do 07) sobre a UFSC anonimizada (swap_names frac=1).

Cada execução = gerar_serie_metrica(artigos, padrão, forma, duracao=3, intensidade=1.5, inicio=None, seed)
(valores padrão da célula de execução do 07); a seed sorteia o período e a comunidade-alvo.
Resultados de cada execução ficam em artefatos/e2_execucoes/ (retomável).

Uso: python e2_semissintetico.py --formas degrau --sorteios 10 --procs 8 [--anos 2016 2023]
     python e2_semissintetico.py --so-tabelas      (refaz tabelas/figura a partir das execuções salvas)
"""
import argparse
import pickle
import time
import traceback
from multiprocessing import get_context

import numpy as np
import pandas as pd

import comum as c

ap = argparse.ArgumentParser()
ap.add_argument("--formas", nargs="+", default=["degrau"])
ap.add_argument("--sorteios", type=int, default=10)
ap.add_argument("--seeds", nargs="+", type=int, help="seeds explícitas (substitui --sorteios); útil para paralelizar em 2 processos")
ap.add_argument("--procs", type=int, default=8)
ap.add_argument("--anos", nargs=2, type=int)
ap.add_argument("--padroes", nargs="+", default=["novos_grupos", "crescimento", "volume"])
ap.add_argument("--so-tabelas", action="store_true")
args = ap.parse_args()
SUF = ("_teste" if args.anos else "") + c.SUF_HASH
DIR = c.ART / f"e2_execucoes{SUF}"
DIR.mkdir(exist_ok=True)
DURACAO, INTENSIDADE = 3, c.VAR_INTENSIDADE   # 3 e 1,5 = padrão da célula de execução do 07 (KG_INTENSIDADE muda)
log = c.Log("e2_semissintetico" + SUF)

f05 = c.carregar_funcoes("05_deteccao.ipynb")
f07 = c.carregar_funcoes("07_gerador_anomalias.ipynb")   # usa `config` já sobrescrito em memória
assert f07.cfg is c.cfg and f07.cfg.JANELA_MESES == c.JANELA_MESES
ARTIGOS = None


def executar(tarefa):
    padrao, forma, seed = tarefa
    arq = DIR / f"{forma}_{padrao}_{seed}.pkl"
    if arq.exists():
        return tarefa, "já existia", 0.0
    t = time.time()
    try:
        m, info = f07.gerar_serie_metrica(ARTIGOS, padrao, forma, DURACAO, INTENSIDADE, None, seed)
        estr, cont = c.detectar(m, f05)
        av = f07.avaliar_deteccao(m, estr, cont, info["periodo"])
        rot = m["anomalia"]
        tops_rot = sorted(rot[rot].index.get_level_values("topico").unique())
        clones = info["clones"]
        # séries dos tópicos rotulados (para a figura) — só o necessário
        art_rot = m.loc[tops_rot].groupby(level="topico").n_artigos.sum() if tops_rot else pd.Series(dtype=float)
        res = {"padrao": padrao, "forma": forma, "seed": seed, "periodo": info["periodo"],
               "tam_alvo": len(info["alvo"]), "n_clones": len(clones), "n_topicos": m.index.get_level_values(0).nunique(),
               "n_janelas": m.index.get_level_values(1).nunique(), "topicos_rotulados": tops_rot,
               "avaliacao": av, "series_rotuladas": m.loc[tops_rot] if tops_rot else None,
               "estr_rot": estr.loc[tops_rot] if tops_rot else None, "cont_rot": cont.loc[tops_rot] if tops_rot else None,
               "segundos": time.time() - t}
        with open(arq, "wb") as fh:
            pickle.dump(res, fh)
        return tarefa, "ok", time.time() - t
    except Exception:
        (DIR / f"{forma}_{padrao}_{seed}.erro.txt").write_text(traceback.format_exc())
        return tarefa, "ERRO", time.time() - t


def carregar_execucoes():
    out = []
    for p in sorted(DIR.glob("*.pkl")):
        with open(p, "rb") as fh:
            out.append(pickle.load(fh))
    return out


if not args.so_tabelas:
    log("parâmetros:", c.params_efetivos(), f"duracao={DURACAO} intensidade={INTENSIDADE}")
    artigos = c.carregar_ufsc(tuple(args.anos) if args.anos else None)
    ARTIGOS, _ = f07.swap_names(artigos, frac=1.0, seed=c.cfg.SEED, prefixo="x_")
    del artigos
    log(f"{len(ARTIGOS)} artigos anonimizados (swap_names frac=1, seed {c.cfg.SEED})")
    seeds = args.seeds if args.seeds else range(args.sorteios)
    tarefas = [(p, f, s) for f in args.formas for s in seeds for p in args.padroes]
    log(f"{len(tarefas)} execuções em {args.procs} processos")
    with get_context("fork").Pool(args.procs, maxtasksperchild=1) as pool:
        for (p, f, s), status, seg in pool.imap_unordered(executar, tarefas):
            log(f"  {f:6s} {p:12s} seed {s:2d}: {status} ({seg:.0f}s) · {log.decorrido() / 60:.0f} min")
    erros = list(DIR.glob("*.erro.txt"))
    if erros:
        log(f"ATENÇÃO: {len(erros)} execuções com erro — ver {DIR}")

# ---------------- tabelas ----------------
execs = carregar_execucoes()
log(f"{len(execs)} execuções salvas")
linhas = []
for e in execs:
    rotm = e["series_rotuladas"].anomalia if e["series_rotuladas"] is not None else None
    n_rot = int(rotm.sum()) if rotm is not None else 0
    n_pares = e["n_topicos"] * e["n_janelas"]
    for (d, sinal), r in e["avaliacao"].iterrows():
        fl = (e["estr_rot"] if sinal == "estrutura" else e["cont_rot"])
        dentro = int(fl[d][rotm].sum()) if n_rot else 0
        n_mesmos_fora = int((~rotm).sum()) if n_rot else 0     # mesmos tópicos rotulados, janelas fora do rótulo
        mesmos_fora = int(fl[d][~rotm].sum()) if n_rot else 0
        linhas.append({"forma": e["forma"], "padrao": e["padrao"], "seed": e["seed"], "detector": c.NOME_DET[d] if d in c.NOME_DET else d,
                       "sinal": sinal, "atraso": r["atraso"], "alarmes_fora": r["alarmes_fora"],
                       "periodo": f"{e['periodo'][0]}–{e['periodo'][1]}", "tam_alvo": e["tam_alvo"],
                       "n_clones": e["n_clones"], "n_topicos": e["n_topicos"], "n_topicos_rotulados": len(e["topicos_rotulados"]),
                       "pares_rotulados": n_rot, "alertas_dentro": dentro,
                       "taxa_dentro": dentro / n_rot if n_rot else np.nan,
                       "taxa_fora": r["alarmes_fora"] / (n_pares - n_rot),
                       "taxa_fora_mesmos_topicos": mesmos_fora / n_mesmos_fora if n_mesmos_fora else np.nan})
bruto = pd.DataFrame(linhas)
bruto.to_csv(c._pasta(c.TAB, SUF) / f"e2_execucoes_bruto{SUF}.csv", index=False)

NOME_PAD = {"novos_grupos": "Novos grupos", "crescimento": "Crescimento", "volume": "Volume"}
ORD_DET = ["z-score", "CUSUM", "Kleinberg"]


def tabela3(df):
    out = []
    for p in ["novos_grupos", "crescimento", "volume"]:
        for d in ORD_DET:
            g = df[(df.padrao == p) & (df.detector == d)]
            if g.empty:
                continue
            row = {"Padrão": NOME_PAD[p], "Detector": d}
            for sinal, rot in [("estrutura", "estrutura"), ("contagem", "contagem")]:
                h = g[g.sinal == sinal]
                det = h.atraso.notna()
                row[f"Detecção {rot}"] = f"{det.sum()}/{len(h)}"
                row[f"Atraso {rot} (meses)"] = float(h.atraso[det].median()) if det.any() else np.nan
            row["_fora_e"] = g[g.sinal == "estrutura"].alarmes_fora.mean()
            row["_fora_c"] = g[g.sinal == "contagem"].alarmes_fora.mean()
            out.append(row)
    t = pd.DataFrame(out)
    t["Alarmes fora da anomalia"] = [f"{a:.1f} / {b:.1f}" for a, b in zip(t._fora_e, t._fora_c)]
    return t[["Padrão", "Detector", "Detecção estrutura", "Detecção contagem", "Atraso estrutura (meses)",
              "Atraso contagem (meses)", "Alarmes fora da anomalia"]]


resumo = bruto.drop_duplicates(["forma", "padrao", "seed"])
nota_base = (f"Recorte UFSC 10 anos anonimizado (swap_names frac=1); forma {{forma}}, duração {DURACAO} anos, intensidade {INTENSIDADE}; "
             f"cada sorteio (seed) escolhe o período e a comunidade-alvo. Detecção = sorteios em que algum tópico rotulado "
             f"alertou dentro das janelas rotuladas. Atraso = mediana, entre os sorteios detectados, dos meses de 1º/jan do "
             f"início do período até o fim da 1ª janela rotulada em alerta. Alarmes fora = média por série (sorteio) do nº de "
             f"pares tópico × janela em alerta fora do rótulo, no formato estrutura / contagem "
             f"(cada série tem {{ntop}} tópicos × {{njan}} janelas, em mediana).")
for forma in ["degrau"]:
    d = bruto[bruto.forma == forma]
    if d.empty:
        continue
    r = resumo[resumo.forma == forma]
    njan = int(np.median([e["n_janelas"] for e in execs if e["forma"] == forma]))
    t3 = tabela3(d)
    c.salvar_tabela(t3, "tabela_3_semissintetico", f"Tabela 3{'' if not SUF else ' (' + SUF.strip('_') + ')'}. Detecção das anomalias injetadas (benchmark semissintético, forma degrau, intensidade {INTENSIDADE:g})",
                    nota_base.format(forma=forma, ntop=int(r.n_topicos.median()), njan=njan), SUF)
    log(t3.to_string())
extra = bruto[bruto.forma.isin(["rampa", "pulso"])]
if not extra.empty:
    partes = []
    for forma in ["rampa", "pulso"]:
        if (extra.forma == forma).any():
            partes.append(tabela3(extra[extra.forma == forma]).assign(Forma=forma.capitalize()))
    tx = pd.concat(partes)
    tx = tx[["Forma"] + [x for x in tx.columns if x != "Forma"]]
    r = resumo[resumo.forma.isin(["rampa", "pulso"])]
    c.salvar_tabela(tx, "tabela_3x_semissintetico_rampa_pulso",
                    "Tabela 3x. Detecção das anomalias injetadas nas formas rampa e pulso",
                    nota_base.format(forma="rampa/pulso", ntop=int(r.n_topicos.median()), njan=njan), SUF)
    log(tx.to_string())

# taxa de alerta dentro × fora do rótulo (linha de base do acaso)
tx_lin = []
for forma in sorted(bruto.forma.unique(), key=["degrau", "rampa", "pulso"].index):
    for p in ["novos_grupos", "crescimento", "volume"]:
        for d in ORD_DET:
            g = bruto[(bruto.forma == forma) & (bruto.padrao == p) & (bruto.detector == d)]
            if g.empty:
                continue
            row = {"Forma": forma.capitalize(), "Padrão": NOME_PAD[p], "Detector": d}
            for sinal in ["estrutura", "contagem"]:
                h = g[g.sinal == sinal]
                row[f"Taxa dentro {sinal}"] = f"{h.taxa_dentro.mean():.1%}"
                row[f"Fora, todos {sinal}"] = f"{h.taxa_fora.mean():.1%}"
                row[f"Fora, mesmos tópicos {sinal}"] = f"{h.taxa_fora_mesmos_topicos.mean():.1%}"
            tx_lin.append(row)
tb = pd.DataFrame(tx_lin)
c.salvar_tabela(tb, "tabela_3b_taxa_alerta", "Tabela 3b. Taxa de alerta dentro e fora do período rotulado (linha de base do acaso)",
                "Taxa dentro = fração dos pares tópico × janela rotulados como anômalos que estão em alerta; taxa fora = mesma "
                "fração em todos os pares não rotulados; fora, mesmos tópicos = fração nos próprios tópicos rotulados, nas janelas "
                "fora do período rotulado (linha de base mais justa, pois tópicos ativos alertam mais). Médias sobre os sorteios. "
                "Taxa dentro próxima da taxa fora indica que a detecção não se distingue do ruído de fundo.", SUF)
log(tb.to_string())

# características das execuções
car = resumo.groupby(["forma", "padrao"]).agg(execucoes=("seed", "count"), tam_alvo_mediana=("tam_alvo", "median"),
                                             clones_mediana=("n_clones", "median"), clones_min=("n_clones", "min"),
                                             clones_max=("n_clones", "max"),
                                             topicos_rotulados_mediana=("n_topicos_rotulados", "median"),
                                             periodos=("periodo", lambda s: ", ".join(f"{k}×{v}" for k, v in s.value_counts().sort_index().items()))).reset_index()
c.salvar_tabela(car, "tabela_e2_execucoes", "Tabela E2. Características das execuções do benchmark", "", SUF)
log(car.to_string())

# ---------------- figura: um exemplo por padrão (forma degrau, menor seed) ----------------
plt = c.estilo()
cols = ["novos_autores", "n_comunidades", "cresc_maior", "n_artigos"]
rot = {"novos_autores": "novos autores", "n_comunidades": "comunidades", "cresc_maior": "cresc. maior", "n_artigos": "artigos"}
exemplos = {}
for p in ["novos_grupos", "crescimento", "volume"]:
    cand = sorted((e for e in execs if e["forma"] == "degrau" and e["padrao"] == p and e["topicos_rotulados"]),
                  key=lambda e: e["seed"])
    if cand:
        exemplos[p] = cand[0]
if exemplos:
    fig, axs = plt.subplots(len(cols), len(exemplos), figsize=(c.LARGURA, 14 * c.CM), sharex=True, squeeze=False)
    meio = pd.Timedelta(days=15 * c.PASSO_MESES)
    for j, (p, e) in enumerate(exemplos.items()):
        m = e["series_rotuladas"]
        rotm = m.anomalia
        janelas = rotm[rotm].index.get_level_values("fim")
        # até 3 tópicos rotulados com mais artigos nas janelas rotuladas
        tops = m[rotm].groupby(level="topico").n_artigos.sum().nlargest(3).index
        for i, col in enumerate(cols):
            ax = axs[i, j]
            ax.axvspan(janelas.min() - meio, janelas.max() + meio, color="0.85", lw=0)
            for k, t in enumerate(tops):
                s = m.loc[t, col]
                ax.plot(s.index, s.values, ls=c.LINHAS[k], color=c.CINZAS[k], marker=c.MARCADORES[k], markevery=12,
                        label=f"tóp. {t}")
            if j == 0:
                ax.set_ylabel(rot[col])
            ax.tick_params(axis="x", rotation=90)
        axs[0, j].set_title(f"{NOME_PAD[p].lower()} (seed {e['seed']}, {e['periodo'][0]}–{e['periodo'][1]})",
                            fontsize=7.5, pad=16)
        axs[0, j].legend(frameon=False, fontsize=6.5, loc="lower center", bbox_to_anchor=(0.5, 0.98), ncol=3,
                         handlelength=1.8, columnspacing=0.6, handletextpad=0.3, title=None)
    for ax in axs[-1]:
        ax.set_xlabel("fim da janela")
        ax.xaxis.set_major_locator(__import__("matplotlib").dates.YearLocator(2))
        ax.xaxis.set_major_formatter(__import__("matplotlib").dates.DateFormatter("%Y"))
    fig.align_ylabels(axs[:, 0])
    fig.tight_layout()
    c.salvar_figura(fig, "fig_e2_exemplos_injecao", SUF); plt.close(fig)

c.salvar_meta("e2", {"params": c.params_efetivos(), "duracao": DURACAO, "intensidade": INTENSIDADE,
                     "formas": sorted(bruto.forma.unique()), "execucoes": len(execs),
                     "segundos_por_execucao_mediana": float(np.median([e["segundos"] for e in execs])) if execs else None,
                     "exemplos_figura": {p: e["seed"] for p, e in exemplos.items()}}, SUF)
log(f"E2 (tabelas) concluído em {log.decorrido():.0f}s")
