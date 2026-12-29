"""Funções que montam os gráficos. Cada uma recebe filtros simples e devolve uma figura Plotly."""

import numpy as np
import pandas as pd
import plotly.graph_objects as go

import dados as D
from tema import CORES, CORES_METODO, GRADE

EIXO_PERIODO = dict(type="log", range=[np.log10(0.3), np.log10(1e5)],
                    tickvals=[1, 10, 100, 1000, 10000, 100000],
                    ticktext=["1", "10", "100", "1.000", "10.000", "100.000"],
                    title="Período orbital (dias)")
EIXO_MASSA = dict(type="log", range=[np.log10(1e-4), np.log10(3e3)],
                  tickvals=[0.001, 0.01, 0.1, 1, 10, 100, 1000],
                  ticktext=["0,001", "0,01", "0,1", "1", "10", "100", "1.000"],
                  title="Massa do planeta (M<sub>J</sub>)")
TEFF_SOL = 5772.0
# O Sol nas bandas do Gaia, estimado a partir de análogos solares
# (Creevey et al. 2023, Gaia DR3 Golden Sample, seção 10.3)
BP_RP_SOL = 0.818
MG_SOL = 4.614
LIMITE_ESTRELA_MJUP = 80  # abaixo disso não há fusão de hidrogênio


def _nasa_ponto(x, y, texto, nome="Confirmados (NASA)"):
    return go.Scatter(x=x, y=y, mode="markers", name=nome, text=texto,
                      marker=dict(color=CORES["nasa"], size=4, opacity=0.6),
                      hovertemplate="%{text}<extra></extra>")


# ---------------------------------------------------------------------------
def descobertas_por_ano():
    cores = {"Trânsito": CORES["transito"], "Velocidade radial": CORES["velocidade_radial"],
             "Astrometria": CORES["astrometria"], "Microlente": "#43AA8B",
             "Imagem direta": "#E9C46A", "Outros": CORES["nasa"]}
    por_ano = (D.nasa.dropna(subset=["disc_year"])
               .groupby(["disc_year", "metodo_pt"]).size().reset_index(name="n"))
    fig = go.Figure()
    for metodo, cor in cores.items():
        g = por_ano[por_ano["metodo_pt"] == metodo]
        fig.add_trace(go.Bar(x=g["disc_year"], y=g["n"], name=metodo, marker_color=cor))
    fig.update_layout(barmode="stack", height=420, xaxis_title="Ano da descoberta",
                      yaxis_title="Planetas confirmados")
    return fig


