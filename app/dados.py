"""Carrega os dados processados (gerados pelos notebooks) uma vez só, quando o app sobe."""

from pathlib import Path

import numpy as np
import pandas as pd

PASTA = Path(__file__).parent / "dados"

cand = pd.read_parquet(PASTA / "candidatos_gaia_final.parquet")
nasa = pd.read_parquet(PASTA / "planetas_nasa_final.parquet")
elipses = pd.read_parquet(PASTA / "populacoes_elipses.parquet")
populacoes = pd.read_parquet(PASTA / "populacoes_resumo.parquet")
cruzamento = pd.read_parquet(PASTA / "cruzamento_nasa.parquet")

def _opcional(nome):
    """Lê um parquet se ele existir (os notebooks 04 e 05 geram alguns arquivos opcionais)."""
    arq = PASTA / nome
    return pd.read_parquet(arq) if arq.exists() else None


incertezas = _opcional("incertezas_candidatos.parquet")
sel_limite = _opcional("selecao_limite.parquet")
sel_populacoes = _opcional("selecao_populacoes.parquet")
sel_completeza = _opcional("selecao_completeza.parquet")
sel_resumo = _opcional("selecao_resumo.parquet")
TEM_SELECAO = all(x is not None for x in (sel_limite, sel_populacoes, sel_completeza, sel_resumo))
RESUMO_SEL = sel_resumo.iloc[0].to_dict() if sel_resumo is not None else {}

cand = cand.drop_duplicates(["source_id", "gaia_candidate_id"]).reset_index(drop=True)
if incertezas is not None:
    cand = cand.merge(incertezas, on=["source_id", "gaia_candidate_id"], how="left")

METODOS_PT = {
    "Transit": "Trânsito", "Radial Velocity": "Velocidade radial", "Microlensing": "Microlente",
    "Imaging": "Imagem direta", "Astrometry": "Astrometria",
}
nasa["metodo_pt"] = nasa["discoverymethod"].map(METODOS_PT).fillna("Outros")


def coordenadas_xyz(ra_graus, dec_graus, dist_pc):
    """Posição 3D em parsecs, com o Sol na origem."""
    ra, dec = np.radians(ra_graus), np.radians(dec_graus)
    return (dist_pc * np.cos(dec) * np.cos(ra),
            dist_pc * np.cos(dec) * np.sin(ra),
            dist_pc * np.sin(dec))


cand["x_pc"], cand["y_pc"], cand["z_pc"] = coordenadas_xyz(cand["ra"], cand["dec"], cand["distancia_pc"])

# Rótulo para escolher um sistema no Explorador
cand["rotulo"] = cand["gaia_candidate_id"].astype(str) + np.where(
    cand["known_system"].notna(), " · " + cand["known_system"].astype(str), ""
)

# ---------------------------------------------------------------------------
# Números de destaque (calculados, nunca digitados à mão)
astro = cand[cand["metodo"] == "Astrometria"]
KPI = {
    "candidatos": len(cand),
    "novos": int((cand["status_novidade"] == "Novo no DR4").sum()),
    "astrometria_nasa": int((nasa["discoverymethod"] == "Astrometry").sum()),
    "provaveis_planetas": int((astro.get("classe_massa") == "Provável < 20 M_J").sum()),
    "reencontrados": int((cruzamento["metodo"] == "Astrometria").sum()),
    "confirmados_nasa": len(nasa),
}
KPI["pct_novos"] = round(100 * KPI["novos"] / KPI["candidatos"])

# Quão bem determinadas estão as massas da astrometria?
KPI["astro_total"] = len(astro)
KPI["astro_massa_medida"] = int(astro["massa_planeta_mjup"].notna().sum())
_so_limite = astro["massa_planeta_mjup"].isna() & astro["m2_upper_mjup"].notna()
KPI["astro_so_limite"] = int(_so_limite.sum())
KPI["astro_limite_abaixo_80"] = int((_so_limite & (astro["m2_upper_mjup"] <= 80)).sum())

transitos_val = cruzamento[(cruzamento["metodo"] == "Trânsito")]
_ast = cruzamento[cruzamento["metodo"] == "Astrometria"]
KPI["erro_periodo_pct"] = float(100 * (_ast["periodo_d"] / _ast["pl_orbper"] - 1).abs().median()) if len(_ast) else float("nan")

# ---------------------------------------------------------------------------
# Zona habitável (Kopparapu et al. 2014) — para desenhar no Explorador
COEF_ZH = {
    "venus_recente": (1.776, 2.136e-4, 2.533e-8, -1.332e-11, -3.097e-15),
    "estufa_descontrolado": (1.107, 1.332e-4, 1.580e-8, -8.308e-12, -1.931e-15),
    "estufa_maximo": (0.356, 6.171e-5, 1.698e-9, -3.198e-12, -5.575e-16),
    "marte_primitivo": (0.320, 5.547e-5, 1.526e-9, -2.874e-12, -5.011e-16),
}


def s_eff(teff, limite):
    s0, a, b, c, d = COEF_ZH[limite]
    t = np.asarray(teff, dtype=float) - 5780
    return s0 + a * t + b * t**2 + c * t**3 + d * t**4


def distancia_zh(lum_lsol, teff, limite):
    """Distância (UA) de um limite da zona habitável."""
    return float(np.sqrt(lum_lsol / s_eff(teff, limite)))
