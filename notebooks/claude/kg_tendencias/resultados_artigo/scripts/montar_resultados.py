"""Monta resultados_artigo/RESULTADOS.md a partir de tabelas/, artefatos/meta_*.json e dos textos
escritos à mão em scripts/textos/ (achados.md e ressalvas.md).

Uso: python montar_resultados.py
"""
import json

import pandas as pd

import comum as c

TXT = c.AQUI / "textos"


def meta(nome):
    p = c.ART / f"meta_{nome}.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def tabela(nome):
    p = c.TAB / f"{nome}.md"
    return p.read_text(encoding="utf-8").strip() if p.exists() else f"_(tabela `{nome}` não gerada — ver Ressalvas)_"


def fmt_t(seg):
    if seg is None:
        return "—"
    seg = int(seg)
    return f"{seg // 3600} h {seg % 3600 // 60:02d} min" if seg >= 3600 else f"{seg // 60} min {seg % 60:02d} s"


# ---------- sensibilidade à semente de hash (E1) ----------
def tabela_sens_hash():
    base = c.TAB / "tabela_2_atraso_sintetico.csv"
    outras = sorted((c.TAB / "sensibilidade_hash").glob("tabela_2_atraso_sintetico_hash*.csv"))
    if not base.exists() or not outras:
        return None
    ds = {"0": pd.read_csv(base)}
    ds.update({p.stem.split("_hash")[-1]: pd.read_csv(p) for p in outras})
    chave = ["Evento", "Detector"]
    out = ds["0"][chave].copy()
    for sinal in ["Estrutura", "Contagem"]:
        vals = pd.concat({h: d.set_index(chave)[sinal] for h, d in ds.items()}, axis=1)
        out[f"{sinal} (h=0)"] = vals["0"].values
        out[f"{sinal}: valores com h=0..{len(ds) - 1}"] = [
            ", ".join("—" if pd.isna(v) else f"{v:.0f}" for v in r) for r in vals.to_numpy()]
    md = c.pipe_table(out)
    return ("**Tabela 2s. Sensibilidade da Tabela 2 à semente de hash do Python (PYTHONHASHSEED)**\n\n" + md +
            f"\n\nMesma base sintética e SEED 42; só muda PYTHONHASHSEED ({len(ds)} valores). — = não detectado em 60 meses.")


def _csv(nome, suf):
    for p in [c.TAB / f"{nome}{suf}.csv", c.TAB / "variantes" / f"{nome}{suf}.csv"]:
        if p.exists():
            return pd.read_csv(p)
    return None


VARIANTES_E3 = [("Principal (hash 0, 12/1, tópicos)", ""), ("Semente de hash 1", "_hash1"), ("Semente de hash 2", "_hash2"),
                ("Janela 36 meses, passo 12", "_j36p12"), ("TF-IDF título + tópicos", "_tt"), ("MIN_METRICAS = 2", "_min2")]


def tabela_robustez():
    linhas = []
    for nome, suf in VARIANTES_E3:
        tt, t4, t4b = _csv("tabela_topicos_reais", suf), _csv("tabela_4_concordancia", suf), _csv("tabela_4b_antecedencia", suf)
        if tt is None or t4 is None:
            continue
        v = dict(zip(tt.Medida, tt.Valor))
        vida = next((val for k, val in v.items() if k.startswith("Vida útil (janelas)")), "")
        t4 = t4.set_index("Detector").reindex(["z-score", "CUSUM", "Kleinberg"])
        lin = {"Variante": nome, "Tópicos": v.get("Tópicos (linhagens) formados", ""),
               "Vida mediana (janelas)": vida.split(" / ")[2] if vida else "",
               "Similaridade média": str(v.get("Similaridade média dos casamentos (desvio)", "")).split(" ")[0],
               "Só estrutura / só contagem (z; C; K)": "; ".join(f"{int(r['Só estrutura'])}/{int(r['Só contagem'])}" for _, r in t4.iterrows())}
        if t4b is not None:
            g = t4b[t4b["Porte do tópico"].str.startswith("≥ 10")].set_index("Detector").reindex(["z-score", "CUSUM", "Kleinberg"])
            pct = lambda x: str(x).split("(")[-1].rstrip(")") if "(" in str(x) else str(x)
            lin["≥ 10 art./janela: estrutura antes / contagem antes (z; C; K)"] = "; ".join(
                f"{pct(r['Estrutura antes'])}/{pct(r['Contagem antes'])}" for _, r in g.iterrows())
        linhas.append(lin)
    if len(linhas) < 2:
        return None
    return ("**Tabela R. Robustez dos resultados reais (E3) a escolhas do pipeline**\n\n" + c.pipe_table(pd.DataFrame(linhas).fillna("")) +
            "\n\nCada linha refaz o E3 mudando uma escolha (as demais como na principal). Na janela 36/12 a vida é medida em janelas "
            "anuais (não comparável às demais) e o z-score/CUSUM usam hist = 4. MIN_METRICAS = 2 reaproveita comunidades e "
            "métricas da principal e só refaz a detecção. Colunas de alerta: Tabelas 4 e 4b de cada variante.")