def nicho(classes, mostrar_limites=True, mostrar_populacoes=True):
    astro = D.cand[(D.cand["metodo"] == "Astrometria") & D.cand["periodo_d"].notna()]
    if classes:
        astro = astro[astro["classe_massa"].isin(classes)]
    nasa = D.nasa.dropna(subset=["pl_orbper", "pl_bmassj"])

    fig = go.Figure()
    fig.add_trace(_nasa_ponto(nasa["pl_orbper"], nasa["pl_bmassj"], nasa["pl_name"]))
    if mostrar_populacoes:
        for nome, g in D.elipses.groupby("nome", sort=False):
            fig.add_trace(go.Scatter(x=g["periodo_d"], y=g["massa_mjup"], mode="lines", name=nome,
                                     line=dict(width=1.5, dash="dot"), hoverinfo="name",
                                     legendgroup="populacoes",
                                     legendgrouptitle_text="Populações (modelo GMM)"))
    if mostrar_limites:
        # Limites acima de ~80 M_J (massa mínima de uma estrela) quase não restringem nada
        lim = astro[astro["massa_planeta_mjup"].isna() & (astro["m2_upper_mjup"] <= LIMITE_ESTRELA_MJUP)]
        fig.add_trace(go.Scatter(
            x=lim["periodo_d"], y=lim["m2_upper_mjup"], mode="markers",
            name=f"Gaia DR4 — só limite superior, < 80 M_J ({len(lim):,})".replace(",", "."),
            marker=dict(symbol="triangle-down", size=6, color=CORES["astrometria"], opacity=0.2),
            text=lim["gaia_candidate_id"], hovertemplate="%{text}<br>massa ≤ %{y:.1f} M_J<extra></extra>"))
    med = astro[astro["massa_planeta_mjup"].notna()]
    fig.add_trace(go.Scatter(
        x=med["periodo_d"], y=med["massa_planeta_mjup"], mode="markers",
        name=f"Gaia DR4 — massa medida ({len(med):,})".replace(",", "."),
        marker=dict(size=6, color=CORES["astrometria"], line=dict(width=0.5, color=CORES["fundo"])),
        text=med["gaia_candidate_id"],
        hovertemplate="%{text}<br>P = %{x:.0f} d<br>M = %{y:.1f} M_J<extra></extra>"))
    fig.add_hline(y=13, line_dash="dash", line_color=CORES["texto_secundario"],
                  annotation_text="~13 M_J: planeta / anã marrom", annotation_position="bottom right")
    fig.add_vline(x=66 / 12 * 365.25, line_dash="dot", line_color=CORES["texto_secundario"],
                  annotation_text="duração dos dados do DR4", annotation_position="top left")
    fig.update_xaxes(**EIXO_PERIODO)
    fig.update_yaxes(**EIXO_MASSA)
    fig.update_layout(height=640)
    return fig


def _filtra_metodos(df, metodos):
    return df[df["metodo"].isin(metodos)] if metodos else df


def hr_observacional(metodos, so_boas_paralaxes=True):
    df = D.cand.dropna(subset=["bp_rp", "mag_abs_g"]).drop_duplicates("source_id")
    if so_boas_paralaxes:
        df = df[df["paralaxe_sobre_erro"] > 10]
    df = _filtra_metodos(df, metodos)
    fig = go.Figure()
    for metodo, g in df.groupby("metodo"):
        fig.add_trace(go.Scatter(x=g["bp_rp"], y=g["mag_abs_g"], mode="markers", name=metodo,
                                 marker=dict(size=4, opacity=0.6, color=CORES_METODO.get(metodo)),
                                 text=g["rotulo"], hovertemplate="%{text}<extra></extra>"))
    fig.add_trace(go.Scatter(x=[BP_RP_SOL], y=[MG_SOL], mode="markers+text", name="Sol", text=["Sol"],
                             textposition="top center",
                             marker=dict(symbol="star", size=14, color=CORES["destaque"])))
    fig.update_xaxes(title="Cor BP − RP (mais vermelho →)")
    fig.update_yaxes(title="Magnitude absoluta G", autorange="reversed")
    fig.update_layout(height=600)
    return fig


def hr_fisico(metodos):
    tmin, tmax, lmin, lmax = 2300, 12000, 1e-4, 1e3
    df = D.cand.dropna(subset=["teff_k", "lum_lsol"]).drop_duplicates("source_id")
    df = _filtra_metodos(df[df["teff_k"].between(tmin, tmax) & df["lum_lsol"].between(lmin, lmax)], metodos)
    nasa = D.nasa.dropna(subset=["teff_k", "lum_lsol"]).drop_duplicates("hostname")
    nasa = nasa[nasa["teff_k"].between(tmin, tmax) & nasa["lum_lsol"].between(lmin, lmax)]
    fig = go.Figure()
    fig.add_trace(_nasa_ponto(nasa["teff_k"], nasa["lum_lsol"], nasa["hostname"],
                              "Hospedeiras conhecidas (NASA)"))
    for metodo, g in df.groupby("metodo"):
        fig.add_trace(go.Scatter(x=g["teff_k"], y=g["lum_lsol"], mode="markers", name=metodo,
                                 marker=dict(size=4, opacity=0.7, color=CORES_METODO.get(metodo)),
                                 text=g["rotulo"], hovertemplate="%{text}<extra></extra>"))
    fig.add_trace(go.Scatter(x=[TEFF_SOL], y=[1], mode="markers+text", name="Sol", text=["Sol"],
                             textposition="top center",
                             marker=dict(symbol="star", size=14, color=CORES["destaque"])))
    fig.update_xaxes(type="log", range=[np.log10(tmax), np.log10(tmin)],
                     tickvals=[3000, 4000, 5000, 6000, 8000, 10000], title="Temperatura efetiva (K)")
    fig.update_yaxes(type="log", range=[np.log10(lmin), np.log10(lmax)], title="Luminosidade (L☉)",
                     tickvals=[1e-4, 1e-3, 0.01, 0.1, 1, 10, 100, 1000],
                     ticktext=["0,0001", "0,001", "0,01", "0,1", "1", "10", "100", "1.000"])
    fig.update_layout(height=600)
    return fig


