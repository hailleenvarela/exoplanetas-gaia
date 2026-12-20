"""
Passo 6 — Barras de erro dos parâmetros das estrelas (Gaia DR3).

O passo 4 trouxe raio, temperatura, massa e luminosidade das estrelas, mas não
as incertezas. O Gaia DR3 publica, para cada parâmetro, os percentis 16 e 84
(colunas *_lower e *_upper). Este passo baixa essas colunas para o notebook 04
propagar as incertezas.

É opcional: sem este arquivo, o notebook 04 usa erros típicos fixos e avisa.

Saída: dados/brutos/gaia_erros_estrela_dr3.parquet

Rodar a partir da raiz do projeto, com o venv ativo:
    python3 scripts/06_baixar_erros_estrela.py
"""

import io
from pathlib import Path

import pandas as pd
import pyvo
import requests

RAIZ = Path(__file__).resolve().parents[1]
BRUTOS = RAIZ / "dados" / "brutos"
GAIA = pyvo.dal.TAPService("https://gea.esac.esa.int/tap-server/tap")

DESEJADAS = [
    "teff_gspphot_lower", "teff_gspphot_upper",
    "radius_gspphot_lower", "radius_gspphot_upper",
    "radius_flame_lower", "radius_flame_upper",
    "mass_flame_lower", "mass_flame_upper",
    "lum_flame_lower", "lum_flame_upper",
]


def colunas_existentes(tabela: str) -> set[str]:
    adql = f"SELECT column_name FROM TAP_SCHEMA.columns WHERE table_name = '{tabela}'"
    return set(GAIA.search(adql).to_table().to_pandas()["column_name"].str.lower())


def consultar_csv(adql: str) -> pd.DataFrame:
    """Consulta assíncrona com resultado em CSV (evita o defeito do VOTable do DR4)."""
    job = GAIA.submit_job(adql, FORMAT="csv")
    try:
        job.run()
        job.wait(phases=["COMPLETED", "ERROR", "ABORTED"], timeout=1800)
        job.raise_if_error()
        resposta = requests.get(job.result_uri, timeout=600)
        resposta.raise_for_status()
        if resposta.text.lstrip().startswith("<"):
            raise RuntimeError("o servidor devolveu XML em vez de CSV")
        return pd.read_csv(io.StringIO(resposta.text), low_memory=False)
    finally:
        try:
            job.delete()
        except Exception:
            pass


def main() -> None:
    existentes = colunas_existentes("gaiadr3.astrophysical_parameters")
    colunas = [c for c in DESEJADAS if c in existentes]
    faltando = sorted(set(DESEJADAS) - set(colunas))
    if faltando:
        print("Colunas não encontradas (serão ignoradas):", ", ".join(faltando))

    adql = f"""
    SELECT n.source_id, n.dr3_source_id,
           {", ".join(f"ap.{c}" for c in colunas)}
    FROM gaiadr4.dr3_neighbourhood AS n
    JOIN gaiadr4.gaia_exoplanet_candidates AS c ON n.source_id = c.source_id
    JOIN gaiadr3.astrophysical_parameters AS ap ON ap.source_id = n.dr3_source_id
    """
    df = consultar_csv(adql).drop_duplicates(["source_id", "dr3_source_id"])
    BRUTOS.mkdir(parents=True, exist_ok=True)
    df.to_parquet(BRUTOS / "gaia_erros_estrela_dr3.parquet", index=False)
    print(f"gaia_erros_estrela_dr3.parquet: {len(df)} linhas")
    print(df[colunas].notna().mean().round(2).to_string())


if __name__ == "__main__":
    main()
