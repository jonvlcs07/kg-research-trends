# Resultados experimentais — tendências temáticas em redes de coautoria


Gerado por `scripts/montar_resultados.py`. Tabelas também em `tabelas/*.csv`; figuras em `figuras/` (PNG 300 dpi e PDF).

## 1. Parâmetros efetivamente usados

| Item                    | Valor                                                                                                                            |
| ----------------------- | -------------------------------------------------------------------------------------------------------------------------------- |
| Recorte real (E2, E3)   | UFSC 10 anos — `data/raw/openalex_ufsc_artigos_2016-11-22_2026-11-22.parquet`                                                    |
| Artigos (E3)            | 55.473                                                                                                                           |
| Artigos (E1, sintético) | 1.060                                                                                                                            |
| Janela / passo          | 12 meses / 1 mês                                                                                                                 |
| Leiden                  | modularidade ponderada, resolução 1.0, seed 42, comunidades com ≥ 3 autores (networkx `leiden_communities`)                      |
| Texto do TF-IDF         | tópicos OpenAlex (coluna `topicos`, concatenados) (E2, E3); vocabulário sintético do gerador (E1)                                |
| TF-IDF                  | `TfidfVectorizer(sublinear_tf=True)` ajustado sobre o documento de cada comunidade; top 10 termos                                |
| Casamento               | max(Jaccard dos temas, Jaccard dos membros) com o perfil do tópico ≥ 0.2                                                         |
| Métricas estruturais    | novos_autores, n_comunidades, cresc_maior; contagem: n_artigos                                                                   |
| z-score                 | limiar 2.0, hist 48 janelas (4 × 12, ajustado ao passo 1), min_hist 3                                                            |
| CUSUM                   | k 0.5, h 4.0, hist 48, min_hist 3 (sobre o z-score)                                                                              |
| Kleinberg               | s 2.0, γ 1.0 (só métricas de contagem)                                                                                           |
| Piso do desvio-padrão   | novos_autores 1.0, n_comunidades 1.0, cresc_maior 0.1, n_artigos 1.0                                                             |
| Alerta estrutural       | ≥ 1 métrica em explosão na janela (por detector)                                                                                 |
| Sementes                | SEED 42 (gerador sintético, Leiden, anonimização); E2: seeds 0–9 sorteiam período e comunidade-alvo; PYTHONHASHSEED = 0          |
| E2                      | duração 3 anos, intensidade 1.5, formas degrau, pulso, rampa, 60 execuções                                                       |
| Tempo de execução       | E1 0 min 07 s; E2 36 min 27 s por execução (mediana), 8 em paralelo; E3 26 min 59 s (pipeline 01→06); E3b (antecedência) < 1 min |
| Ambiente                | Python 3.12 (.venv do repositório), 12 núcleos, 62 GB RAM                                                                        |

## 2. Tabelas

### E1 — dados sintéticos

**Tabela P. Pureza dos tópicos encontrados nos dados sintéticos**

| Tópico encontrado | Tópico real | Pureza | Nº de janelas | Temas dominantes (top 6)          |
| ----------------- | ----------- | ------ | ------------- | --------------------------------- |
| 6                 | 0           | 1.00   | 148           | t0w1 t0w14 t0w10 t0w12 t0w11 t0w4 |
| 1                 | 0           | 1.00   | 175           | t0w8 t0w7 t0w9 t0w2 t0w1 t0w12    |
| 3                 | 1           | 1.00   | 193           | t1w0 t1w13 t1w7 t1w1 t1w9 t1w10   |
| 9                 | 1           | 1.00   | 45            | t1w13 t1w0 t1w9 t1w3 t1w7 t1w10   |
| 4                 | 2           | 1.00   | 188           | t2w7 t2w1 t2w11 t2w4 t2w2 t2w10   |
| 5                 | 2           | 1.00   | 172           | t2w11 t2w0 t2w10 t2w9 t2w4 t2w14  |
| 0                 | 3           | 1.00   | 191           | t3w4 t3w13 t3w9 t3w14 t3w11 t3w5  |
| 2                 | 4           | 1.00   | 187           | t4w11 t4w4 t4w0 t4w2 t4w9 t4w12   |
| 11                | 4           | 1.00   | 26            | t4w6 t4w9 t4w13 t4w4 t4w5 t4w7    |
| 7                 | 5           | 1.00   | 70            | t5w2 t5w14 t5w10 t5w7 t5w1 t5w4   |
| 8                 | 5           | 1.00   | 21            | t5w0 t5w6 t5w2 t5w12 t5w14 t5w10  |
| 10                | 5           | 1.00   | 10            | t5w13 t5w11 t5w12 t5w5 t5w14 t5w2 |

12 tópicos encontrados para 6 tópicos reais. Pureza média 1.00; ponderada por artigos 1.00; mínima 1.00. Pureza = fração dos artigos do tópico encontrado que pertencem ao tópico real majoritário.

**Tabela 2. Atraso do 1º alerta (meses) nos eventos sintéticos**

| Evento            | Detector  | Estrutura | Contagem |
| ----------------- | --------- | --------- | -------- |
| Estrutural (2016) | z-score   | 17        | 19       |
| Estrutural (2016) | CUSUM     | 19        | 19       |
| Estrutural (2016) | Kleinberg | 10        | 39       |
| Volume (2015)     | z-score   | 0         | 1        |
| Volume (2015)     | CUSUM     | 11        | 2        |
| Volume (2015)     | Kleinberg | 0         | 0        |
| Nascimento (2019) | z-score   | 1         | 8        |
| Nascimento (2019) | CUSUM     | 8         | 8        |
| Nascimento (2019) | Kleinberg | 1         | 13       |

Atraso = meses entre 1º de janeiro do ano do evento e o fim da 1ª janela em alerta de um tópico encontrado cujo tópico real é o do evento; vazio = não detectado em 60 meses.

**Tabela 2s. Sensibilidade da Tabela 2 à semente de hash do Python (PYTHONHASHSEED)**

| Evento            | Detector  | Estrutura (h=0) | Estrutura: valores com h=0..4 | Contagem (h=0) | Contagem: valores com h=0..4 |
| ----------------- | --------- | --------------- | ----------------------------- | -------------- | ---------------------------- |
| Estrutural (2016) | z-score   | 17              | 17, 17, 17, 17, 17            | 19             | 19, 19, 19, 19, 19           |
| Estrutural (2016) | CUSUM     | 19              | 19, 19, 19, 19, 19            | 19             | 19, 19, 19, 19, 19           |
| Estrutural (2016) | Kleinberg | 10              | 10, 10, 10, 10, 10            | 39             | 39, 39, 39, 39, 39           |
| Volume (2015)     | z-score   | 0               | 0, 0, 0, 0, 0                 | 1              | 1, 1, 1, 1, 1                |
| Volume (2015)     | CUSUM     | 11              | 11, 25, 25, 11, 25            | 2              | 2, 2, 2, 2, 2                |
| Volume (2015)     | Kleinberg | 0               | 0, 0, 0, 0, 0                 | 0              | 0, 1, 1, 1, 1                |
| Nascimento (2019) | z-score   | 1               | 1, 1, 1, 1, 1                 | 8              | 8, 8, 8, 8, 8                |
| Nascimento (2019) | CUSUM     | 8               | 8, 8, 8, 8, 8                 | 8              | 8, 8, 8, 8, 8                |
| Nascimento (2019) | Kleinberg | 1               | 1, 1, 1, 1, 1                 | 13             | 13, 13, 13, 13, 13           |

Mesma base sintética e SEED 42; só muda PYTHONHASHSEED (5 valores). — = não detectado em 60 meses.

### E2 — benchmark semissintético

**Tabela 3. Detecção das anomalias injetadas (benchmark semissintético, forma degrau, intensidade 1.5)**

