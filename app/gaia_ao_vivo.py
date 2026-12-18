"""Consulta ao vivo ao ESA Gaia Archive para uma estrela.

Usa o endpoint síncrono do TAP com resposta em CSV (evita o defeito do VOTable do DR4)
e um tempo limite curto: se o arquivo do Gaia não responder, o app segue com os dados salvos.
"""

import io

import pandas as pd
import requests

TAP_SYNC = "https://gea.esac.esa.int/tap-server/tap/sync"
TEMPO_LIMITE_S = 20


def _consulta(adql: str) -> pd.DataFrame:
    resposta = requests.post(
        TAP_SYNC,
        data={"REQUEST": "doQuery", "LANG": "ADQL", "FORMAT": "csv", "QUERY": adql},
        timeout=TEMPO_LIMITE_S,
    )
    resposta.raise_for_status()
    if resposta.text.lstrip().startswith("<"):
        raise RuntimeError("o Gaia Archive devolveu uma mensagem de erro em vez de dados")
    return pd.read_csv(io.StringIO(resposta.text))


def consultar_estrela(source_id: int) -> dict:
    """Devolve {'estrela': DataFrame, 'orbitas': DataFrame} ou levanta exceção."""
    sid = int(source_id)  # garante que só um número entra na consulta
    estrela = _consulta(
        "SELECT source_id, ra, dec, parallax, parallax_error, phot_g_mean_mag, bp_rp, ruwe "
        f"FROM gaiadr4.gaia_source WHERE source_id = {sid}"
    )
    orbitas = _consulta(
        "SELECT solution_type, period, period_error, eccentricity, inclination, significance "
        f"FROM gaiadr4.nss_two_body_orbit WHERE source_id = {sid}"
    )
    return {"estrela": estrela, "orbitas": orbitas}
