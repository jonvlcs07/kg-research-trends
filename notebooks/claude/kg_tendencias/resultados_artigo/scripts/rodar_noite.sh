#!/usr/bin/env bash
# Rodada noturna (~7 h com 10 processos), do mais valioso para o menos — se interromper, o principal já saiu:
#   1. E4  poder preditivo (estrutura × contagem)                    ~5 min
#   2. E3  com MIN_METRICAS=2 (só refaz a detecção)                   ~3 min
#   3. E3  robustez: hash 1, hash 2, janela 36/12, título+tópicos     ~40 min (4 em paralelo)
#   4. E2  degrau com intensidade 3 e 6 (10 sorteios × 3 padrões)    ~4 h
#   5. E2  rampa e pulso, intensidade 1,5 (5 sorteios × 3 padrões)   ~2 h
#   6. RESULTADOS.md e pacote_final.zip
# Uso (da raiz do repositório):  bash notebooks/claude/kg_tendencias/resultados_artigo/scripts/rodar_noite.sh
# Pode ser interrompido e rodado de novo: o E2 pula execuções já salvas; os demais passos são rápidos ou idempotentes.
# Uma etapa que falhar é registrada no log e as seguintes continuam.
set -uo pipefail
cd "$(dirname "$0")"
PY=../../../../../.venv/bin/python
LOG=../logs/rodar_noite.log
PROCS=${PROCS:-10}
etapa() { echo "[$(date '+%H:%M:%S')] $*" | tee -a "$LOG"; }
roda() { "$@" >> "$LOG" 2>&1 || etapa "  FALHOU: $* (ver $LOG)"; }

etapa "===== início (PROCS=$PROCS)"

etapa "1/6 E4 — poder preditivo"
roda $PY e4_preditivo.py

etapa "2/6 E3 com MIN_METRICAS=2"
KG_MIN_METRICAS=2 roda $PY e3_reais.py --pkl-base e3.pkl
KG_MIN_METRICAS=2 roda $PY e3b_antecedencia.py

etapa "3/6 E3 robustez (4 variantes em paralelo)"
( KG_HASHSEED=1 roda $PY e3_reais.py && KG_HASHSEED=1 roda $PY e3b_antecedencia.py ) &
( KG_HASHSEED=2 roda $PY e3_reais.py && KG_HASHSEED=2 roda $PY e3b_antecedencia.py ) &
( KG_JANELA=36 KG_PASSO=12 roda $PY e3_reais.py && KG_JANELA=36 KG_PASSO=12 roda $PY e3b_antecedencia.py ) &
( KG_TEXTO=titulo_topicos roda $PY e3_reais.py && KG_TEXTO=titulo_topicos roda $PY e3b_antecedencia.py ) &
wait

etapa "4/6 E2 degrau, intensidade 3 e 6"
KG_INTENSIDADE=3 roda $PY e2_semissintetico.py --formas degrau --sorteios 10 --procs "$PROCS"
KG_INTENSIDADE=6 roda $PY e2_semissintetico.py --formas degrau --sorteios 10 --procs "$PROCS"

etapa "5/6 E2 rampa e pulso (5 sorteios cada)"
roda $PY e2_semissintetico.py --formas rampa pulso --sorteios 5 --procs "$PROCS"

etapa "6/6 RESULTADOS.md e pacote_final.zip"
roda $PY montar_resultados.py
roda $PY - <<'EOF'
import zipfile, pathlib
raiz = pathlib.Path("..")
with zipfile.ZipFile(raiz / "pacote_final.zip", "w", zipfile.ZIP_DEFLATED) as z:
    z.write(raiz / "RESULTADOS.md", "RESULTADOS.md")
    for f in sorted((raiz / "figuras").glob("*.png")):
        z.write(f, f"figuras/{f.name}")
print("pacote_final.zip atualizado")
EOF
etapa "===== fim"