| Padrão       | Detector  | Detecção estrutura | Detecção contagem | Atraso estrutura (meses) | Atraso contagem (meses) | Alarmes fora da anomalia |
| ------------ | --------- | ------------------ | ----------------- | ------------------------ | ----------------------- | ------------------------ |
| Novos grupos | z-score   | 10/10              | 7/10              | 0                        | 1                       | 7984.8 / 8957.5          |
| Novos grupos | CUSUM     | 10/10              | 8/10              | 1                        | 2                       | 5700.4 / 6403.6          |
| Novos grupos | Kleinberg | 9/10               | 9/10              | 0                        | 0                       | 31775.7 / 26720.0        |
| Crescimento  | z-score   | 10/10              | 9/10              | 0                        | 3                       | 7941.2 / 8889.0          |
| Crescimento  | CUSUM     | 10/10              | 9/10              | 0.50                     | 1                       | 5691.7 / 6381.6          |
| Crescimento  | Kleinberg | 10/10              | 9/10              | 0                        | 0                       | 31682.0 / 26735.1        |
| Volume       | z-score   | 10/10              | 10/10             | 0.50                     | 2                       | 7961.0 / 8964.4          |
| Volume       | CUSUM     | 9/10               | 9/10              | 3                        | 1                       | 5693.6 / 6410.4          |
| Volume       | Kleinberg | 9/10               | 10/10             | 0                        | 0                       | 31844.7 / 26720.8        |

Recorte UFSC 10 anos anonimizado (swap_names frac=1); forma degrau, duração 3 anos, intensidade 1.5; cada sorteio (seed) escolhe o período e a comunidade-alvo. Detecção = sorteios em que algum tópico rotulado alertou dentro das janelas rotuladas. Atraso = mediana, entre os sorteios detectados, dos meses de 1º/jan do início do período até o fim da 1ª janela rotulada em alerta. Alarmes fora = média por série (sorteio) do nº de pares tópico × janela em alerta fora do rótulo, no formato estrutura / contagem (cada série tem 1408 tópicos × 110 janelas, em mediana).

**Tabela 3b. Taxa de alerta dentro e fora do período rotulado (linha de base do acaso)**

| Forma  | Padrão       | Detector  | Taxa dentro estrutura | Fora, todos estrutura | Fora, mesmos tópicos estrutura | Taxa dentro contagem | Fora, todos contagem | Fora, mesmos tópicos contagem |
| ------ | ------------ | --------- | --------------------- | --------------------- | ------------------------------ | -------------------- | -------------------- | ----------------------------- |
| Degrau | Novos grupos | z-score   | 8.8%                  | 5.1%                  | 8.5%                           | 13.3%                | 5.8%                 | 8.9%                          |
| Degrau | Novos grupos | CUSUM     | 7.3%                  | 3.7%                  | 6.6%                           | 10.2%                | 4.1%                 | 6.9%                          |
| Degrau | Novos grupos | Kleinberg | 37.9%                 | 20.5%                 | 23.6%                          | 28.0%                | 17.2%                | 17.3%                         |
| Degrau | Crescimento  | z-score   | 11.1%                 | 5.1%                  | 9.1%                           | 14.8%                | 5.7%                 | 9.6%                          |
| Degrau | Crescimento  | CUSUM     | 7.4%                  | 3.7%                  | 6.0%                           | 10.2%                | 4.1%                 | 7.7%                          |
| Degrau | Crescimento  | Kleinberg | 37.2%                 | 20.5%                 | 19.9%                          | 38.6%                | 17.3%                | 13.5%                         |
| Degrau | Volume       | z-score   | 8.7%                  | 5.1%                  | 8.6%                           | 15.0%                | 5.8%                 | 9.1%                          |
| Degrau | Volume       | CUSUM     | 5.9%                  | 3.7%                  | 5.5%                           | 9.6%                 | 4.1%                 | 7.3%                          |
| Degrau | Volume       | Kleinberg | 32.9%                 | 20.5%                 | 19.3%                          | 28.9%                | 17.2%                | 14.4%                         |
| Rampa  | Novos grupos | z-score   | 10.0%                 | 5.2%                  | 5.9%                           | 14.9%                | 5.8%                 | 4.8%                          |
| Rampa  | Novos grupos | CUSUM     | 9.9%                  | 3.7%                  | 4.3%                           | 10.4%                | 4.1%                 | 4.1%                          |
| Rampa  | Novos grupos | Kleinberg | 45.8%                 | 20.6%                 | 22.5%                          | 39.7%                | 17.3%                | 13.9%                         |
| Rampa  | Crescimento  | z-score   | 12.8%                 | 5.1%                  | 6.8%                           | 16.1%                | 5.8%                 | 6.0%                          |
| Rampa  | Crescimento  | CUSUM     | 10.7%                 | 3.7%                  | 4.3%                           | 12.4%                | 4.1%                 | 5.5%                          |
| Rampa  | Crescimento  | Kleinberg | 40.7%                 | 20.6%                 | 17.9%                          | 31.7%                | 17.2%                | 13.9%                         |
| Rampa  | Volume       | z-score   | 12.6%                 | 5.1%                  | 7.6%                           | 16.7%                | 5.7%                 | 6.3%                          |
| Rampa  | Volume       | CUSUM     | 9.7%                  | 3.6%                  | 4.0%                           | 11.9%                | 4.1%                 | 5.3%                          |
| Rampa  | Volume       | Kleinberg | 36.5%                 | 20.5%                 | 17.9%                          | 30.2%                | 17.1%                | 12.5%                         |
| Pulso  | Novos grupos | z-score   | 8.8%                  | 5.1%                  | 8.4%                           | 9.8%                 | 5.7%                 | 8.0%                          |
| Pulso  | Novos grupos | CUSUM     | 7.4%                  | 3.7%                  | 6.4%                           | 9.2%                 | 4.1%                 | 6.2%                          |
| Pulso  | Novos grupos | Kleinberg | 30.8%                 | 20.4%                 | 23.7%                          | 37.0%                | 17.2%                | 22.1%                         |
| Pulso  | Crescimento  | z-score   | 14.2%                 | 5.1%                  | 6.7%                           | 15.1%                | 5.7%                 | 6.4%                          |
| Pulso  | Crescimento  | CUSUM     | 10.0%                 | 3.7%                  | 4.8%                           | 11.2%                | 4.1%                 | 5.7%                          |
| Pulso  | Crescimento  | Kleinberg | 42.7%                 | 20.5%                 | 17.6%                          | 37.7%                | 17.2%                | 10.4%                         |
| Pulso  | Volume       | z-score   | 10.9%                 | 5.1%                  | 6.8%                           | 14.8%                | 5.7%                 | 7.0%                          |
| Pulso  | Volume       | CUSUM     | 7.3%                  | 3.6%                  | 4.4%                           | 10.6%                | 4.1%                 | 6.2%                          |
| Pulso  | Volume       | Kleinberg | 35.4%                 | 20.4%                 | 19.2%                          | 37.8%                | 17.1%                | 10.6%                         |

Taxa dentro = fração dos pares tópico × janela rotulados como anômalos que estão em alerta; taxa fora = mesma fração em todos os pares não rotulados; fora, mesmos tópicos = fração nos próprios tópicos rotulados, nas janelas fora do período rotulado (linha de base mais justa, pois tópicos ativos alertam mais). Médias sobre os sorteios. Taxa dentro próxima da taxa fora indica que a detecção não se distingue do ruído de fundo.

**Tabela E2. Características das execuções do benchmark**

