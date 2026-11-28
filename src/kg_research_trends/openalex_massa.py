"""Download em massa do OpenAlex (ex.: todos os artigos do Brasil) COM API key.

Diferente de `openalex.py` (pensado para uso sem chave), aqui:

- A paginação é por cursor (sem o limite de 10.000 por consulta).
- A coleta é dividida em partes: um ano por parte, ou um mês por parte nos anos
  grandes. Cada parte vira um arquivo `AAAA-MM-DD_AAAA-MM-DD.jsonl.gz` com os
  registros brutos da API (nada se perde). O arquivo só aparece quando a parte
  termina (escreve em `.tmp` e renomeia), então rodar de novo retoma de onde parou.
- Várias partes são baixadas em paralelo (`n_workers`).
- Nada é impresso no notebook: tudo vai para o log (loguru). Acompanhe com
  `tail -f logs/<arquivo>.log`. A cada `intervalo_log_s` segundos sai uma linha
  PROGRESSO com tempo, artigos, %, velocidade, ETA, chamadas e custo.

Uso::

    from kg_research_trends.logs import configurar_logs
    from kg_research_trends.openalex_massa import baixar_openalex

    configurar_logs(dir_logs="logs", nome="coleta_brasil", notebook=False)
    resumo = baixar_openalex(pais="BR", dir_saida="data/raw/openalex_brasil")
"""

from __future__ import annotations

import calendar
import gzip
import json
import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

import pandas as pd
import requests
from loguru import logger

from kg_research_trends.openalex import (
    BASE_URL,
    OrcamentoDiarioEsgotado,
    _extrair_campos,
    _formatar_duracao,
    _montar_filtro,
    _normalizar_data,
)

PER_PAGE = 100  # máximo da API
CUSTO_POR_CHAMADA = 0.0001  # US$ por chamada de listagem (estimativa; o real vem nos headers)
LIMITE_POR_PARTE = 20_000  # anos com mais artigos que isso são baixados mês a mês
TENTATIVAS_PARTE = 3  # vezes que uma parte é baixada de novo se o cursor terminar antes do fim
SUFIXO = ".jsonl.gz"


class _Interrompido(Exception):
    """Outra parte falhou ou o usuário interrompeu: as demais param."""