def distancias(metodos):
    df = _filtra_metodos(D.cand.dropna(subset=["distancia_pc"]).drop_duplicates("source_id"), metodos)
    fig = go.Figure()
    for metodo, g in df.groupby("metodo"):
        fig.add_trace(go.Histogram(x=np.log10(g["distancia_pc"]), name=metodo, opacity=0.65,
                                   marker_color=CORES_METODO.get(metodo), xbins=dict(size=0.05)))
    marcas = [3, 10, 30, 100, 300, 1000, 3000]
    fig.update_xaxes(tickvals=np.log10(marcas), ticktext=[f"{m:,}".replace(",", ".") for m in marcas],
                     title="Distância (parsecs, escala log)")
    fig.update_yaxes(title="Estrelas")
    fig.update_layout(barmode="overlay", height=380)
    return fig


def zona_habitavel(metodos, so_planetas=False):
    df = _filtra_metodos(D.cand.dropna(subset=["insolacao_terra", "teff_k"]), metodos)
    if so_planetas:
        df = df[(df["metodo"] != "Astrometria") | (df["classe_massa"] == "Provável < 20 M_J")]
    teff = np.linspace(2600, 7200, 200)
    b = {k: D.s_eff(teff, k) for k in D.COEF_ZH}
    fig = go.Figure()
    for (ext, int_), nome, alfa in [(("venus_recente", "marte_primitivo"), "Zona habitável otimista", 0.15),
                                   (("estufa_descontrolado", "estufa_maximo"), "Zona habitável conservadora", 0.35)]:
        fig.add_trace(go.Scatter(x=np.r_[b[ext], b[int_][::-1]], y=np.r_[teff, teff[::-1]],
                                 fill="toself", fillcolor=f"rgba(59,178,115,{alfa})",
                                 line=dict(width=0), name=nome, hoverinfo="skip"))
    nasa = D.nasa.dropna(subset=["insolacao_terra", "teff_k"])
    fig.add_trace(_nasa_ponto(nasa["insolacao_terra"], nasa["teff_k"], nasa["pl_name"]))
    for metodo, g in df.groupby("metodo"):
        fig.add_trace(go.Scatter(x=g["insolacao_terra"], y=g["teff_k"], mode="markers", name=metodo,
                                 marker=dict(size=5, opacity=0.75, color=CORES_METODO.get(metodo)),
                                 text=g["rotulo"], hovertemplate="%{text}<extra></extra>"))
    fig.add_trace(go.Scatter(x=[1, 0.037], y=[TEFF_SOL, TEFF_SOL], mode="markers+text",
                             text=["Terra", "Júpiter"], textposition="top center", name="Sistema Solar",
                             marker=dict(symbol="star", size=12, color=CORES["destaque"])))
    marcas = [10000, 1000, 100, 10, 1, 0.1, 0.01, 0.001]
    fig.update_xaxes(type="log", range=[np.log10(3e4), np.log10(5e-4)], tickvals=marcas,
                     ticktext=["10.000", "1.000", "100", "10", "1", "0,1", "0,01", "0,001"],
                     title="Insolação (Terra = 1) — mais frio →")
    fig.update_yaxes(title="Temperatura da estrela (K)", range=[2400, 7400])
    fig.update_layout(height=620)
    return fig


