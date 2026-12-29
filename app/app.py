"""Exoplanetas do Gaia DR4 — app Shiny for Python.

Rodar localmente (de dentro da pasta app/):  shiny run --reload app.py
"""

from pathlib import Path

import numpy as np
import pandas as pd
from shiny import App, reactive, render, ui
from shinywidgets import output_widget, render_plotly

import dados as D
import graficos as G
from gaia_ao_vivo import consultar_estrela
from tema import CORES, CSS, LINK_FONTES

WWW = Path(__file__).parent / "www"

# Imagens: baixe-as para app/www/imagens/ com estes nomes. Uma imagem que não existir
# simplesmente não aparece. Confira a licença na página de cada imagem antes de publicar.
LICENCA_CC = "https://creativecommons.org/licenses/by-sa/3.0/igo/"
IMAGENS = {
    "ceu": dict(arquivo="ceu-gaia.jpg", titulo="O céu visto pelo Gaia",
                credito="ESA/Gaia/DPAC", licenca="CC BY-SA 3.0 IGO", link_licenca=LICENCA_CC),
    "gaia4b": dict(arquivo="gaia-4b.jpg", titulo="Concepção artística do exoplaneta Gaia-4b",
                   credito="ESA/Gaia/DPAC/M. Marcussen", licenca="", link_licenca=""),
    "via_lactea": dict(arquivo="via-lactea.jpg", titulo="A Via Láctea segundo os dados do Gaia",
                       credito="ESA/Gaia/DPAC, Stefan Payne-Wardenaar", licenca="CC BY-SA 3.0 IGO",
                       link_licenca=LICENCA_CC),
}


def existe(chave):
    return (WWW / "imagens" / IMAGENS[chave]["arquivo"]).exists()


def credito(chave):
    img = IMAGENS[chave]
    partes = [f"Crédito: {img['credito']}"]
    if img["licenca"]:
        partes.append(ui.a(img["licenca"], href=img["link_licenca"], target="_blank")
                      if img["link_licenca"] else img["licenca"])
    return ui.div(*[p if i == 0 else ui.span(" · ", p) for i, p in enumerate(partes)], class_="credito")


def figura(chave):
    if not existe(chave):
        return ui.div()
    img = IMAGENS[chave]
    return ui.div(ui.img(src=f"imagens/{img['arquivo']}", alt=img["titulo"]),
                  ui.div(img["titulo"], class_="rotulo"), credito(chave), class_="figura")


def numero(valor, rotulo):
    return ui.div(ui.div(valor, class_="numero"), ui.div(rotulo, class_="rotulo"), class_="cartao")


def br(n):
    return f"{n:,}".replace(",", ".")


def dec(v, casas=1):
    """Número decimal no formato brasileiro: 0,9 · 2,7."""
    return f"{v:.{casas}f}".replace(".", ",")


METODOS = ["Astrometria", "Trânsito", "Velocidade radial"]
CLASSES = ["Provável < 20 M_J", "Provável 20–80 M_J", "Incerto"]

# ---------------------------------------------------------------------------
# Página Início
estilo_hero = (f"background-image: linear-gradient(160deg, rgba(18,48,75,0.35), rgba(10,24,40,0.6)), "
               f"url('imagens/{IMAGENS['ceu']['arquivo']}');") if existe("ceu") else ""

pops = D.populacoes.set_index("nome")
destaques_pop = []
for nome in ["Gigantes frios", "Super-Júpiteres frios"]:
    if nome not in pops.index:
        continue
    n_nasa = int((D.nasa["nome_populacao"] == nome).sum())
    n_gaia = int((D.cand["nome_populacao"] == nome).sum())
    total = max(n_nasa + n_gaia, 1)
    p = pops.loc[nome]
    destaques_pop.append(ui.div(
        ui.div(ui.span(f"{nome} · ~{p['periodo_tipico_d'] / 365.25:.1f} anos · ".replace(".", ","),
                       f"{p['massa_tipica_mjup']:.1f} M".replace(".", ","), ui.tags.sub("J"),
                       style="font-weight:600"),
               ui.span(f"{br(n_nasa)} confirmados + {br(n_gaia)} candidatos", class_="texto2"),
               style="display:flex; justify-content:space-between; gap:12px; font-size:0.9rem; margin-bottom:8px"),
        ui.div(ui.div(style=f"width:{100 * n_nasa / total:.0f}%; background:{CORES['nasa']}"),
               ui.div(style=f"width:{100 * n_gaia / total:.0f}%; background:{CORES['astrometria']}"),
               class_="barra"),
        style="margin-bottom:18px"))

