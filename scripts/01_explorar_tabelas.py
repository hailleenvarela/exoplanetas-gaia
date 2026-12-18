"""
Passo 1 — Explorar as tabelas disponíveis (Gaia DR4 + NASA Exoplanet Archive).

Não baixa os dados ainda: só descobre quais tabelas existem e quais colunas
elas têm, e salva tudo em dados/metadados/ para decidirmos o que baixar.

Rodar a partir da raiz do projeto:
    python3 scripts/01_explorar_tabelas.py
"""

from pathlib import Path

import pandas as pd
import pyvo

RAIZ = Path(__file__).resolve().parents[1]
SAIDA = RAIZ / "dados" / "metadados"
SAIDA.mkdir(parents=True, exist_ok=True)

GAIA_TAP = "https://gea.esac.esa.int/tap-server/tap"
NASA_TAP = "https://exoplanetarchive.ipac.caltech.edu/TAP"

# Palavras que indicam tabelas ligadas a exoplanetas / órbitas no Gaia DR4
PALAVRAS_GAIA = ["planet", "exo", "nss", "orbit", "transit"]


def consulta(servico: pyvo.dal.TAPService, adql: str) -> pd.DataFrame:
    """Roda uma consulta ADQL síncrona e devolve um DataFrame."""
    return servico.run_sync(adql).to_table().to_pandas()


def explorar_gaia() -> None:
    print("\n=== Gaia DR4 (ESA) ===")
    gaia = pyvo.dal.TAPService(GAIA_TAP)

    tabelas = consulta(
        gaia,
        "SELECT table_name, description "
        "FROM tap_schema.tables "
        "WHERE schema_name = 'gaiadr4'",
    )
    tabelas.to_csv(SAIDA / "gaia_dr4_todas_tabelas.csv", index=False)
    print(f"{len(tabelas)} tabelas no esquema gaiadr4")

    filtro = tabelas["table_name"].str.lower().str.contains("|".join(PALAVRAS_GAIA))
    relevantes = tabelas[filtro]
    relevantes.to_csv(SAIDA / "gaia_dr4_tabelas_relevantes.csv", index=False)
    print("Tabelas que parecem relevantes:")
    print(relevantes["table_name"].to_string(index=False))

    # Colunas e número de linhas de cada tabela relevante
    for nome in relevantes["table_name"]:
        colunas = consulta(
            gaia,
            "SELECT column_name, datatype, unit, description "
            "FROM tap_schema.columns "
            f"WHERE table_name = '{nome}'",
        )
        arquivo = nome.replace(".", "__")
        colunas.to_csv(SAIDA / f"colunas_{arquivo}.csv", index=False)
        try:
            n = consulta(gaia, f"SELECT COUNT(*) AS n FROM {nome}")["n"].iloc[0]
        except Exception as erro:  # tabelas muito grandes podem dar timeout
            n = f"não contado ({type(erro).__name__})"
        print(f"  {nome}: {len(colunas)} colunas, {n} linhas")


def explorar_nasa() -> None:
    print("\n=== NASA Exoplanet Archive ===")
    nasa = pyvo.dal.TAPService(NASA_TAP)

    colunas = consulta(
        nasa,
        "SELECT column_name, datatype, unit, description "
        "FROM TAP_SCHEMA.columns "
        "WHERE table_name = 'pscomppars'",
    )
    colunas.to_csv(SAIDA / "colunas_nasa__pscomppars.csv", index=False)

    n = consulta(nasa, "SELECT COUNT(*) AS n FROM pscomppars")["n"].iloc[0]
    print(f"pscomppars: {len(colunas)} colunas, {n} planetas confirmados")

    # Já confere se existe coluna com ID do Gaia (para o cruzamento)
    ids_gaia = colunas[colunas["column_name"].str.contains("gaia", case=False)]
    print("Colunas com 'gaia' no nome:")
    print(ids_gaia[["column_name", "description"]].to_string(index=False))


if __name__ == "__main__":
    explorar_nasa()
    explorar_gaia()
    print(f"\nMetadados salvos em: {SAIDA}")