# --------------------------------------------------------------------------- #
# Cliente HTTP (thread-safe, nunca loga a api_key)
# --------------------------------------------------------------------------- #
class _Cliente:
    def __init__(self, api_key: str, parar: threading.Event):
        self.api_key = api_key
        self.parar = parar
        self._local = threading.local()
        self._lock = threading.Lock()
        self.chamadas = 0
        self.custo_usd = 0.0
        self.restante_usd: float | None = None
        self.novas_tentativas = 0

    def _sessao(self) -> requests.Session:
        if getattr(self._local, "sessao", None) is None:
            self._local.sessao = requests.Session()
        return self._local.sessao

    def _uso(self, resp: requests.Response) -> None:
        h = resp.headers
        try:
            with self._lock:
                if "X-RateLimit-Cost-USD" in h:
                    self.custo_usd += float(h["X-RateLimit-Cost-USD"])
                if "X-RateLimit-Remaining-USD" in h:
                    self.restante_usd = float(h["X-RateLimit-Remaining-USD"])
        except ValueError:
            pass

    def _esperar(self, motivo: str, espera: float, tentativa: int, total: int) -> None:
        with self._lock:
            self.novas_tentativas += 1
        logger.warning(
            f"{motivo}. Nova tentativa em {espera:.0f}s ({tentativa}/{total})."
        )
        if self.parar.wait(espera):
            raise _Interrompido()

    def get(self, params: dict[str, Any], tentativas: int = 10) -> dict[str, Any]:
        params = {**params, "api_key": self.api_key}
        for t in range(1, tentativas + 1):
            if self.parar.is_set():
                raise _Interrompido()
            try:
                resp = self._sessao().get(BASE_URL, params=params, timeout=120)
            except (
                requests.ConnectionError,
                requests.Timeout,
                requests.exceptions.ChunkedEncodingError,
            ) as erro:
                # só o tipo do erro: a mensagem traz a URL com a api_key
                self._esperar(f"Erro de rede ({type(erro).__name__})", min(2**t, 120), t, tentativas)
                continue

            self._uso(resp)
            if resp.status_code == 429:
                if "daily_budget" in resp.text[:1000]:
                    raise OrcamentoDiarioEsgotado(
                        "Orçamento diário da API esgotado. Rode de novo depois que "
                        "zerar (meia-noite UTC = 21h em Brasília); as partes prontas "
                        "não são baixadas de novo."
                    )
                espera = float(resp.headers.get("Retry-After") or 2**t)
                self._esperar("HTTP 429 (limite de velocidade)", espera, t, tentativas)
                continue
            if resp.status_code >= 500:
                self._esperar(f"HTTP {resp.status_code} no OpenAlex", min(2**t, 120), t, tentativas)
                continue
            if not resp.ok:
                msg = f"HTTP {resp.status_code} do OpenAlex: {resp.text[:300]}"
                logger.error(msg)
                raise RuntimeError(msg)  # sem raise_for_status: a mensagem dele tem a api_key
            try:
                dados = resp.json()
            except ValueError:
                self._esperar("Resposta não é JSON", min(2**t, 120), t, tentativas)
                continue
            with self._lock:
                self.chamadas += 1
            return dados
        raise RuntimeError(f"Falha após {tentativas} tentativas (filtro: {params.get('filter')}).")

    def resumo(self) -> str:
        restante = f"US$ {self.restante_usd:.2f}" if self.restante_usd is not None else "?"
        return (
            f"{self.chamadas:,} chamadas | US$ {self.custo_usd:.2f} gastos | "
            f"restante hoje {restante} | novas tentativas {self.novas_tentativas}"
        )


# --------------------------------------------------------------------------- #
# Partes da coleta
# --------------------------------------------------------------------------- #
@dataclass
class _Parte:
    inicio: date
    fim: date
    filtro: str
    previsto: int

    @property
    def arquivo(self) -> str:
        return f"{self.inicio}_{self.fim}{SUFIXO}"


def _montar_partes(
    cliente: _Cliente,
    filtro_base: str,
    data_inicio: str | None,
    data_fim: str | None,
    limite_por_parte: int,
) -> list[_Parte]:
    filtro = filtro_base
    if data_inicio:
        filtro += f",from_publication_date:{data_inicio}"
    if data_fim:
        filtro += f",to_publication_date:{data_fim}"
    dados = cliente.get({"filter": filtro, "group_by": "publication_year", "per_page": 200})
    por_ano = {
        int(g["key"]): g["count"]
        for g in dados.get("group_by", [])
        if str(g.get("key", "")).isdigit() and 1 <= int(g["key"]) <= 9999 and g.get("count")
    }

    d_ini = date.fromisoformat(data_inicio) if data_inicio else date.min
    d_fim = date.fromisoformat(data_fim) if data_fim else date.max

    def parte(ini: date, fim: date, previsto: int) -> _Parte | None:
        ini, fim = max(ini, d_ini), min(fim, d_fim)
        if ini > fim:
            return None
        f = f"{filtro_base},from_publication_date:{ini},to_publication_date:{fim}"
        return _Parte(ini, fim, f, previsto)

    partes: list[_Parte] = []
    for ano, n in sorted(por_ano.items()):
        if n <= limite_por_parte:
            p = parte(date(ano, 1, 1), date(ano, 12, 31), n)
            if p:
                partes.append(p)
            continue
        meses = [
            parte(date(ano, m, 1), date(ano, m, calendar.monthrange(ano, m)[1]), 0)
            for m in range(1, 13)
        ]
        meses = [p for p in meses if p]
        for p in meses:  # o previsto por mês é só para o ETA
            p.previsto = round(n / len(meses))
        partes.extend(meses)
    logger.info(f"Filtro: {filtro}")
    logger.info(f"Artigos por ano: {dict(sorted(por_ano.items()))}")
    return partes