# Frase da página inicial com os dois grupos, calculada dos dados
def _anos(nome):
    return f"~{pops.loc[nome, 'periodo_tipico_d'] / 365.25:.1f}".replace(".", ",") if nome in pops.index else "?"

_com_massa = D.cand["nome_populacao"].notna()
_nos_dois = D.cand["nome_populacao"].isin(["Gigantes frios", "Super-Júpiteres frios"])
_pct_dois = round(100 * _nos_dois.sum() / max(_com_massa.sum(), 1))
texto_grupos = (f"Um modelo estatístico de populações, treinado nos planetas confirmados, mostra que {_pct_dois}% "
                f"dos candidatos do Gaia com massa medida caem em dois grupos de gigantes com órbitas de anos: "
                f"os gigantes frios ({_anos('Gigantes frios')} anos) e os super-Júpiteres frios "
                f"({_anos('Super-Júpiteres frios')} anos). Os dois eram raros até agora porque são difíceis de "
                "achar por outros métodos.")
if not {"Gigantes frios", "Super-Júpiteres frios"} <= set(pops.index):  # outro ajuste do modelo
    texto_grupos = ("Um modelo estatístico de populações, treinado nos planetas confirmados, mostra que quase "
                    "todos os candidatos do Gaia com massa medida caem em grupos de gigantes com órbitas de anos.")

pagina_inicio = ui.nav_panel(
    "Início",
    ui.div(ui.div(
        ui.div("Análise de dados · Gaia DR4", class_="sobretitulo"),
        ui.h1("O que o Gaia acrescenta ao mapa dos exoplanetas?", style="font-size:2.6rem; max-width:780px"),
        ui.p(f"Em dezembro de 2026, o telescópio Gaia publicou {br(D.KPI['candidatos'])} candidatos a "
             "exoplaneta. Este app compara esses candidatos com os planetas já confirmados e mostra onde "
             "o Gaia muda o que sabíamos.", class_="lead2"),
        credito("ceu") if existe("ceu") else ui.div(),
        class_="dentro"), class_="hero", style=estilo_hero),
    ui.div(
        ui.layout_columns(
            numero(br(D.KPI["candidatos"]), "candidatos a exoplaneta no Gaia DR4"),
            numero(f"{D.KPI['pct_novos']}%", f"são novos: {br(D.KPI['novos'])} nunca tinham sido apontados"),
            numero(ui.HTML(f"<span class='texto2'>{D.KPI['astrometria_nasa']}</span> → "
                           f"<span style='color:{CORES['astrometria']}'>{br(D.KPI['provaveis_planetas'])}</span>"),
                   "por astrometria: planetas confirmados até hoje → candidatos do DR4 provavelmente abaixo de 20 M_J"),
            numero(str(D.KPI["reencontrados"]),
                   f"planetas conhecidos reencontrados pelo Gaia, período a ~{D.KPI['erro_periodo_pct']:.0f}% do da NASA"),
            col_widths=[3, 3, 3, 3]),
        ui.h2("O Gaia não achou um tipo novo de planeta. Multiplicou um tipo raro.", style="margin-top:48px"),
        ui.p(texto_grupos, class_="lead2"),
        ui.div(*destaques_pop,
               ui.div(ui.span(class_="legenda-cor", style=f"background:{CORES['nasa']}"), "Confirmados (NASA)",
                      ui.span(class_="legenda-cor", style=f"background:{CORES['astrometria']}; margin-left:20px"),
                      "Candidatos Gaia DR4 com massa medida", class_="texto2", style="font-size:0.85rem"),
               class_="cartao", style="margin-top:16px"),
        ui.layout_columns(
            ui.div(ui.h2("Uma técnica que quase não aparecia na história", style="margin-top:48px"),
                   ui.p(f"Dos {br(D.KPI['confirmados_nasa'])} planetas confirmados, só "
                        f"{D.KPI['astrometria_nasa']} foram descobertos por astrometria — a técnica do Gaia.",
                        class_="texto2"),
                   output_widget("g_descobertas")),
            ui.div(figura("gaia4b"), style="margin-top:48px") if existe("gaia4b") else None,
            col_widths=[8, 4] if existe("gaia4b") else [12]),
        class_="conteudo"),
)

