# Tendências temáticas em redes de coautoria

Pipeline em notebooks curtos, numerados e encadeados. Cada um define funções (célula com tag `funcoes`), executa, salva em `artefatos/` e termina numa **análise final** única.

## Funções principais

| Função | Notebook | Entra → Sai |
|---|---|---|
| `janelas_deslizantes(data_min, data_max, tamanho, passo)` | 01 | datas → janelas mensais `(inicio, fim)` |
| `get_temporal_graph(tabela, inicio, fim)` | 01 | tabela de artigos + meses `AAAA-MM-01` → grafo de coautoria da janela |
| `extract_theme(comunidade, modelo, top_k)` | 02 | comunidade → lista de temas (TF‑IDF) |
| `track_community(a, b, limiar)` | 03 | duas comunidades → são a mesma? (Jaccard de temas ou membros) |
| `new_authors`, `n_communities`, `largest_growth`, `n_articles` | 04 | comunidades de um tópico → métrica |
| `detect_zscore`, `detect_cusum`, `detect_kleinberg` | 05 | série temporal → série booleana de explosão |
| `swap_names(artigos, frac, mapa)` | 07 | troca nomes de autores/artigos (frac=1: anonimiza; em clones: cria autores novos) |
| `select_anomaly_period(anos, duracao, aquecimento)` | 07 | escolhe `(inicio, fim)` com histórico suficiente antes |
| `inject_pattern(artigos, pool, periodo, padrao, forma, intensidade)` | 07 | clona artigos do alvo no período com o swap do padrão |
| `gerar_serie_metrica(artigos, padrao, ...)` | 07 | tabela existente → séries de métricas com anomalia rotulada |

## Notebooks

| # | Notebook | Saída |
|---|----------|-------|
| 00 | `00_dados` — CSV real ou sintético com eventos conhecidos | `artigos.pkl`, `eventos.pkl` |
| 01 | `01_janelas` — janelas mensais deslizantes (`JANELA_MESES`, `PASSO_MESES`) | `grafos.pkl` |
| 02 | `02_leiden` — Leiden por janela + temas TF‑IDF | `comunidades.pkl` |
| 03 | `03_casamento` — linhagens (tópicos) via `track_community` | `comunidades_topicos.pkl` |
| 04 | `04_metricas` — 3 métricas estruturais + contagem de artigos | `metricas.pkl` |
| 05 | `05_deteccao` — 3 detectores, alerta estrutural por detector | `flags_estrutura.pkl`, `alertas_estrutura.pkl` |
| 06 | `06_comparacao` — mesmos detectores sobre a contagem; comparação | — |
| 07 | `07_gerador_anomalias` — benchmark semissintético: injeta `novos_grupos`, `crescimento` ou `volume` | `series_anomalas.pkl` |

Parâmetros em `config.py`. `nbfuncs.carregar_funcoes("05_deteccao.ipynb")` importa as funções de um notebook (usado nos testes e no 06).

## Rodar
```bash
pip install -r requirements.txt
jupyter lab            # execute 00 → 06 em ordem
pytest                 # unitários por notebook + integração (roda os 8 notebooks em ~5 s)
```

## Dados reais
Em `config.py`, aponte `FONTE_DADOS` para um CSV com `paper_id, data_publicacao, autores, texto` (autores separados por `;`; texto = título + resumo ou palavras‑chave). Sem `data_publicacao`, a coluna `ano` vira 1º de janeiro e só faz sentido usar `PASSO_MESES = 12`. Sem `topico_real`, a avaliação contra eventos do 06 é pulada e o resto roda igual.

## Janelas mensais
O tempo é medido em meses: cada janela é `(inicio, fim)` com Timestamps no dia 1 do mês, e `fim` rotula a janela em todas as tabelas.
Com `JANELA_MESES = 36` e `PASSO_MESES = 12` o resultado é o mesmo das antigas janelas anuais de 3 anos. Para uma janela nova por mês use `PASSO_MESES = 1`;
como os detectores medem histórico em nº de janelas (`hist` em `PARAMS_DETECTORES`), aumente `hist` na mesma proporção. Atrasos de detecção (06 e 07) são em meses.

