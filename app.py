"""Painel da frota de veículos: Belo Horizonte, Betim e Contagem (dez/2025).

Fonte dos dados: Base dos Dados (https://basedosdados.org/).
Execute com: streamlit run app.py
"""

# =============================================================================
# BLOCO 1 - IMPORTAR AS FERRAMENTAS
# st monta a página; pd lê/manipula tabelas; px cria os gráficos.
# Path monta o caminho do arquivo no Windows e no Linux.
# =============================================================================
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="Frota de veículos - BH, Betim e Contagem", layout="wide")
st.title("Frota de veículos: Belo Horizonte, Betim e Contagem")
st.caption("Bernardo Iannini - dezembro de 2025")

# =============================================================================
# BLOCO 2 - VALORES REUTILIZADOS
# Os nomes das cidades precisam ser EXATAMENTE iguais aos do CSV.
# =============================================================================
PASTA = Path(__file__).resolve().parent
ARQUIVO = PASTA / "numero_veiculos.csv"
CIDADES = ["Belo Horizonte", "Betim", "Contagem"]
ANO = 2025
MES = 12
CORES = {"Belo Horizonte": "#FF6B6B", "Betim": "#00F5D4", "Contagem": "#FFD166"}

# =============================================================================
# BLOCO 3 - CARREGAR O CSV COM PANDAS (PASSO 1, item 1)
# =============================================================================
try:
    df = pd.read_csv(ARQUIVO, encoding="utf-8")
    obrigatorias = ["ano", "mes", "id_municipio_nome", "tipo_veiculo", "quantidade"]
    faltando = [c for c in obrigatorias if c not in df.columns]
    if faltando:
        st.error(f"Colunas ausentes no arquivo: {faltando}")
        st.stop()
    for coluna in ["ano", "mes", "quantidade"]:
        df[coluna] = pd.to_numeric(df[coluna], errors="raise")
except (OSError, ValueError) as erro:
    st.error(f"Não foi possível carregar os dados: {erro}")
    st.stop()

# =============================================================================
# BLOCO 4 - TRATAR OS DADOS (PASSO 1, itens 2 a 5)
# 2. isin(CIDADES) mantém só BH, Betim e Contagem.
# 3. ano == 2025 e mes == 12: a quantidade é ESTOQUE da frota no mês,
#    então somar os 12 meses contaria o mesmo veículo várias vezes.
# 4. Mantemos id_municipio_nome, tipo_veiculo e quantidade.
#    groupby garante UMA linha por cidade e tipo de veículo.
# 5. Tudo é feito em memória; nenhum arquivo novo de dados é criado.
# Tipos com quantidade zero são removidos para a pizza ficar legível.
# =============================================================================
df_filtrado = df[
    (df["id_municipio_nome"].isin(CIDADES))
    & (df["ano"] == ANO)
    & (df["mes"] == MES)
].copy()

df_frota = (
    df_filtrado.groupby(["id_municipio_nome", "tipo_veiculo"], as_index=False)["quantidade"]
    .sum()
)
df_frota = df_frota[df_frota["quantidade"] > 0]
df_frota = df_frota.sort_values(["id_municipio_nome", "quantidade"], ascending=[True, False])

if df_frota.empty:
    st.warning("Nenhuma linha passou pelo filtro. Confira cidades, ano e mês.")
    st.stop()

# Total da frota por cidade (usado em métricas e gráficos).
df_total = (
    df_frota.groupby("id_municipio_nome", as_index=False)["quantidade"].sum()
    .rename(columns={"quantidade": "total"})
)

# =============================================================================
# BLOCO 5 - NAVEGAÇÃO
# =============================================================================
st.sidebar.header("Controles")
opcao = st.sidebar.radio("Visualização", ["Tabela", "Gráficos"])

colunas = st.columns(len(CIDADES))
for coluna, (_, linha) in zip(colunas, df_total.iterrows()):
    coluna.metric(linha["id_municipio_nome"], f"{linha['total']:,}".replace(",", "."))