pagina_nicho = ui.nav_panel(
    "O nicho do Gaia",
    ui.div(
        ui.h1("Onde estão os planetas do Gaia?"),
        ui.p("Massa × período dos candidatos de astrometria (azul) sobre os planetas confirmados (cinza). "
             "As linhas pontilhadas são os componentes do modelo de mistura gaussiana: populações "
             "estatísticas, que não provam por si só populações físicas distintas. As massas mínimas "
             "(M sin i) dos confirmados foram corrigidas estatisticamente antes do ajuste.",
             class_="lead2"),
        ui.layout_columns(
            ui.input_checkbox_group("classes", "Classe pelas probabilidades do Gaia", CLASSES, selected=CLASSES, inline=True),
            ui.input_switch("populacoes", "Mostrar populações (GMM)", True),
            col_widths=[7, 5]),
        output_widget("g_nicho"),
        ui.div(
            ui.h3("Quantos candidatos têm a massa bem determinada?"),
            ui.p(f"Dos {br(D.KPI['astro_total'])} candidatos de astrometria, só "
                 f"{br(D.KPI['astro_massa_medida'])} têm a massa do companheiro medida — são os pontos do gráfico. "
                 f"Outros {br(D.KPI['astro_so_limite'])} têm apenas um limite superior, e em só "
                 f"{br(D.KPI['astro_limite_abaixo_80'])} deles esse limite fica abaixo de ~80 massas de Júpiter, "
                 "a massa mínima de uma estrela. Ou seja: para a grande maioria dos candidatos, os dados do DR4 "
                 "ainda não dizem se o companheiro é um planeta, uma anã marrom ou uma estrela pequena — "
                 "medidas de velocidade radial ou o próximo release do Gaia vão decidir.",
                 class_="lead2"),
            class_="cartao", style="margin-top:24px"),
        class_="conteudo"),
)