| forma  | padrao       | execucoes | tam_alvo_mediana | clones_mediana | clones_min | clones_max | topicos_rotulados_mediana | periodos                              |
| ------ | ------------ | --------- | ---------------- | -------------- | ---------- | ---------- | ------------------------- | ------------------------------------- |
| degrau | crescimento  | 10        | 6                | 9              | 6          | 42         | 3                         | 2022–2024×3, 2023–2025×3, 2024–2026×4 |
| degrau | novos_grupos | 10        | 6                | 9              | 6          | 42         | 1                         | 2022–2024×3, 2023–2025×3, 2024–2026×4 |
| degrau | volume       | 10        | 6                | 9              | 6          | 42         | 3                         | 2022–2024×3, 2023–2025×3, 2024–2026×4 |
| pulso  | crescimento  | 5         | 6                | 7              | 4          | 7          | 4                         | 2022–2024×1, 2023–2025×1, 2024–2026×3 |
| pulso  | novos_grupos | 5         | 6                | 7              | 4          | 7          | 1                         | 2022–2024×1, 2023–2025×1, 2024–2026×3 |
| pulso  | volume       | 5         | 6                | 7              | 4          | 7          | 5                         | 2022–2024×1, 2023–2025×1, 2024–2026×3 |
| rampa  | crescimento  | 5         | 6                | 6              | 3          | 6          | 3                         | 2022–2024×1, 2023–2025×1, 2024–2026×3 |
| rampa  | novos_grupos | 5         | 6                | 6              | 3          | 6          | 2                         | 2022–2024×1, 2023–2025×1, 2024–2026×3 |
| rampa  | volume       | 5         | 6                | 6              | 3          | 6          | 3                         | 2022–2024×1, 2023–2025×1, 2024–2026×3 |

**Tabela 3x. Detecção das anomalias injetadas nas formas rampa e pulso**

| Forma | Padrão       | Detector  | Detecção estrutura | Detecção contagem | Atraso estrutura (meses) | Atraso contagem (meses) | Alarmes fora da anomalia |
| ----- | ------------ | --------- | ------------------ | ----------------- | ------------------------ | ----------------------- | ------------------------ |
| Rampa | Novos grupos | z-score   | 5/5                | 5/5               | 1                        | 13                      | 7998.8 / 8953.6          |
| Rampa | Novos grupos | CUSUM     | 5/5                | 5/5               | 3                        | 4                       | 5703.6 / 6389.4          |
| Rampa | Novos grupos | Kleinberg | 5/5                | 4/5               | 0                        | 0                       | 31959.4 / 26736.0        |
| Rampa | Crescimento  | z-score   | 5/5                | 5/5               | 0                        | 10                      | 7973.8 / 8949.2          |
| Rampa | Crescimento  | CUSUM     | 5/5                | 5/5               | 3                        | 4                       | 5685.2 / 6393.6          |
| Rampa | Crescimento  | Kleinberg | 5/5                | 5/5               | 0                        | 1                       | 31919.8 / 26675.0        |
| Rampa | Volume       | z-score   | 5/5                | 5/5               | 0                        | 4                       | 7921.8 / 8894.6          |
| Rampa | Volume       | CUSUM     | 5/5                | 5/5               | 1                        | 2                       | 5674.8 / 6373.8          |
| Rampa | Volume       | Kleinberg | 5/5                | 5/5               | 0                        | 1                       | 31831.6 / 26680.0        |
| Pulso | Novos grupos | z-score   | 5/5                | 3/5               | 1                        | 1                       | 7971.2 / 8904.2          |
| Pulso | Novos grupos | CUSUM     | 5/5                | 4/5               | 2                        | 2                       | 5686.0 / 6389.8          |
| Pulso | Novos grupos | Kleinberg | 4/5                | 5/5               | 1                        | 0                       | 31686.8 / 26642.0        |
| Pulso | Crescimento  | z-score   | 5/5                | 5/5               | 0                        | 3                       | 7934.4 / 8854.8          |
| Pulso | Crescimento  | CUSUM     | 5/5                | 5/5               | 1                        | 0                       | 5664.4 / 6361.2          |
| Pulso | Crescimento  | Kleinberg | 5/5                | 5/5               | 0                        | 0                       | 31721.2 / 26684.0        |
| Pulso | Volume       | z-score   | 5/5                | 5/5               | 0                        | 2                       | 7933.2 / 8912.6          |
| Pulso | Volume       | CUSUM     | 5/5                | 5/5               | 1                        | 0                       | 5676.8 / 6384.4          |
| Pulso | Volume       | Kleinberg | 5/5                | 5/5               | 0                        | 0                       | 31725.8 / 26635.2        |

Recorte UFSC 10 anos anonimizado (swap_names frac=1); forma rampa/pulso, duração 3 anos, intensidade 1.5; cada sorteio (seed) escolhe o período e a comunidade-alvo. Detecção = sorteios em que algum tópico rotulado alertou dentro das janelas rotuladas. Atraso = mediana, entre os sorteios detectados, dos meses de 1º/jan do início do período até o fim da 1ª janela rotulada em alerta. Alarmes fora = média por série (sorteio) do nº de pares tópico × janela em alerta fora do rótulo, no formato estrutura / contagem (cada série tem 1414 tópicos × 110 janelas, em mediana).

**Tabela 3c. Efeito da intensidade da injeção (forma degrau)**

| Intensidade | Padrão       | Detector  | Sorteios | Detecção E / C | Estrutura: dentro / fora (mesmos tópicos) | Contagem: dentro / fora (mesmos tópicos) |
| ----------- | ------------ | --------- | -------- | -------------- | ----------------------------------------- | ---------------------------------------- |
| 1.5×        | Novos grupos | CUSUM     | 10       | 10/10 · 8/10   | 7.3% / 6.6%                               | 10.2% / 6.9%                             |
| 3×          | Novos grupos | CUSUM     | 10       | 10/10 · 7/10   | 6.4% / 6.7%                               | 11.4% / 7.2%                             |
| 6×          | Novos grupos | CUSUM     | 10       | 10/10 · 7/10   | 6.5% / 6.7%                               | 12.9% / 6.8%                             |
| 1.5×        | Novos grupos | Kleinberg | 10       | 9/10 · 9/10    | 37.9% / 23.6%                             | 28.0% / 17.3%                            |
| 3×          | Novos grupos | Kleinberg | 10       | 9/10 · 9/10    | 32.7% / 21.7%                             | 42.4% / 14.6%                            |
| 6×          | Novos grupos | Kleinberg | 10       | 9/10 · 9/10    | 42.2% / 23.5%                             | 51.2% / 9.8%                             |
| 1.5×        | Novos grupos | z-score   | 10       | 10/10 · 7/10   | 8.8% / 8.5%                               | 13.3% / 8.9%                             |
| 3×          | Novos grupos | z-score   | 10       | 10/10 · 7/10   | 7.5% / 9.6%                               | 16.3% / 9.4%                             |
| 6×          | Novos grupos | z-score   | 10       | 10/10 · 7/10   | 7.6% / 9.2%                               | 17.9% / 9.9%                             |
| 1.5×        | Crescimento  | CUSUM     | 10       | 10/10 · 9/10   | 7.4% / 6.0%                               | 10.2% / 7.7%                             |
| 3×          | Crescimento  | CUSUM     | 10       | 9/10 · 9/10    | 5.8% / 6.5%                               | 10.9% / 7.4%                             |
| 6×          | Crescimento  | CUSUM     | 10       | 10/10 · 9/10   | 6.5% / 5.7%                               | 14.8% / 6.4%                             |
| 1.5×        | Crescimento  | Kleinberg | 10       | 10/10 · 9/10   | 37.2% / 19.9%                             | 38.6% / 13.5%                            |
| 3×          | Crescimento  | Kleinberg | 10       | 9/10 · 9/10    | 39.1% / 25.4%                             | 42.3% / 15.9%                            |
| 6×          | Crescimento  | Kleinberg | 10       | 10/10 · 9/10   | 44.7% / 26.3%                             | 44.1% / 10.2%                            |
| 1.5×        | Crescimento  | z-score   | 10       | 10/10 · 9/10   | 11.1% / 9.1%                              | 14.8% / 9.6%                             |
| 3×          | Crescimento  | z-score   | 10       | 10/10 · 9/10   | 10.0% / 9.8%                              | 15.2% / 9.8%                             |
| 6×          | Crescimento  | z-score   | 10       | 10/10 · 9/10   | 9.0% / 8.2%                               | 19.1% / 8.6%                             |
| 1.5×        | Volume       | CUSUM     | 10       | 9/10 · 9/10    | 5.9% / 5.5%                               | 9.6% / 7.3%                              |
| 3×          | Volume       | CUSUM     | 10       | 9/10 · 9/10    | 5.5% / 5.6%                               | 11.7% / 7.6%                             |
| 6×          | Volume       | CUSUM     | 10       | 9/10 · 10/10   | 6.1% / 5.5%                               | 14.5% / 6.9%                             |
| 1.5×        | Volume       | Kleinberg | 10       | 9/10 · 10/10   | 32.9% / 19.3%                             | 28.9% / 14.4%                            |
| 3×          | Volume       | Kleinberg | 10       | 9/10 · 10/10   | 36.6% / 20.0%                             | 42.3% / 13.3%                            |
| 6×          | Volume       | Kleinberg | 10       | 9/10 · 10/10   | 42.1% / 18.2%                             | 51.0% / 6.9%                             |
| 1.5×        | Volume       | z-score   | 10       | 10/10 · 10/10  | 8.7% / 8.6%                               | 15.0% / 9.1%                             |
| 3×          | Volume       | z-score   | 10       | 10/10 · 10/10  | 8.2% / 8.7%                               | 18.6% / 9.5%                             |
| 6×          | Volume       | z-score   | 10       | 9/10 · 10/10   | 8.3% / 7.6%                               | 21.1% / 8.6%                             |