def tabela_intensidade():
    partes_ = []
    for suf, inten in [("", 1.5), ("_int3", 3), ("_int6", 6)]:
        b = _csv("e2_execucoes_bruto", suf)
        if b is None:
            continue
        b = b[b.forma == "degrau"]
        for (p, d), g in b.groupby(["padrao", "detector"], sort=False):
            e, q = g[g.sinal == "estrutura"], g[g.sinal == "contagem"]
            partes_.append({"Intensidade": f"{inten:g}×", "Padrão": {"novos_grupos": "Novos grupos", "crescimento": "Crescimento", "volume": "Volume"}[p],
                            "Detector": d, "Sorteios": len(e),
                            "Detecção E / C": f"{e.atraso.notna().sum()}/{len(e)} · {q.atraso.notna().sum()}/{len(q)}",
                            "Estrutura: dentro / fora (mesmos tópicos)": f"{e.taxa_dentro.mean():.1%} / {e.taxa_fora_mesmos_topicos.mean():.1%}",
                            "Contagem: dentro / fora (mesmos tópicos)": f"{q.taxa_dentro.mean():.1%} / {q.taxa_fora_mesmos_topicos.mean():.1%}"})
    if len({x["Intensidade"] for x in partes_}) < 2:
        return None
    t = pd.DataFrame(partes_)
    ordem = {"Novos grupos": 0, "Crescimento": 1, "Volume": 2}
    t = t.sort_values(["Padrão", "Detector", "Intensidade"], key=lambda s: s.map(ordem) if s.name == "Padrão" else s)
    return ("**Tabela 3c. Efeito da intensidade da injeção (forma degrau)**\n\n" + c.pipe_table(t) +
            "\n\nIntensidade = multiplicador do nº de artigos clonados por ano em relação à produção anual da comunidade-alvo "
            "(1,5× = padrão do notebook 07). Dentro = taxa de alerta nos pares rotulados; fora = nos mesmos tópicos, fora do período.")


m1, m2, m3 = meta("e1"), meta("e2"), meta("e3")
p = (m3 or m1 or {}).get("params", {})
det = p.get("PARAMS_DETECTORES", {})

import time
n_e2 = len(list((c.ART / "e2_execucoes").glob("degrau_*.pkl")))
aviso = ("" if n_e2 >= 30 else
         f"> **VERSÃO PROVISÓRIA** — gerada em {time.strftime('%d/%m %H:%M')} com {n_e2} de 30 execuções do E2 (forma degrau). "
         "E1 e E3 estão completos; os números do E2 (Tabelas 3, 3b, E2 e figura e2) ainda vão mudar.\n")
partes = ["# Resultados experimentais — tendências temáticas em redes de coautoria\n", aviso,
          "Gerado por `scripts/montar_resultados.py`. Tabelas também em `tabelas/*.csv`; figuras em `figuras/` (PNG 300 dpi e PDF).\n"]

