"""Física usada na análise: todas as fórmulas num lugar só.

Convenções de unidades (o nome de cada argumento diz a unidade):
    paralaxe em mas, distância em pc, período em dias, semieixo em UA,
    massas de estrela em M☉, massas de planeta em M_J, raios de estrela em R☉,
    raios de planeta em R_J, luminosidade em L☉, insolação em unidades da Terra.

Todas as funções aceitam números ou arrays (numpy / pandas) e devolvem NaN
onde a entrada não tem sentido físico (paralaxe ≤ 0, massa ≤ 0 etc.), em vez
de quebrar ou devolver um número errado em silêncio.
"""

from __future__ import annotations

import numpy as np

# ---------------------------------------------------------------------------
# Constantes
MSOL_EM_MJUP = 1047.57   # 1 massa solar em massas de Júpiter
RSOL_EM_RJUP = 9.731     # 1 raio solar em raios de Júpiter (equatorial)
TEFF_SOL = 5772.0        # temperatura efetiva do Sol (K), IAU 2015
LOGG_SOL = 4.438         # gravidade superficial do Sol (cgs)
DIAS_POR_ANO = 365.25

# Limites operacionais, não fronteiras universais: o limite da queima de deutério varia com a
# composição (cerca de 11 a 16 M_J). As probabilidades do catálogo Gaia usam outros cortes (20 e 80 M_J).
LIMITE_ANA_MARROM_MJUP = 13.0   # queima de deutério: planeta / anã marrom
LIMITE_ESTELAR_MJUP = 80.0      # queima de hidrogênio: anã marrom / estrela

# Kopparapu et al. (2014), ApJL 787, L29 — coeficientes de S_eff(T_eff)
# (S_eff☉, a, b, c, d), válidos para 2600 K ≤ T_eff ≤ 7200 K
COEF_ZH = {
    "venus_recente": (1.776, 2.136e-4, 2.533e-8, -1.332e-11, -3.097e-15),
    "estufa_descontrolado": (1.107, 1.332e-4, 1.580e-8, -8.308e-12, -1.931e-15),
    "estufa_maximo": (0.356, 6.171e-5, 1.698e-9, -3.198e-12, -5.575e-16),
    "marte_primitivo": (0.320, 5.547e-5, 1.526e-9, -2.874e-12, -5.011e-16),
}
TEFF_MIN_ZH, TEFF_MAX_ZH = 2600.0, 7200.0


def _positivo(x):
    """Converte em array float e troca valores ≤ 0 por NaN."""
    x = np.asarray(x, dtype=float)
    return np.where(x > 0, x, np.nan)


# ---------------------------------------------------------------------------
# Astrometria da estrela
def distancia_pc(paralaxe_mas):
    """Distância (pc) = 1000 / paralaxe (mas). Paralaxe ≤ 0 → NaN."""
    return 1000.0 / _positivo(paralaxe_mas)


def magnitude_absoluta(mag_aparente, paralaxe_mas):
    """M = m + 5 log10(paralaxe em mas) − 10 (sem extinção)."""
    return np.asarray(mag_aparente, dtype=float) + 5 * np.log10(_positivo(paralaxe_mas)) - 10


# ---------------------------------------------------------------------------
# Estrela
def luminosidade_lsol(raio_rsol, teff_k):
    """Stefan-Boltzmann em unidades solares: L = R² (T/T☉)⁴."""
    return _positivo(raio_rsol) ** 2 * (_positivo(teff_k) / TEFF_SOL) ** 4


def massa_por_logg(logg_cgs, raio_rsol):
    """M/M☉ = 10^(log g − log g☉) · (R/R☉)², de g = GM/R²."""
    return 10 ** (np.asarray(logg_cgs, dtype=float) - LOGG_SOL) * _positivo(raio_rsol) ** 2


# ---------------------------------------------------------------------------
# Órbita
def semieixo_ua(periodo_d, massa_estrela_msol, massa_planeta_mjup=0.0):
    """3ª lei de Kepler: a³ = P² (M★ + M_p), com P em anos, a em UA, massas em M☉."""
    p_anos = _positivo(periodo_d) / DIAS_POR_ANO
    m_p = np.nan_to_num(np.asarray(massa_planeta_mjup, dtype=float), nan=0.0) / MSOL_EM_MJUP
    massa_total = _positivo(massa_estrela_msol) + m_p
    return np.cbrt(p_anos**2 * massa_total)


def insolacao_terra(lum_lsol, semieixo_ua_):
    """Fluxo recebido em unidades do fluxo da Terra: S = L / a²."""
    return _positivo(lum_lsol) / _positivo(semieixo_ua_) ** 2


