"""Testes das fórmulas físicas contra casos conhecidos (Sol, Terra, Júpiter).

Rodar da raiz do projeto:  python -m pytest
"""

import numpy as np
import pandas as pd
import pytest

from exogaia import fisica as F


# --- Astrometria da estrela -------------------------------------------------
def test_distancia_100mas_eh_10pc():
    assert F.distancia_pc(100) == pytest.approx(10.0)


def test_distancia_paralaxe_invalida_vira_nan():
    d = F.distancia_pc([10, 0, -0.5, np.nan])
    assert d[0] == pytest.approx(100.0)
    assert np.isnan(d[1:]).all()


def test_magnitude_absoluta_a_10pc_igual_aparente():
    assert F.magnitude_absoluta(7.3, 100) == pytest.approx(7.3)


def test_magnitude_absoluta_100x_mais_longe_soma_10():
    # 10 pc → 1000 pc: 5 log10(100) = 10 magnitudes
    assert F.magnitude_absoluta(15.0, 1) == pytest.approx(5.0)


# --- Estrela ----------------------------------------------------------------
def test_luminosidade_do_sol():
    assert F.luminosidade_lsol(1.0, F.TEFF_SOL) == pytest.approx(1.0)


def test_luminosidade_escala_com_t4():
    assert F.luminosidade_lsol(1.0, 2 * F.TEFF_SOL) == pytest.approx(16.0)


def test_massa_por_logg_do_sol():
    assert F.massa_por_logg(F.LOGG_SOL, 1.0) == pytest.approx(1.0)


# --- Órbita -----------------------------------------------------------------
def test_kepler_terra():
    assert F.semieixo_ua(365.25, 1.0) == pytest.approx(1.0, rel=1e-6)


def test_kepler_jupiter():
    # P = 4332,59 d, a = 5,20 UA (NASA Jupiter Fact Sheet)
    assert F.semieixo_ua(4332.59, 1.0, 1.0) == pytest.approx(5.20, abs=0.01)


def test_kepler_massa_planeta_nan_eh_ignorada():
    assert F.semieixo_ua(365.25, 1.0, np.nan) == pytest.approx(1.0, rel=1e-6)


def test_insolacao_da_terra_e_de_jupiter():
    assert F.insolacao_terra(1.0, 1.0) == pytest.approx(1.0)
    assert F.insolacao_terra(1.0, 5.2) == pytest.approx(0.037, abs=0.001)


def test_insolacao_media_circular_igual_semieixo():
    assert F.insolacao_media_terra(1.0, 1.0, 0.0) == pytest.approx(1.0)


def test_insolacao_media_excentrica():
    # e = 0,45: 1/√(1 − 0,2025) = 1,12
    assert F.insolacao_media_terra(1.0, 1.0, 0.45) == pytest.approx(1.1197, abs=1e-3)


def test_insolacao_media_excentricidade_invalida():
    assert np.isnan(F.insolacao_media_terra(1.0, 1.0, 1.2))


def test_assinatura_jupiter_a_10pc():
    # Clássico da literatura: Júpiter visto a 10 pc move o Sol ~500 μas
    alfa = F.assinatura_astrometrica_uas(1.0, 1.0, 5.2, 10.0)
    assert alfa == pytest.approx(496, abs=3)


def test_assinatura_terra_a_10pc():
    # Terra: ~0,3 μas, muito abaixo do alcance do Gaia
    m_terra_mjup = 1 / 317.8
    alfa = F.assinatura_astrometrica_uas(m_terra_mjup, 1.0, 1.0, 10.0)
    assert alfa == pytest.approx(0.30, abs=0.01)


def test_assinatura_escala_com_inverso_da_distancia():
    perto = F.assinatura_astrometrica_uas(1.0, 1.0, 5.2, 10.0)
    longe = F.assinatura_astrometrica_uas(1.0, 1.0, 5.2, 100.0)
    assert perto / longe == pytest.approx(10.0)


# --- Trânsito ---------------------------------------------------------------
def test_profundidade_zero():
    assert F.profundidade_fracao(0.0) == pytest.approx(0.0)


def test_jupiter_transitando_o_sol_ida_e_volta():
    delta = (1 / F.RSOL_EM_RJUP) ** 2             # ~1 %
    mmag = -2.5 * np.log10(1 - delta) * 1000      # ~11,5 mmag
    assert F.profundidade_fracao(mmag) == pytest.approx(delta)
    assert F.raio_planeta_rjup(1.0, F.profundidade_fracao(mmag)) == pytest.approx(1.0)


def test_profundidade_negativa_vira_nan():
    assert np.isnan(F.profundidade_fracao(-5.0))


# --- Zona habitável ---------------------------------------------------------
def test_zona_habitavel_do_sol_kopparapu_2014():
    # Kopparapu et al. 2014, Tabela 1 (1 M☉): 0,95 e 1,67 UA
    interno = F.distancia_zh_ua(1.0, 5780, "estufa_descontrolado")
    externo = F.distancia_zh_ua(1.0, 5780, "estufa_maximo")
    assert interno == pytest.approx(0.95, abs=0.01)
    assert externo == pytest.approx(1.67, abs=0.01)


def test_zona_habitavel_fora_da_validade_vira_nan():
    assert np.isnan(F.s_eff(2000, "estufa_maximo"))
    assert np.isnan(F.s_eff(9000, "estufa_maximo"))


def test_limites_em_ordem():
    # Para qualquer T_eff válida: Vênus recente > estufa descontrolado > estufa máximo > Marte
    teff = np.linspace(2600, 7200, 50)
    s = [F.s_eff(teff, k) for k in ["venus_recente", "estufa_descontrolado",
                                    "estufa_maximo", "marte_primitivo"]]
    assert all((s[i] > s[i + 1]).all() for i in range(3))


def test_terra_e_marte_na_zona_habitavel_venus_nao():
    assert F.na_zona_habitavel(1.0, 5780)                  # Terra
    assert F.na_zona_habitavel(0.43, 5780)                 # Marte (1,52 UA < 1,67 UA)
    assert not F.na_zona_habitavel(1.91, 5780)             # Vênus


def test_faixa_so_do_limite_otimista():
    # S = 0,34 (~1,71 UA): entre estufa máximo (0,356) e Marte primitivo (0,320)
    assert F.na_zona_habitavel(0.34, 5780, otimista=True)
    assert not F.na_zona_habitavel(0.34, 5780)


# --- Classificação ----------------------------------------------------------
@pytest.mark.parametrize("massa, esperado", [
    (1.0, "planeta"), (12.9, "planeta"), (13.0, "anã marrom"),
    (79.9, "anã marrom"), (80.0, "estrela"), (0.0, None), (np.nan, None),
])
def test_classe_massa(massa, esperado):
    assert F.classe_massa(massa) == esperado


# --- Funciona com pandas ----------------------------------------------------
def test_aceita_series_do_pandas():
    plx = pd.Series([100.0, 10.0, None])
    d = F.distancia_pc(plx)
    assert d[:2] == pytest.approx([10.0, 100.0])
    assert np.isnan(d[2])
