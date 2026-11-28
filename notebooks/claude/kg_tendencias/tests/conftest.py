import sys
from pathlib import Path

import matplotlib
import pytest

matplotlib.use("Agg")
RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from nbfuncs import carregar_funcoes  # noqa: E402


@pytest.fixture(scope="session")
def nb():
    """nb("02_leiden") -> namespace com as funções do notebook."""
    cache = {}
    return lambda nome: cache.setdefault(nome, carregar_funcoes(f"{nome}.ipynb"))