def insolacao_media_terra(lum_lsol, semieixo_ua_, excentricidade=0.0):
    """Fluxo médio no tempo numa órbita kepleriana: <S> = L / (a² √(1 − e²)).

    Para e = 0 é igual a insolacao_terra. Excentricidades fora de [0, 1) viram NaN.
    """
    e = np.asarray(excentricidade, dtype=float)
    e = np.where((e >= 0) & (e < 1), e, np.nan)
    return insolacao_terra(lum_lsol, semieixo_ua_) / np.sqrt(1 - e**2)


def assinatura_astrometrica_uas(massa_planeta_mjup, massa_estrela_msol, semieixo_ua_, dist_pc):
    """Semiamplitude do movimento da estrela no céu (μas).

    Hipótese: companheiro escuro (planeta ou anã marrom), cuja luz é desprezível. Então o
    fotocentro medido pelo Gaia coincide com a estrela. Para um companheiro luminoso, o
    fotocentro se move a₀ = |M₂/(M₁+M₂) − F₂/(F₁+F₂)| · a, menos que a estrela.

    A estrela orbita o centro de massa a uma distância a★ = a · M_p / (M★ + M_p);
    vista a d parsecs, isso dá α = a★ (UA) / d (pc) segundos de arco.
    """
    m_p = _positivo(massa_planeta_mjup) / MSOL_EM_MJUP
    razao = m_p / (_positivo(massa_estrela_msol) + m_p)
    return 1e6 * razao * _positivo(semieixo_ua_) / _positivo(dist_pc)


# ---------------------------------------------------------------------------
# Trânsito
def profundidade_fracao(profundidade_mmag):
    """Profundidade em fração do fluxo: δ = 1 − 10^(−0,4 Δm), Δm em magnitudes."""
    dm = np.asarray(profundidade_mmag, dtype=float) / 1000.0
    return np.where(dm >= 0, 1 - 10 ** (-0.4 * dm), np.nan)


def raio_planeta_rjup(raio_estrela_rsol, profundidade_frac):
    """δ ≈ (R_p / R★)² ⇒ R_p = R★ √δ, convertido para raios de Júpiter."""
    delta = np.asarray(profundidade_frac, dtype=float)
    delta = np.where((delta >= 0) & (delta < 1), delta, np.nan)
    return _positivo(raio_estrela_rsol) * np.sqrt(delta) * RSOL_EM_RJUP


# ---------------------------------------------------------------------------
# Zona habitável (Kopparapu et al. 2014)
def s_eff(teff_k, limite):
    """Fluxo efetivo (unidades da Terra) de um limite da zona habitável.

    Fora de 2600–7200 K o ajuste não vale e a função devolve NaN.
    """
    s0, a, b, c, d = COEF_ZH[limite]
    teff = np.asarray(teff_k, dtype=float)
    t = teff - 5780.0
    s = s0 + a * t + b * t**2 + c * t**3 + d * t**4
    return np.where((teff >= TEFF_MIN_ZH) & (teff <= TEFF_MAX_ZH), s, np.nan)


def distancia_zh_ua(lum_lsol, teff_k, limite):
    """Distância (UA) de um limite da zona habitável: d = √(L / S_eff)."""
    return np.sqrt(_positivo(lum_lsol) / s_eff(teff_k, limite))


def na_zona_habitavel(insolacao, teff_k, otimista=False):
    """True se a insolação cai entre os limites conservadores (ou otimistas)."""
    interno, externo = (("venus_recente", "marte_primitivo") if otimista
                        else ("estufa_descontrolado", "estufa_maximo"))
    s = np.asarray(insolacao, dtype=float)
    return (s <= s_eff(teff_k, interno)) & (s >= s_eff(teff_k, externo))


# ---------------------------------------------------------------------------
# Classificação pela massa
def classe_massa(massa_mjup):
    """'planeta' (< 13 M_J), 'anã marrom' (13–80 M_J), 'estrela' (≥ 80 M_J) ou None."""
    m = np.asarray(massa_mjup, dtype=float)
    classe = np.select(
        [m < LIMITE_ANA_MARROM_MJUP, m < LIMITE_ESTELAR_MJUP, m >= LIMITE_ESTELAR_MJUP],
        ["planeta", "anã marrom", "estrela"],
        default=None,
    )
    classe = np.where(np.isfinite(m) & (m > 0), classe, None)
    return classe.item() if classe.ndim == 0 else classe