def _pagina_selecao():
    if not D.TEM_SELECAO:
        return None
    r = D.RESUMO_SEL
    pct_det = 100 * r["nasa_detectaveis"] / r["nasa_avaliaveis"]
    comp = D.sel_completeza
    acima = comp[comp["faixa"].str.extract(r"\(([\d.]+),", expand=False).astype(float) >= 1]
    teto = 100 * (acima["reencontrados"].sum() / acima["planetas"].sum()) if acima["planetas"].sum() else float("nan")
    return ui.nav_panel(
        "O que o Gaia vê",
        ui.div(
            ui.h1("O Gaia vê planetas diferentes ou só olha para outro lugar?"),
            ui.p("A astrometria mede o quanto a estrela balança em torno do centro de massa. Esse balanço cresce "
                 "com a massa do planeta e com o tamanho da órbita, e diminui com a distância. Por isso o Gaia só "
                 "enxerga planetas grandes em órbitas longas — e isso precisa entrar na comparação com os "
                 "planetas já conhecidos.", class_="lead2"),
            ui.h3("O que o Gaia consegue ver"),
            ui.p(f"A linha dourada é a menor massa que o Gaia detecta em cada período, para uma estrela típica dos "
                 f"candidatos ({dec(r['m_tipica_msol'])} massa solar). É um limite empírico, medido nos próprios "
                 "dados: a menor assinatura detectada em cada faixa de brilho. Ele inclui os cortes de qualidade "
                 "do catálogo e não é o limite do instrumento. Ela vale para uma distância só, então "
                 "destacamos os candidatos cuja estrela está perto da distância escolhida: eles devem ficar quase "
                 "todos acima da linha. Mova a distância e veja a região mudar.", class_="texto2"),
            ui.input_slider("dist_sel", "Distância da estrela (parsecs)", 10, 500,
                            int(round(r["d_tipica_pc"])), step=10, width="100%"),
            output_widget("g_sensibilidade"),
            ui.layout_columns(
                ui.div(
                    ui.h3("O limite está certo?"),
                    ui.p("Para os planetas já conhecidos, calculamos o balanço que cada um provoca na estrela e "
                         "conferimos se o Gaia o reencontrou. Abaixo do limite, quase nenhum; acima, o salto "
                         f"aparece exatamente onde o limite prevê. Acima dele, o Gaia reencontrou {teto:.0f}% dos planetas "
                         "conhecidos: o catálogo de candidatos deixa de fora parte dos planetas detectáveis, por "
                         "cortes de qualidade.",
                         class_="texto2"),
                    output_widget("g_completeza"), class_="cartao"),
                ui.div(
                    ui.h3("A mesma mistura, vista por uma janela"),
                    ui.p(f"Só {dec(pct_det)}% dos planetas confirmados estariam ao alcance do Gaia. "
                         "Comparando o Gaia com esses — e não com todos —, a diferença entre as misturas de "
                         f"componentes do modelo cai de {dec(r['dvt_inteira'], 2)} para {dec(r['dvt_detectavel'], 2)} (0 = idênticas, 1 = nada em comum). O Gaia não "
                         "achou outro tipo de planeta: achou muito mais do mesmo tipo, onde ele enxerga.",
                         class_="texto2"),
                    output_widget("g_mistura"), class_="cartao"),
                col_widths=[6, 6]),
            class_="conteudo"),
    )


pagina_selecao = _pagina_selecao()

pagina_estrelas = ui.nav_panel(
    "Que estrelas?",
    ui.div(
        ui.h1("Ao redor de que estrelas?"),
        ui.p("A astrometria encontra estrelas menores, mais frias e próximas; o trânsito, estrelas parecidas "
             "com o Sol e mais distantes.", class_="lead2"),
        ui.layout_columns(
            ui.input_checkbox_group("metodos_hr", "Método", METODOS, selected=METODOS, inline=True),
            ui.input_radio_buttons("tipo_hr", "Diagrama", {"obs": "Cor × magnitude (observacional)",
                                                          "fis": "Temperatura × luminosidade (físico)"},
                                   inline=True),
            col_widths=[5, 7]),
        output_widget("g_hr"),
        ui.h3("A que distância estão?", style="margin-top:32px"),
        output_widget("g_dist"),
        class_="conteudo"),
)

pagina_zh = ui.nav_panel(
    "Zona habitável",
    ui.div(
        ui.h1("Algum recebe a insolação de uma zona habitável?"),
        ui.p("Insolação média ao longo da órbita × temperatura da estrela. Faixas verdes: limites de insolação "
             "da zona habitável clássica de Kopparapu et al. (2014), calculados para planetas rochosos. A "
             "insolação considera a excentricidade quando ela é significativa. Estar na faixa não significa ser "
             "habitável: quase todos os candidatos são gigantes gasosos ou anãs marrons, e o interesse está em "
             "possíveis luas ao redor deles.", class_="lead2"),
        ui.layout_columns(
            ui.input_checkbox_group("metodos_zh", "Método", METODOS, selected=METODOS, inline=True),
            ui.input_switch("so_planetas", "Só candidatos com P(< 20 M_J) ≥ 50%", False),
            col_widths=[7, 5]),
        output_widget("g_zh"),
        ui.h3("Candidatos com insolação na zona habitável conservadora", style="margin-top:32px"),
        ui.output_data_frame("t_zh"),
        class_="conteudo"),
)

