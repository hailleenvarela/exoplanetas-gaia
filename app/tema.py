"""Cores, fontes e estilo do app — TUDO o que é visual mora aqui.

Para trocar as cores do app inteiro, mude só os valores de CORES.
"""

import plotly.graph_objects as go
import plotly.io as pio

CORES = {
    # Base do tema escuro: azul clássico escuro, turquesa e dourado (a mesma paleta do portfólio)
    "fundo": "#0A1828",
    "superficie": "#10243A",
    "borda": "#1F3B57",
    "texto": "#EAEFF4",
    "texto_corpo": "#C9D3DD",
    "texto_secundario": "#9BADBF",
    "destaque": "#BFA181",   # dourado: textos de destaque, linhas de referência, o Sol
    "acento": "#178582",     # turquesa: botões, controles e aba ativa
    # Dados (iguais em todos os gráficos)
    "astrometria": "#4EA8DE",
    "transito": "#F28C28",
    "velocidade_radial": "#B794F4",
    "nasa": "#5C677D",
    "zona_habitavel": "#3BB273",
}

GRADE = "rgba(155,173,191,0.14)"  # linhas de grade dos gráficos, discretas

CORES_METODO = {
    "Astrometria": CORES["astrometria"],
    "Trânsito": CORES["transito"],
    "Velocidade radial": CORES["velocidade_radial"],
    "Outro": CORES["nasa"],
}

FONTE_TITULOS = "Space Grotesk"
FONTE_TEXTO = "Inter"
LINK_FONTES = (
    "https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600"
    "&family=Space+Grotesk:wght@500;700&display=swap"
)

# Tema dos gráficos (Plotly)
pio.templates["exo"] = go.layout.Template(
    layout=dict(
        paper_bgcolor="rgba(0,0,0,0)",
        separators=",.",  # vírgula decimal, ponto de milhar
        plot_bgcolor="rgba(0,0,0,0)",  # o gráfico usa o mesmo fundo da página
        font=dict(family=f"{FONTE_TEXTO}, sans-serif", color=CORES["texto"], size=13),
        title=dict(font=dict(family=f"{FONTE_TITULOS}, sans-serif", size=18)),
        xaxis=dict(gridcolor=GRADE, zerolinecolor=GRADE, linecolor=CORES["borda"],
                   automargin=True, title=dict(standoff=12), exponentformat="none"),
        yaxis=dict(gridcolor=GRADE, zerolinecolor=GRADE, linecolor=CORES["borda"],
                   automargin=True, title=dict(standoff=12), exponentformat="none"),
        legend=dict(orientation="h", yanchor="top", y=-0.18, x=0, bgcolor="rgba(0,0,0,0)"),
        hoverlabel=dict(bgcolor=CORES["fundo"], bordercolor=CORES["borda"],
                        font=dict(color=CORES["texto"])),
        margin=dict(l=80, r=20, t=40, b=60),
        colorway=[CORES["astrometria"], CORES["transito"], CORES["velocidade_radial"],
                  CORES["zona_habitavel"], CORES["destaque"], CORES["nasa"]],
    )
)
pio.templates.default = "exo"