Intensidade = multiplicador do nº de artigos clonados por ano em relação à produção anual da comunidade-alvo (1,5× = padrão do notebook 07). Dentro = taxa de alerta nos pares rotulados; fora = nos mesmos tópicos, fora do período.

### E3 — dados reais

**Tabela 5.1. Estatísticas descritivas do recorte UFSC 10 anos**

| Estatística                 | Valor             | Mediana | Mín.  | Máx.   |
| --------------------------- | ----------------- | ------- | ----- | ------ |
| Artigos                     | 55.473            |         |       |        |
| Autores únicos              | 101.320           |         |       |        |
| Período                     | 2016-11 a 2026-11 |         |       |        |
| Janelas (12 meses, passo 1) | 110               |         |       |        |
| Artigos por janela          |                   | 5570    | 4504  | 6399   |
| Autores (nós) por janela    |                   | 16894   | 12137 | 21369  |
| Arestas por janela          |                   | 114243  | 69037 | 205367 |
| Comunidades por janela      |                   | 772     | 675   | 859    |
| Cobertura por janela        |                   | 0.86    | 0.80  | 0.88   |

Cobertura = fração dos artigos da janela atribuídos a alguma comunidade (Leiden, tamanho ≥ 3).

**Tabela T. Linhagens temáticas (tópicos) no recorte UFSC 10 anos**

| Medida                                                     | Valor                       |
| ---------------------------------------------------------- | --------------------------- |
| Comunidades (todas as janelas)                             | 84.581                      |
| Tópicos (linhagens) formados                               | 1.435                       |
| Vida útil (janelas): mín / p25 / mediana / p75 / p90 / máx | 1 / 13 / 32 / 58 / 81 / 110 |
| Vida útil média (janelas)                                  | 38.3                        |
| Tópicos com 1 janela                                       | 42 (3%)                     |
| Tópicos com ≥ 12 janelas (≥ 1 ano)                         | 1157 (81%)                  |
| Tópicos presentes em todas as 110 janelas                  | 12                          |
| Casamentos (comunidade continuou um tópico)                | 83.146                      |
| Similaridade média dos casamentos (desvio)                 | 0.69 (0.25)                 |
| Similaridade mediana dos casamentos                        | 0.67                        |

Similaridade = max(Jaccard dos temas, Jaccard dos membros) com o perfil do tópico; limiar 0.2.

**Tabela 4. Concordância entre alertas estruturais e de contagem (pares tópico × janela)**

| Detector  | Ambos | Só estrutura | Só contagem |
| --------- | ----- | ------------ | ----------- |
| CUSUM     | 2016  | 3698         | 4458        |
| Kleinberg | 22199 | 10159        | 4775        |
| z-score   | 3728  | 4291         | 5416        |

Total de pares tópico × janela: 157.850.

**Tabela 4b. Antecedência entre inícios de alerta estrutural e de contagem, por porte do tópico**

| Porte do tópico                   | Detector  | Inícios estruturais | Estrutura antes | Antecedência mediana (meses) | Simultâneo | Contagem antes | Estrutura sozinha | Contagem sozinha |
| --------------------------------- | --------- | ------------------- | --------------- | ---------------------------- | ---------- | -------------- | ----------------- | ---------------- |
| < 3 artigos/janela (815 tópicos)  | z-score   | 2956                | 546 (18%)       | 4                            | 875 (30%)  | 287 (10%)      | 1248 (42%)        | 21               |
| < 3 artigos/janela (815 tópicos)  | CUSUM     | 2467                | 966 (39%)       | 2                            | 734 (30%)  | 329 (13%)      | 438 (18%)         | 161              |
| < 3 artigos/janela (815 tópicos)  | Kleinberg | 1238                | 182 (15%)       | 4                            | 634 (51%)  | 59 (5%)        | 363 (29%)         | 153              |
| 3–9 artigos/janela (512 tópicos)  | z-score   | 2549                | 540 (21%)       | 4                            | 897 (35%)  | 447 (18%)      | 665 (26%)         | 29               |
| 3–9 artigos/janela (512 tópicos)  | CUSUM     | 2220                | 852 (38%)       | 1                            | 656 (30%)  | 389 (18%)      | 323 (15%)         | 222              |
| 3–9 artigos/janela (512 tópicos)  | Kleinberg | 1073                | 226 (21%)       | 3.50                         | 432 (40%)  | 135 (13%)      | 280 (26%)         | 159              |
| ≥ 10 artigos/janela (108 tópicos) | z-score   | 589                 | 104 (18%)       | 3                            | 246 (42%)  | 133 (23%)      | 106 (18%)         | 4                |
| ≥ 10 artigos/janela (108 tópicos) | CUSUM     | 516                 | 151 (29%)       | 1                            | 206 (40%)  | 90 (17%)       | 69 (13%)          | 20               |
| ≥ 10 artigos/janela (108 tópicos) | Kleinberg | 415                 | 95 (23%)        | 4                            | 147 (35%)  | 81 (20%)       | 92 (22%)          | 27               |

Episódio = início de um trecho de alerta. Cada início estrutural é pareado ao início de contagem mais próximo em ±12 meses (percentuais sobre os inícios estruturais). Contagem sozinha = inícios de contagem sem início estrutural em ±12 meses. Porte = mediana de artigos por janela nas janelas em que o tópico aparece.

**Tabela C. Os 5 tópicos com mais janelas em alerta só estrutural**

| Tópico | Temas dominantes (top 6)                                                     | Vida (janelas) | Artigos/janela (mediana) | Janelas só estrutura | Janelas em alerta só estrutural                                    | Contagem alertou depois? |
| ------ | ---------------------------------------------------------------------------- | -------------- | ------------------------ | -------------------- | ------------------------------------------------------------------ | ------------------------ |
| 646    | reuse wastewater diabetes mhealth fecal participation                        | 43             | 2                        | 46                   | 2019-02–2019-04; 2019-06–2019-08; 2019-10–2022-11; 2023-05–2023-06 | sim, 2019-05 (+3 meses)  |
| 508    | neurogenesis neuroplasticity epigenetics neurobiology mechanisms methylation | 38             | 1                        | 44                   | 2018-06–2022-01                                                    | sim, 2023-05 (+59 meses) |
| 407    | negotiation agent intelligent formal learning tutoring                       | 53             | 1                        | 41                   | 2017-12–2018-02; 2020-11; 2021-02–2024-02                          | sim, 2018-03 (+3 meses)  |
| 512    | journalism media podcasts communication radio digital                        | 67             | 3                        | 41                   | 2018-10–2020-10; 2022-04–2023-06; 2023-09                          | sim, 2020-11 (+25 meses) |
| 738    | robots agent control distributed mobile immune                               | 29             | 1                        | 40                   | 2022-01–2025-04                                                    | não                      |

