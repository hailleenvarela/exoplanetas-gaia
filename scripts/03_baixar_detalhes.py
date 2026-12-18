"""
Passo 3 — Baixar os detalhes de cada candidato e os planetas confirmados da NASA.

Para os ~9.600 candidatos do Gaia DR4, baixa:
  - massas (nss_masses)
  - órbitas astrométricas (nss_two_body_orbit e nss_multiple_orbits)
  - trânsitos (vari_planetary_transit)
  - dados da estrela (gaia_source e parâmetros astrofísicos)
E também os planetas confirmados da NASA (pscomppars).

Tudo vai para dados/brutos/*.parquet. Nada é juntado ainda: a junção e a
limpeza ficam para o notebook de EDA.

Como os nomes de algumas colunas do DR4 ainda não foram conferidos, o script
consulta o tap_schema antes e só pede as colunas que existem.

Rodar a partir da raiz do projeto, com o venv ativo:
    python3 scripts/03_baixar_detalhes.py | tee dados/metadados/resumo_passo3.txt

Para atualizar só a tabela da NASA (rápido, sem baixar o Gaia de novo):
    python3 scripts/03_baixar_detalhes.py --so-nasa
"""

import sys

import io
from pathlib import Path

import pandas as pd
import pyvo
import requests

RAIZ = Path(__file__).resolve().parents[1]
BRUTOS = RAIZ / "dados" / "brutos"
METADADOS = RAIZ / "dados" / "metadados"
BRUTOS.mkdir(parents=True, exist_ok=True)

GAIA = pyvo.dal.TAPService("https://gea.esac.esa.int/tap-server/tap")
NASA = pyvo.dal.TAPService("https://exoplanetarchive.ipac.caltech.edu/TAP")


def adql_candidatos(tabela: str, colunas: list[str] | None = None) -> str:
    """Consulta só as estrelas da lista oficial de candidatos.

    Usa JOIN com nomes qualificados (t. / c.), porque o parser do Gaia
    rejeita o source_id ambíguo numa subconsulta IN. Como 14 estrelas
    aparecem duas vezes na lista de candidatos, o JOIN duplica essas
    linhas; a função baixar() remove as duplicatas depois.
    """
    selecao = ", ".join(f"t.{c}" for c in colunas) if colunas else "t.*"
    return (
        f"SELECT {selecao} FROM {tabela} AS t "
        "JOIN gaiadr4.gaia_exoplanet_candidates AS c "
        "ON t.source_id = c.source_id"
    )

# Colunas desejadas; as que não existirem são ignoradas (e avisadas)
COLUNAS_GAIA_SOURCE = [
    "source_id", "ra", "dec", "l", "b", "parallax", "parallax_error",
    "pmra", "pmdec", "ruwe", "phot_g_mean_mag", "bp_rp", "radial_velocity",
]
COLUNAS_ESTRELA = [
    "source_id", "teff_gspphot", "logg_gspphot", "mh_gspphot",
    "radius_flame", "radius_gspphot", "mass_flame", "age_flame",
    "lum_flame", "distance_gspphot",
]
COLUNAS_NASA = [
    "pl_name", "hostname", "sy_snum", "sy_pnum", "discoverymethod",
    "disc_year", "disc_facility", "pl_orbper", "pl_orbsmax", "pl_orbeccen",
    "pl_bmassj", "pl_bmassprov", "pl_radj", "pl_eqt", "st_teff", "st_rad",
    "st_mass", "st_met", "sy_dist", "ra", "dec", "sy_gaiamag",
    "gaia_dr4_id", "gaia_dr3_id", "gaia_dr2_id",
]


def para_pandas(resultado) -> pd.DataFrame:
    df = resultado.to_table().to_pandas()
    for col in df.select_dtypes(include="object"):
        df[col] = df[col].apply(lambda v: v.decode() if isinstance(v, bytes) else v)
    return df


def colunas_existentes(servico, tabela: str) -> list[str]:
    # A NASA usa TAP_SCHEMA em maiúsculas; o Gaia aceita minúsculas
    esquema = "TAP_SCHEMA" if servico is NASA else "tap_schema"
    adql = (
        f"SELECT column_name FROM {esquema}.columns "
        f"WHERE table_name = '{tabela}'"
    )
    return para_pandas(servico.run_sync(adql))["column_name"].str.lower().tolist()


def escolher_colunas(servico, tabela: str, desejadas: list[str]) -> list[str]:
    existentes = colunas_existentes(servico, tabela)
    faltando = [c for c in desejadas if c not in existentes]
    if faltando:
        print(f"  [aviso] {tabela} não tem: {', '.join(faltando)}")
    return [c for c in desejadas if c in existentes]