pagina_mapa = ui.nav_panel(
    "Mapa",
    ui.div(
        ui.h1("Onde estão no céu?"),
        ui.p("Cada ponto é uma estrela com candidato, no céu inteiro em coordenadas galácticas: "
             "o centro do mapa é o centro da Via Láctea e a linha do meio é o disco da galáxia.",
             class_="lead2"),
        ui.layout_columns(
            ui.input_checkbox_group("metodos_mapa", "Método", METODOS, selected=METODOS, inline=True),
            ui.input_slider("dist_max", "Distância máxima (parsecs)", 20, 3000, 3000, step=20),
            ui.input_radio_buttons("tipo_mapa", "Visão", {"ceu": "Mapa do céu", "3d": "3D (exige WebGL)"},
                                   inline=True),
            col_widths=[5, 4, 3]),
        output_widget("g_mapa"),
        figura("via_lactea"),
        class_="conteudo"),
)

pagina_explorador = ui.nav_panel(
    "Explorador",
    ui.div(
        ui.h1("Explore um sistema"),
        ui.p("Escolha um candidato para ver a ficha, a órbita (vista de cima) e a zona habitável da estrela.",
             class_="lead2"),
        ui.input_selectize("sistema", "Candidato", choices=[], width="100%"),
        ui.layout_columns(
            ui.div(ui.h3("Ficha"), ui.output_table("t_ficha"), class_="cartao"),
            ui.div(output_widget("g_orbita"), class_="cartao"),
            col_widths=[5, 7]),
        ui.div(
            ui.h3("Consulta ao vivo ao Gaia"),
            ui.p("Busca agora, no ESA Gaia Archive, os dados atuais desta estrela. Se o arquivo não "
                 "responder em 20 segundos, os dados salvos acima continuam valendo.", class_="texto2"),
            ui.input_action_button("consultar", "Consultar o Gaia Archive", class_="btn-primary"),
            ui.output_ui("ao_vivo"),
            class_="cartao", style="margin-top:16px"),
        class_="conteudo"),
)

pagina_validacao = ui.nav_panel(
    "Validação",
    ui.div(
        ui.h1("Dá para confiar?"),
        ui.p("Checagens independentes dos dados e dos métodos usados neste app.", class_="lead2"),
        ui.output_ui("kpis_validacao"),
        ui.layout_columns(
            ui.div(ui.h3("Planetas conhecidos reencontrados pela astrometria"), output_widget("g_val_per")),
            ui.div(ui.h3("Períodos dos trânsitos: Gaia × NASA"),
                   ui.p("Picos em ½, 2, ⅓… são harmônicos: o Gaia viu o mesmo planeta, mas escolheu um "
                        "múltiplo do período verdadeiro.", class_="texto2"),
                   output_widget("g_val_tr")),
            col_widths=[6, 6]),
        class_="conteudo"),
)

pagina_metodologia = ui.nav_panel(
    "Metodologia",
    ui.div(ui.markdown((Path(__file__).parent / "metodologia.md").read_text(encoding="utf-8")),
           class_="conteudo metodologia"),
)

app_ui = ui.page_navbar(
    *[p for p in (pagina_inicio, pagina_nicho, pagina_selecao) if p is not None], pagina_estrelas, pagina_zh, pagina_mapa, pagina_explorador,
    pagina_validacao, pagina_metodologia,
    title=ui.HTML("Exoplanetas <span>Gaia DR4</span>"),
    id="pagina",
    header=ui.head_content(
        ui.tags.link(rel="preconnect", href="https://fonts.googleapis.com"),
        ui.tags.link(rel="stylesheet", href=LINK_FONTES),
        ui.tags.style(CSS),
    ),
    window_title="Exoplanetas do Gaia DR4",
    fillable=False,
)