# 1. Parâmetros
partes.append("## 1. Parâmetros efetivamente usados\n")
linhas = [
    ("Recorte real (E2, E3)", f"{c.RECORTE} — `{c.ARQUIVO_DADOS.relative_to(c.REPO)}`"),
    ("Artigos (E3)", f"{m3['n_artigos']:,}".replace(",", ".") if m3 else "—"),
    ("Artigos (E1, sintético)", f"{m1['n_artigos']:,}".replace(",", ".") if m1 else "—"),
    ("Janela / passo", f"{p.get('JANELA_MESES')} meses / {p.get('PASSO_MESES')} mês"),
    ("Leiden", f"modularidade ponderada, resolução {p.get('LEIDEN_RESOLUCAO')}, seed {p.get('SEED')}, "
               f"comunidades com ≥ {p.get('MIN_TAM_COMUNIDADE')} autores (networkx `leiden_communities`)"),
    ("Texto do TF-IDF", f"{c.TEXTO_TFIDF} (E2, E3); vocabulário sintético do gerador (E1)"),
    ("TF-IDF", f"`TfidfVectorizer(sublinear_tf=True)` ajustado sobre o documento de cada comunidade; top {p.get('TOP_TERMOS')} termos"),
    ("Casamento", f"max(Jaccard dos temas, Jaccard dos membros) com o perfil do tópico ≥ {p.get('JACCARD_LIMIAR')}"),
    ("Métricas estruturais", ", ".join(p.get("METRICAS", [])) + "; contagem: n_artigos"),
    ("z-score", f"limiar {det.get('zscore', {}).get('limiar')}, hist {det.get('zscore', {}).get('hist')} janelas "
                f"(4 × 12, ajustado ao passo 1), min_hist {det.get('zscore', {}).get('min_hist')}"),
    ("CUSUM", f"k {det.get('cusum', {}).get('k')}, h {det.get('cusum', {}).get('h')}, hist {det.get('cusum', {}).get('hist')}, "
              f"min_hist {det.get('cusum', {}).get('min_hist')} (sobre o z-score)"),
    ("Kleinberg", f"s {det.get('kleinberg', {}).get('s_fator')}, γ {det.get('kleinberg', {}).get('gamma')} (só métricas de contagem)"),
    ("Piso do desvio-padrão", ", ".join(f"{k} {v}" for k, v in p.get("PISO_STD", {}).items())),
    ("Alerta estrutural", f"≥ {p.get('MIN_METRICAS')} métrica em explosão na janela (por detector)"),
    ("Sementes", f"SEED {p.get('SEED')} (gerador sintético, Leiden, anonimização); E2: seeds 0–9 sorteiam período e "
                 f"comunidade-alvo; PYTHONHASHSEED = {p.get('PYTHONHASHSEED')}"),
    ("E2", (f"duração {m2['duracao']} anos, intensidade {m2['intensidade']}, formas {', '.join(m2['formas'])}, "
            f"{m2['execucoes']} execuções" if m2 else "—")),
    ("Tempo de execução", "; ".join(x for x in [
        f"E1 {fmt_t(m1['segundos'])}" if m1 else "",
        f"E2 {fmt_t(m2['segundos_por_execucao_mediana'])} por execução (mediana), 8 em paralelo" if m2 and m2.get("segundos_por_execucao_mediana") else "",
        f"E3 {fmt_t(m3['segundos_pipeline'])} (pipeline 01→06)" if m3 else "",
        "E3b (antecedência) < 1 min"] if x)),
    ("Ambiente", "Python 3.12 (.venv do repositório), 12 núcleos, 62 GB RAM"),
]
partes.append(c.pipe_table(pd.DataFrame(linhas, columns=["Item", "Valor"])) + "\n")

# 2. Tabelas
partes.append("## 2. Tabelas\n")
partes.append("### E1 — dados sintéticos\n")
for n in ["tabela_pureza_sintetico", "tabela_2_atraso_sintetico"]:
    partes.append(tabela(n) + "\n")
s = tabela_sens_hash()
if s:
    partes.append(s + "\n")
partes.append("### E2 — benchmark semissintético\n")
for n in ["tabela_3_semissintetico", "tabela_3b_taxa_alerta", "tabela_e2_execucoes"]:
    partes.append(tabela(n) + "\n")
if (c.TAB / "tabela_3x_semissintetico_rampa_pulso.md").exists():
    partes.append(tabela("tabela_3x_semissintetico_rampa_pulso") + "\n")
ti = tabela_intensidade()
if ti:
    partes.append(ti + "\n")
