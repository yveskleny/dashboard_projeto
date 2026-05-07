"""
Dashboard de Venda de Imóveis no Distrito Federal
==================================================
Requisitos:
    pip install streamlit pandas plotly

Execução:
    streamlit run dashboard_venda_df.py
"""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# ──────────────────────────────────────────────────────────────
# CONFIGURAÇÃO DA PÁGINA
# ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Venda de Imóveis – DF",
    page_icon="🏡",
    layout="wide",
    initial_sidebar_state="expanded",
)

PALETTE = px.colors.qualitative.Bold
ACCENT = "#1A7A4A"  # verde — tom vendas

st.markdown(
    """
<style>
    .block-container { padding-top: 1.5rem; }
    h1 { color: #0D3B26; }
    h2, h3 { color: #1A7A4A; }
    [data-testid="stMetricValue"] { font-size: 1.4rem; }
</style>
""",
    unsafe_allow_html=True,
)


# ──────────────────────────────────────────────────────────────
# CARREGAMENTO E LIMPEZA DOS DADOS
# ──────────────────────────────────────────────────────────────
@st.cache_data
def load_data(path: str) -> pd.DataFrame:
    df = pd.read_csv(path)
    if "Unnamed: 0" in df.columns:
        df = df.drop(columns=["Unnamed: 0"])

    # Tipagem
    for c in ["cidade", "sub_regiao", "ra", "corretora", "tipo_imovel"]:
        df[c] = df[c].astype("category")
    df["quartos"] = df["quartos"].astype(int)

    # Variável derivada: preço por m²
    df["preco_m2"] = (df["preco"] / df["area"]).round(0)

    # Faixas de preço (em milhões)
    bins = [0, 500_000, 1_000_000, 1_500_000, 2_000_000, 3_000_000, float("inf")]
    labels = ["< 500k", "500k–1M", "1M–1,5M", "1,5M–2M", "2M–3M", "> 3M"]
    df["faixa_preco"] = pd.cut(df["preco"], bins=bins, labels=labels)

    # Remove coordenadas claramente fora do DF
    df_geo_valid = df[df["lat"].between(-16.1, -15.4) & df["lng"].between(-48.3, -47.3)]
    return df, df_geo_valid


DATA_PATH = "dados_venda.csv"  # ajuste o caminho se necessário
df_raw, df_geo_raw = load_data(DATA_PATH)

# ──────────────────────────────────────────────────────────────
# SIDEBAR – FILTROS GLOBAIS
# ──────────────────────────────────────────────────────────────
st.sidebar.title("🔍 Filtros")

tipo_opts = ["Todos"] + sorted(df_raw["tipo_imovel"].cat.categories.tolist())
tipo_sel = st.sidebar.selectbox("Tipo de imóvel", tipo_opts)

ra_opts = ["Todas"] + sorted(df_raw["ra"].cat.categories.tolist())
ra_sel = st.sidebar.selectbox("Região Administrativa (RA)", ra_opts)

preco_min = int(df_raw["preco"].min())
preco_max = int(df_raw["preco"].max())
preco_range = st.sidebar.slider(
    "Faixa de preço (R$)",
    preco_min,
    preco_max,
    (preco_min, min(5_000_000, preco_max)),
    step=50_000,
    format="R$ %d",
)

quartos_opts = sorted(df_raw["quartos"].unique().tolist())
quartos_sel = st.sidebar.multiselect(
    "Nº de quartos", quartos_opts, default=quartos_opts
)

# Aplica filtros
df = df_raw.copy()
if tipo_sel != "Todos":
    df = df[df["tipo_imovel"] == tipo_sel]
if ra_sel != "Todas":
    df = df[df["ra"] == ra_sel]
df = df[df["preco"].between(*preco_range)]
if quartos_sel:
    df = df[df["quartos"].isin(quartos_sel)]

df_geo = df[df["lat"].between(-16.1, -15.4) & df["lng"].between(-48.3, -47.3)]

st.sidebar.markdown(f"**{len(df):,}** imóveis selecionados de **{len(df_raw):,}**")

