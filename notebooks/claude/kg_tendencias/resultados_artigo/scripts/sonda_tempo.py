"""Sonda de custo: roda 01→04 da UFSC num recorte curto de anos e cronometra cada etapa."""
import sys, time
import comum as c
a0, a1 = int(sys.argv[1]), int(sys.argv[2])
log = c.Log("sonda_tempo")
f01, f02, f03, f04, f05 = (c.carregar_funcoes(n) for n in ["01_janelas.ipynb", "02_leiden.ipynb", "03_casamento.ipynb", "04_metricas.ipynb", "05_deteccao.ipynb"])
art = c.carregar_ufsc((a0, a1))
log(f"recorte {a0}-{a1}: {len(art)} artigos")
grafos, coms, m = c.rodar_01_04(art, f01, f02, f03, f04, log)
t = time.time(); estr, cont = c.detectar(m, f05); log(f"  05/06 detecção em {time.time()-t:.0f}s")
log(f"comunidades/janela mediana {coms.groupby('fim').size().median()} · total {log.decorrido():.0f}s")
