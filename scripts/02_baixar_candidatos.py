"""
Passo 2 — Baixar a lista oficial de candidatos do Gaia DR4 e entender sua composição.

- Baixa gaiadr4.gaia_exoplanet_candidates inteira (~9.600 linhas) e salva em parquet.
- Mostra a contagem por origem, tipo de solução, comentários etc.
- Mostra as colunas de nss_masses e vari_planetary_transit (lidas dos CSVs do passo 1).

Rodar a partir da raiz do projeto, com o venv ativo:
    python3 scripts/02_baixar_candidatos.py
"""

from pathlib import Path

import pandas as pd
import pyvo

RAIZ = Path(__file__).resolve().parents[1]
BRUTOS = RAIZ / "dados" / "brutos"
METADADOS = RAIZ / "dados" / "metadados"
BRUTOS.mkdir(parents=True, exist_ok=True)

GAIA_TAP = "https://gea.esac.esa.int/tap-server/tap"

pd.set_option("display.width", 200)
pd.set_option("display.max_colwidth", 90)


def baixar_candidatos() -> pd.DataFrame:
    gaia = pyvo.dal.TAPService(GAIA_TAP)
    # Assíncrono: consultas síncronas podem ser cortadas num limite de linhas
    resultado = gaia.run_async("SELECT * FROM gaiadr4.gaia_exoplanet_candidates")
    df = resultado.to_table().to_pandas()

    # Colunas de texto às vezes chegam como bytes
    for col in df.select_dtypes(include="object"):
        df[col] = df[col].apply(lambda v: v.decode() if isinstance(v, bytes) else v)

    df.to_parquet(BRUTOS / "gaia_exoplanet_candidates.parquet", index=False)
    return df


def resumir(df: pd.DataFrame) -> None:
    print(f"\n=== gaia_exoplanet_candidates: {len(df)} linhas ===")
    print(f"source_id únicos: {df['source_id'].nunique()}")

    for col in ["origin", "solution_type", "comments"]:
        print(f"\n--- {col} ---")
        print(df[col].replace("", pd.NA).value_counts(dropna=False).to_string())

    print("\n--- origem x tipo de solução ---")
    print(pd.crosstab(df["solution_type"], df["origin"], margins=True).to_string())

    for col in ["gaia_confirmed_id", "known_system"]:
        preenchidos = df[col].replace("", pd.NA).notna().sum()
        print(f"\n{col}: {preenchidos} linhas preenchidas")
        print(df.loc[df[col].replace("", pd.NA).notna(), col].head(10).to_string())


def mostrar_colunas(tabela: str) -> None:
    arquivo = METADADOS / f"colunas_{tabela.replace('.', '__')}.csv"
    colunas = pd.read_csv(arquivo)
    print(f"\n=== Colunas de {tabela} ===")
    print(colunas[["column_name", "unit", "description"]].fillna("").to_string(index=False))


if __name__ == "__main__":
    candidatos = baixar_candidatos()
    resumir(candidatos)
    mostrar_colunas("gaiadr4.nss_masses")
    mostrar_colunas("gaiadr4.vari_planetary_transit")
    print(f"\nParquet salvo em: {BRUTOS / 'gaia_exoplanet_candidates.parquet'}")