CSS = f"""
:root {{
  --fundo: {CORES['fundo']}; --superficie: {CORES['superficie']}; --borda: {CORES['borda']};
  --texto: {CORES['texto']}; --texto2: {CORES['texto_secundario']}; --destaque: {CORES['destaque']};
  --acento: {CORES['acento']}; --corpo: {CORES['texto_corpo']};
}}
body {{ background: var(--fundo); color: var(--texto); font-family: '{FONTE_TEXTO}', system-ui, sans-serif; }}
h1, h2, h3, .navbar-brand {{ font-family: '{FONTE_TITULOS}', sans-serif; font-weight: 700; }}
a {{ color: var(--destaque); }}
.navbar {{ background: #0C1C30 !important; border-bottom: 1px solid var(--borda); }}
.navbar .nav-link {{ color: var(--texto2) !important; }}
.navbar .nav-link.active, .navbar .nav-link:hover {{ color: var(--texto) !important; }}
.navbar .nav-link.active {{ box-shadow: inset 0 -2px 0 var(--acento); }}
.navbar-brand {{ color: var(--texto) !important; }}
.navbar-brand span {{ color: var(--destaque); }}
.conteudo {{ max-width: 1120px; margin: 0 auto; padding: 32px 24px 64px; }}
.lead2 {{ font-size: 1.1rem; line-height: 1.6; color: var(--corpo); max-width: 760px; }}
.texto2 {{ color: var(--texto2); }}
.cartao {{ background: var(--superficie); border: 1px solid var(--borda); border-radius: 12px; padding: 20px; height: 100%; }}
.numero {{ font-family: '{FONTE_TITULOS}', sans-serif; font-size: 2.1rem; font-weight: 700; line-height: 1.1; }}
.rotulo {{ margin-top: 6px; font-size: 0.9rem; line-height: 1.45; color: var(--texto2); }}
.hero {{ position: relative; min-height: 380px; display: flex; align-items: flex-end;
         background: linear-gradient(160deg, #12304B 0%, var(--fundo) 70%); background-size: cover;
         background-position: center; border-bottom: 1px solid var(--borda); }}
.hero::after {{ content: ""; position: absolute; inset: 0;
                background: linear-gradient(180deg, rgba(10,24,40,0.1) 20%, rgba(10,24,40,0.95) 90%); }}
.hero .dentro {{ position: relative; z-index: 1; max-width: 1120px; width: 100%; margin: 0 auto; padding: 48px 24px 32px; }}
.sobretitulo {{ font-size: 0.8rem; letter-spacing: 0.12em; text-transform: uppercase; color: var(--destaque); font-weight: 600; }}
.credito {{ font-size: 0.75rem; color: var(--texto2); margin-top: 6px; }}
.credito a {{ color: var(--texto2); text-decoration: underline; }}
.barra {{ display: flex; height: 14px; border-radius: 7px; overflow: hidden; background: var(--fundo); }}
.legenda-cor {{ display: inline-block; width: 12px; height: 12px; border-radius: 3px; margin-right: 6px; vertical-align: -1px; }}
.figura img {{ width: 100%; border-radius: 12px; border: 1px solid var(--borda); }}
.form-control, .form-select, .selectize-input, .selectize-dropdown {{ background: var(--superficie) !important;
  color: var(--texto) !important; border-color: var(--borda) !important; }}
.selectize-dropdown .active {{ background: var(--borda) !important; }}
.form-check-label, .control-label, label {{ color: var(--texto); }}
.table {{ color: var(--texto); --bs-table-bg: transparent; --bs-table-color: var(--texto); border-color: var(--borda); }}
.btn-primary {{ background: var(--acento); border-color: var(--acento); color: #FFFFFF; font-weight: 600; }}
.btn-primary:hover {{ background: #1A9A96; border-color: #1A9A96; color: #FFFFFF; }}
input[type=checkbox], input[type=radio] {{ accent-color: var(--acento); }}
input[type=checkbox]:checked, input[type=radio]:checked {{ background-color: var(--acento) !important; border-color: var(--acento) !important; }}
.form-check-input:checked {{ background-color: var(--acento) !important; border-color: var(--acento) !important; }}
.form-check-input:focus, .form-control:focus {{ box-shadow: 0 0 0 0.2rem rgba(23,133,130,0.35); border-color: var(--acento); }}
.irs--shiny .irs-bar {{ background: var(--acento); border-color: var(--acento); }}
.irs--shiny .irs-single, .irs--shiny .irs-from, .irs--shiny .irs-to {{ background: var(--acento); }}
.irs--shiny .irs-handle, .irs--shiny .irs-handle > i:first-child {{ border-color: var(--acento) !important; background: var(--acento) !important; }}
.irs--shiny .irs-line {{ background: var(--borda); border-color: var(--borda); }}
.irs--shiny .irs-min, .irs--shiny .irs-max, .irs--shiny .irs-grid-text {{ color: var(--texto2); background: transparent; }}
.shiny-data-grid {{ --shiny-datagrid-grid-header-bgcolor: var(--superficie); }}
.shiny-data-grid table {{ background: transparent !important; color: var(--texto) !important;
  border: 1px solid var(--borda) !important; }}
.shiny-data-grid, .shiny-data-grid > div {{ border-color: var(--borda) !important; }}
.shiny-data-grid-summary {{ color: var(--texto2); font-size: 0.85rem; }}
.shiny-data-grid thead th {{ background: var(--superficie) !important; color: var(--texto) !important;
  border-bottom: 1px solid var(--borda) !important; font-weight: 600; }}
.shiny-data-grid tbody td {{ background: transparent !important; color: var(--texto) !important;
  border-color: var(--borda) !important; }}
.shiny-data-grid tbody tr:hover td {{ background: var(--superficie) !important; }}
.shiny-data-grid input {{ background: var(--fundo) !important; color: var(--texto) !important;
  border: 1px solid var(--borda) !important; }}
.metodologia h3 {{ margin-top: 2rem; }}
.metodologia p, .metodologia li {{ line-height: 1.65; color: var(--corpo); }}
code {{ background: var(--superficie); color: var(--destaque); border: 1px solid var(--borda);
  border-radius: 4px; padding: 1px 5px; font-size: 0.85em; }}
pre {{ background: var(--superficie); color: var(--texto); border: 1px solid var(--borda); border-radius: 8px; padding: 12px; }}
pre code {{ border: none; padding: 0; color: var(--texto); }}
"""
