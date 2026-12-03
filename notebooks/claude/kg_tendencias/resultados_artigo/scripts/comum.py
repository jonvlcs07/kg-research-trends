"""Configuração compartilhada pelos scripts dos experimentos do artigo.

Nada aqui altera arquivos do pipeline: o `config` é importado e seus atributos são
sobrescritos só em memória, e `KG_ARTEFATOS` aponta para resultados_artigo/artefatos/.
"""
import json
import os
import sys
import time
from pathlib import Path

# A ordem de iteração de sets de strings depende da semente de hash do Python e muda o resultado
# do Leiden/casamento entre execuções. Fixa a semente re-executando o processo (sem mudar o pipeline).
HASHSEED = os.environ.get("KG_HASHSEED", "0")
if os.environ.get("PYTHONHASHSEED") != HASHSEED:
    os.execve(sys.executable, [sys.executable] + sys.argv, {**os.environ, "PYTHONHASHSEED": HASHSEED})

# Variantes (robustez/sensibilidade) por variável de ambiente; cada uma ganha um sufixo próprio nas saídas,
# que vão para tabelas/variantes/ e figuras/variantes/ — as rodadas principais nunca são sobrescritas.
VAR_JANELA = int(os.environ.get("KG_JANELA", "12"))
VAR_PASSO = int(os.environ.get("KG_PASSO", "1"))
VAR_TEXTO = os.environ.get("KG_TEXTO", "topicos")            # topicos | titulo_topicos
VAR_MIN_METRICAS = os.environ.get("KG_MIN_METRICAS")         # None = padrão do config
VAR_INTENSIDADE = float(os.environ.get("KG_INTENSIDADE", "1.5"))  # só E2
SUF_VAR = "".join([
    "" if HASHSEED == "0" else f"_hash{HASHSEED}",
    "" if (VAR_JANELA, VAR_PASSO) == (12, 1) else f"_j{VAR_JANELA}p{VAR_PASSO}",
    "" if VAR_TEXTO == "topicos" else "_tt",
    "" if VAR_MIN_METRICAS is None else f"_min{VAR_MIN_METRICAS}",
    "" if VAR_INTENSIDADE == 1.5 else f"_int{VAR_INTENSIDADE:g}",
])
SUF_HASH = SUF_VAR   # nome antigo, mantido nos scripts
AQUI = Path(__file__).resolve().parent
SAIDA = AQUI.parent                      # resultados_artigo/
PIPELINE = SAIDA.parent                  # notebooks/claude/kg_tendencias/
REPO = PIPELINE.parents[2]
ART = SAIDA / "artefatos"
TAB, FIG, LOG = SAIDA / "tabelas", SAIDA / "figuras", SAIDA / "logs"
for p in (ART, TAB, FIG, LOG):
    p.mkdir(parents=True, exist_ok=True)

os.environ["KG_ARTEFATOS"] = str(ART)    # antes de importar config
sys.path.insert(0, str(PIPELINE))
os.chdir(PIPELINE)                       # caminhos relativos do pipeline, se houver

import config as cfg  # noqa: E402
from nbfuncs import carregar_funcoes  # noqa: E402

assert Path(cfg.ART).resolve() == ART.resolve(), cfg.ART

# ---------------- parâmetros escolhidos pelo autor ----------------
RECORTE = "UFSC 10 anos"
ARQUIVO_DADOS = REPO / "data/raw/openalex_ufsc_artigos_2016-11-22_2026-11-22.parquet"
TEXTO_TFIDF = ("tópicos OpenAlex (coluna `topicos`, concatenados)" if VAR_TEXTO == "topicos"
               else "título + tópicos OpenAlex")
JANELA_MESES, PASSO_MESES = VAR_JANELA, VAR_PASSO
FATOR_HIST = 12 // PASSO_MESES           # passo 12 → 1: hist × 12 (README); passo 12: hist original

PARAMS = {
    "JANELA_MESES": JANELA_MESES,
    "PASSO_MESES": PASSO_MESES,
    "PARAMS_DETECTORES": {
        "zscore": {**cfg.PARAMS_DETECTORES["zscore"], "hist": cfg.PARAMS_DETECTORES["zscore"]["hist"] * FATOR_HIST},
        "cusum": {**cfg.PARAMS_DETECTORES["cusum"], "hist": cfg.PARAMS_DETECTORES["cusum"]["hist"] * FATOR_HIST},
        "kleinberg": dict(cfg.PARAMS_DETECTORES["kleinberg"]),
    },
}
if VAR_MIN_METRICAS is not None:
    PARAMS["MIN_METRICAS"] = int(VAR_MIN_METRICAS)
