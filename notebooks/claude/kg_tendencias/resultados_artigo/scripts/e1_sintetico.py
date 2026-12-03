"""E1 — dados sintéticos (gerador do 00, EVENTOS_PADRAO, SEED 42): pureza, Tabela 2, figura das séries.

Uso: python e1_sintetico.py [--anos 2008 2012]   (--anos = teste rápido; saídas ganham sufixo _teste)
"""
import argparse
import pickle

import pandas as pd

import comum as c

ap = argparse.ArgumentParser()
ap.add_argument("--anos", nargs=2, type=int)
args = ap.parse_args()
SUF = ("_teste" if args.anos else "") + c.SUF_HASH
log = c.Log("e1_sintetico" + SUF)
log("parâmetros:", c.params_efetivos())

f00, f01, f02, f03, f04, f05, f06 = (c.carregar_funcoes(n) for n in [
    "00_dados.ipynb", "01_janelas.ipynb", "02_leiden.ipynb", "03_casamento.ipynb", "04_metricas.ipynb",
    "05_deteccao.ipynb", "06_comparacao.ipynb"])

kw = {"anos": range(args.anos[0], args.anos[1] + 1)} if args.anos else {}
artigos, eventos = f00.gerar_sintetico(seed=c.cfg.SEED, **kw)   # eventos = EVENTOS_PADRAO
log(f"{len(artigos)} artigos, {artigos.autores.explode().nunique()} autores; eventos:\n{eventos.to_string()}")
grafos, coms, metricas = c.rodar_01_04(artigos, f01, f02, f03, f04, log)
estr, cont = c.detectar(metricas, f05)
mapa = f03.pureza(coms, artigos)
with open(c.ART / f"e1{SUF}.pkl", "wb") as fh:
    pickle.dump({"artigos": artigos, "eventos": eventos, "coms": coms, "metricas": metricas,
                 "estr": estr, "cont": cont, "mapa": mapa}, fh)

# ---------- Tabela de pureza ----------
vida = coms.groupby("topico").agg(janelas=("fim", "nunique"), artigos=("n_artigos", "sum"),
                                  temas=("temas", lambda ts: " ".join(f03.assinatura(list(ts), 6))))
tp = vida.join(mapa).reset_index().sort_values(["topico_real", "artigos"], ascending=[True, False])
tp = tp.rename(columns={"topico": "Tópico encontrado", "topico_real": "Tópico real", "pureza": "Pureza",
                        "janelas": "Nº de janelas", "temas": "Temas dominantes (top 6)"})
tp = tp[["Tópico encontrado", "Tópico real", "Pureza", "Nº de janelas", "Temas dominantes (top 6)"]]
tp["Pureza"] = tp["Pureza"].map("{:.2f}".format)
pond = (vida.join(mapa).eval("pureza * artigos").sum() / vida.artigos.sum())
nota = (f"{len(tp)} tópicos encontrados para {artigos.topico_real.nunique()} tópicos reais. "
        f"Pureza média {mapa.pureza.mean():.2f}; ponderada por artigos {pond:.2f}; mínima {mapa.pureza.min():.2f}. "
        f"Pureza = fração dos artigos do tópico encontrado que pertencem ao tópico real majoritário.")
c.salvar_tabela(tp, "tabela_pureza_sintetico", "Tabela P. Pureza dos tópicos encontrados nos dados sintéticos", nota, SUF)
log(nota)

# ---------- Tabela 2 ----------
av = f06.avaliar_eventos(eventos, mapa, estr, cont, horizonte=60).reset_index()
nome_ev = {"estrutural": "Estrutural", "volume": "Volume", "nascimento": "Nascimento"}
t2 = pd.DataFrame({"Evento": av.evento.map(nome_ev) + " (" + av.ano.astype(str) + ")",
                   "Detector": av.detector.map(c.NOME_DET),
                   "Estrutura": av.estrutura, "Contagem": av.contagem})
ordem_det = {"z-score": 0, "CUSUM": 1, "Kleinberg": 2}
t2 = t2.assign(_o=av.evento.map({"estrutural": 0, "volume": 1, "nascimento": 2}) * 10 + t2.Detector.map(ordem_det))
t2 = t2.sort_values("_o").drop(columns="_o")
c.salvar_tabela(t2, "tabela_2_atraso_sintetico",
                "Tabela 2. Atraso do 1º alerta (meses) nos eventos sintéticos",
                "Atraso = meses entre 1º de janeiro do ano do evento e o fim da 1ª janela em alerta de um tópico "
                "encontrado cujo tópico real é o do evento; vazio = não detectado em 60 meses.", SUF)
log(t2.to_string())

# ---------- Figura ----------
plt = c.estilo()
cols = ["novos_autores", "n_comunidades", "cresc_maior", "n_artigos"]
rot = {"novos_autores": "novos autores", "n_comunidades": "comunidades", "cresc_maior": "cresc. maior", "n_artigos": "artigos"}
fig, axs = plt.subplots(len(cols), 1, figsize=(c.LARGURA, 13 * c.CM), sharex=True)
escolhidos = {}
for j, ev in enumerate(eventos.itertuples()):
    cand = vida.join(mapa)
    cand = cand[cand.topico_real == ev.topico]
    if cand.empty:
        continue
    k = cand.artigos.idxmax()                    # tópico encontrado principal do evento
    escolhidos[ev.tipo] = int(k)
    ini = pd.Timestamp(year=int(ev.ano), month=1, day=1)
    for ax, col in zip(axs, cols):
        s = metricas.loc[k, col]
        ax.plot(s.index, s.values, ls=c.LINHAS[j], color=c.CINZAS[j], marker=c.MARCADORES[j], markevery=12,
                label=f"{nome_ev[ev.tipo].lower()} (tópico {k})")
        ax.axvline(ini, ls=c.LINHAS[j], color=c.CINZAS[j], lw=1.0)
for ax, col in zip(axs, cols):
    ax.set_ylabel(rot[col])
axs[0].legend(ncol=3, frameon=False, loc="lower left", bbox_to_anchor=(0, 1.0))
axs[-1].set_xlabel("fim da janela")
fig.align_ylabels(axs)
fig.tight_layout()
c.salvar_figura(fig, "fig_e1_series_eventos", SUF); plt.close(fig)

c.salvar_meta("e1", {"params": c.params_efetivos(), "n_artigos": len(artigos), "anos": args.anos,
                     "eventos": eventos.to_dict("records"), "topicos_figura": escolhidos,
                     "segundos": round(log.decorrido())}, SUF)
log(f"E1 concluído em {log.decorrido():.0f}s")