# --------------------------------------------------------------------------- #
# Progresso (linha PROGRESSO no log a cada N segundos)
# --------------------------------------------------------------------------- #
class _Progresso:
    def __init__(self, cliente: _Cliente, total: int, ja_prontos: int,
                 partes_total: int, partes_prontas: int, intervalo_s: float):
        self.cliente = cliente
        self.total = total
        self.ja_prontos = ja_prontos  # artigos de partes baixadas em execuções anteriores
        self.partes_total = partes_total
        self.partes_prontas = partes_prontas
        self.intervalo_s = intervalo_s
        self.baixados = 0  # nesta execução
        self.incompletas: list[str] = []
        self.inicio = time.perf_counter()
        self._ultimo = self.inicio
        self._lock = threading.Lock()

    def somar(self, n: int) -> None:
        with self._lock:
            self.baixados += n
            agora = time.perf_counter()
            if agora - self._ultimo < self.intervalo_s:
                return
            self._ultimo = agora
        self.logar()

    def parte_ok(self) -> None:
        with self._lock:
            self.partes_prontas += 1

    def incompleta(self, arquivo: str, n: int, esperado: int) -> None:
        with self._lock:
            self.incompletas.append(f"{arquivo} ({n:,} de {esperado:,})")

    def logar(self, rotulo: str = "PROGRESSO") -> None:
        decorrido = time.perf_counter() - self.inicio
        feitos = self.ja_prontos + self.baixados
        pct = 100 * feitos / self.total if self.total else 100.0
        taxa = self.baixados / decorrido if decorrido > 0 else 0.0
        faltam = max(self.total - feitos, 0)
        eta = _formatar_duracao(faltam / taxa) if taxa > 0 else "?"
        logger.info(
            f"{rotulo} | {_formatar_duracao(decorrido)} | "
            f"{feitos:,} / {self.total:,} artigos ({pct:.1f}%) | "
            f"{taxa:,.0f} art/s | ETA {eta} | "
            f"partes {self.partes_prontas}/{self.partes_total} | {self.cliente.resumo()}"
        )


def _faltam(n: int, esperado: int | None) -> int:
    """Quantos registros faltam além da tolerância (o índice muda um pouco durante a coleta)."""
    if not esperado:
        return 0
    tolerancia = max(10, int(esperado * 0.001))
    return max(esperado - n - tolerancia, 0)


