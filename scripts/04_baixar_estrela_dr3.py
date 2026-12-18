"""
Passo 4 — Ponte DR4 -> DR3 e parâmetros físicos das estrelas.

O Gaia DR4 não tem tabela de parâmetros astrofísicos (raio, massa,
temperatura da estrela). Eles existem no DR3 (gaiadr3.astrophysical_parameters).
Para usá-los, ligamos cada estrela candidata do DR4 ao seu ID no DR3 pela
tabela gaiadr4.dr3_neighbourhood.

A mesma ponte serve depois para cruzar com a NASA, que usa gaia_dr3_id.

Saída: dados/brutos/gaia_ponte_dr3_estrela.parquet
       (uma linha por par source_id DR4 x dr3_source_id)

Rodar a partir da raiz do projeto, com o venv ativo:
    python3 scripts/04_baixar_estrela_dr3.py | tee dados/metadados/resumo_passo4.txt
"""

import io
from pathlib import Path

import pandas as pd
import pyvo
import requests

RAIZ = Path(__file__).resolve().parents[1]
BRUTOS = RAIZ / "dados" / "brutos"

GAIA = pyvo.dal.TAPService("https://gea.esac.esa.int/tap-server/tap")

COLUNAS_ESTRELA_DR3 = [
    "teff_gspphot", "logg_gspphot", "mh_gspphot", "distance_gspphot",
    "radius_gspphot", "radius_flame", "mass_flame", "lum_flame", "age_flame",
]

ADQL = f"""
SELECT n.source_id, n.dr3_source_id, n.probable_match,
       n.angular_distance, n.magnitude_difference,
       {", ".join(f"ap.{c}" for c in COLUNAS_ESTRELA_DR3)}
FROM gaiadr4.dr3_neighbourhood AS n
JOIN gaiadr4.gaia_exoplanet_candidates AS c
  ON n.source_id = c.source_id
LEFT OUTER JOIN gaiadr3.astrophysical_parameters AS ap
  ON ap.source_id = n.dr3_source_id
"""


def consultar_csv(servico, adql: str) -> pd.DataFrame:
    """Consulta assíncrona com resultado em CSV (evita o defeito do VOTable do DR4)."""
    job = servico.submit_job(adql, FORMAT="csv")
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
    df = consultar_csv(GAIA, ADQL)
    # 14 estrelas aparecem duas vezes na lista de candidatos -> remove duplicatas do JOIN
    df = df.drop_duplicates(subset=["source_id", "dr3_source_id"])
    df.to_parquet(BRUTOS / "gaia_ponte_dr3_estrela.parquet", index=False)

    candidatos = pd.read_parquet(BRUTOS / "gaia_exoplanet_candidates.parquet")
    total = candidatos["source_id"].nunique()

    print("\n=== Ponte DR4 -> DR3 ===")
    print(f"linhas: {len(df)}")
    print(f"estrelas candidatas com algum vizinho no DR3: "
          f"{df['source_id'].nunique()} de {total}")
    print(f"estrelas com mais de um vizinho no DR3: "
          f"{(df.groupby('source_id').size() > 1).sum()}")
    print("\nprobable_match:")
    print(df["probable_match"].value_counts(dropna=False).to_string())

    print("\n=== Cobertura dos parâmetros da estrela (DR3) ===")
    for col in COLUNAS_ESTRELA_DR3:
        n = df.loc[df[col].notna(), "source_id"].nunique()
        print(f"  {col:18s} {n:5d} estrelas")

    transito = pd.read_parquet(BRUTOS / "gaia_vari_planetary_transit.parquet")
    com_raio = df.loc[df["radius_flame"].notna() | df["radius_gspphot"].notna(), "source_id"]
    n_transito = transito["source_id"].isin(com_raio).sum()
    print(f"\nCandidatos de trânsito com raio da estrela: {n_transito} de {len(transito)}")

    print(f"\nArquivo salvo em: {BRUTOS / 'gaia_ponte_dr3_estrela.parquet'}")


if __name__ == "__main__":
    main()