partes.append("### E3 — dados reais\n")
for n in ["tabela_5_1_descritivas", "tabela_topicos_reais", "tabela_4_concordancia", "tabela_4b_antecedencia",
          "tabela_casos_reais", "tabela_casos_reais_grandes"]:
    partes.append(tabela(n) + "\n")

tr = tabela_robustez()
if tr:
    partes.append(tr + "\n")

if (c.TAB / "tabela_6_preditivo.md").exists():
    partes.append("### E4 — poder preditivo (exploratório, acrescentado depois)\n")
    for n in ["tabela_6_preditivo", "tabela_6b_delta_auc"]:
        partes.append(tabela(n) + "\n")

# 3. Figuras
partes.append("## 3. Figuras\n")
figs = [
    ("fig_e1_series_eventos", "Métricas estruturais e contagem de artigos dos tópicos encontrados que correspondem aos três eventos sintéticos; linhas verticais marcam o início de cada evento.",
     "Séries mensais (janelas de 12 meses) de novos autores, nº de comunidades, crescimento da maior comunidade e nº de artigos do principal tópico encontrado de cada evento (estrutural, volume, nascimento)."),
    ("fig_e2_exemplos_injecao", "Exemplo de anomalia injetada por padrão no recorte UFSC anonimizado; a faixa cinza marca as janelas rotuladas como anômalas.",
     "Para o primeiro sorteio de cada padrão (novos grupos, crescimento, volume), as quatro métricas dos até três tópicos que receberam mais artigos clonados."),
    ("fig_e3a_linha_do_tempo", "Linha do tempo dos alertas nos tópicos com mais alertas no recorte UFSC (▲ estrutura, ○ contagem; z = z-score, C = CUSUM, K = Kleinberg).",
     "Para os 20 tópicos com mais alertas, em que janelas cada detector disparou pelo sinal estrutural e pelo de contagem."),
    ("fig_e3b_heatmap", "Número de detectores em alerta estrutural por tópico e janela (40 tópicos com mais alertas).",
     "Mapa tópico × fim da janela em tons de cinza (0 a 3 detectores), mostrando quando os alertas estruturais se concentram."),
    ("fig_e3c_series_casos", "Séries das métricas de três tópicos com mais janelas em alerta só estrutural; círculos marcam essas janelas.",
     "Ilustra os casos da Tabela C: tópicos minúsculos (1–3 artigos/janela) em que o alerta só estrutural vem da simples presença de uma comunidade."),
    ("fig_e3d_series_casos_grandes", "Séries das métricas de dois tópicos com ≥ 10 artigos/janela em que o alerta estrutural mais vezes antecedeu o de contagem (▲ alerta estrutural, ○ alerta de contagem, qualquer detector).",
     "Casos da Tabela C2: o aumento de comunidades e de autores novos precede o pico de artigos em alguns episódios, mas os alertas são frequentes nos dois sinais."),
]
if (c.FIG / "fig_e4_auc_preditivo.png").exists():
    figs.append(("fig_e4_auc_preditivo", "AUC da previsão de crescimento ≥ 50% em 12 meses por ano de teste, com variáveis de contagem, de estrutura e ambas (HistGradientBoosting).",
                 "Compara o poder preditivo das séries estruturais com o da contagem de artigos, para tópicos com ≥ 3 e ≥ 10 artigos/janela."))
for nome, leg, oque in figs:
    ok = (c.FIG / f"{nome}.png").exists()
    partes.append(f"- **`figuras/{nome}.png` / `.pdf`**{'' if ok else ' — _não gerada_'}  \n"
                  f"  Legenda sugerida: {leg}  \n  O que mostra: {oque}")
partes.append("")

# 4 e 5. textos escritos à mão
for titulo, arq in [("## 4. Principais achados", "achados.md"), ("## 5. Ressalvas", "ressalvas.md")]:
    partes.append(titulo + "\n")
    f = TXT / arq
    partes.append(f.read_text(encoding="utf-8").strip() + "\n" if f.exists() else "_(pendente)_\n")

(c.SAIDA / "RESULTADOS.md").write_text("\n".join(partes), encoding="utf-8")
print("RESULTADOS.md escrito")
