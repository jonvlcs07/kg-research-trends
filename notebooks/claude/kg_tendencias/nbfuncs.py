"""Carrega funções definidas dentro dos notebooks (células com a tag `funcoes`).

Assim a lógica fica visível no notebook e os testes importam exatamente o mesmo código.
"""
import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any

RAIZ = Path(__file__).resolve().parent


def _celulas(nome: str) -> list[dict]:
    """Células de código de um notebook.

    Args:
        nome: nome do arquivo .ipynb, relativo à pasta deste módulo.

    Returns:
        Lista das células de código (dicionários no formato nbformat).
    """
    nb = json.loads((RAIZ / nome).read_text(encoding="utf-8"))
    return [c for c in nb["cells"] if c["cell_type"] == "code"]


def carregar_funcoes(nome: str) -> SimpleNamespace:
    """Executa só as células com a tag `funcoes` do notebook e devolve o que foi definido.

    Args:
        nome: nome do arquivo .ipynb (ex.: "05_deteccao.ipynb").

    Returns:
        Namespace com as funções e constantes definidas nas células `funcoes`.

    Exemplo:
        >>> f05 = carregar_funcoes("05_deteccao.ipynb")
        >>> f05.detect_zscore(serie, limiar=2.0)
    """
    ns = {"__name__": nome}
    for c in _celulas(nome):
        if "funcoes" in c.get("metadata", {}).get("tags", []):
            exec(compile("".join(c["source"]), nome, "exec"), ns)
    return SimpleNamespace(**{k: v for k, v in ns.items() if not k.startswith("__")})


def rodar_notebook(nome: str) -> dict[str, Any]:
    """Executa todas as células de código do notebook, sem Jupyter (usado no teste de integração).

    Args:
        nome: nome do arquivo .ipynb.

    Returns:
        Namespace global (dict) ao final da execução. `display` vira uma função vazia.
    """
    ns = {"__name__": "__main__", "display": lambda *a, **k: None}
    for c in _celulas(nome):
        exec(compile("".join(c["source"]), nome, "exec"), ns)
    return ns