for k, v in PARAMS.items():              # sobrescreve só em memória (07 lê cfg.*)
    setattr(cfg, k, v)

NOME_DET = {"zscore": "z-score", "cusum": "CUSUM", "kleinberg": "Kleinberg"}


def params_efetivos() -> dict:
    """Todos os parâmetros do pipeline em vigor neste processo."""
    nomes = ["SEED", "JANELA_MESES", "PASSO_MESES", "LEIDEN_RESOLUCAO", "MIN_TAM_COMUNIDADE", "TOP_TERMOS",
             "JACCARD_LIMIAR", "PARAMS_DETECTORES", "PISO_STD", "MIN_METRICAS", "METRICAS"]
    return {**{n: getattr(cfg, n) for n in nomes}, "PYTHONHASHSEED": os.environ.get("PYTHONHASHSEED")}


# ---------------- dados reais ----------------
def carregar_ufsc(anos: tuple[int, int] | None = None):
    """Converte o parquet da UFSC no formato do 00 e lê com `carregar_csv` do próprio notebook.

    texto = tópicos OpenAlex separados por espaço; autores separados por '|'.
    """
    import pandas as pd
    df = pd.read_parquet(ARQUIVO_DADOS)
    if anos:
        df = df[df.ano.between(*anos)]
    SEP = "|"   # há nomes com ';' no OpenAlex; '|' não aparece em nenhum nome
    tem_sep = df.autores.map(lambda xs: any(SEP in a for a in xs)).sum()
    if tem_sep:
        raise ValueError(f"{tem_sep} artigos com '{SEP}' em nome de autor — separador ambíguo")
    sufx = "" if VAR_TEXTO == "topicos" else "_tt"
    csv = ART / (f"ufsc_pipeline{sufx}.csv" if not anos else f"ufsc_pipeline{sufx}_{anos[0]}_{anos[1]}.csv")
    texto = df.topicos.map(" ".join)
    if VAR_TEXTO == "titulo_topicos":
        texto = df.titulo.fillna("") + " " + texto
    pd.DataFrame({"paper_id": df.id, "data_publicacao": df.data_publicacao, "ano": df.ano,
                  "autores": df.autores.map(SEP.join), "texto": texto}).to_csv(csv, index=False)
    return carregar_funcoes("00_dados.ipynb").carregar_csv(csv, sep_autores=SEP)


# ---------------- pipeline 01→04 com parâmetros explícitos ----------------
def rodar_01_04(artigos, f01, f02, f03, f04, log=print):
    """Mesmo encadeamento das células de execução dos notebooks 01–04, com cronometragem."""
    import pandas as pd
    t = time.time()
    jans = f01.janelas_deslizantes(artigos.data_publicacao.min(), artigos.data_publicacao.max(),
                                   cfg.JANELA_MESES, cfg.PASSO_MESES)
    grafos = [f01.get_temporal_graph(artigos, i, f) for i, f in jans]
    log(f"  01 janelas: {len(grafos)} grafos em {time.time() - t:.0f}s"); t = time.time()
    coms = pd.DataFrame([r for G in grafos for r in f02.comunidades_da_janela(
        G, artigos, cfg.LEIDEN_RESOLUCAO, cfg.SEED, cfg.MIN_TAM_COMUNIDADE)])
    modelo = f02.fit_theme_model(coms["doc"])
    coms["temas"] = [f02.extract_theme(c, modelo, cfg.TOP_TERMOS) for c in coms.to_dict("records")]
    coms = coms.drop(columns="doc")
    log(f"  02 leiden+tfidf: {len(coms)} comunidades em {time.time() - t:.0f}s"); t = time.time()
    coms = f03.casar_comunidades(coms, cfg.JACCARD_LIMIAR, cfg.TOP_TERMOS)
    log(f"  03 casamento: {coms.topico.nunique()} tópicos em {time.time() - t:.0f}s"); t = time.time()
    metricas = f04.metricas_por_topico(coms)
    log(f"  04 métricas: {len(metricas)} linhas em {time.time() - t:.0f}s")
    return grafos, coms, metricas


