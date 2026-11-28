"""Configuração de logs com loguru: arquivo detalhado + saída mínima no notebook.

- Arquivo: tudo a partir de DEBUG (cada página, tentativas, tracebacks completos).
- Notebook: só mensagens marcadas para o notebook (``logger.bind(notebook=True)``)
  e avisos/erros, em uma linha cada, sem traceback. A barra de progresso do
  tqdm fica intacta porque a saída passa por ``tqdm.write``.

Uso::

    from kg_research_trends.logs import configurar_logs
    arquivo_log = configurar_logs(dir_logs="../logs", nome="coleta_ufsc")
"""

from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path

from loguru import logger
from tqdm import tqdm

FORMATO_ARQUIVO = (
    "{time:YYYY-MM-DD HH:mm:ss.SSS} | {level: <8} | "
    "{name}:{function}:{line} | {message}"
)

_configurado = False


def _formato_notebook(record) -> str:
    # Formato como função: o loguru NÃO anexa o traceback (ele vai só pro arquivo).
    return "{time:HH:mm:ss} | {level: <7} | {message}\n"


def _filtro_notebook(record) -> bool:
    return record["extra"].get("notebook", False) or record["level"].no >= 30  # WARNING+


def _sink_notebook(mensagem: str) -> None:
    tqdm.write(str(mensagem), end="", file=sys.stdout)


def configurar_logs(
    dir_logs: str | Path = "logs",
    nome: str = "openalex",
    nivel_arquivo: str = "DEBUG",
    notebook: bool = True,
) -> Path:
    """Remove os sinks atuais e cria: um arquivo novo por execução + saída mínima.

    Retorna o caminho do arquivo de log criado.
    """
    global _configurado
    logger.remove()

    dir_logs = Path(dir_logs)
    dir_logs.mkdir(parents=True, exist_ok=True)
    caminho = (dir_logs / f"{nome}_{datetime.now():%Y%m%d_%H%M%S}.log").resolve()

    logger.add(
        caminho,
        level=nivel_arquivo,
        format=FORMATO_ARQUIVO,
        encoding="utf-8",
        backtrace=True,
        diagnose=False,  # True mostraria valores de variáveis (ex.: api_key) no log
    )
    if notebook:
        logger.add(
            _sink_notebook,
            level="INFO",
            format=_formato_notebook,
            filter=_filtro_notebook,
            colorize=False,
        )

    _configurado = True
    logger.debug(f"Logs configurados. Arquivo: {caminho}")
    return caminho


def garantir_logs() -> None:
    """Se ninguém chamou `configurar_logs`, troca o sink padrão do loguru
    (que imprime DEBUG no notebook) pela saída mínima, sem arquivo."""
    global _configurado
    if _configurado:
        return
    logger.remove()
    logger.add(
        _sink_notebook,
        level="INFO",
        format=_formato_notebook,
        filter=_filtro_notebook,
        colorize=False,
    )
    _configurado = True