def _baixar_parte(
    cliente: _Cliente, parte: _Parte, pasta: Path, campos: list[str] | None,
    progresso: _Progresso,
) -> int:
    """Baixa uma parte inteira por cursor.

    Confere o total com o `meta.count` da primeira página: o OpenAlex às vezes
    encerra o cursor antes do fim (página vazia ou sem `next_cursor`) sem dar
    erro. Nesse caso a parte é baixada de novo, até `TENTATIVAS_PARTE` vezes;
    se continuar faltando, o arquivo fica salvo e a parte é marcada como
    incompleta (WARNING no log e `partes_incompletas` no resumo).
    """
    destino = pasta / parte.arquivo
    tmp = destino.with_name(destino.name + ".tmp")
    t0 = time.perf_counter()

    for tentativa in range(1, TENTATIVAS_PARTE + 1):
        params: dict[str, Any] = {"filter": parte.filtro, "per_page": PER_PAGE, "cursor": "*"}
        if campos:
            params["select"] = ",".join(campos)
        n = 0
        esperado: int | None = None
        try:
            with gzip.open(tmp, "wt", encoding="utf-8") as f:
                while True:
                    dados = cliente.get(params)
                    meta = dados.get("meta") or {}
                    if esperado is None:
                        esperado = meta.get("count")
                    resultados = dados.get("results") or []
                    for w in resultados:
                        f.write(json.dumps(w, ensure_ascii=False))
                        f.write("\n")
                    n += len(resultados)
                    progresso.somar(len(resultados))
                    cursor = meta.get("next_cursor")
                    if not resultados or not cursor:
                        break
                    params["cursor"] = cursor
        except BaseException:
            tmp.unlink(missing_ok=True)
            raise

        faltam = _faltam(n, esperado)
        if not faltam:
            break
        if tentativa < TENTATIVAS_PARTE:
            logger.warning(
                f"Parte {parte.inicio}..{parte.fim}: cursor terminou antes do fim "
                f"({n:,} de {esperado:,}). Baixando a parte de novo "
                f"({tentativa + 1}/{TENTATIVAS_PARTE})."
            )
            progresso.somar(-n)  # a parte recomeça do zero
        else:
            logger.warning(
                f"PARTE INCOMPLETA | {parte.inicio}..{parte.fim}: {n:,} de {esperado:,} "
                f"depois de {TENTATIVAS_PARTE} tentativas. O arquivo fica salvo; para "
                f"tentar de novo, apague {destino.name} e rode a coleta outra vez."
            )
            progresso.incompleta(destino.name, n, esperado)

    tmp.replace(destino)
    logger.info(
        f"Parte {parte.inicio}..{parte.fim}: {n:,} artigos em "
        f"{_formatar_duracao(time.perf_counter() - t0)}"
    )
    return n


# --------------------------------------------------------------------------- #
# Funções públicas
# --------------------------------------------------------------------------- #
def _preparar(pais, tipo, data_inicio, data_fim, api_key, area=None):
    api_key = api_key or os.getenv("OPENALEX_API_KEY")
    if not api_key:
        raise ValueError("Sem API key: coloque OPENALEX_API_KEY=... no .env da raiz do projeto.")
    inicio = _normalizar_data(data_inicio, fim=False)
    fim = _normalizar_data(data_fim, fim=True)
    # area: área principal (primary_topic.field), nome em inglês ("Computer Science") ou ID (17)
    filtro_base = _montar_filtro(pais, None, None, tipo, area_principal=area)
    return api_key, inicio, fim, filtro_base