Só estrutural = ao menos um detector com alerta estrutural e nenhum detector com alerta de contagem na janela. Atraso da contagem medido a partir da 1ª janela só estrutural.

**Tabela C2. Tópicos com ≥ 10 artigos/janela em que o alerta estrutural mais vezes antecedeu o de contagem**

| Tópico | Temas dominantes (top 6)                                    | Vida (janelas) | Artigos/janela (mediana) | Episódios estrutura antes | Detectores                | Inícios estruturais (antecedência em meses)                                                                                                                                                                |
| ------ | ----------------------------------------------------------- | -------------- | ------------------------ | ------------------------- | ------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 34     | formation galaxies galactic stellar planetary astrophysical | 110            | 25                       | 12                        | z-score, CUSUM, Kleinberg | 2018-03 (C, +1); 2018-03 (z, +1); 2018-11 (z, +4); 2019-01 (C, +3); 2019-01 (z, +2); 2019-10 (C, +3); 2023-07 (z, +8); 2023-10 (C, +6); 2023-10 (K, +5); 2023-10 (z, +5); 2026-03 (K, +7); 2026-04 (C, +7) |
| 950    | mycorrhizal fungi fungal descriptions plant pathogens       | 62             | 13                       | 10                        | z-score, CUSUM, Kleinberg | 2021-07 (C, +1); 2022-03 (K, +10); 2022-04 (C, +1); 2022-07 (C, +2); 2022-09 (z, +4); 2024-02 (C, +7); 2024-02 (z, +6); 2024-06 (C, +3); 2024-08 (C, +1); 2025-08 (K, +5)                                  |
| 715    | sports martial training exercise vlsi low                   | 54             | 30.50                    | 10                        | z-score, CUSUM, Kleinberg | 2021-07 (C, +3); 2022-10 (z, +2); 2022-12 (C, +1); 2023-04 (C, +1); 2023-04 (K, +3); 2025-01 (K, +4); 2025-03 (z, +2); 2025-04 (C, +2); 2026-01 (C, +1); 2026-10 (C, +1)                                   |
| 28     | control uncertain stroke dc converters stability            | 109            | 22                       | 9                         | z-score, CUSUM, Kleinberg | 2019-01 (C, +6); 2019-01 (z, +8); 2019-04 (C, +3); 2019-04 (z, +5); 2019-07 (z, +2); 2019-09 (C, +1); 2020-01 (z, +1); 2021-09 (K, +7); 2021-11 (K, +5)                                                    |
| 53     | knowledge supply chain sharing organizational management    | 110            | 76                       | 9                         | z-score, CUSUM, Kleinberg | 2019-01 (z, +12); 2019-09 (z, +4); 2019-10 (C, +3); 2020-04 (K, +2); 2021-09 (K, +9); 2022-03 (K, +3); 2022-05 (K, +1); 2024-03 (K, +3); 2024-05 (K, +1)                                                   |

Ordenados por nº de detectores e de episódios em que a estrutura começou a alertar antes da contagem (até 12 meses). Letra = detector (z = z-score, C = CUSUM, K = Kleinberg); +n = meses até o início do alerta de contagem.

**Tabela R. Robustez dos resultados reais (E3) a escolhas do pipeline**

| Variante                          | Tópicos | Vida mediana (janelas) | Similaridade média | Só estrutura / só contagem (z; C; K) | ≥ 10 art./janela: estrutura antes / contagem antes (z; C; K) |
| --------------------------------- | ------- | ---------------------- | ------------------ | ------------------------------------ | ------------------------------------------------------------ |
| Principal (hash 0, 12/1, tópicos) | 1.435   | 32                     | 0.69               | 4291/5416; 3698/4458; 10159/4775     | 18%/23%; 29%/17%; 23%/20%                                    |
| Semente de hash 1                 | 1.421   | 32                     | 0.69               | 4307/5378; 3720/4465; 10088/4749     | 21%/21%; 30%/20%; 22%/22%                                    |
| Semente de hash 2                 | 1.413   | 34                     | 0.69               | 4243/5363; 3708/4441; 10035/4868     | 17%/23%; 27%/21%; 28%/24%                                    |
| Janela 36 meses, passo 12         | 959     | 4                      | 0.50               | 362/212; 325/138; 652/381            | 5%/6%; 5%/5%; 7%/10%                                         |
| TF-IDF título + tópicos           | 5.232   | 12                     | 0.88               | 5310/8712; 4376/7522; 10625/4771     | 15%/23%; 28%/17%; 24%/14%                                    |
| MIN_METRICAS = 2                  | 1.435   | 32                     | 0.69               | 727/8114; 399/6054; 1395/18654       | 15%/27%; 20%/18%; 19%/33%                                    |

Cada linha refaz o E3 mudando uma escolha (as demais como na principal). Na janela 36/12 a vida é medida em janelas anuais (não comparável às demais) e o z-score/CUSUM usam hist = 4. MIN_METRICAS = 2 reaproveita comunidades e métricas da principal e só refaz a detecção. Colunas de alerta: Tabelas 4 e 4b de cada variante.

### E4 — poder preditivo (exploratório, acrescentado depois)

**Tabela 6. Poder preditivo do crescimento de artigos em 12 meses: contagem × estrutura (UFSC)**

| Porte               | Variáveis            | Modelo    | AUC (média; mín–máx) | AP (taxa base) | Spearman do crescimento | Pares de teste |
| ------------------- | -------------------- | --------- | -------------------- | -------------- | ----------------------- | -------------- |
| ≥ 3 artigos/janela  | Contagem             | HGB       | 0.593 (0.565–0.631)  | 0.182 (0.141)  | 0.241                   | 9524           |
| ≥ 3 artigos/janela  | Contagem             | Logística | 0.592 (0.567–0.635)  | 0.188 (0.141)  |                         | 9524           |
| ≥ 3 artigos/janela  | Estrutura            | HGB       | 0.585 (0.558–0.612)  | 0.173 (0.141)  | 0.227                   | 9524           |
| ≥ 3 artigos/janela  | Estrutura            | Logística | 0.581 (0.572–0.590)  | 0.188 (0.141)  |                         | 9524           |
| ≥ 3 artigos/janela  | Contagem + estrutura | HGB       | 0.587 (0.573–0.603)  | 0.182 (0.141)  | 0.233                   | 9524           |
| ≥ 3 artigos/janela  | Contagem + estrutura | Logística | 0.601 (0.577–0.614)  | 0.188 (0.141)  |                         | 9524           |
| ≥ 10 artigos/janela | Contagem             | HGB       | 0.584 (0.569–0.598)  | 0.144 (0.109)  | 0.198                   | 2827           |
| ≥ 10 artigos/janela | Contagem             | Logística | 0.546 (0.517–0.594)  | 0.123 (0.109)  |                         | 2827           |
| ≥ 10 artigos/janela | Estrutura            | HGB       | 0.583 (0.546–0.604)  | 0.132 (0.109)  | 0.195                   | 2827           |
| ≥ 10 artigos/janela | Estrutura            | Logística | 0.566 (0.552–0.594)  | 0.135 (0.109)  |                         | 2827           |
| ≥ 10 artigos/janela | Contagem + estrutura | HGB       | 0.586 (0.572–0.599)  | 0.139 (0.109)  | 0.212                   | 2827           |
| ≥ 10 artigos/janela | Contagem + estrutura | Logística | 0.586 (0.566–0.599)  | 0.144 (0.109)  |                         | 2827           |

