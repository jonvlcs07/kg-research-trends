# KG Research Trends

Projeto da disciplina de Grafos de Conhecimento: identificação de tendências em publicações científicas e comunidades emergentes em grafos temporais de autores, artigos e temas.

## Pré-requisitos

Instale o [uv](https://docs.astral.sh/uv/getting-started/installation/).

## Configuração

Na raiz do projeto:

```bash
uv python install 3.11
uv sync
uv run python -m ipykernel install --user --name kg-research-trends --display-name "Python (kg-research-trends)"
uv run jupyter lab
```

O comando `uv sync` cria `.venv` e instala as dependências do `pyproject.toml` (e cria `uv.lock` se ainda não existir). Para adicionar pacotes: `uv add nome-do-pacote`.

## Estrutura

- `notebooks/`: análises exploratórias e notebook de referência.
- `data/raw/`: dados originais.
- `data/processed/`: dados tratados e grafos temporais.
- `src/kg_research_trends/`: código reutilizável.
- `outputs/figures/`: gráficos.
- `outputs/tables/`: tabelas e resultados.

## Sobre o notebook original

`notebooks/day_18_arxiv_analysis.ipynb` utiliza `networkx`, `numpy`, `pandas`, `scipy` e `scikit-network`, além de módulos da biblioteca padrão e IPython (instalado como dependência do Jupyter).

**Importante:** o arquivo CSV `data/arxiv_network_science_data.csv` referenciado pelo notebook original não foi fornecido. Coloque-o em `data/` e execute o notebook a partir da raiz do projeto, ou ajuste o caminho de leitura conforme o diretório de execução.

O pacote de projeto inclui todas as dependências declaradas, mas a instalação na sua máquina precisa ser feita com `uv sync`.