# ---------------------------------------------------------------------------
def server(input, output, session):
    opcoes = D.cand.dropna(subset=["semieixo_ua"]).drop_duplicates("gaia_candidate_id")
    escolhas = dict(zip(opcoes["gaia_candidate_id"], opcoes["rotulo"]))
    inicial = opcoes.loc[opcoes["known_system"] == "GJ876", "gaia_candidate_id"]
    ui.update_selectize("sistema", choices=escolhas, server=True,
                        selected=inicial.iloc[0] if len(inicial) else next(iter(escolhas), None))

    @render_plotly
    def g_descobertas():
        return G.descobertas_por_ano()

    @render_plotly
    def g_nicho():
        return G.nicho(list(input.classes()), mostrar_limites=False,
                       mostrar_populacoes=input.populacoes())

    @render_plotly
    def g_sensibilidade():
        return G.sensibilidade(input.dist_sel())

    @render_plotly
    def g_completeza():
        return G.completeza()

    @render_plotly
    def g_mistura():
        return G.mistura_populacoes()

    @render_plotly
    def g_hr():
        metodos = list(input.metodos_hr())
        return G.hr_observacional(metodos) if input.tipo_hr() == "obs" else G.hr_fisico(metodos)

    @render_plotly
    def g_dist():
        return G.distancias(list(input.metodos_hr()))

    @render_plotly
    def g_zh():
        return G.zona_habitavel(list(input.metodos_zh()), input.so_planetas())

    @render.data_frame
    def t_zh():
        df = D.cand[(D.cand["zona_habitavel"] == "Zona habitável conservadora")
                    & D.cand["metodo"].isin(list(input.metodos_zh()))]
        if input.so_planetas():
            df = df[(df["metodo"] != "Astrometria") | (df["classe_massa"] == "Provável < 20 M_J")]
        cols = {"gaia_candidate_id": "Candidato", "known_system": "Sistema conhecido", "metodo": "Método",
                "massa_planeta_mjup": "Massa (M_J)", "periodo_d": "Período (dias)",
                "semieixo_ua": "Semieixo (UA)", "teff_k": "Teff estrela (K)", "distancia_pc": "Distância (pc)"}
        tab = df[list(cols)].rename(columns=cols).sort_values("Distância (pc)")
        tab["Teff estrela (K)"] = tab["Teff estrela (K)"].round(0).astype("Int64")
        tab["Distância (pc)"] = tab["Distância (pc)"].round(1)
        tab["Período (dias)"] = tab["Período (dias)"].round(0)
        return render.DataGrid(tab.round(2), height="360px", width="100%",
                               summary="Mostrando {start} a {end} de {total} candidatos")

    @render_plotly
    def g_mapa():
        if input.tipo_mapa() == "3d":
            return G.mapa_3d(list(input.metodos_mapa()), input.dist_max())
        return G.mapa_ceu(list(input.metodos_mapa()), input.dist_max())

    @reactive.calc
    def linha_sistema():
        sid = input.sistema()
        sel = D.cand[D.cand["gaia_candidate_id"] == sid]
        return sel.iloc[0] if len(sel) else None

    @render.table
    def t_ficha():
        l = linha_sistema()
        if l is None:
            return pd.DataFrame()
        def fmt(v, casas=2, unidade=""):
            return "—" if pd.isna(v) else f"{v:,.{casas}f}{unidade}".replace(",", "X").replace(".", ",").replace("X", ".")
        def pct(v):
            return "—" if v is None or pd.isna(v) else f"{100 * v:.0f}%"
        def intervalo(linha, base, casas, unidade):
            lo, md, hi = (linha.get(f"{base}_p{q}") for q in (16, 50, 84))
            if md is None or pd.isna(md):
                return "—"
            return f"{fmt(md, casas)} ({fmt(lo, casas)} a {fmt(hi, casas)}){unidade}"
        campos = [
            ("Sistema conhecido", l.get("known_system") if pd.notna(l.get("known_system")) else "—"),
            ("Método", l.get("metodo")), ("Situação", l.get("status_novidade")),
            ("Classe (probabilidades do Gaia)", l.get("classe_massa") if pd.notna(l.get("classe_massa")) else "—"),
            ("P(< 20 M_J) segundo o Gaia", pct(l.get("exoplanet_candidate_hrd_proba"))),
            ("Massa do companheiro", fmt(l.get("massa_planeta_mjup"), 1, " M_J")),
            ("Limite superior de massa", fmt(l.get("m2_upper_mjup"), 1, " M_J")),
            ("Período", fmt(l.get("periodo_d"), 1, " dias")),
            ("Semieixo maior", fmt(l.get("semieixo_ua"), 2, " UA")),
            ("Excentricidade", fmt(l.get("eccentricity"), 2)),
            ("Insolação na zona habitável?", l.get("zona_habitavel")),
            ("Probabilidade de ser planeta (< 13 M_J)", pct(l.get("p_planeta_mc"))),
            ("Probabilidade de insolação na zona habitável", pct(l.get("p_zh"))),
            ("Insolação média (68% de confiança)", intervalo(l, "insolacao", 2, " × Terra")),
            ("Massa e órbita", l.get("associacao_massa_orbita") if pd.notna(l.get("associacao_massa_orbita")) else "—"),
            ("Raio do planeta (68% de confiança)", intervalo(l, "raio", 2, " R_J")),
            ("Distância", fmt(l.get("distancia_pc"), 1, " pc")),
            ("Temperatura da estrela", fmt(l.get("teff_k"), 0, " K")),
            ("Massa da estrela", fmt(l.get("massa_estrela_msol"), 2, " M☉")),
            ("Gaia DR4 source_id", str(l.get("source_id"))),
        ]
        return pd.DataFrame(campos, columns=["", "Valor"])

    @render_plotly
    def g_orbita():
        l = linha_sistema()
        return G.orbita(l if l is not None else pd.Series(dtype=object))

    resultado_ao_vivo = reactive.value(None)

    @reactive.effect
    @reactive.event(input.sistema)
    def _limpa():
        resultado_ao_vivo.set(None)

    @reactive.effect
    @reactive.event(input.consultar)
    def _consulta():
        l = linha_sistema()
        if l is None:
            return
        try:
            resultado_ao_vivo.set(consultar_estrela(int(l["source_id"])))
        except Exception as erro:  # rede, tempo limite, erro do servidor
            resultado_ao_vivo.set({"erro": f"{type(erro).__name__}: {erro}"})

    @render.ui
    def ao_vivo():
        r = resultado_ao_vivo.get()
        if r is None:
            return ui.div()
        if "erro" in r:
            return ui.div(ui.p("O Gaia Archive não respondeu agora. Os dados salvos continuam valendo.",
                               style=f"color:{CORES['destaque']}; margin-top:12px"),
                          ui.p(r["erro"], class_="texto2", style="font-size:0.8rem"))
        partes = [ui.h4("Estrela (gaiadr4.gaia_source)", style="margin-top:16px"),
                  ui.HTML(r["estrela"].to_html(index=False, classes="table table-sm", float_format="%.4g"))]
        if len(r["orbitas"]):
            partes += [ui.h4("Soluções orbitais (gaiadr4.nss_two_body_orbit)"),
                       ui.HTML(r["orbitas"].to_html(index=False, classes="table table-sm", float_format="%.4g"))]
        return ui.div(*partes)

    @render.ui
    def kpis_validacao():
        cz = D.cruzamento
        tr = cz[cz["metodo"] == "Trânsito"]
        mesmo = tr[tr["concordancia"] == "Mesmo período"].merge(
            D.cand[["gaia_candidate_id", "raio_planeta_rjup"]], on="gaia_candidate_id"
        ).dropna(subset=["pl_radj", "raio_planeta_rjup"])
        razao_raio = (mesmo["raio_planeta_rjup"] / mesmo["pl_radj"]).median() if len(mesmo) else np.nan
        harmonicos = tr["concordancia"].fillna("").str.match(r"^(Múltiplo|Fração)").sum()
        return ui.layout_columns(
            numero(str(D.KPI["reencontrados"]), "planetas conhecidos reencontrados pela astrometria"),
            numero(f"{D.KPI['erro_periodo_pct']:.1f}%".replace(".", ","), "diferença mediana de período em relação à NASA"),
            numero(f"{razao_raio:.2f}×".replace(".", ","), "raio estimado ÷ raio da NASA (trânsitos com o mesmo período)"),
            numero(f"{int((tr['concordancia'] == 'Mesmo período').sum())} + {harmonicos}",
                   "trânsitos com o mesmo período + harmônicos"),
            col_widths=[3, 3, 3, 3])

    @render_plotly
    def g_val_per():
        return G.validacao_periodos()

    @render_plotly
    def g_val_tr():
        return G.validacao_transitos()


app = App(app_ui, server, static_assets=WWW)