def detectar(metricas, f05):
    """Alertas estruturais (05) e de contagem (06) com os parâmetros em vigor."""
    estr = f05.alerta_estrutural(f05.aplicar_detectores(metricas, cfg.METRICAS, cfg.PARAMS_DETECTORES,
                                                        cfg.PISO_STD), cfg.MIN_METRICAS)
    cont = f05.aplicar_detectores(metricas, ["n_artigos"], cfg.PARAMS_DETECTORES, cfg.PISO_STD).droplevel(1, axis=1)
    return estr, cont


# ---------------- saídas ----------------
class Log:
    """Escreve no terminal e em logs/<nome>.log."""

    def __init__(self, nome: str):
        self.f = open(LOG / f"{nome}.log", "a", encoding="utf-8")
        self.t0 = time.time()
        self(f"===== {time.strftime('%Y-%m-%d %H:%M:%S')} · {nome} · argv={sys.argv[1:]}")

    def __call__(self, *msg):
        s = " ".join(str(m) for m in msg)
        print(s, flush=True)
        self.f.write(s + "\n"); self.f.flush()

    def decorrido(self) -> float:
        return time.time() - self.t0


def pipe_table(df) -> str:
    """DataFrame → tabela Markdown com pipes (sem depender do `tabulate`). NaN vira célula vazia."""
    import pandas as pd

    def cel(v):
        if v is None or (isinstance(v, float) and pd.isna(v)):
            return ""
        if isinstance(v, float):
            return f"{v:.0f}" if v.is_integer() else f"{v:.2f}"
        return str(v).replace("|", "\\|")
    linhas = [[str(x) for x in df.columns]] + [[cel(v) for v in r] for r in df.itertuples(index=False)]
    w = [max(len(l[i]) for l in linhas) for i in range(len(df.columns))]
    fmt = lambda l: "| " + " | ".join(x.ljust(w[i]) for i, x in enumerate(l)) + " |"
    return "\n".join([fmt(linhas[0]), "| " + " | ".join("-" * x for x in w) + " |"] + [fmt(l) for l in linhas[1:]])


def _pasta(base: Path, sufixo: str) -> Path:
    """Saídas principais em base/; testes em base/teste/; variantes em base/variantes/."""
    p = base if not sufixo else base / ("teste" if sufixo.startswith("_teste") else "variantes")
    p.mkdir(parents=True, exist_ok=True)
    return p


def salvar_tabela(df, nome: str, titulo: str, nota: str = "", sufixo: str = ""):
    """Grava tabelas/<nome>.csv e .md (pipe table). `df` já com as colunas finais."""
    nome = nome + sufixo
    pasta = _pasta(TAB, sufixo)
    df.to_csv(pasta / f"{nome}.csv", index=False)
    md = f"**{titulo}**\n\n" + pipe_table(df) + (f"\n\n{nota}" if nota else "") + "\n"
    (pasta / f"{nome}.md").write_text(md, encoding="utf-8")
    return md


def salvar_meta(nome: str, dados: dict, sufixo: str = ""):
    (SAIDA / "artefatos" / f"meta_{nome}{sufixo}.json").write_text(
        json.dumps(dados, ensure_ascii=False, indent=2, default=str), encoding="utf-8")


# ---------------- estilo das figuras ----------------
CM = 1 / 2.54
LARGURA = 16 * CM
MARCADORES = ["o", "s", "^", "D", "v", "P", "X"]
LINHAS = ["-", "--", ":", "-."]
CINZAS = ["0.0", "0.35", "0.6", "0.2", "0.5"]


def estilo():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({
        "font.size": 9, "axes.labelsize": 9, "xtick.labelsize": 8, "ytick.labelsize": 8,
        "legend.fontsize": 8, "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": True, "grid.color": "0.88", "grid.linewidth": 0.5, "lines.linewidth": 1.2,
        "lines.markersize": 3.5, "savefig.dpi": 300, "pdf.fonttype": 42, "font.family": "DejaVu Sans",
    })
    return plt


def salvar_figura(fig, nome: str, sufixo: str = ""):
    for ext in ("png", "pdf"):
        fig.savefig(_pasta(FIG, sufixo) / f"{nome}{sufixo}.{ext}", dpi=300, bbox_inches="tight")


ROTULO_METRICA = {"novos_autores": "novos autores", "n_comunidades": "nº de comunidades",
                  "cresc_maior": "cresc. maior com.", "n_artigos": "nº de artigos"}