def estimar_coleta(
    pais: str | None = "BR",
    tipo: str | None = "article",
    data_inicio: str | int | None = None,
    data_fim: str | int | None = None,
    api_key: str | None = None,
    area: str | int | list | None = None,
) -> dict[str, Any]:
    """Uma única chamada: quantos artigos, quantas chamadas e quanto deve custar.

    `pais=None` = mundo inteiro. `area` filtra pela área principal do OpenAlex
    (ex.: "Computer Science" ou 17).
    """
    api_key, inicio, fim, filtro_base = _preparar(pais, tipo, data_inicio, data_fim, api_key, area)
    cliente = _Cliente(api_key, threading.Event())
    partes = _montar_partes(cliente, filtro_base, inicio, fim, LIMITE_POR_PARTE)
    total = sum(p.previsto for p in partes)
    chamadas = sum(-(-p.previsto // PER_PAGE) + 1 for p in partes)
    return {
        "artigos": total,
        "partes": len(partes),
        "chamadas_previstas": chamadas,
        "custo_previsto_usd": round(chamadas * CUSTO_POR_CHAMADA, 2),
        "restante_hoje_usd": cliente.restante_usd,
    }


def baixar_openalex(
    dir_saida: str | Path,
    pais: str | None = "BR",
    tipo: str | None = "article",
    data_inicio: str | int | None = None,
    data_fim: str | int | None = None,
    campos: list[str] | None = None,
    n_workers: int = 4,
    intervalo_log_s: float = 30,
    limite_por_parte: int = LIMITE_POR_PARTE,
    api_key: str | None = None,
    area: str | int | list | None = None,
) -> dict[str, Any]:
    """Baixa todos os works do filtro para `dir_saida` (um .jsonl.gz por parte).

    `campos=None` baixa o registro completo; uma lista (ex.: ["id", "title",
    "authorships"]) usa o `select` da API. `pais=None` = mundo inteiro; `area`
    filtra pela área principal (ex.: "Computer Science"). Rodar de novo com os
    mesmos parâmetros pula as partes já prontas. Retorna um resumo curto.
    """
    api_key, inicio, fim, filtro_base = _preparar(pais, tipo, data_inicio, data_fim, api_key, area)
    pasta = Path(dir_saida)
    pasta.mkdir(parents=True, exist_ok=True)

    consulta = {"filtro": filtro_base, "data_inicio": inicio, "data_fim": fim,
                "campos": campos, "limite_por_parte": limite_por_parte}
    arq_consulta = pasta / "consulta.json"
    if arq_consulta.exists():
        anterior = json.loads(arq_consulta.read_text(encoding="utf-8"))
        if anterior != consulta:
            raise ValueError(
                f"{pasta} já tem uma coleta com outros parâmetros ({anterior}). "
                "Use outra pasta em dir_saida."
            )
    else:
        arq_consulta.write_text(json.dumps(consulta, indent=2, ensure_ascii=False), encoding="utf-8")

    parar = threading.Event()
    cliente = _Cliente(api_key, parar)
    t0 = time.perf_counter()
    status = "concluido"

    try:
        partes = _montar_partes(cliente, filtro_base, inicio, fim, limite_por_parte)
        prontas = [p for p in partes if (pasta / p.arquivo).exists()]
        pendentes = [p for p in partes if not (pasta / p.arquivo).exists()]
        pendentes.sort(key=lambda p: p.previsto, reverse=True)  # maiores primeiro

        total = sum(p.previsto for p in partes)
        chamadas = sum(-(-p.previsto // PER_PAGE) + 1 for p in pendentes)
        logger.info(
            f"INICIO | {total:,} artigos em {len(partes)} partes | {len(prontas)} já prontas, "
            f"{len(pendentes)} a baixar | ~{chamadas:,} chamadas, ~US$ "
            f"{chamadas * CUSTO_POR_CHAMADA:.2f} | {n_workers} em paralelo | pasta {pasta.resolve()}"
        )
        progresso = _Progresso(
            cliente, total, sum(p.previsto for p in prontas),
            len(partes), len(prontas), intervalo_log_s,
        )

        executor = ThreadPoolExecutor(max_workers=n_workers)
        futuros = {
            executor.submit(_baixar_parte, cliente, p, pasta, campos, progresso): p
            for p in pendentes
        }
        try:
            for fut in as_completed(futuros):
                fut.result()
                progresso.parte_ok()
        except BaseException:
            parar.set()  # as outras partes param na próxima chamada
            for f in futuros:
                f.cancel()
            raise
        finally:
            executor.shutdown(wait=True)
        progresso.logar("FIM")

    except OrcamentoDiarioEsgotado as erro:
        status = "orcamento_esgotado"
        logger.error(str(erro))
    except KeyboardInterrupt:
        status = "interrompido"
        logger.warning("Interrompido pelo usuário. Partes prontas ficam salvas; rode de novo para continuar.")
    except Exception as erro:
        logger.opt(exception=True).error(f"Coleta quebrou: {type(erro).__name__}: {erro} | {cliente.resumo()}")
        raise

    prontas = len(list(pasta.glob(f"*{SUFIXO}")))
    resumo = {
        "status": status,
        "partes_prontas": f"{prontas}/{len(partes) if 'partes' in locals() else '?'}",
        "tempo": _formatar_duracao(time.perf_counter() - t0),
        "chamadas": cliente.chamadas,
        "custo_usd": round(cliente.custo_usd, 2),
        "restante_hoje_usd": cliente.restante_usd,
        "pasta": str(pasta.resolve()),
    }
    if "progresso" in locals() and progresso.incompletas:
        resumo["partes_incompletas"] = progresso.incompletas
    logger.info(f"RESUMO | {resumo}")
    return resumo


def converter_para_parquet(
    dir_bruto: str | Path,
    dir_saida: str | Path,
    pais: str | None = "BR",
) -> int:
    """Converte cada .jsonl.gz em um .parquet com colunas planas.

    Usa as mesmas colunas de `openalex.buscar_artigos_por_pais` (com extras)
    e adiciona `autores_ids` e `referencias` (IDs dos works citados).
    Uma parte por vez, para não estourar a memória. Pula as já convertidas.
    Retorna o número de artigos convertidos nesta execução.
    """
    dir_bruto, dir_saida = Path(dir_bruto), Path(dir_saida)
    dir_saida.mkdir(parents=True, exist_ok=True)
    arquivos = sorted(dir_bruto.glob(f"*{SUFIXO}"))
    t0, total = time.perf_counter(), 0
    logger.info(f"CONVERSAO | {len(arquivos)} arquivos de {dir_bruto.resolve()}")

    for i, arq in enumerate(arquivos, 1):
        destino = dir_saida / arq.name.replace(SUFIXO, ".parquet")
        if destino.exists():
            continue
        linhas = []
        with gzip.open(arq, "rt", encoding="utf-8") as f:
            for linha in f:
                w = json.loads(linha)
                r = _extrair_campos(w, pais, incluir_extras=True)
                r["autores_ids"] = [
                    (a.get("author") or {}).get("id") for a in w.get("authorships") or []
                ]
                r["referencias"] = w.get("referenced_works") or []
                linhas.append(r)
        tmp = destino.with_name(destino.name + ".tmp")
        pd.DataFrame(linhas).to_parquet(tmp, index=False)
        tmp.replace(destino)
        total += len(linhas)
        logger.info(
            f"CONVERSAO | {i}/{len(arquivos)} {arq.name}: {len(linhas):,} artigos | "
            f"total {total:,} | {_formatar_duracao(time.perf_counter() - t0)}"
        )
    logger.info(f"CONVERSAO FIM | {total:,} artigos em {_formatar_duracao(time.perf_counter() - t0)}")
    return total


def juntar_parquet(dir_parquet: str | Path, arquivo_final: str | Path) -> int:
    """Junta os .parquet de cada parte num único arquivo (sem duplicados).

    Lê parte por parte com pandas (evita conflito de schema entre partes em que
    uma coluna veio toda vazia). Precisa de RAM para o df inteiro, ~2x no pico.
    Retorna o número de artigos no arquivo final.
    """
    dir_parquet, arquivo_final = Path(dir_parquet), Path(arquivo_final)
    arquivos = sorted(dir_parquet.glob("*.parquet"))
    t0 = time.perf_counter()
    logger.info(f"JUNTAR | {len(arquivos)} partes de {dir_parquet.resolve()}")

    df = pd.concat([pd.read_parquet(a) for a in arquivos], ignore_index=True)
    duplicados = int(df.duplicated("id").sum())
    if duplicados:
        logger.warning(f"JUNTAR | {duplicados:,} artigos duplicados removidos")
        df = df.drop_duplicates("id", ignore_index=True)

    arquivo_final.parent.mkdir(parents=True, exist_ok=True)
    tmp = arquivo_final.with_name(arquivo_final.name + ".tmp")
    df.to_parquet(tmp, index=False)
    tmp.replace(arquivo_final)
    logger.info(
        f"JUNTAR FIM | {len(df):,} artigos em {arquivo_final.resolve()} "
        f"({arquivo_final.stat().st_size / 1e9:.2f} GB) | "
        f"{_formatar_duracao(time.perf_counter() - t0)}"
    )
    return len(df)