# ──────────────────────────────────────────────────────────────
# CABEÇALHO
# ──────────────────────────────────────────────────────────────
st.title("🏡 Dashboard · Venda de Imóveis no Distrito Federal")
st.caption(
    "Análise exploratória completa — dados, tipos de variáveis e estatísticas descritivas"
)
st.divider()

# ══════════════════════════════════════════════════════════════
# ABAS
# ══════════════════════════════════════════════════════════════
tab_dados, tab_tipos, tab_descr = st.tabs(
    ["📋 Dados", "🏷️ Tipos de Variáveis", "📊 Análise Descritiva"]
)

# ══════════════════════════════════════════════════════════════
# ABA 1 – DADOS BRUTOS
# ══════════════════════════════════════════════════════════════
with tab_dados:
    st.subheader("Amostra dos dados filtrados")

    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric("Total de imóveis", f"{len(df):,}")
    k2.metric("Preço médio", f"R$ {df['preco'].mean() / 1e6:.2f}M")
    k3.metric("Preço mediano", f"R$ {df['preco'].median() / 1e6:.2f}M")
    k4.metric("Área média", f"{df['area'].mean():.0f} m²")
    k5.metric("Preço médio por m²", f"R$ {df['preco_m2'].mean():,.0f}")

    st.dataframe(
        df.sort_values("preco", ascending=False).reset_index(drop=True),
        use_container_width=True,
        height=430,
    )

    st.subheader("Resumo estatístico — variáveis numéricas")
    num_cols = ["preco", "area", "condominio", "quartos", "suites", "vagas", "preco_m2"]
    st.dataframe(
        df[num_cols].describe().T.style.format("{:.2f}"),
        use_container_width=True,
    )

# ══════════════════════════════════════════════════════════════
# ABA 2 – TIPOS DE VARIÁVEIS
# ══════════════════════════════════════════════════════════════
with tab_tipos:
    st.subheader("Inventário de variáveis")

    dtype_map = {
        "preco": ("Numérica Contínua", "R$ — preço de venda do imóvel"),
        "area": ("Numérica Contínua", "m² — área útil do imóvel"),
        "condominio": ("Numérica Contínua", "R$ — taxa de condomínio mensal"),
        "preco_m2": (
            "Numérica Contínua",
            "R$/m² — preço por metro quadrado (derivada)",
        ),
        "quartos": ("Numérica Discreta", "Quantidade de quartos"),
        "suites": ("Numérica Discreta", "Quantidade de suítes"),
        "vagas": ("Numérica Discreta", "Vagas de garagem"),
        "cidade": ("Categórica Nominal", "Bairro/cidade no DF"),
        "sub_regiao": ("Categórica Nominal", "Sub-região dentro da RA"),
        "ra": ("Categórica Nominal", "Região Administrativa"),
        "corretora": ("Categórica Nominal", "Imobiliária responsável"),
        "creci": ("Categórica Nominal", "Registro CRECI da corretora"),
        "faixa_preco": ("Categórica Ordinal", "Faixa de preço em milhões (derivada)"),
        "tipo_imovel": ("Categórica Nominal", "Casa ou Apartamento"),
        "lat": ("Geoespacial", "Latitude — coordenada geográfica"),
        "lng": ("Geoespacial", "Longitude — coordenada geográfica"),
    }

    meta_df = pd.DataFrame(
        [
            (
                col,
                info[0],
                info[1],
                str(df_raw.get(col, df[col]).dtype),
                df.get(col, df[col]).nunique() if col in df.columns else "—",
                df_raw[col].isnull().sum() if col in df_raw.columns else 0,
            )
            for col, info in dtype_map.items()
            if col in df.columns or col in df_raw.columns
        ],
        columns=[
            "Variável",
            "Tipo Estatístico",
            "Descrição",
            "dtype Python",
            "Únicos/Categorias",
            "Nulos",
        ],
    )
    st.dataframe(meta_df, use_container_width=True, hide_index=True)

    tipo_counts = meta_df["Tipo Estatístico"].value_counts().reset_index()
    tipo_counts.columns = ["Tipo", "Qtd"]
    fig_pie = px.pie(
        tipo_counts,
        values="Qtd",
        names="Tipo",
        title="Proporção de tipos de variáveis",
        color_discrete_sequence=PALETTE,
        hole=0.4,
    )
    st.plotly_chart(fig_pie, use_container_width=True)

