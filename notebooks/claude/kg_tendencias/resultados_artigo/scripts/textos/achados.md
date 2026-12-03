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