def mapa_ceu(metodos, dist_max):
    """Céu inteiro em coordenadas galácticas (projeção Mollweide). Não usa WebGL."""
    df = _filtra_metodos(D.cand.dropna(subset=["l", "b"]).drop_duplicates("source_id"), metodos)
    df = df[df["distancia_pc"] <= dist_max]
    # Longitude galáctica de -180 a 180, crescendo para a esquerda (convenção astronômica)
    lon = -(((df["l"] + 180) % 360) - 180)
    fig = go.Figure()
    for metodo in df["metodo"].unique():
        m = df["metodo"] == metodo
        fig.add_trace(go.Scattergeo(lon=lon[m], lat=df.loc[m, "b"], mode="markers", name=metodo,
                                    marker=dict(size=4, color=CORES_METODO.get(metodo), opacity=0.75),
                                    text=df.loc[m, "rotulo"] + "<br>" + df.loc[m, "distancia_pc"].round(0).astype(str) + " pc",
                                    hovertemplate="%{text}<extra></extra>"))
    fig.update_geos(projection_type="mollweide", showland=False, showcoastlines=False,
                    showcountries=False, showocean=False, showframe=True, framecolor=CORES["borda"],
                    bgcolor="rgba(0,0,0,0)",
                    lataxis=dict(showgrid=True, gridcolor=GRADE, dtick=30, range=[-90, 90]),
                    lonaxis=dict(showgrid=True, gridcolor=GRADE, dtick=60, range=[-180, 180]),
                    projection_scale=1, center=dict(lon=0, lat=0))
    fig.update_layout(height=560, margin=dict(l=10, r=10, t=10, b=40))
    return fig


def mapa_3d(metodos, dist_max):
    df = _filtra_metodos(D.cand.dropna(subset=["x_pc"]).drop_duplicates("source_id"), metodos)
    df = df[df["distancia_pc"] <= dist_max]
    fig = go.Figure()
    for metodo, g in df.groupby("metodo"):
        fig.add_trace(go.Scatter3d(x=g["x_pc"], y=g["y_pc"], z=g["z_pc"], mode="markers", name=metodo,
                                   marker=dict(size=2.5, color=CORES_METODO.get(metodo), opacity=0.8),
                                   text=g["rotulo"], hovertemplate="%{text}<extra></extra>"))
    fig.add_trace(go.Scatter3d(x=[0], y=[0], z=[0], mode="markers+text", text=["Sol"], name="Sol",
                               marker=dict(size=6, color=CORES["destaque"], symbol="diamond")))
    eixo = dict(backgroundcolor=CORES["fundo"], gridcolor=CORES["borda"], showbackground=True,
                zerolinecolor=CORES["borda"])
    fig.update_layout(height=680, scene=dict(xaxis=dict(title="x (pc)", **eixo),
                                             yaxis=dict(title="y (pc)", **eixo),
                                             zaxis=dict(title="z (pc)", **eixo), aspectmode="data"))
    return fig