if opcao == "Tabela":
    st.header("Tabela tratada: dezembro de 2025")
    st.write(f"{len(df)} registros de origem; {len(df_frota)} após o tratamento.")
    cidade_tab = st.selectbox("Cidade", ["Todas"] + CIDADES)
    tabela = df_frota if cidade_tab == "Todas" else df_frota[df_frota["id_municipio_nome"] == cidade_tab]
    st.dataframe(
        tabela[["id_municipio_nome", "tipo_veiculo", "quantidade"]],
        width="stretch",
        hide_index=True,
    )

else:
    st.header("Gráficos")

    # 1. Pizza: composição da frota de uma cidade escolhida.
    st.subheader("1. Pizza: composição da frota por tipo")
    cidade = st.selectbox("Cidade da pizza", CIDADES)
    fig_pizza = px.pie(
        df_frota[df_frota["id_municipio_nome"] == cidade],
        names="tipo_veiculo",
        values="quantidade",
        title=f"Composição da frota - {cidade} (dez/2025)",
        template="plotly_dark",
    )
    fig_pizza.update_traces(textposition="inside", textinfo="percent+label")
    st.plotly_chart(fig_pizza, width="stretch", theme=None)

    # 2. Barras: total da frota por cidade.
    st.subheader("2. Barras: frota total por cidade")
    fig_total = px.bar(
        df_total,
        x="id_municipio_nome",
        y="total",
        color="id_municipio_nome",
        color_discrete_map=CORES,
        text_auto=True,
        title="Frota total por cidade (dez/2025)",
        template="plotly_dark",
        labels={"id_municipio_nome": "Cidade", "total": "Veículos"},
    )
    st.plotly_chart(fig_total, width="stretch", theme=None)

    # 3. Barras agrupadas: principais tipos nas três cidades.
    st.subheader("3. Barras agrupadas: principais tipos de veículo")
    principais = (
        df_frota.groupby("tipo_veiculo")["quantidade"].sum().nlargest(6).index
    )
    fig_grupo = px.bar(
        df_frota[df_frota["tipo_veiculo"].isin(principais)],
        x="tipo_veiculo",
        y="quantidade",
        color="id_municipio_nome",
        barmode="group",
        color_discrete_map=CORES,
        title="Seis tipos mais comuns por cidade (dez/2025)",
        template="plotly_dark",
        labels={"tipo_veiculo": "Tipo", "quantidade": "Veículos", "id_municipio_nome": "Cidade"},
    )
    fig_grupo.update_yaxes(type="log")
    st.plotly_chart(fig_grupo, width="stretch", theme=None)
    st.caption("Eixo Y em escala logarítmica para BH não esconder Betim e Contagem.")

    # 4. Barras empilhadas 100%: participação de cada tipo dentro da cidade.
    st.subheader("4. Barras empilhadas: participação percentual por tipo")
    df_pct = df_frota.merge(df_total, on="id_municipio_nome")
    df_pct["percentual"] = df_pct["quantidade"] / df_pct["total"] * 100
    df_pct["tipo"] = df_pct["tipo_veiculo"].where(
        df_pct["tipo_veiculo"].isin(principais), "outros tipos"
    )
    df_pct = df_pct.groupby(["id_municipio_nome", "tipo"], as_index=False)["percentual"].sum()
    fig_pct = px.bar(
        df_pct,
        x="id_municipio_nome",
        y="percentual",
        color="tipo",
        barmode="stack",
        title="Participação de cada tipo na frota (%)",
        template="plotly_dark",
        labels={"id_municipio_nome": "Cidade", "percentual": "%", "tipo": "Tipo"},
    )
    st.plotly_chart(fig_pct, width="stretch", theme=None)

st.divider()
st.caption("Fonte: Base dos Dados - frota de veículos dos municípios de MG, dezembro de 2025.")
st.markdown("[basedosdados.org](https://basedosdados.org/)")
