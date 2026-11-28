"""Coleta de artigos do OpenAlex filtrados por país, instituição, área e data.

Uso básico::

    from kg_research_trends.logs import configurar_logs
    from kg_research_trends.openalex import buscar_artigos_por_pais

    configurar_logs(dir_logs="logs", nome="coleta")   # opcional, recomendado
    df = buscar_artigos_por_pais("BR", instituicao="I4104125", data_inicio=2016)

Como a busca completa funciona SEM chave:

- Sem chave, a paginação por cursor só devolve a primeira página, mas a
  paginação por página (`page=1, 2, ...`) funciona até 10.000 resultados por
  consulta. Por isso a coleta é dividida por ano de publicação; um ano com mais
  de 10.000 artigos é dividido ao meio (por data) até cada parte caber.
- A ordenação é pelo ID OpenAlex (`sort=openalex`), única por artigo, para a
  paginação não pular nem repetir artigos.
- Com `dir_checkpoint`, cada ano concluído é salvo em parquet. Se a execução
  quebrar (rede, orçamento diário esgotado...), rodar de novo reaproveita os
  anos já baixados.

Sobre o orçamento (https://help.openalex.org/access/example-costs/):

- Cada chamada de listagem custa US$ 0,0001 e traz até 100 artigos.
- Sem chave: US$ 0,10/dia, compartilhados por todos do seu IP (~100 mil
  artigos). Com chave gratuita (``OPENALEX_API_KEY``): US$ 1/dia. O orçamento
  zera à meia-noite UTC (21h em Brasília).
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import time
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import pandas as pd
import requests
from loguru import logger
from tqdm import tqdm

from kg_research_trends.logs import garantir_logs

BASE_URL = "https://api.openalex.org/works"
PER_PAGE = 100  # máximo suportado pela API
MAX_AMOSTRA = 10_000  # limite do parâmetro `sample` no OpenAlex
LIMITE_PAGINACAO = 10_000  # page * per_page não pode passar disso
ORDENACAO = "openalex"  # ID OpenAlex: único por artigo -> paginação estável

log_nb = logger.bind(notebook=True)  # mensagens que também aparecem no notebook

# As 26 áreas (fields) do OpenAlex: nome -> ID. Lista estável (GET /fields).
AREAS: dict[str, int] = {
    "Agricultural and Biological Sciences": 11,
    "Arts and Humanities": 12,
    "Biochemistry, Genetics and Molecular Biology": 13,
    "Business, Management and Accounting": 14,
    "Chemical Engineering": 15,
    "Chemistry": 16,
    "Computer Science": 17,
    "Decision Sciences": 18,
    "Earth and Planetary Sciences": 19,
    "Economics, Econometrics and Finance": 20,
    "Energy": 21,
    "Engineering": 22,
    "Environmental Science": 23,
    "Immunology and Microbiology": 24,
    "Materials Science": 25,
    "Mathematics": 26,
    "Medicine": 27,
    "Neuroscience": 28,
    "Nursing": 29,
    "Pharmacology, Toxicology and Pharmaceutics": 30,
    "Physics and Astronomy": 31,
    "Psychology": 32,
    "Social Sciences": 33,
    "Dentistry": 35,
    "Health Professions": 36,
    "Veterinary": 34,
}

# Só os campos de nível raiz necessários (o `select` não aceita campos aninhados).
CAMPOS_SELECT = [
    "id",
    "doi",
    "title",
    "publication_year",
    "publication_date",
    "authorships",
    "cited_by_count",
    "primary_topic",
    "topics",
    "keywords",
    "sustainable_development_goals",
]


def _normalizar_data(valor: str | int | None, fim: bool) -> str | None:
    """Aceita 'AAAA-MM-DD' ou apenas o ano (2020 / '2020')."""
    if valor is None:
        return None
    valor = str(valor).strip()
    if len(valor) == 4 and valor.isdigit():
        return f"{valor}-12-31" if fim else f"{valor}-01-01"
    return valor


def _como_lista(valor: Any) -> list:
    if valor is None:
        return []
    if isinstance(valor, (list, tuple, set)):
        return list(valor)
    return [valor]


def _id_area(area: str | int) -> int:
    """Converte nome ("Computer Science") ou ID (17, "17", "fields/17") em ID."""
    texto = str(area).strip().rstrip("/").split("/")[-1]
    if texto.isdigit():
        return int(texto)
    por_nome = {nome.lower(): i for nome, i in AREAS.items()}
    if texto.lower() not in por_nome:
        raise ValueError(
            f"Área desconhecida: {area!r}. Use o nome em inglês ou o ID. "
            f"Opções: {', '.join(sorted(AREAS))}"
        )
    return por_nome[texto.lower()]


def _id_instituicao(inst: str) -> str:
    """Aceita "I4104125" ou "https://openalex.org/I4104125"."""
    return str(inst).strip().rstrip("/").split("/")[-1].upper()


def _montar_filtro(
    pais: str | None,
    data_inicio: str | int | None,
    data_fim: str | int | None,
    tipo: str | None,
    area_principal: str | int | list | None = None,
    instituicao: str | list | None = None,
) -> str:
    filtros = []
    if pais:
        filtros.append(f"authorships.countries:{pais.upper()}")
    if (inicio := _normalizar_data(data_inicio, fim=False)) is not None:
        filtros.append(f"from_publication_date:{inicio}")
    if (fim := _normalizar_data(data_fim, fim=True)) is not None:
        filtros.append(f"to_publication_date:{fim}")
    if tipo:
        filtros.append(f"type:{tipo}")
    if areas := _como_lista(area_principal):
        # `|` = OU entre os valores
        ids = "|".join(str(_id_area(a)) for a in areas)
        filtros.append(f"primary_topic.field.id:{ids}")
    if insts := _como_lista(instituicao):
        # `lineage` inclui também as sub-instituições (departamentos, campi...)
        ids = "|".join(_id_instituicao(i) for i in insts)
        filtros.append(f"authorships.institutions.lineage:{ids}")
    if not filtros:
        raise ValueError("Informe ao menos um filtro (pais, instituicao, area...).")
    return ",".join(filtros)


class OrcamentoDiarioEsgotado(RuntimeError):
    """A API recusou a chamada porque o orçamento diário acabou."""


@dataclass
class _Estado:
    """Sessão HTTP + contabilidade de uso da API durante uma coleta."""

    session: requests.Session
    api_key: str | None = None
    chamadas: int = 0
    custo_usd: float = 0.0
    restante_usd: float | None = None
    reset_s: int | None = None
    inicio: float = field(default_factory=time.perf_counter)

    def resumo_uso(self) -> str:
        restante = (
            f"US$ {self.restante_usd:.4f}" if self.restante_usd is not None else "?"
        )
        return (
            f"{self.chamadas} chamadas, US$ {self.custo_usd:.4f} gastos, "
            f"restante hoje: {restante}"
        )


def _atualizar_uso(estado: _Estado, resp: requests.Response) -> None:
    h = resp.headers
    try:
        if "X-RateLimit-Cost-USD" in h:
            estado.custo_usd += float(h["X-RateLimit-Cost-USD"])
        if "X-RateLimit-Remaining-USD" in h:
            estado.restante_usd = float(h["X-RateLimit-Remaining-USD"])
        if "X-RateLimit-Reset" in h:
            estado.reset_s = int(float(h["X-RateLimit-Reset"]))
    except ValueError:
        logger.debug(f"Cabeçalhos de uso inesperados: {dict(h)}")


def _get(
    estado: _Estado,
    params: dict[str, Any],
    tentativas: int = 8,
) -> dict[str, Any]:
    """GET com novas tentativas em erro de rede, 429 e 5xx.

    Nunca registra `params` inteiro no log, para não vazar a api_key.
    """
    if estado.api_key:
        params = {**params, "api_key": estado.api_key}
    rotulo = f"page={params.get('page', '-')} | {params.get('filter', '')}"

    for tentativa in range(1, tentativas + 1):
        t0 = time.perf_counter()
        try:
            resp = estado.session.get(BASE_URL, params=params, timeout=90)
        except (
            requests.ConnectionError,
            requests.Timeout,
            requests.exceptions.ChunkedEncodingError,
        ) as erro:
            espera = min(2**tentativa, 120)
            logger.warning(
                f"Erro de rede ({type(erro).__name__}). Tentativa "
                f"{tentativa}/{tentativas}; nova tentativa em {espera}s."
            )
            logger.debug(f"Detalhe do erro de rede: {erro!r} | {rotulo}")
            time.sleep(espera)
            continue

        duracao = time.perf_counter() - t0
        _atualizar_uso(estado, resp)

        if resp.status_code == 429:
            corpo = resp.text[:500]
            if "daily_budget" in corpo:
                horas = (estado.reset_s or 0) / 3600
                logger.debug(f"Resposta 429 daily_budget: {corpo}")
                raise OrcamentoDiarioEsgotado(
                    f"Orçamento diário da API esgotado ({estado.resumo_uso()}). "
                    f"Zera em ~{horas:.1f} h (meia-noite UTC)."
                )
            espera = float(resp.headers.get("Retry-After") or 2**tentativa)
            logger.warning(
                f"Limite de velocidade (429). Aguardando {espera:.0f}s "
                f"(tentativa {tentativa}/{tentativas})."
            )
            logger.debug(f"Resposta 429: {corpo} | {rotulo}")
            time.sleep(espera)
            continue

        if resp.status_code >= 500:
            espera = min(2**tentativa, 120)
            logger.warning(
                f"Erro {resp.status_code} no servidor do OpenAlex. Nova tentativa "
                f"em {espera}s ({tentativa}/{tentativas})."
            )
            logger.debug(f"Resposta {resp.status_code}: {resp.text[:500]} | {rotulo}")
            time.sleep(espera)
            continue

        if not resp.ok:
            logger.error(f"HTTP {resp.status_code}: {resp.text[:300]}")
            logger.debug(f"Requisição que falhou: {rotulo}")
            resp.raise_for_status()

        estado.chamadas += 1
        logger.debug(
            f"HTTP 200 em {duracao:.2f}s, {len(resp.content) / 1e6:.2f} MB | "
            f"{rotulo} | restante hoje: US$ {estado.restante_usd}"
        )
        return resp.json()

    raise RuntimeError(f"Falha após {tentativas} tentativas: {rotulo}")


def _paginar(
    estado: _Estado,
    params: dict[str, Any],
    limite: int | None,
    barra: tqdm,
    primeira: dict[str, Any] | None = None,
) -> tuple[list[dict[str, Any]], int]:
    """Pagina por `page` até acabar, até `limite` ou até 10.000 resultados.

    Retorna (works, total_informado_pela_api).
    """
    params = dict(params, per_page=PER_PAGE, page=params.get("page", 1))
    dados = primeira if primeira is not None else _get(estado, params)
    total = dados["meta"].get("count") or 0
    alvo = min(total, LIMITE_PAGINACAO)
    if limite is not None:
        alvo = min(alvo, limite)

    works: list[dict[str, Any]] = []
    while True:
        resultados = dados.get("results", [])[: alvo - len(works)]
        works.extend(resultados)
        barra.update(len(resultados))
        if not resultados or len(works) >= alvo:
            break
        params["page"] += 1
        dados = _get(estado, params)
    return works, total


def _coletar_intervalo(
    estado: _Estado,
    filtro_base: str,
    inicio: date,
    fim: date,
    limite: int | None,
    barra: tqdm,
) -> tuple[list[dict[str, Any]], bool]:
    """Coleta [inicio, fim]. Divide ao meio se passar de 10.000 artigos.

    Retorna (works, completo). `completo` é False se parou por `limite` ou se
    um único dia tinha mais de 10.000 artigos.
    """
    params = {
        "filter": f"{filtro_base},from_publication_date:{inicio},"
        f"to_publication_date:{fim}",
        "select": ",".join(CAMPOS_SELECT),
        "sort": ORDENACAO,
        "per_page": PER_PAGE,
        "page": 1,
    }
    primeira = _get(estado, params)
    total = primeira["meta"].get("count") or 0

    if total > LIMITE_PAGINACAO and inicio < fim:
        meio = inicio + (fim - inicio) // 2
        logger.info(
            f"{inicio}..{fim}: {total:,} artigos (> {LIMITE_PAGINACAO:,}). "
            f"Dividindo em {inicio}..{meio} e {meio + timedelta(days=1)}..{fim}."
        )
        a, completo_a = _coletar_intervalo(
            estado, filtro_base, inicio, meio, limite, barra
        )
        if limite is not None:
            limite -= len(a)
            if limite <= 0:
                return a, False
        b, completo_b = _coletar_intervalo(
            estado, filtro_base, meio + timedelta(days=1), fim, limite, barra
        )
        return a + b, completo_a and completo_b

    if total > LIMITE_PAGINACAO:
        log_nb.warning(
            f"{inicio}: {total:,} artigos num único dia; só os primeiros "
            f"{LIMITE_PAGINACAO:,} serão coletados."
        )

    works, total = _paginar(estado, params, limite, barra, primeira=primeira)
    completo = len(works) >= total
    if not completo and (limite is None or len(works) < limite):
        logger.warning(
            f"{inicio}..{fim}: a API informou {total:,} artigos, mas vieram "
            f"{len(works):,}."
        )
    return works, completo


def _nomes_unicos(itens: list[str | None]) -> list[str]:
    """Remove None e duplicados preservando a ordem."""
    return list(dict.fromkeys(i for i in itens if i))


def _extrair_campos(
    work: dict[str, Any],
    pais: str | None,
    incluir_extras: bool,
) -> dict[str, Any]:
    authorships = work.get("authorships") or []
    topics = work.get("topics") or []

    instituicoes = [
        inst for a in authorships for inst in (a.get("institutions") or [])
    ]

    registro: dict[str, Any] = {
        "id": work.get("id"),
        "titulo": work.get("title"),
        "ano": work.get("publication_year"),
        "autores": _nomes_unicos(
            [(a.get("author") or {}).get("display_name") for a in authorships]
        ),
        "topicos": _nomes_unicos([t.get("display_name") for t in topics]),
        "citacoes": work.get("cited_by_count"),
        "instituicoes": _nomes_unicos([i.get("display_name") for i in instituicoes]),
        "instituicoes_pais": _nomes_unicos(
            [
                i.get("display_name")
                for i in instituicoes
                if pais and (i.get("country_code") or "").upper() == pais.upper()
            ]
        ),
    }

    if incluir_extras:
        primario = work.get("primary_topic") or {}
        registro.update(
            {
                "data_publicacao": work.get("publication_date"),
                "doi": work.get("doi"),
                # Hierarquia: domínio > área (field) > subárea (subfield) > tópico
                "topico_principal": primario.get("display_name"),
                "subarea_principal": (primario.get("subfield") or {}).get("display_name"),
                "area_principal": (primario.get("field") or {}).get("display_name"),
                "dominio_principal": (primario.get("domain") or {}).get("display_name"),
                "subareas": _nomes_unicos(
                    [(t.get("subfield") or {}).get("display_name") for t in topics]
                ),
                "areas": _nomes_unicos(
                    [(t.get("field") or {}).get("display_name") for t in topics]
                ),
                "dominios": _nomes_unicos(
                    [(t.get("domain") or {}).get("display_name") for t in topics]
                ),
                "palavras_chave": _nomes_unicos(
                    [k.get("display_name") for k in work.get("keywords") or []]
                ),
                "ods": _nomes_unicos(
                    [
                        s.get("display_name")
                        for s in work.get("sustainable_development_goals") or []
                    ]
                ),
            }
        )
    return registro


def _contar_por_ano(estado: _Estado, filtro: str) -> dict[int, int]:
    dados = _get(estado, {"filter": filtro, "group_by": "publication_year"})
    contagens = {
        int(g["key"]): g["count"]
        for g in dados.get("group_by", [])
        if str(g.get("key", "")).isdigit() and g.get("count")
    }
    return dict(sorted(contagens.items()))


def _dir_da_consulta(dir_checkpoint: str | Path, descricao: dict[str, Any]) -> Path:
    """Subpasta própria para cada consulta (filtros diferentes não se misturam)."""
    texto = json.dumps(descricao, sort_keys=True, ensure_ascii=False)
    pasta = Path(dir_checkpoint) / hashlib.sha1(texto.encode()).hexdigest()[:12]
    pasta.mkdir(parents=True, exist_ok=True)
    (pasta / "consulta.json").write_text(
        json.dumps(descricao, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return pasta


def _formatar_duracao(segundos: float) -> str:
    m, s = divmod(int(segundos), 60)
    h, m = divmod(m, 60)
    return f"{h}h{m:02d}m{s:02d}s" if h else f"{m}m{s:02d}s"


def _coleta_amostra(
    estado: _Estado,
    filtro: str,
    n_amostra: int,
    seed: int,
    verbose: bool,
) -> list[dict[str, Any]]:
    params = {
        "filter": filtro,
        "select": ",".join(CAMPOS_SELECT),
        "sample": n_amostra,
        "seed": seed,
    }
    log_nb.info(f"Amostra aleatória de {n_amostra:,} artigos (seed={seed}).")
    with tqdm(total=n_amostra, desc="Artigos", unit="art", disable=not verbose) as barra:
        works, _ = _paginar(estado, params, n_amostra, barra)
    return works


def _coleta_completa(
    estado: _Estado,
    filtro_base: str,
    data_inicio: str | None,
    data_fim: str | None,
    max_resultados: int | None,
    pasta: Path | None,
    converter,
    verbose: bool,
) -> list[pd.DataFrame]:
    filtro_com_datas = filtro_base
    if data_inicio:
        filtro_com_datas += f",from_publication_date:{data_inicio}"
    if data_fim:
        filtro_com_datas += f",to_publication_date:{data_fim}"

    por_ano = _contar_por_ano(estado, filtro_com_datas)
    total = sum(por_ano.values())
    alvo = min(total, max_resultados) if max_resultados else total
    chamadas_previstas = sum(math.ceil(n / PER_PAGE) for n in por_ano.values())
    if max_resultados:
        chamadas_previstas = min(chamadas_previstas, math.ceil(alvo / PER_PAGE) + len(por_ano))

    logger.info(f"Filtro: {filtro_com_datas}")
    logger.info(f"Artigos por ano: {por_ano}")
    log_nb.info(
        f"{total:,} artigos em {len(por_ano)} anos. Coletando {alvo:,} "
        f"(~{chamadas_previstas} chamadas, ~US$ {chamadas_previstas * 0.0001:.4f})."
    )
    if estado.restante_usd is not None:
        restante_chamadas = int(estado.restante_usd / 0.0001)
        if restante_chamadas < chamadas_previstas:
            log_nb.warning(
                f"Restam ~{restante_chamadas} chamadas no orçamento de hoje, menos "
                f"que as ~{chamadas_previstas} previstas. A coleta deve parar no "
                "meio; com checkpoint, rode de novo depois que o orçamento zerar."
            )
        else:
            log_nb.info(f"Orçamento de hoje: US$ {estado.restante_usd:.4f} disponíveis.")

    d_inicio = date.fromisoformat(data_inicio) if data_inicio else None
    d_fim = date.fromisoformat(data_fim) if data_fim else None

    partes: list[pd.DataFrame] = []
    coletados = 0
    with tqdm(total=alvo, desc="Artigos", unit="art", disable=not verbose) as barra:
        for ano, n_ano in por_ano.items():
            if max_resultados is not None and coletados >= max_resultados:
                break
            ini = max(date(ano, 1, 1), d_inicio) if d_inicio else date(ano, 1, 1)
            fim = min(date(ano, 12, 31), d_fim) if d_fim else date(ano, 12, 31)
            barra.set_postfix_str(str(ano))
            arquivo = pasta / f"{ini}_{fim}.parquet" if pasta else None

            if arquivo is not None and arquivo.exists():
                df_ano = pd.read_parquet(arquivo)
                if max_resultados is not None:
                    df_ano = df_ano.head(max_resultados - coletados)
                logger.info(f"{ano}: {len(df_ano):,} artigos lidos do checkpoint {arquivo.name}.")
                partes.append(df_ano)
                coletados += len(df_ano)
                barra.update(len(df_ano))
                continue

            t0 = time.perf_counter()
            limite = None if max_resultados is None else max_resultados - coletados
            works, completo = _coletar_intervalo(
                estado, filtro_base, ini, fim, limite, barra
            )
            df_ano = pd.DataFrame([converter(w) for w in works])
            partes.append(df_ano)
            coletados += len(df_ano)
            logger.info(
                f"{ano}: {len(df_ano):,} artigos (previstos {n_ano:,}) em "
                f"{_formatar_duracao(time.perf_counter() - t0)} | {estado.resumo_uso()}"
            )
            if arquivo is not None and completo:
                df_ano.to_parquet(arquivo, index=False)
                logger.debug(f"{ano}: checkpoint salvo em {arquivo}.")
            elif arquivo is not None:
                logger.info(f"{ano}: incompleto (limite atingido), checkpoint não salvo.")
    return partes


def buscar_artigos_por_pais(
    pais: str | None = "BR",
    data_inicio: str | int | None = None,
    data_fim: str | int | None = None,
    area_principal: str | int | list[str | int] | None = None,
    instituicao: str | list[str] | None = None,
    n_amostra: int | None = None,
    seed: int = 42,
    max_resultados: int | None = None,
    tipo: str | None = "article",
    incluir_extras: bool = True,
    dir_checkpoint: str | Path | None = None,
    api_key: str | None = None,
    verbose: bool = True,
) -> pd.DataFrame:
    """Coleta artigos do OpenAlex (por país, instituição, área e período).

    Parâmetros
    ----------
    pais:
        Código ISO 3166-1 alfa-2 do país (ex.: "BR", "PT", "US"). Use None
        para não filtrar por país (ex.: buscando só por instituição).
    data_inicio, data_fim:
        Intervalo de publicação, inclusivo. Aceita "AAAA-MM-DD" ou só o ano
        (2020 vira 2020-01-01 no início e 2020-12-31 no fim).
    area_principal:
        Área (field) do tópico principal do artigo. Nome em inglês
        ("Computer Science"), ID (17) ou lista deles (combinados com OU).
        Os nomes válidos estão em `AREAS`.
    instituicao:
        ID OpenAlex da instituição ("I4104125" = UFSC) ou lista de IDs
        (combinados com OU). Inclui as sub-instituições dela.
    n_amostra:
        Se informado, devolve uma amostra aleatória de `n_amostra` artigos
        (máx. 10.000), sorteada pelo próprio OpenAlex. Deixa a busca leve.
    seed:
        Semente da amostra, para resultados reprodutíveis.
    max_resultados:
        Teto para a busca completa (sem amostra), para não gastar o orçamento
        sem querer. Pega os anos em ordem crescente.
    tipo:
        Tipo de work no OpenAlex ("article", "review", "book-chapter"...).
        Use None para não filtrar por tipo.
    incluir_extras:
        Se True, inclui as colunas análogas a tópicos (subárea, área, domínio,
        palavras-chave, ODS), além de data de publicação e DOI.
    dir_checkpoint:
        Pasta para salvar cada ano concluído da busca completa. Rodar de novo
        com os mesmos filtros reaproveita o que já foi baixado.
    api_key:
        Chave do OpenAlex. Se None, usa a variável de ambiente OPENALEX_API_KEY.
        Não é obrigatória: sem ela, a busca usa o orçamento compartilhado do IP.
    verbose:
        Mostra a barra de progresso.

    Retorna
    -------
    DataFrame com uma linha por artigo. Colunas básicas: titulo, ano, autores,
    topicos, citacoes, instituicoes (todas) e instituicoes_pais (só as de `pais`).

    Os filtros são combinados com E: país E período E área E instituição.
    Os logs vão para os sinks do loguru (veja `kg_research_trends.logs`).
    """
    garantir_logs()
    if n_amostra is not None and not 1 <= n_amostra <= MAX_AMOSTRA:
        raise ValueError(f"n_amostra deve estar entre 1 e {MAX_AMOSTRA}.")

    api_key = api_key or os.getenv("OPENALEX_API_KEY")
    inicio = _normalizar_data(data_inicio, fim=False)
    fim = _normalizar_data(data_fim, fim=True)
    filtro_base = _montar_filtro(pais, None, None, tipo, area_principal, instituicao)
    converter = lambda w: _extrair_campos(w, pais, incluir_extras)  # noqa: E731

    log_nb.info(
        f"Iniciando coleta ({'com' if api_key else 'sem'} API key): "
        f"{filtro_base} | período {inicio or 'início'} a {fim or 'hoje'}."
    )
    with requests.Session() as session:
        estado = _Estado(session=session, api_key=api_key)
        try:
            if n_amostra is not None:
                filtro = _montar_filtro(pais, inicio, fim, tipo, area_principal, instituicao)
                works = _coleta_amostra(estado, filtro, n_amostra, seed, verbose)
                partes = [pd.DataFrame([converter(w) for w in works])]
            else:
                pasta = None
                if dir_checkpoint is not None:
                    pasta = _dir_da_consulta(
                        dir_checkpoint,
                        {
                            "filtro": filtro_base,
                            "data_inicio": inicio,
                            "data_fim": fim,
                            "pais": pais,
                            "incluir_extras": incluir_extras,
                        },
                    )
                    logger.info(f"Checkpoints em: {pasta}")
                partes = _coleta_completa(
                    estado, filtro_base, inicio, fim, max_resultados, pasta,
                    converter, verbose,
                )
        except OrcamentoDiarioEsgotado as erro:
            log_nb.error(
                f"{erro} Os anos já concluídos ficaram no checkpoint; rode de novo "
                "depois que o orçamento zerar." if dir_checkpoint else
                f"{erro} Use dir_checkpoint para não perder o progresso."
            )
            raise
        except Exception as erro:
            logger.opt(exception=True).error(
                f"Coleta interrompida: {type(erro).__name__}: {erro} | {estado.resumo_uso()}"
            )
            raise

    partes = [p for p in partes if not p.empty]
    df = pd.concat(partes, ignore_index=True) if partes else pd.DataFrame()
    if not df.empty:
        duplicados = df.duplicated("id").sum()
        if duplicados:
            logger.warning(f"{duplicados} artigos duplicados removidos.")
            df = df.drop_duplicates("id", ignore_index=True)

    log_nb.success(
        f"Concluído: {len(df):,} artigos em "
        f"{_formatar_duracao(time.perf_counter() - estado.inicio)} | {estado.resumo_uso()}."
    )
    return df