def orbita(linha: pd.Series):
    """Desenha a órbita (vista de cima) com a zona habitável e referências do Sistema Solar."""
    fig = go.Figure()
    a = linha.get("semieixo_ua")
    e = linha.get("eccentricity")
    e = 0.0 if pd.isna(e) else float(e)
    lum, teff = linha.get("lum_lsol"), linha.get("teff_k")
    t = np.linspace(0, 2 * np.pi, 300)
    alcance = 1.5

    if pd.notna(lum) and pd.notna(teff) and 2600 <= teff <= 7200:
        r_int = D.distancia_zh(lum, teff, "estufa_descontrolado")
        r_ext = D.distancia_zh(lum, teff, "estufa_maximo")
        x = np.r_[r_ext * np.cos(t), r_int * np.cos(t[::-1])]
        y = np.r_[r_ext * np.sin(t), r_int * np.sin(t[::-1])]
        fig.add_trace(go.Scatter(x=x, y=y, fill="toself", fillcolor="rgba(59,178,115,0.30)",
                                 line=dict(width=0), name="Zona habitável conservadora (insolação)", hoverinfo="skip"))
        alcance = max(alcance, r_ext * 1.2)

    for r, nome in [(1.0, "órbita da Terra"), (5.2, "órbita de Júpiter")]:
        fig.add_trace(go.Scatter(x=r * np.cos(t), y=r * np.sin(t), mode="lines", name=nome,
                                 line=dict(color=CORES["texto_secundario"], width=1, dash="dot"),
                                 hoverinfo="name"))

    if pd.notna(a):
        E = t
        x = a * (np.cos(E) - e)
        y = a * np.sqrt(1 - e**2) * np.sin(E)
        fig.add_trace(go.Scatter(x=x, y=y, mode="lines", name="órbita do candidato",
                                 line=dict(color=CORES["destaque"], width=3), hoverinfo="name"))
        fig.add_trace(go.Scatter(x=[a * (1 - e)], y=[0], mode="markers", name="planeta (periastro)",
                                 marker=dict(size=12, color=CORES["destaque"])))
        alcance = max(alcance, a * (1 + e) * 1.15)

    fig.add_trace(go.Scatter(x=[0], y=[0], mode="markers", name="estrela",
                             marker=dict(size=18, color="#FFD27A", line=dict(width=0))))
    fig.update_xaxes(range=[-alcance, alcance], title="UA", scaleanchor="y", scaleratio=1)
    fig.update_yaxes(range=[-alcance, alcance], title="UA")
    fig.update_layout(height=520, margin=dict(l=50, r=20, t=20, b=50))
    return fig


def validacao_periodos():
    g = D.cruzamento[D.cruzamento["metodo"] == "Astrometria"].dropna(subset=["periodo_d", "pl_orbper"])
    lim = [30, 1e4]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=lim, y=lim, mode="lines", name="1:1",
                             line=dict(dash="dash", color=CORES["texto_secundario"])))
    fig.add_trace(go.Scatter(x=g["pl_orbper"], y=g["periodo_d"], mode="markers",
                             name="Planetas conhecidos reencontrados",
                             marker=dict(size=9, color=CORES["astrometria"]), text=g["pl_name"],
                             hovertemplate="%{text}<br>NASA %{x:.0f} d · Gaia %{y:.0f} d<extra></extra>"))
    marcas = dict(tickvals=[30, 100, 300, 1000, 3000, 10000],
                  ticktext=["30", "100", "300", "1.000", "3.000", "10.000"])
    fig.update_xaxes(type="log", range=np.log10(lim), title="Período na NASA (dias)", **marcas)
    fig.update_yaxes(type="log", range=np.log10(lim), title="Período medido pelo Gaia (dias)", **marcas)
    fig.update_layout(height=480)
    return fig


def validacao_transitos():
    g = D.cruzamento[D.cruzamento["metodo"] == "Trânsito"].dropna(subset=["razao_periodo"])
    fig = go.Figure(go.Histogram(x=np.log2(g["razao_periodo"]), xbins=dict(size=0.04),
                                 marker_color=CORES["transito"]))
    fig.update_xaxes(tickvals=np.log2([1/8, 1/4, 1/3, 1/2, 1, 2, 3, 4, 8]),
                     ticktext=["⅛", "¼", "⅓", "½", "1", "2", "3", "4", "8"], range=[-5, 5],
                     title="Período do Gaia ÷ período da NASA")
    fig.update_yaxes(title="Candidatos de trânsito")
    fig.update_layout(height=380, showlegend=False)
    return fig