Alvo: o tópico ter ≥ 1.5× os artigos da janela t na janela t+12 (sem sobreposição). Pares tópico × janela com ≥ 3 (ou ≥ 10) artigos na janela t. Validação temporal com 3 anos de teste (t de out/2022 a set/2025), treino só com t + 12 meses anterior ao teste. AUC e AP = média das 3 dobras; Spearman = correlação entre o log-crescimento previsto (regressor HGB) e o observado. HGB = HistGradientBoosting.

**Tabela 6b. Ganho de AUC ao acrescentar as variáveis estruturais à contagem, por ano de teste**

| Porte               | Teste (t)       | Modelo    | ΔAUC (C+E − C) | IC 95% (bootstrap por tópico) |
| ------------------- | --------------- | --------- | -------------- | ----------------------------- |
| ≥ 3 artigos/janela  | 2022-10–2023-09 | HGB       | +0.008         | [-0.028; +0.044]              |
| ≥ 3 artigos/janela  | 2022-10–2023-09 | Logística | +0.010         | [-0.027; +0.047]              |
| ≥ 3 artigos/janela  | 2023-10–2024-09 | HGB       | -0.046         | [-0.082; -0.012]              |
| ≥ 3 artigos/janela  | 2023-10–2024-09 | Logística | -0.021         | [-0.054; +0.012]              |
| ≥ 3 artigos/janela  | 2024-10–2025-09 | HGB       | +0.019         | [-0.021; +0.060]              |
| ≥ 3 artigos/janela  | 2024-10–2025-09 | Logística | +0.037         | [+0.003; +0.073]              |
| ≥ 10 artigos/janela | 2022-10–2023-09 | HGB       | -0.014         | [-0.115; +0.065]              |
| ≥ 10 artigos/janela | 2022-10–2023-09 | Logística | +0.066         | [-0.096; +0.178]              |
| ≥ 10 artigos/janela | 2023-10–2024-09 | HGB       | +0.001         | [-0.064; +0.073]              |
| ≥ 10 artigos/janela | 2023-10–2024-09 | Logística | +0.004         | [-0.062; +0.069]              |
| ≥ 10 artigos/janela | 2024-10–2025-09 | HGB       | +0.017         | [-0.071; +0.101]              |
| ≥ 10 artigos/janela | 2024-10–2025-09 | Logística | +0.049         | [-0.045; +0.120]              |

IC por bootstrap (300 reamostras dos tópicos do teste). Intervalo contendo 0 = sem ganho detectável.

## 3. Figuras

- **`figuras/fig_e1_series_eventos.png` / `.pdf`**  
  Legenda sugerida: Métricas estruturais e contagem de artigos dos tópicos encontrados que correspondem aos três eventos sintéticos; linhas verticais marcam o início de cada evento.  
  O que mostra: Séries mensais (janelas de 12 meses) de novos autores, nº de comunidades, crescimento da maior comunidade e nº de artigos do principal tópico encontrado de cada evento (estrutural, volume, nascimento).
- **`figuras/fig_e2_exemplos_injecao.png` / `.pdf`**  
  Legenda sugerida: Exemplo de anomalia injetada por padrão no recorte UFSC anonimizado; a faixa cinza marca as janelas rotuladas como anômalas.  
  O que mostra: Para o primeiro sorteio de cada padrão (novos grupos, crescimento, volume), as quatro métricas dos até três tópicos que receberam mais artigos clonados.
- **`figuras/fig_e3a_linha_do_tempo.png` / `.pdf`**  
  Legenda sugerida: Linha do tempo dos alertas nos tópicos com mais alertas no recorte UFSC (▲ estrutura, ○ contagem; z = z-score, C = CUSUM, K = Kleinberg).  
  O que mostra: Para os 20 tópicos com mais alertas, em que janelas cada detector disparou pelo sinal estrutural e pelo de contagem.
- **`figuras/fig_e3b_heatmap.png` / `.pdf`**  
  Legenda sugerida: Número de detectores em alerta estrutural por tópico e janela (40 tópicos com mais alertas).  
  O que mostra: Mapa tópico × fim da janela em tons de cinza (0 a 3 detectores), mostrando quando os alertas estruturais se concentram.
- **`figuras/fig_e3c_series_casos.png` / `.pdf`**  
  Legenda sugerida: Séries das métricas de três tópicos com mais janelas em alerta só estrutural; círculos marcam essas janelas.  
  O que mostra: Ilustra os casos da Tabela C: tópicos minúsculos (1–3 artigos/janela) em que o alerta só estrutural vem da simples presença de uma comunidade.
- **`figuras/fig_e3d_series_casos_grandes.png` / `.pdf`**  
  Legenda sugerida: Séries das métricas de dois tópicos com ≥ 10 artigos/janela em que o alerta estrutural mais vezes antecedeu o de contagem (▲ alerta estrutural, ○ alerta de contagem, qualquer detector).  
  O que mostra: Casos da Tabela C2: o aumento de comunidades e de autores novos precede o pico de artigos em alguns episódios, mas os alertas são frequentes nos dois sinais.
- **`figuras/fig_e4_auc_preditivo.png` / `.pdf`**  
  Legenda sugerida: AUC da previsão de crescimento ≥ 50% em 12 meses por ano de teste, com variáveis de contagem, de estrutura e ambas (HistGradientBoosting).  
  O que mostra: Compara o poder preditivo das séries estruturais com o da contagem de artigos, para tópicos com ≥ 3 e ≥ 10 artigos/janela.

## 4. Principais achados

- **(QP1) Sintético: as linhagens são puras.** Os 6 tópicos reais viraram 12 linhagens, todas com pureza 1,00. Nenhuma linhagem mistura tópicos. Alguns tópicos reais se partem em 2 ou 3 linhagens, o que é fragmentação, não mistura (Tabela P).
- **(QP1) Real (UFSC): as linhagens são longas e estáveis.** As 84.581 comunidades (≈ 770 por janela, cobrindo 86% dos artigos) formaram 1.435 linhagens. A vida útil mediana é de 32 janelas (p25 = 13, p75 = 58), 81% duram ≥ 12 janelas, e 98% das comunidades continuaram um tópico existente, com similaridade média de 0,69 (mediana 0,67). Isso não prova coerência temática: há linhagens com temas misturados (ex.: "sports martial training exercise vlsi"), porque o casamento também aceita continuidade só por membros (Tabela T).
- **(QP2) Sintético: a estrutura detecta antes nos eventos estruturais.**
  - Na entrada de novos labs (2016), o sinal estrutural alertou em 10–19 meses e a contagem em 19–39 meses. A maior vantagem foi a do Kleinberg: 10 vs. 39 meses.
  - No nascimento de um tópico (2019), a estrutura alertou em 1 mês (z-score e Kleinberg) e a contagem em 8–13 meses.
  - No evento de volume puro (2015), a contagem alertou em 1–2 meses. A estrutura também alertou (0 meses com z-score e Kleinberg, 11 meses com CUSUM), ou seja, ela não é específica para mudança estrutural (Tabela 2).
- **(QP2) Semissintético (UFSC, 10 sorteios por padrão): pelo critério do notebook 07, quase tudo é "detectado".** O sinal estrutural detecta 9–10 de 10 sorteios em todos os padrões e detectores, com atraso mediano de 0–3 meses; a contagem detecta 7–10 de 10, com 0–3 meses (Tabela 3). Esse critério é permissivo: basta qualquer alerta, em qualquer tópico que recebeu clones, em qualquer janela rotulada. Por série, há ≈ 5.700–8.000 (z-score/CUSUM) e ≈ 32.000 (Kleinberg) pares em alerta estrutural fora da anomalia.
- **(QP2) Semissintético: comparada à linha de base, a injeção padrão quase não se distingue do ruído no sinal estrutural.** A comparação é com os mesmos tópicos fora do período injetado (Tabela 3b):
  - z-score estrutural: 8,7–11,1% dentro contra 8,5–9,1% fora (≈ 1,0–1,2×);
  - CUSUM estrutural: 5,9–7,4% contra 5,5–6,6% (≈ 1,1×);
  - Kleinberg estrutural: 33–38% contra 19–24% (≈ 1,6–1,9×).

  O sinal de contagem separa um pouco melhor: z-score 13–15% contra 9–10% e Kleinberg 28–39% contra 14–17%. Isso vale **até no padrão novos grupos**, que deveria favorecer a estrutura. Os três padrões dão taxas parecidas, então as métricas estruturais não distinguem novos grupos de simples aumento de volume. A injeção padrão é pequena: comunidade-alvo com mediana de 6 autores e 9 artigos clonados por ano (6–42), contra ≈ 5.500 artigos por janela (Tabela E2).