def tabela_de_parametros_astrofisicos() -> str | None:
    """Procura o nome da tabela de parâmetros astrofísicos do DR4."""
    todas = pd.read_csv(METADADOS / "gaia_dr4_todas_tabelas.csv")["table_name"]
    preferida = "gaiadr4.astrophysical_parameters"
    if preferida in set(todas):
        return preferida
    candidatas = todas[todas.str.contains("astrophysical_parameters")].tolist()
    print(f"  tabelas de parâmetros astrofísicos encontradas: {candidatas}")
    return candidatas[0] if candidatas else None


def consultar_csv(servico, adql: str) -> pd.DataFrame:
    """Roda uma consulta assíncrona pedindo o resultado em CSV.

    Não usamos o VOTable (formato padrão) porque algumas tabelas do DR4
    declaram colunas de texto num formato que o astropy recusa
    (ex.: 'Invalid size specifier 50x' em original_solution_types).
    """
    job = servico.submit_job(adql, FORMAT="csv")
    try:
        job.run()
        job.wait(phases=["COMPLETED", "ERROR", "ABORTED"], timeout=1800)
        job.raise_if_error()
        resposta = requests.get(job.result_uri, timeout=600)
        resposta.raise_for_status()
        texto = resposta.text
        if texto.lstrip().startswith("<"):
            raise RuntimeError("o servidor devolveu XML em vez de CSV")
        return pd.read_csv(io.StringIO(texto), low_memory=False)
    finally:
        try:
            job.delete()
        except Exception:
            pass


def baixar(servico, adql: str, arquivo: str) -> pd.DataFrame:
    df = consultar_csv(servico, adql)
    chaves = [c for c in ("source_id", "solution_id") if c in df.columns]
    if chaves:
        df = df.drop_duplicates(subset=chaves)
    df.to_parquet(BRUTOS / arquivo, index=False)
    print(f"  {arquivo}: {len(df)} linhas, {df.shape[1]} colunas")
    return df


def baixar_nasa() -> None:
    print("\n=== NASA Exoplanet Archive: planetas confirmados ===")
    cols = escolher_colunas(NASA, "pscomppars", COLUNAS_NASA)
    df = baixar(NASA, f"SELECT {', '.join(cols)} FROM pscomppars", "nasa_pscomppars.parquet")
    if "gaia_dr4_id" in df:
        print(f"  planetas com gaia_dr4_id preenchido: {df['gaia_dr4_id'].notna().sum()}")
    gaia = df[df["pl_name"].str.startswith("Gaia-", na=False)]
    print(f"  planetas com nome Gaia-#: {', '.join(sorted(gaia['pl_name']))}")


def main() -> None:
    if "--so-nasa" in sys.argv:
        baixar_nasa()
        return

    print("\n=== Gaia DR4: detalhes dos candidatos ===")

    baixar(GAIA, adql_candidatos("gaiadr4.nss_masses"),
           "gaia_nss_masses.parquet")

    baixar(GAIA, adql_candidatos("gaiadr4.nss_two_body_orbit"),
           "gaia_nss_two_body_orbit.parquet")

    baixar(GAIA, adql_candidatos("gaiadr4.nss_multiple_orbits"),
           "gaia_nss_multiple_orbits.parquet")

    baixar(GAIA,
           "SELECT * FROM gaiadr4.vari_planetary_transit",
           "gaia_vari_planetary_transit.parquet")

    cols = escolher_colunas(GAIA, "gaiadr4.gaia_source", COLUNAS_GAIA_SOURCE)
    baixar(GAIA, adql_candidatos("gaiadr4.gaia_source", cols),
           "gaia_source_candidatos.parquet")

    tabela_ap = tabela_de_parametros_astrofisicos()
    if tabela_ap:
        cols = escolher_colunas(GAIA, tabela_ap, COLUNAS_ESTRELA)
        baixar(GAIA, adql_candidatos(tabela_ap, cols),
               "gaia_parametros_estrela.parquet")
    else:
        print("  [aviso] tabela de parâmetros astrofísicos não encontrada")

    print("\n=== Colunas de gaiadr4.dr3_neighbourhood (para o cruzamento com a NASA) ===")
    print(", ".join(colunas_existentes(GAIA, "gaiadr4.dr3_neighbourhood")))

    baixar_nasa()

    print(f"\nArquivos salvos em: {BRUTOS}")


if __name__ == "__main__":
    main()
