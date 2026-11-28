"""Parâmetros compartilhados por todos os notebooks."""
import os
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
ART = Path(os.environ.get("KG_ARTEFATOS", RAIZ / "artefatos"))  # saídas intermediárias

# Dados: caminho de um CSV real (paper_id, ano, autores 'a1;a2', texto). None = sintético.
FONTE_DADOS = None
SEED = 42

# 01 · Janelas (em meses; os dados precisam da coluna data_publicacao)
JANELA_MESES = 36
PASSO_MESES = 12   # 1 = uma janela nova por mês. Os detectores (05) medem histórico em
                   # nº de janelas: com passo menor, aumente `hist` em PARAMS_DETECTORES.

# 02 · Leiden + TF-IDF
LEIDEN_RESOLUCAO = 1.0
MIN_TAM_COMUNIDADE = 3
TOP_TERMOS = 10

# 03 · Casamento
JACCARD_LIMIAR = 0.2

# 05 · Detecção de explosões
PARAMS_DETECTORES = {
    "zscore": {"limiar": 2.0, "hist": 4, "min_hist": 3},
    "cusum": {"k": 0.5, "h": 4.0, "hist": 4, "min_hist": 3},
    "kleinberg": {"s_fator": 2.0, "gamma": 1.0},
}
PISO_STD = {"novos_autores": 1.0, "n_comunidades": 1.0, "cresc_maior": 0.1, "n_artigos": 1.0}
MIN_METRICAS = 1    # alerta estrutural: nº mínimo de métricas em explosão na mesma janela

METRICAS = ["novos_autores", "n_comunidades", "cresc_maior"]