- **(QP2) Semissintético: aumentar a injeção reforça só a contagem, não a estrutura.** Repetimos o degrau com intensidade 3× e 6×, com os mesmos 10 sorteios (mesmos períodos e comunidades-alvo; mediana de 18 e 36 artigos clonados por ano). A comparação continua sendo com os mesmos tópicos fora do período (Tabela 3c):
  - z-score estrutural: dentro ≈ fora nas três intensidades (6×: 7,6–9,0% contra 7,6–9,2%, ≈ 0,8–1,1×);
  - CUSUM estrutural: idem (6×: 6,1–6,5% contra 5,5–6,7%, ≈ 1,0–1,1×);
  - Kleinberg estrutural: sobe pouco, de ≈ 1,6–1,9× (1,5×) para ≈ 1,7–2,3× (6×).

  A contagem, em contraste, separa cada vez mais: com 6×, z-score 18–21% contra 9–10% (≈ 1,8–2,5×), CUSUM 13–15% contra 6–7% (≈ 1,9–2,3×) e Kleinberg 44–51% contra 7–10% (≈ 4,3–7,4×). Isso vale nos três padrões, inclusive no de novos grupos. Com o critério permissivo da Tabela 3, a detecção quase não muda (7–10 de 10 em todas as intensidades). **Conclusão:** a falta de separação no sinal estrutural não se deve ao tamanho pequeno da injeção. As métricas estruturais (novos autores, nº de comunidades, crescimento da maior comunidade) não respondem à injeção, mesmo quando ela é 4× maior. Ressalva: mesmo com 6×, os clones (36/ano em mediana) continuam pequenos diante de ≈ 5.500 artigos por janela.
- **(QP2) Semissintético: nas formas rampa e pulso (5 sorteios cada, intensidade 1,5×), a estrutura separa um pouco melhor que no degrau, mas a contagem continua igual ou melhor.** Pela Tabela 3x, a detecção é de 3–5 de 5, e na rampa o z-score estrutural alerta antes da contagem (0–1 contra 4–13 meses). Pela Tabela 3b, comparando com os mesmos tópicos fora do período:
  - rampa, estrutura: z-score ≈ 1,7–1,9×, CUSUM ≈ 2,3–2,5×, Kleinberg ≈ 2,0–2,3×;
  - rampa, contagem: z-score ≈ 2,6–3,1×, CUSUM ≈ 2,2–2,5×, Kleinberg ≈ 2,3–2,9×;
  - pulso com novos grupos: a estrutura não se separa do ruído (z-score 8,8% contra 8,4%; CUSUM 7,4% contra 6,4%).

  Parte da diferença em relação ao degrau pode vir dos sorteios, e não da forma. A linha de base "fora" da rampa e do pulso é mais baixa (4–8% contra 5–9% no z-score e no CUSUM), e 3 dos 5 períodos caem em 2024–2026, que termina em um ano incompleto.
- **(QP3) Real: em tópicos de porte razoável, a estrutura não antecede a contagem de forma sistemática.** Nos 108 tópicos com ≥ 10 artigos/janela, cada início de alerta estrutural foi pareado ao início de contagem mais próximo (±12 meses):
  - estrutura antes: 18–29% dos episódios, com antecedência mediana de 1–4 meses;
  - simultâneo: 35–42%;
  - contagem antes: 17–23%;
  - estrutura sozinha: 13–22%.
  
  Inícios de contagem sem nenhum início estrutural próximo são raros: 4 a 27 por detector. Quando a contagem alerta, a estrutura quase sempre alerta junto, coerente com novos autores e nº de comunidades crescerem com o volume (Tabela 4b).
- **(QP3) Real: alertas "só estruturais" vêm sobretudo de tópicos minúsculos.** No total de pares tópico × janela, o Kleinberg tem mais "só estrutura" que "só contagem" (10.159 vs. 4.775). No z-score e no CUSUM ocorre o contrário: 4.291 vs. 5.416 e 3.698 vs. 4.458 (Tabela 4). Os 5 tópicos com mais janelas só estruturais têm 1–3 artigos/janela, e o alerta vem da simples presença de uma comunidade (Tabela C, fig. e3c). Entre os tópicos maiores há casos ilustrativos, como o tópico 34 (astrofísica) em 2018–2019, quando comunidades e autores novos sobem antes do pico de artigos (Tabela C2, fig. e3d).
- **(QP3) Real: as conclusões do E3 resistem às variações do pipeline (Tabela R).**
  - **Semente de hash 1 e 2:** praticamente iguais à principal (1.413–1.435 tópicos, vida mediana de 32–34 janelas). Nos tópicos com ≥ 10 artigos/janela, "estrutura antes" fica em 17–30% e "contagem antes" em 20–24%.
  - **TF-IDF com título + tópicos:** fragmenta muito mais (5.232 tópicos, vida mediana de 12 janelas), mas o padrão se mantém: estrutura antes 15–28% contra contagem antes 14–23%. O z-score segue com mais "contagem antes" e o CUSUM com mais "estrutura antes", como na principal.
  - **`MIN_METRICAS = 2`** (exigir duas métricas estruturais em alerta): os alertas só estruturais caem 5–9× (z-score 727, CUSUM 399, Kleinberg 1.395) e passam a ser bem mais raros que os só de contagem. Nos tópicos com ≥ 10 artigos/janela, "contagem antes" passa a dominar no z-score (15% contra 27%) e no Kleinberg (19% contra 33%). Ou seja, um critério mais rigoroso não faz a estrutura antecipar mais.
  - **Janela de 36 meses com passo de 12:** com só cerca de 10 janelas no recorte inteiro, quase não sobram episódios pareados (5–10% em cada direção). Essa variante não serve para medir antecedência.

  Em nenhuma variante a estrutura antecede a contagem de forma sistemática.

- **(QP3, exploratório — E4) A estrutura não melhora a previsão de crescimento além da contagem.** A pergunta prevista foi se o tópico cresce ≥ 50% em artigos nos 12 meses seguintes (taxa base de 14%; 22.064 pares tópico × janela com ≥ 3 artigos; validação temporal em 3 anos de teste). O poder preditivo é fraco em todos os casos: AUC de 0,59 só com contagem, 0,59 só com estrutura e 0,59–0,60 com as duas (HGB e logística). Nos tópicos com ≥ 10 artigos/janela, a AUC fica em 0,55–0,59. O ganho de AUC ao acrescentar a estrutura varia de −0,046 a +0,066 conforme o ano e o modelo. Em 10 das 12 combinações, o IC 95% (bootstrap por tópico) contém 0, e as duas exceções têm sinais opostos (Tabelas 6 e 6b, fig. e4).

## 5. Ressalvas

**Decisões tomadas na execução**

