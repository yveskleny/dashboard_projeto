"""
Dashboard de Aluguel de Imóveis no Distrito Federal
====================================================
Requisitos:
    pip install streamlit pandas plotly

Execução:
    streamlit run dashboard_aluguel_df.py
"""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

# ──────────────────────────────────────────────────────────────
# CONFIGURAÇÃO DA PÁGINA
# ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Aluguel de Imóveis – DF",
    page_icon="🏠",
    layout="wide",
    initial_sidebar_state="expanded",
)

PALETTE = px.colors.qualitative.Bold
ACCENT = "#1E6FD9"

st.markdown(
    """
<style>
    .block-container { padding-top: 1.5rem; }
    .metric-label  { font-size: 0.85rem; color: #666; }
    h1 { color: #1E3A5F; }
    h2, h3 { color: #1E6FD9; }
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
    # Remove coluna de índice duplicada, se houver
    if "Unnamed: 0" in df.columns:
        df = df.drop(columns=["Unnamed: 0"])
    # Tipagem explícita
    cat_cols = ["cidade", "sub_regiao", "ra", "corretora", "creci", "tipo_imovel"]
    for c in cat_cols:
        df[c] = df[c].astype("category")
    int_cols = ["quartos"]
    for c in int_cols:
        df[c] = df[c].astype(int)
    return df


DATA_PATH = "dados_aluguel.csv"  # ajuste o caminho se necessário
df_raw = load_data(DATA_PATH)

# ──────────────────────────────────────────────────────────────
# SIDEBAR – FILTROS GLOBAIS
# ──────────────────────────────────────────────────────────────
st.sidebar.title("🔍 Filtros")

tipo_opts = ["Todos"] + sorted(df_raw["tipo_imovel"].cat.categories.tolist())
tipo_sel = st.sidebar.selectbox("Tipo de imóvel", tipo_opts)

ra_opts = ["Todas"] + sorted(df_raw["ra"].cat.categories.tolist())
ra_sel = st.sidebar.selectbox("Região Administrativa (RA)", ra_opts)

preco_min, preco_max = int(df_raw["preco"].min()), int(df_raw["preco"].max())
preco_range = st.sidebar.slider(
    "Faixa de preço (R$)", preco_min, preco_max, (preco_min, preco_max), step=500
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

st.sidebar.markdown(f"**{len(df):,}** imóveis selecionados de **{len(df_raw):,}**")

# ──────────────────────────────────────────────────────────────
# CABEÇALHO
# ──────────────────────────────────────────────────────────────
st.title("🏠 Dashboard · Aluguel de Imóveis no Distrito Federal")
st.caption(
    "Análise exploratória completa — dados, tipos de variáveis e estatísticas descritivas"
)
st.divider()

# ══════════════════════════════════════════════════════════════
# ABA 1 · DADOS BRUTOS
# ABA 2 · TIPOS DE VARIÁVEIS
# ABA 3 · ANÁLISE DESCRITIVA
# ══════════════════════════════════════════════════════════════
tab_dados, tab_tipos, tab_descr = st.tabs(
    ["📋 Dados", "🏷️ Tipos de Variáveis", "📊 Análise Descritiva"]
)

# ══════════════════════════════════════════════════════════════
# ABA 1 – DADOS BRUTOS
# ══════════════════════════════════════════════════════════════
with tab_dados:
    st.subheader("Amostra dos dados filtrados")

    # KPIs rápidos
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Total de imóveis", f"{len(df):,}")
    k2.metric("Preço médio", f"R$ {df['preco'].mean():,.0f}")
    k3.metric("Área média", f"{df['area'].mean():.0f} m²")
    k4.metric("Condomínio médio", f"R$ {df['condominio'].mean():,.0f}")

    st.dataframe(
        df.sort_values("preco", ascending=False).reset_index(drop=True),
        use_container_width=True,
        height=450,
    )

    st.subheader("Resumo estatístico numérico")
    num_cols = ["preco", "area", "condominio", "quartos", "suites", "vagas"]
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
        "preco": ("Numérica Contínua", "R$ — valor do aluguel mensal"),
        "area": ("Numérica Contínua", "m² — área útil do imóvel"),
        "condominio": ("Numérica Contínua", "R$ — taxa de condomínio mensal"),
        "quartos": ("Numérica Discreta", "Quantidade de quartos"),
        "suites": ("Numérica Discreta", "Quantidade de suítes"),
        "vagas": ("Numérica Discreta", "Vagas de garagem"),
        "cidade": ("Categórica Nominal", "Bairro/cidade no DF"),
        "sub_regiao": ("Categórica Nominal", "Sub-região dentro da RA"),
        "ra": ("Categórica Nominal", "Região Administrativa"),
        "corretora": ("Categórica Nominal", "Imobiliária responsável"),
        "creci": ("Categórica Nominal", "Registro CRECI da corretora"),
        "lat": ("Geoespacial", "Latitude — coordenada geográfica"),
        "lng": ("Geoespacial", "Longitude — coordenada geográfica"),
        "tipo_imovel": ("Categórica Nominal", "Casa ou Apartamento"),
    }

    meta_df = pd.DataFrame(
        [
            (
                col,
                info[0],
                info[1],
                str(df_raw[col].dtype),
                df_raw[col].nunique(),
                df_raw[col].isnull().sum(),
            )
            for col, info in dtype_map.items()
        ],
        columns=[
            "Variável",
            "Tipo Estatístico",
            "Descrição",
            "dtype Python",
            "Categorias/Únicos",
            "Nulos",
        ],
    )
    st.dataframe(meta_df, use_container_width=True, hide_index=True)

    # Gráfico pizza — proporção de tipos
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
    fig_pie.update_layout(legend_title="Tipo")
    st.plotly_chart(fig_pie, use_container_width=True)

# ══════════════════════════════════════════════════════════════
# ABA 3 – ANÁLISE DESCRITIVA
# ══════════════════════════════════════════════════════════════
with tab_descr:
    # ── 3.1 VARIÁVEIS NUMÉRICAS CONTÍNUAS ──────────────────────
    st.subheader("3.1 · Variáveis Numéricas Contínuas")

    col_a, col_b = st.columns(2)

    # Histograma + KDE — Preço
    with col_a:
        fig_preco = px.histogram(
            df,
            x="preco",
            nbins=40,
            title="Distribuição do Preço de Aluguel",
            labels={"preco": "Preço (R$)"},
            color_discrete_sequence=[ACCENT],
            marginal="box",
            opacity=0.85,
        )
        fig_preco.update_layout(bargap=0.05)
        st.plotly_chart(fig_preco, use_container_width=True)

    # Histograma + KDE — Área
    with col_b:
        fig_area = px.histogram(
            df,
            x="area",
            nbins=40,
            title="Distribuição da Área (m²)",
            labels={"area": "Área (m²)"},
            color_discrete_sequence=["#E07B39"],
            marginal="box",
            opacity=0.85,
        )
        fig_area.update_layout(bargap=0.05)
        st.plotly_chart(fig_area, use_container_width=True)

    col_c, col_d = st.columns(2)

    # Histograma — Condomínio
    with col_c:
        fig_cond = px.histogram(
            df,
            x="condominio",
            nbins=35,
            title="Distribuição do Condomínio (R$)",
            labels={"condominio": "Condomínio (R$)"},
            color_discrete_sequence=["#6A4C9C"],
            marginal="box",
            opacity=0.85,
        )
        st.plotly_chart(fig_cond, use_container_width=True)

    # Scatter — Área vs Preço
    with col_d:
        fig_scatter = px.scatter(
            df,
            x="area",
            y="preco",
            color="tipo_imovel",
            title="Área × Preço por Tipo de Imóvel",
            labels={"area": "Área (m²)", "preco": "Preço (R$)"},
            trendline="ols",
            opacity=0.6,
            color_discrete_sequence=PALETTE,
        )
        st.plotly_chart(fig_scatter, use_container_width=True)

    # Box plots — Preço por tipo de imóvel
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

    # ── 3.2 VARIÁVEIS NUMÉRICAS DISCRETAS ──────────────────────
    st.divider()
    st.subheader("3.2 · Variáveis Numéricas Discretas")

    col_e, col_f, col_g = st.columns(3)

    for col_widget, var, label, color in [
        (col_e, "quartos", "Quartos", "#1E6FD9"),
        (col_f, "suites", "Suítes", "#E07B39"),
        (col_g, "vagas", "Vagas", "#2A9D8F"),
    ]:
        counts = df[var].value_counts().sort_index().reset_index()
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

    # Box plots — Preço por nº de quartos
    fig_box_quartos = px.box(
        df,
        x="quartos",
        y="preco",
        color="quartos",
        title="Preço por Número de Quartos",
        labels={"quartos": "Quartos", "preco": "Preço (R$)"},
        points="outliers",
        color_discrete_sequence=PALETTE,
    )
    fig_box_quartos.update_layout(showlegend=False)
    st.plotly_chart(fig_box_quartos, use_container_width=True)

    # ── 3.3 VARIÁVEIS CATEGÓRICAS ───────────────────────────────
    st.divider()
    st.subheader("3.3 · Variáveis Categóricas")

    # Tipo de imóvel — pizza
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

    # RA — barras horizontais
    with col_i:
        ra_dist = df["ra"].value_counts().reset_index()
        ra_dist.columns = ["ra", "count"]
        fig_ra = px.bar(
            ra_dist,
            x="count",
            y="ra",
            orientation="h",
            title="Imóveis por Região Administrativa",
            labels={"ra": "RA", "count": "Imóveis"},
            color="count",
            color_continuous_scale="Blues",
            text_auto=True,
        )
        fig_ra.update_layout(
            yaxis=dict(autorange="reversed"), coloraxis_showscale=False
        )
        st.plotly_chart(fig_ra, use_container_width=True)

    # Cidade — top 15 (barras horizontais)
    cidade_dist = df["cidade"].value_counts().head(15).reset_index()
    cidade_dist.columns = ["cidade", "count"]
    fig_cidade = px.bar(
        cidade_dist,
        x="count",
        y="cidade",
        orientation="h",
        title="Top 15 Cidades/Bairros com mais Imóveis",
        labels={"cidade": "Cidade/Bairro", "count": "Imóveis"},
        color="count",
        color_continuous_scale="Teal",
        text_auto=True,
    )
    fig_cidade.update_layout(
        yaxis=dict(autorange="reversed"), coloraxis_showscale=False
    )
    st.plotly_chart(fig_cidade, use_container_width=True)

    # Preço médio por RA — barras
    preco_ra = (
        df.groupby("ra", observed=True)["preco"]
        .mean()
        .sort_values(ascending=False)
        .reset_index()
    )
    preco_ra.columns = ["ra", "preco_medio"]
    fig_preco_ra = px.bar(
        preco_ra,
        x="ra",
        y="preco_medio",
        title="Preço Médio de Aluguel por RA",
        labels={"ra": "Região Administrativa", "preco_medio": "Preço Médio (R$)"},
        color="preco_medio",
        color_continuous_scale="RdBu",
        text_auto=".0f",
    )
    fig_preco_ra.update_layout(coloraxis_showscale=False, xaxis_tickangle=-30)
    st.plotly_chart(fig_preco_ra, use_container_width=True)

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
        color_continuous_scale="Purples",
        text_auto=True,
    )
    fig_corr.update_layout(yaxis=dict(autorange="reversed"), coloraxis_showscale=False)
    st.plotly_chart(fig_corr, use_container_width=True)

    # ── 3.4 CORRELAÇÕES ─────────────────────────────────────────
    st.divider()
    st.subheader("3.4 · Matriz de Correlação (variáveis numéricas)")

    num_vars = ["preco", "area", "condominio", "quartos", "suites", "vagas"]
    corr_matrix = df[num_vars].corr()
    fig_corr_heat = px.imshow(
        corr_matrix,
        text_auto=".2f",
        color_continuous_scale="RdBu_r",
        zmin=-1,
        zmax=1,
        title="Correlação de Pearson entre variáveis numéricas",
        aspect="auto",
    )
    st.plotly_chart(fig_corr_heat, use_container_width=True)

    # ── 3.5 VARIÁVEIS GEOESPACIAIS ──────────────────────────────
    st.divider()
    st.subheader("3.5 · Distribuição Geoespacial")

    # Filtra coordenadas realistas para o DF
    df_geo = df[
        df["lat"].between(-16.1, -15.4) & df["lng"].between(-48.3, -47.3)
    ].copy()

    st.caption(f"{len(df_geo):,} imóveis com coordenadas válidas para o DF")

    if len(df_geo) > 0:
        fig_map = px.scatter_mapbox(
            df_geo,
            lat="lat",
            lon="lng",
            color="preco",
            size="area",
            hover_name="cidade",
            hover_data={
                "preco": True,
                "area": True,
                "quartos": True,
                "tipo_imovel": True,
                "ra": True,
            },
            color_continuous_scale="Viridis",
            size_max=18,
            zoom=10,
            center={"lat": -15.78, "lon": -47.93},
            mapbox_style="carto-positron",
            title="Mapa de Imóveis — cor = Preço, tamanho = Área",
            labels={"preco": "Preço (R$)", "area": "Área (m²)"},
        )
        fig_map.update_layout(height=560)
        st.plotly_chart(fig_map, use_container_width=True)
    else:
        st.info(
            "Nenhum imóvel com coordenadas válidas para o DF nos filtros selecionados."
        )

    # ── 3.6 ANÁLISE BIVARIADA EXTRA ─────────────────────────────
    st.divider()
    st.subheader("3.6 · Comparativos Adicionais")

    col_j, col_k = st.columns(2)

    # Violin — Preço por tipo × RA
    with col_j:
        top_ra = df["ra"].value_counts().head(5).index.tolist()
        df_violin = df[df["ra"].isin(top_ra)]
        fig_violin = px.violin(
            df_violin,
            x="ra",
            y="preco",
            color="tipo_imovel",
            title="Distribuição de Preço — Top 5 RAs por tipo",
            labels={"ra": "RA", "preco": "Preço (R$)"},
            box=True,
            points=False,
            color_discrete_sequence=PALETTE,
        )
        fig_violin.update_layout(xaxis_tickangle=-20)
        st.plotly_chart(fig_violin, use_container_width=True)

    # Sunburst — RA → Tipo → Quartos
    with col_k:
        df_sun = df.copy()
        df_sun["quartos_label"] = df_sun["quartos"].astype(str) + " qtos"
        fig_sun = px.sunburst(
            df_sun,
            path=["ra", "tipo_imovel", "quartos_label"],
            values="preco",
            title="Hierarquia: RA → Tipo → Quartos (por soma de preço)",
            color_discrete_sequence=PALETTE,
        )
        st.plotly_chart(fig_sun, use_container_width=True)

    # Treemap — Cidade × Preço médio
    preco_cidade = (
        df.groupby(["ra", "cidade"], observed=True)["preco"].mean().reset_index()
    )
    preco_cidade.columns = ["ra", "cidade", "preco_medio"]
    fig_tree = px.treemap(
        preco_cidade,
        path=["ra", "cidade"],
        values="preco_medio",
        color="preco_medio",
        color_continuous_scale="Blues",
        title="Preço Médio por RA e Cidade (Treemap)",
    )
    st.plotly_chart(fig_tree, use_container_width=True)

# ──────────────────────────────────────────────────────────────
# RODAPÉ
# ──────────────────────────────────────────────────────────────
st.divider()
st.caption("Dashboard · Aluguel de Imóveis no DF · Desenvolvido com Streamlit + Plotly")