# ---------------------------------------------------------------------------
# Viés de seleção (notebook 05)
MSOL_EM_MJUP = 1047.57


def _alfa_limite(G):
    """Menor assinatura detectável (μas) para uma estrela de brilho G, medida no notebook 05."""
    lim = D.sel_limite.sort_values("G")
    return float(np.interp(G, lim["G"], lim["alfa_min"]))


def massa_minima_mjup(periodo_d, m_estrela_msol, dist_pc, G):
    """Massa mínima detectável: α_min = (M_p / M★)(a / d), com a pela 3ª lei de Kepler."""
    a_ua = np.cbrt((np.asarray(periodo_d) / 365.25) ** 2 * m_estrela_msol)
    return _alfa_limite(G) * 1e-6 * dist_pc * m_estrela_msol / a_ua * MSOL_EM_MJUP


def sensibilidade(dist_pc):
    r = D.RESUMO_SEL
    m_estrela, d_tip, g_tip = r["m_tipica_msol"], r["d_tipica_pc"], r["g_tipico"]
    # A mesma estrela típica, levada para outra distância: fica mais fraca ou mais brilhante
    G = g_tip + 5 * np.log10(dist_pc / d_tip)
    p = np.logspace(np.log10(r["p_min_d"]), np.log10(r["p_max_d"]), 120)
    m_min = massa_minima_mjup(p, m_estrela, dist_pc, G)

    nasa = D.nasa.dropna(subset=["pl_orbper", "pl_bmassj"])
    astro = D.cand[(D.cand["metodo"] == "Astrometria") & D.cand["massa_planeta_mjup"].notna()]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=np.r_[p, p[::-1]], y=np.r_[m_min, np.full(len(p), 3e3)], fill="toself",
                             fillcolor="rgba(191,161,129,0.12)", line=dict(width=0), hoverinfo="skip",
                             name="Região que o Gaia enxerga"))
    fig.add_trace(_nasa_ponto(nasa["pl_orbper"], nasa["pl_bmassj"], nasa["pl_name"]))
    # A linha vale para UMA distância: destacamos só os candidatos com estrela perto dela (±30%)
    perto = astro["distancia_pc"].between(dist_pc / 1.3, dist_pc * 1.3)
    outros, sel = astro[~perto], astro[perto]
    acima = sel["massa_planeta_mjup"] >= massa_minima_mjup(sel["periodo_d"], m_estrela, dist_pc, G)
    fig.add_trace(go.Scatter(x=outros["periodo_d"], y=outros["massa_planeta_mjup"], mode="markers",
                             name="Gaia DR4 — estrelas em outras distâncias", text=outros["gaia_candidate_id"],
                             marker=dict(size=4, color=CORES["astrometria"], opacity=0.15),
                             hovertemplate="%{text}<extra></extra>"))
    rotulo = (f"Gaia DR4 — estrelas a {dist_pc / 1.3:.0f}–{dist_pc * 1.3:.0f} pc "
              f"({len(sel)}; {100 * acima.mean():.0f}% acima da linha)" if len(sel)
              else "Gaia DR4 — nenhuma estrela nessa distância")
    fig.add_trace(go.Scatter(x=sel["periodo_d"], y=sel["massa_planeta_mjup"], mode="markers",
                             name=rotulo, text=sel["gaia_candidate_id"],
                             customdata=sel["distancia_pc"],
                             marker=dict(size=7, color=CORES["astrometria"],
                                         line=dict(width=0.5, color=CORES["fundo"])),
                             hovertemplate="%{text}<br>P = %{x:.0f} d · M = %{y:.1f} M_J"
                                           "<br>d = %{customdata:.0f} pc<extra></extra>"))
    fig.add_trace(go.Scatter(x=p, y=m_min, mode="lines", name=f"Limite para uma estrela a {dist_pc:.0f} pc",
                             line=dict(color=CORES["destaque"], width=3),
                             hovertemplate="P = %{x:.0f} d<br>massa mínima = %{y:.1f} M_J<extra></extra>"))
    # Referências do Sistema Solar
    fig.add_trace(go.Scatter(x=[4332.6, 365.25], y=[1.0, 1 / 317.8], mode="markers+text",
                             text=["Júpiter", "Terra"], textposition="middle right", name="Sistema Solar",
                             marker=dict(symbol="star", size=13, color=CORES["texto"]),
                             hovertemplate="%{text}<extra></extra>"))
    fig.add_hline(y=13, line_dash="dash", line_color=CORES["texto_secundario"],
                  annotation_text="~13 M_J: planeta / anã marrom", annotation_position="bottom right")
    fig.update_xaxes(**EIXO_PERIODO)
    fig.update_yaxes(**EIXO_MASSA)
    fig.update_layout(height=680, legend=dict(orientation="h", y=-0.22, yanchor="top"), margin=dict(b=150))
    return fig