- **Texto do TF-IDF = só os tópicos OpenAlex.** A resposta foi "topicos", que interpretei como apenas a coluna `topicos` (rótulos OpenAlex concatenados), sem o título. Como os rótulos são poucos e padronizados, os "temas" das comunidades são palavras desses rótulos (ex.: *journalism media podcasts*). Isso tende a inflar o Jaccard de temas e facilita o casamento.
- **Parâmetros passados sem editar o `config.py`.** Os scripts importam o `config` e sobrescrevem em memória `JANELA_MESES=12`, `PASSO_MESES=1` e `hist` = 4 × 12 = 48 janelas para z-score e CUSUM (README: "aumente `hist` na mesma proporção"). O `min_hist` ficou em 3, porque o README só manda ajustar `hist`. O Kleinberg não tem histórico. Os demais parâmetros são os padrões do `config.py`. O notebook 07 lê `cfg.*` diretamente, e o mesmo objeto sobrescrito é usado (o script verifica isso). `KG_ARTEFATOS` aponta para `resultados_artigo/artefatos/`.
- **Separador de autores `|`.** 17 nomes no OpenAlex contêm `;` (ex.: "Mariana Lima; UNIPLAC Wroblescki"). Para não partir esses nomes, o CSV intermediário usa `|` e chama `carregar_csv(..., sep_autores="|")` do próprio notebook 00. Nenhum nome contém `|`.
- **Semente de hash fixada (`PYTHONHASHSEED=0`).** Com a mesma `SEED=42`, duas execuções do E1 deram números diferentes. A ordem de iteração de `set`/`frozenset` de strings muda a cada processo Python e afeta o Leiden (networkx) e o casamento. Não alterei o código: os scripts reexecutam o Python com `PYTHONHASHSEED=0`, e aí os resultados ficam idênticos entre execuções. Na Tabela 2s (E1 com 5 sementes de hash), só 2 das 18 células variam. No E3, as sementes 1 e 2 dão praticamente os mesmos números (Tabela R). A sensibilidade do E2 à semente de hash **não** foi medida.
- **Tabela C seguiu a especificação, e foi preciso complementá-la.** Os 5 tópicos com mais janelas "só estruturais" são linhagens minúsculas (1–3 artigos/janela). Nelas o alerta vem sobretudo do Kleinberg tratando a simples presença de 1 comunidade como "explosão" em relação à média da vida do tópico. Por isso acrescentei a análise de antecedência por porte (Tabela 4b), os casos entre tópicos com ≥ 10 artigos/janela (Tabela C2) e a figura `fig_e3d`. Essas três saídas não foram pedidas e podem ser descartadas.
- **Definições usadas no E2.** "Detecção" segue `avaliar_deteccao` do 07: o sorteio conta como detectado se **qualquer** tópico que recebeu clones alertou em **qualquer** janela rotulada. As janelas rotuladas incluem as que só se sobrepõem parcialmente ao período, e os tópicos rotulados incluem os que receberam 1 clone. O critério é permissivo, e por isso a Tabela 3b compara com a taxa de alerta fora do rótulo. "Alarmes fora da anomalia" = média, por série (= sorteio), do nº de pares tópico × janela em alerta fora do rótulo. Esse nº soma todos os tópicos da base (~1.400) e por isso é grande.
- **Arquivos fora do que foi pedido.** Além dos três scripts pedidos, criei `comum.py` (configuração compartilhada), `e3b_antecedencia.py` (lê o resultado do E3), `montar_resultados.py` (gera este arquivo) e `sonda_tempo.py` (medição de custo inicial). As saídas dos testes rápidos estão em `tabelas/teste/` e `figuras/teste/`, e as de sensibilidade à semente de hash em `*/sensibilidade_hash/`.

**O que não rodou**

- **Rodada noturna executada (29–30/11, das 19h24 à 1h40, sem falhas)** com `scripts/rodar_noite.sh`. Ela produziu:
  1. E4 repetido, com números idênticos aos anteriores (Tabelas 6 e 6b, `fig_e4`). O E4 é exploratório e foi pedido depois da especificação original. Não houve ajuste de hiperparâmetros: os valores do HGB e da logística foram fixados de antemão.
  2. E3 com `MIN_METRICAS = 2` (Tabela R).
  3. Robustez do E3: sementes de hash 1 e 2, janela 36/12, TF-IDF com título + tópicos (Tabela R).
  4. E2 degrau com intensidade 3× e 6×, 10 sorteios por padrão (Tabela 3c). Os sorteios são os mesmos da intensidade 1,5×, então a comparação é pareada.
  5. E2 rampa e pulso com intensidade 1,5× (Tabelas 3x e 3b). Foram **5 sorteios** por padrão, menos que os 10 pedidos, para caber em uma noite.

  As saídas das variantes estão em `tabelas/variantes/` e `figuras/variantes/`. As figuras do artigo (`figuras/*.png`) continuam sendo as da configuração principal.
- **Não rodou:** a rampa e o pulso com 10 sorteios, a rampa e o pulso com intensidade maior e o E2 com outras sementes de hash.
- **E2 degrau completo:** 30 execuções (10 sorteios × 3 padrões), sem erros. Os sorteios só caíram em períodos com início em 2022, 2023 e 2024 (3, 3 e 4 vezes); nenhum começou em 2021.

**Limitações**

- **Desambiguação de autores.** Os autores são identificados pelo nome como string do OpenAlex. Homônimos se fundem, e variações do mesmo nome viram autores distintos. Há nomes com entidades HTML não decodificadas (ex.: "Nat&aacute;lia") e com afiliação colada ao nome. As listas de autores do OpenAlex têm teto de 100 nomes (0,1% dos artigos). Tudo isso afeta `novos_autores` e a estrutura das comunidades.
- **Bordas do recorte.** 2016 só tem nov–dez e 2026 vai até 21/nov. A primeira janela completa termina em 2017-10, e no E2 os períodos sorteáveis começam em 2021–2024 (aquecimento de 5 anos = janela + `hist`). Os períodos que começam em 2024 terminam em 2026, um ano incompleto.
- **Linhagens podem misturar temas.** O casamento usa max(Jaccard dos temas, Jaccard dos membros), então um mesmo grupo de autores que muda de assunto, ou que publica em áreas distintas, mantém a linhagem. Ex.: o tópico 715 tem temas "sports martial training exercise **vlsi** low".
- **Muitos alertas em todos os detectores.** Com `MIN_METRICAS = 1` e 3 métricas, basta uma métrica disparar para haver alerta estrutural. No E3, o Kleinberg marca alerta estrutural em 20,5% de todos os pares tópico × janela, e o z-score em 5,1%. Parte importante dos alertas está em tópicos com 1–3 artigos/janela (815 dos 1.435 tópicos). Com `MIN_METRICAS = 2`, os alertas só estruturais caem 5–9×, mas a estrutura não passa a anteceder a contagem (Tabela R).
- **Poucos sorteios no E2.** São 10 sorteios no degrau e 5 na rampa e no pulso, com períodos concentrados em 2022–2026. As diferenças entre as formas podem refletir os sorteios. Com 5 sorteios, uma diferença de 1 sorteio vale 20 pontos percentuais na taxa de detecção.
- **Início das séries.** Com `min_hist = 3` e `hist = 48`, nas primeiras janelas de cada tópico o z-score usa só 3–4 pontos de histórico. O CUSUM, em especial, forma trechos longos de alerta no começo de várias séries (ver fig. e3a, tópicos 155, 146 e 53 em 2017–2019).
- **Janelas sobrepostas (12 meses, passo 1).** Cada artigo entra em 12 janelas consecutivas. As séries são fortemente autocorrelacionadas, e um mesmo evento gera vários pares em alerta seguidos. As contagens das Tabelas 4 e 4b não são observações independentes.
- **Memória e tempo.** Não houve problema de memória: pico de ~4–5 GB por processo, com 62 GB disponíveis. O gargalo é o casamento (notebook 03), que compara cada comunidade com todos os tópicos: 16 min no E3 completo.
- **Versão do código.** Os resultados correspondem aos notebooks e ao `config.py` como estavam em 29/11, às 15h52 (as funções são lidas no início de cada script). Se a metodologia mudar, as execuções do E2 em `artefatos/e2_execucoes/` não podem ser misturadas com execuções novas: apague a pasta e rode de novo.
- **Arquivo pré-existente no `git status`.** `notebooks/06_coleta_completa_cs_mundo.ipynb` já aparecia como modificado antes desta sessão e não foi tocado.