# ══════════════════════════════════════════════════════════════
# ABA 3 – ANÁLISE DESCRITIVA
# ══════════════════════════════════════════════════════════════
with tab_descr:
    # ── 3.1 VARIÁVEIS NUMÉRICAS CONTÍNUAS ──────────────────────
    st.subheader("3.1 · Variáveis Numéricas Contínuas")

    col_a, col_b = st.columns(2)

    with col_a:
        fig_preco = px.histogram(
            df,
            x="preco",
            nbins=50,
            title="Distribuição do Preço de Venda",
            labels={"preco": "Preço (R$)"},
            color_discrete_sequence=[ACCENT],
            marginal="box",
            opacity=0.85,
        )
        fig_preco.update_layout(bargap=0.04)
        st.plotly_chart(fig_preco, use_container_width=True)

    with col_b:
        fig_m2 = px.histogram(
            df,
            x="preco_m2",
            nbins=50,
            title="Distribuição do Preço por m²",
            labels={"preco_m2": "R$/m²"},
            color_discrete_sequence=["#E07B39"],
            marginal="box",
            opacity=0.85,
        )
        fig_m2.update_layout(bargap=0.04)
        st.plotly_chart(fig_m2, use_container_width=True)

    col_c, col_d = st.columns(2)

    with col_c:
        fig_area = px.histogram(
            df,
            x="area",
            nbins=45,
            title="Distribuição da Área (m²)",
            labels={"area": "Área (m²)"},
            color_discrete_sequence=["#6A4C9C"],
            marginal="box",
            opacity=0.85,
        )
        st.plotly_chart(fig_area, use_container_width=True)

    with col_d:
        fig_cond = px.histogram(
            df,
            x="condominio",
            nbins=40,
            title="Distribuição do Condomínio (R$)",
            labels={"condominio": "Condomínio (R$)"},
            color_discrete_sequence=["#2A9D8F"],
            marginal="box",
            opacity=0.85,
        )
        st.plotly_chart(fig_cond, use_container_width=True)

    # Scatter — Área vs Preço por tipo
    fig_scatter = px.scatter(
        df,
        x="area",
        y="preco",
        color="tipo_imovel",
        title="Área × Preço de Venda por Tipo de Imóvel",
        labels={"area": "Área (m²)", "preco": "Preço (R$)"},
        trendline="ols",
        opacity=0.45,
        color_discrete_sequence=PALETTE,
        hover_data=["ra", "quartos", "preco_m2"],
    )
    st.plotly_chart(fig_scatter, use_container_width=True)

    # Box — Preço por tipo
    fig_box_tipo = px.box(
        df,
        x="tipo_imovel",
        y="preco",
        color="tipo_imovel",
        title="Distribuição de Preços por Tipo de Imóvel",
        labels={"tipo_imovel": "Tipo", "preco": "Preço (R$)"},
        points="outliers",
        color_discrete_sequence=PALETTE,
    )
    st.plotly_chart(fig_box_tipo, use_container_width=True)

    # ── 3.2 FAIXA DE PREÇO (ordinal derivada) ──────────────────
    st.divider()
    st.subheader("3.2 · Faixas de Preço")

    col_fa, col_fb = st.columns(2)

    with col_fa:
        faixa_dist = (
            df["faixa_preco"]
            .value_counts()
            .reindex(["< 500k", "500k–1M", "1M–1,5M", "1,5M–2M", "2M–3M", "> 3M"])
            .fillna(0)
            .reset_index()
        )
        faixa_dist.columns = ["faixa_preco", "count"]
        fig_faixa = px.bar(
            faixa_dist,
            x="faixa_preco",
            y="count",
            title="Volume de Imóveis por Faixa de Preço",
            labels={"faixa_preco": "Faixa", "count": "Imóveis"},
            color="faixa_preco",
            color_discrete_sequence=px.colors.sequential.Greens[1:],
            text_auto=True,
        )
        fig_faixa.update_layout(showlegend=False, bargap=0.15)
        st.plotly_chart(fig_faixa, use_container_width=True)

    with col_fb:
        faixa_tipo = (
            df.groupby(["faixa_preco", "tipo_imovel"], observed=True)
            .size()
            .reset_index(name="count")
        )
        fig_faixa_tipo = px.bar(
            faixa_tipo,
            x="faixa_preco",
            y="count",
            color="tipo_imovel",
            barmode="group",
            title="Faixa de Preço por Tipo de Imóvel",
            labels={"faixa_preco": "Faixa", "count": "Imóveis", "tipo_imovel": "Tipo"},
            color_discrete_sequence=PALETTE,
            text_auto=True,
            category_orders={
                "faixa_preco": [
                    "< 500k",
                    "500k–1M",
                    "1M–1,5M",
                    "1,5M–2M",
                    "2M–3M",
                    "> 3M",
                ]
            },
        )
        fig_faixa_tipo.update_layout(bargap=0.1)
        st.plotly_chart(fig_faixa_tipo, use_container_width=True)

    # ── 3.3 VARIÁVEIS NUMÉRICAS DISCRETAS ──────────────────────
    st.divider()
    st.subheader("3.3 · Variáveis Numéricas Discretas")

    col_e, col_f, col_g = st.columns(3)
    for col_widget, var, label, color in [
        (col_e, "quartos", "Quartos", "#1A7A4A"),
        (col_f, "suites", "Suítes", "#E07B39"),
        (col_g, "vagas", "Vagas", "#6A4C9C"),
    ]:
        s = df[var].copy()
        if var == "vagas":
            # Converte tudo para string com rótulo "10+" para vagas >= 10
            s = s.clip(upper=10).astype(int).astype(str)
            s = s.replace("10", "10+")
            order = [str(i) for i in range(1, 10)] + ["10+"]
            counts = s.value_counts().reindex(order).dropna().reset_index()
        else:
            counts = s.value_counts().sort_index().reset_index()
        counts.columns = [var, "count"]
        fig_bar = px.bar(
            counts,
            x=var,
            y="count",
            title=f"Frequência — {label}",
            labels={var: label, "count": "Imóveis"},
            color_discrete_sequence=[color],
            text_auto=True,
        )
        fig_bar.update_layout(bargap=0.2)
        col_widget.plotly_chart(fig_bar, use_container_width=True)

    # Box preço × quartos
    df_qrt = df[df["quartos"] <= 8]
    fig_box_q = px.box(
        df_qrt,
        x="quartos",
        y="preco",
        color="quartos",
        title="Preço de Venda por Número de Quartos",
        labels={"quartos": "Quartos", "preco": "Preço (R$)"},
        points="outliers",
        color_discrete_sequence=PALETTE,
    )
    fig_box_q.update_layout(showlegend=False)
    st.plotly_chart(fig_box_q, use_container_width=True)

    # Box preço/m² × quartos
    fig_box_m2q = px.box(
        df_qrt,
        x="quartos",
        y="preco_m2",
        color="quartos",
        title="Preço por m² segundo Número de Quartos",
        labels={"quartos": "Quartos", "preco_m2": "R$/m²"},
        points="outliers",
        color_discrete_sequence=PALETTE,
    )
    fig_box_m2q.update_layout(showlegend=False)
    st.plotly_chart(fig_box_m2q, use_container_width=True)

    # ── 3.4 VARIÁVEIS CATEGÓRICAS ───────────────────────────────
    st.divider()
    st.subheader("3.4 · Variáveis Categóricas")

    col_h, col_i = st.columns(2)

    with col_h:
        tipo_dist = df["tipo_imovel"].value_counts().reset_index()
        tipo_dist.columns = ["tipo_imovel", "count"]
        fig_tipo = px.pie(
            tipo_dist,
            values="count",
            names="tipo_imovel",
            title="Composição por Tipo de Imóvel",
            color_discrete_sequence=PALETTE,
            hole=0.45,
        )
        st.plotly_chart(fig_tipo, use_container_width=True)

    with col_i:
        ra_dist = df["ra"].value_counts().reset_index()
        ra_dist.columns = ["ra", "count"]
        fig_ra = px.bar(
            ra_dist,
            x="count",
            y="ra",
            orientation="h",
            title="Imóveis à Venda por Região Administrativa",
            labels={"ra": "RA", "count": "Imóveis"},
            color="count",
            color_continuous_scale="Greens",
            text_auto=True,
        )
        fig_ra.update_layout(
            yaxis=dict(autorange="reversed"), coloraxis_showscale=False
        )
        st.plotly_chart(fig_ra, use_container_width=True)

    # Top 15 cidades
    cidade_dist = df["cidade"].value_counts().head(15).reset_index()
    cidade_dist.columns = ["cidade", "count"]
    fig_cidade = px.bar(
        cidade_dist,
        x="count",
        y="cidade",
        orientation="h",
        title="Top 15 Bairros/Cidades com mais Imóveis à Venda",
        labels={"cidade": "Bairro", "count": "Imóveis"},
        color="count",
        color_continuous_scale="Teal",
        text_auto=True,
    )
    fig_cidade.update_layout(
        yaxis=dict(autorange="reversed"), coloraxis_showscale=False
    )
    st.plotly_chart(fig_cidade, use_container_width=True)

    col_j, col_k = st.columns(2)

    # Preço médio por RA
    with col_j:
        preco_ra = (
            df.groupby("ra", observed=True)["preco"]
            .mean()
            .sort_values(ascending=False)
            .reset_index()
        )
        preco_ra.columns = ["ra", "preco_medio"]
        fig_pra = px.bar(
            preco_ra,
            x="ra",
            y="preco_medio",
            title="Preço Médio de Venda por RA",
            labels={"ra": "RA", "preco_medio": "Preço Médio (R$)"},
            color="preco_medio",
            color_continuous_scale="RdYlGn",
            text_auto=".2s",
        )
        fig_pra.update_layout(coloraxis_showscale=False, xaxis_tickangle=-30)
        st.plotly_chart(fig_pra, use_container_width=True)

    # Preço médio por m² por RA
    with col_k:
        m2_ra = (
            df.groupby("ra", observed=True)["preco_m2"]
            .mean()
            .sort_values(ascending=False)
            .reset_index()
        )
        m2_ra.columns = ["ra", "preco_m2_medio"]
        fig_m2ra = px.bar(
            m2_ra,
            x="ra",
            y="preco_m2_medio",
            title="Preço Médio por m² por RA",
            labels={"ra": "RA", "preco_m2_medio": "R$/m² médio"},
            color="preco_m2_medio",
            color_continuous_scale="Purples",
            text_auto=".0f",
        )
        fig_m2ra.update_layout(coloraxis_showscale=False, xaxis_tickangle=-30)
        st.plotly_chart(fig_m2ra, use_container_width=True)

    # Top 10 corretoras
    corr_dist = df["corretora"].value_counts().head(10).reset_index()
    corr_dist.columns = ["corretora", "count"]
    fig_corr = px.bar(
        corr_dist,
        x="count",
        y="corretora",
        orientation="h",
        title="Top 10 Corretoras por Número de Anúncios",
        labels={"corretora": "Corretora", "count": "Anúncios"},
        color="count",
        color_continuous_scale="Mint",
        text_auto=True,
    )
    fig_corr.update_layout(yaxis=dict(autorange="reversed"), coloraxis_showscale=False)
    st.plotly_chart(fig_corr, use_container_width=True)

    # ── 3.5 CORRELAÇÕES ─────────────────────────────────────────
    st.divider()
    st.subheader("3.5 · Matriz de Correlação (variáveis numéricas)")

    num_vars = ["preco", "preco_m2", "area", "condominio", "quartos", "suites", "vagas"]
    corr_matrix = df[num_vars].corr()
    fig_heat = px.imshow(
        corr_matrix,
        text_auto=".2f",
        color_continuous_scale="RdBu_r",
        zmin=-1,
        zmax=1,
        title="Correlação de Pearson entre variáveis numéricas",
        aspect="auto",
    )
    st.plotly_chart(fig_heat, use_container_width=True)

    # ── 3.6 GEOESPACIAL ─────────────────────────────────────────
    st.divider()
    st.subheader("3.6 · Distribuição Geoespacial")

    st.caption(f"{len(df_geo):,} imóveis com coordenadas válidas para o DF")

    if len(df_geo) > 0:
        fig_map = px.scatter_mapbox(
            df_geo,
            lat="lat",
            lon="lng",
            color="preco_m2",
            size="area",
            hover_name="cidade",
            hover_data={
                "preco": True,
                "preco_m2": True,
                "area": True,
                "quartos": True,
                "tipo_imovel": True,
                "ra": True,
            },
            color_continuous_scale="RdYlGn_r",
            size_max=18,
            zoom=10,
            center={"lat": -15.82, "lon": -47.97},
            mapbox_style="carto-positron",
            title="Mapa de Imóveis — cor = R$/m², tamanho = Área",
            labels={"preco_m2": "R$/m²", "area": "Área (m²)"},
        )
        fig_map.update_layout(height=560)
        st.plotly_chart(fig_map, use_container_width=True)
    else:
        st.info(
            "Nenhum imóvel com coordenadas válidas para o DF nos filtros selecionados."
        )

    # ── 3.7 ANÁLISE BIVARIADA EXTRA ─────────────────────────────
    st.divider()
    st.subheader("3.7 · Comparativos Adicionais")

    col_l, col_m = st.columns(2)

    # Violin — preço/m² por tipo × top RA
    with col_l:
        top_ra = df["ra"].value_counts().head(5).index.tolist()
        df_vl = df[df["ra"].isin(top_ra)]
        fig_violin = px.violin(
            df_vl,
            x="ra",
            y="preco_m2",
            color="tipo_imovel",
            title="Preço/m² — Top 5 RAs por Tipo",
            labels={"ra": "RA", "preco_m2": "R$/m²"},
            box=True,
            points=False,
            color_discrete_sequence=PALETTE,
        )
        fig_violin.update_layout(xaxis_tickangle=-20)
        st.plotly_chart(fig_violin, use_container_width=True)

    # Sunburst — RA → tipo → faixa preço
    with col_m:
        fig_sun = px.sunburst(
            df,
            path=["ra", "tipo_imovel", "faixa_preco"],
            values="preco",
            title="Hierarquia: RA → Tipo → Faixa (soma de preço)",
            color_discrete_sequence=PALETTE,
        )
        st.plotly_chart(fig_sun, use_container_width=True)

    # Treemap — RA → cidade × preço médio/m²
    preco_cidade = (
        df.groupby(["ra", "cidade"], observed=True)["preco_m2"].mean().reset_index()
    )
    preco_cidade.columns = ["ra", "cidade", "preco_m2_medio"]
    fig_tree = px.treemap(
        preco_cidade,
        path=["ra", "cidade"],
        values="preco_m2_medio",
        color="preco_m2_medio",
        color_continuous_scale="RdYlGn_r",
        title="Preço Médio por m² — RA → Cidade (Treemap)",
    )
    st.plotly_chart(fig_tree, use_container_width=True)

    # Strip chart — preço por nº de suítes (top 5)
    df_strip = df[df["suites"].isin([1, 2, 3, 4, 5])]
    fig_strip = px.strip(
        df_strip,
        x="suites",
        y="preco",
        color="tipo_imovel",
        title="Distribuição de Preços por Número de Suítes",
        labels={"suites": "Suítes", "preco": "Preço (R$)"},
        color_discrete_sequence=PALETTE,
        stripmode="overlay",
    )
    st.plotly_chart(fig_strip, use_container_width=True)

# ──────────────────────────────────────────────────────────────
# RODAPÉ
# ──────────────────────────────────────────────────────────────
st.divider()
st.caption("Dashboard · Venda de Imóveis no DF · Desenvolvido com Streamlit + Plotly")