def mistura_populacoes():
    t = D.sel_populacoes.copy()
    t = t.rename(columns={"Gaia — prováveis planetas": "Gaia — planetas < 13 M_J"})  # arquivos antigos
    t = t[(t["NASA — todos"] > 0) | (t["Gaia — planetas < 13 M_J"] > 0)]
    t["NASA inteira"] = 100 * t["NASA — todos"] / t["NASA — todos"].sum()
    t = t.sort_values("NASA inteira", ascending=True)
    fig = go.Figure()
    for col, nome, cor in [("NASA inteira", "Todos os confirmados (NASA)", CORES["nasa"]),
                           ("mistura NASA detectável (%)", "Confirmados que o Gaia conseguiria ver",
                            CORES["texto_secundario"]),
                           ("mistura Gaia (%)", "Candidatos do Gaia com massa < 13 M_J", CORES["astrometria"])]:
        fig.add_trace(go.Bar(y=t["nome_populacao"], x=t[col], name=nome, orientation="h", marker_color=cor,
                             hovertemplate="%{y}: %{x:.0f}%<extra>" + nome + "</extra>"))
    fig.update_layout(barmode="group", height=480, xaxis_title="% dos planetas de cada grupo",
                      legend=dict(orientation="h", y=-0.18))
    return fig


def _rotulo_faixa(txt):
    a, b = txt.strip("(]").split(", ")
    fmt = lambda v: "∞" if v == "inf" else f"{float(v):g}".replace(".", ",")
    return f"{fmt(a)}–{fmt(b)}"


def completeza():
    c = D.sel_completeza.copy()
    c["rotulo"] = c["faixa"].map(_rotulo_faixa)
    fig = go.Figure(go.Scatter(
        x=c["rotulo"], y=100 * c["fração"], mode="markers+lines",
        error_y=dict(type="data", symmetric=False, array=100 * (c["hi"] - c["fração"]),
                     arrayminus=100 * (c["fração"] - c["lo"]), color=CORES["texto_secundario"]),
        marker=dict(size=10, color=CORES["astrometria"]), line=dict(color=CORES["astrometria"]),
        customdata=np.c_[c["reencontrados"], c["planetas"]],
        hovertemplate="%{customdata[0]} de %{customdata[1]} reencontrados<extra></extra>"))
    rotulos = list(c["rotulo"])
    if "1–3" in rotulos:  # fronteira α = limite, entre as faixas "0,3–1" e "1–3"
        fig.add_vline(x=rotulos.index("1–3") - 0.5, line_dash="dot", line_color=CORES["destaque"],
                      annotation_text="limite empírico", annotation_position="top left")
    fig.update_xaxes(title="Assinatura do planeta ÷ limite empírico (faixas)", type="category")
    fig.update_yaxes(title="% reencontrados pelo Gaia", range=[-3, 100])
    fig.update_layout(height=400, showlegend=False)
    return fig
