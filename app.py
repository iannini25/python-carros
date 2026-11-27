"""Simulado resolvido: nove questões de Pandas + Plotly Express + Streamlit.

Abra README.md para executar e GUIA_DA_PROVA.md para estudar.
Procure por QUESTAO 1, QUESTAO 2 etc. com Ctrl+F no VS Code.
Os blocos de linhas iniciadas com # são os comentários explicativos.
Esta string inicial é uma docstring: documenta o arquivo.
"""

# =============================================================================
# BLOCO 1 - IMPORTAR AS FERRAMENTAS
# import disponibiliza uma biblioteca; as cria um apelido para usá-la.
# st monta a página; pd lê/manipula tabelas; px cria todos os gráficos.
# Path, da biblioteca padrão do Python, monta caminhos de arquivos.
# Não importamos plotly.graph_objects: o enunciado exige Plotly Express.
# =============================================================================
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

# Configura o título da aba e usa a largura da página.
st.set_page_config(page_title="Painel Streamlit da frota de veículos", layout="wide")
st.title("Belo Horizonte, Betim e Contagem")
st.caption("Bernardo Iannini")

# =============================================================================
# BLOCO 2 - DEFINIR VALORES QUE VAMOS REUTILIZAR
# MAIÚSCULAS indicam, por convenção, configurações que não pretendemos alterar.
# Uma lista usa []; um dicionário usa {chave: valor}.
# A chave do dicionário de cores deve ser EXATAMENTE o texto do DataFrame.
# Na tabela está 'Santa Ines', sem acento, mesmo que o título use 'Santa Inês'.
# __file__ é o caminho deste app.py; .parent pega sua pasta.
# O operador / de Path junta partes do caminho no Windows e no Linux.
# =============================================================================
PASTA = Path(__file__).resolve().parent
BAIRROS = ["Taquaril", "Santa Ines"]
DIMENSOES = ["Educacao", "Saude", "Habitacao", "Infraestrutura", "Cultura"]
CORES = {"Taquaril": "#FF6B6B", "Santa Ines": "#00F5D4"}
ROTULOS_DIMENSOES = {
    "Educacao": "Educação",
    "Saude": "Saúde",
    "Habitacao": "Habitação",
    "Infraestrutura": "Infraestrutura",
    "Cultura": "Cultura",
}

# =============================================================================
# BLOCO 3 - CARREGAR CSV OU EXCEL COM PANDAS
# A barra lateral devolve a opção escolhida como uma string.
# if/else escolhe qual trecho executar; a indentação delimita cada bloco.
# O CSV e o XLSX incluídos contêm os MESMOS 17 registros de modelo.py.
# O padrão é CSV, com vírgula separando colunas e ponto nos decimais.
# Para a prova, substitua o arquivo e os nomes de colunas conforme o enunciado.
# =============================================================================
st.sidebar.header("Controles")
formato = st.sidebar.radio("Arquivo de exemplo", ["CSV", "Excel (.xlsx)"])

try:
    if formato == "CSV":
        df = pd.read_csv(PASTA / "dados" / "iqvu_modelo.csv", encoding="utf-8")
        # CSV brasileiro pode exigir sep=";" e decimal=",".
        # Exemplo: pd.read_csv(caminho, sep=";", decimal=",", encoding="utf-8")
    else:
        df = pd.read_excel(
            PASTA / "dados" / "iqvu_modelo.xlsx",
            sheet_name="IQVU",
            engine="openpyxl",
        )
        # sheet_name identifica a aba; sheet_name=0 lê a primeira aba.
        # Outra opção é engine="calamine", com python-calamine instalado.
        # Não se escreve 'import openpyxl' para este uso: o pandas chama o motor.

    # Uma lista de colunas permite verificar se o arquivo tem o que precisamos.
    obrigatorias = ["NOMEUP", "ANO", "SERIE", "IQVU"] + DIMENSOES
    faltando = [coluna for coluna in obrigatorias if coluna not in df.columns]
    if faltando:
        st.error(f"Colunas ausentes no arquivo: {faltando}")
        st.stop()

    # Colunas numéricas precisam ser números para calcular e desenhar gráficos.
    # O for repete a conversão para cada nome de coluna da lista.
    # errors='raise' mostra o problema em vez de converter texto inválido em vazio.
    for coluna in ["ANO", "IQVU"] + DIMENSOES:
        df[coluna] = pd.to_numeric(df[coluna], errors="raise")

    if df[obrigatorias].isna().any().any():
        st.error("Há células vazias nas colunas usadas. Confira o arquivo.")
        st.stop()
except (OSError, ValueError, ImportError) as erro:
    # try tenta executar; except trata erros de arquivo, leitura ou dependência.
    # f'...{erro}' insere o conteúdo da variável no texto (f-string).
    st.error(f"Não foi possível carregar os dados: {erro}")
    st.stop()

# =============================================================================
# BLOCO 4 - FILTRAR LINHAS E SELECIONAR COLUNAS
# df['NOMEUP'] seleciona uma coluna (Series).
# .isin(BAIRROS) devolve True nas linhas que pertencem aos bairros da lista.
# == COMPARA; = ATRIBUI. Aqui comparamos a série com 'SERIE HISTORICA'.
# & combina condições elemento a elemento: ambas devem ser verdadeiras.
# Cada condição precisa de parênteses. Não use 'and' entre Series do pandas.
# df[condicao] mantém só as linhas True. .copy() cria uma tabela independente.
# sort_values ordena os anos de cada bairro; px.line liga na ordem recebida.
# df[[...]] usa uma LISTA de colunas para devolver um novo DataFrame.
# =============================================================================
df_filtrado = df[
    (df["NOMEUP"].isin(BAIRROS))
    & (df["SERIE"] == "SERIE HISTORICA")
].copy()
df_filtrado = df_filtrado.sort_values(["NOMEUP", "ANO"])
df_tabela = df_filtrado[["NOMEUP", "ANO", "IQVU"]].copy()

if df_filtrado.empty:
    st.warning("Nenhuma linha passou pelo filtro. Confira os nomes e a série.")
    st.stop()

# =============================================================================
# BLOCO 5 - PREPARAR AS TABELAS DAS QUESTÕES 4, 5 E 6
# Primeiro filtramos 2016: não misture vários anos nesses três gráficos.
# O formato largo tem uma coluna para cada dimensão.
# melt converte para formato longo: cada dimensão vira uma LINHA.
# id_vars mantém o identificador; value_vars escolhe o que será 'desempilhado'.
# var_name dá nome à coluna das dimensões; value_name, à coluna dos números.
# rename(columns={antigo: novo}) troca nomes; replace troca valores das células.
# Assim não digitamos à mão as dez notas nem corremos o risco de divergir da base.
# =============================================================================
df_2016 = df_filtrado[df_filtrado["ANO"] == 2016].copy()

dados_empilhado = df_2016.melt(
    id_vars="NOMEUP",
    value_vars=DIMENSOES,
    var_name="Dimensao",
    value_name="Valor",
).rename(columns={"NOMEUP": "Bairro"})
dados_empilhado["Dimensao"] = dados_empilhado["Dimensao"].replace(
    ROTULOS_DIMENSOES
)
dados_pizza = df_2016[["NOMEUP", "IQVU"]].rename(columns={"NOMEUP": "Bairro"})
dados_radar = dados_empilhado.rename(columns={"Valor": "Nota"})

# =============================================================================
# BLOCO 6 - NAVEGAR ENTRE TABELA E GRÁFICOS
# Ao alterar um radio, o Streamlit executa o arquivo novamente de cima a baixo.
# st.dataframe exibe a tabela interativa. hide_index oculta o índice das linhas.
# width='stretch' ocupa a largura disponível na versão usada neste projeto.
# O gabarito usa use_container_width=True, equivalente em versões anteriores.
# A preparação dos dados fica ANTES do if para servir às duas visualizações.
# =============================================================================
opcao = st.sidebar.radio("Visualização", ["Tabela", "Gráficos"])

if opcao == "Tabela":
    st.header("Tabela filtrada: série histórica")
    st.write(f"{len(df)} registros de origem; {len(df_tabela)} após o filtro.")
    st.dataframe(df_tabela, width="stretch", hide_index=True)
    with st.expander("Conferir as tabelas usadas nas questões 4, 5 e 6"):
        # with agrupa os comandos que devem aparecer dentro do expansor.
        st.write("Questão 4: dados_empilhado")
        st.dataframe(dados_empilhado, width="stretch", hide_index=True)
        st.write("Questão 5: dados_pizza")
        st.dataframe(dados_pizza, width="stretch", hide_index=True)
        st.write("Questão 6: dados_radar")
        st.dataframe(dados_radar, width="stretch", hide_index=True)

elif opcao == "Gráficos":
    st.header("As 9 questões resolvidas")

    # =========================================================================
    # QUESTAO 1 - LINHA INDIVIDUAL: TAQUARIL
    # Objetivo: mostrar IQVU ao longo dos anos só de Taquaril.
    # px.line recebe a TABELA; x/y recebem os NOMES das colunas como strings.
    # markers=True mostra os pontos; title e template configuram a aparência.
    # A figura é um objeto guardado em fig_linha_taquaril, ainda não exibido.
    # update_traces altera a linha e os pontos (cor, espessura e tamanho).
    # update_xaxes(type='category') usa só os anos existentes, sem 1995.5 etc.
    # st.plotly_chart coloca a figura na página. px.line sozinho não a exibe.
    # =========================================================================
    st.subheader("1. Linha individual: Taquaril")
    df_taquaril = df_tabela[df_tabela["NOMEUP"] == "Taquaril"]
    fig_linha_taquaril = px.line(
        df_taquaril,
        x="ANO",
        y="IQVU",
        markers=True,
        title="Evolução do IQVU - Taquaril (1994 a 2016)",
        template="plotly_dark",
    )
    fig_linha_taquaril.update_traces(
        line_color="#FF6B6B", line_width=3, marker_size=8
    )
    fig_linha_taquaril.update_xaxes(type="category")
    st.plotly_chart(fig_linha_taquaril, width="stretch", theme=None)

    # =========================================================================
    # QUESTAO 2 - LINHA INDIVIDUAL: SANTA INÊS
    # Mesmo raciocínio da questão 1, mas outra tabela filtrada e outra figura.
    # O filtro usa 'Santa Ines' exatamente como está no arquivo (sem acento).
    # A cor exigida agora é #00F5D4. São DOIS gráficos independentes.
    # theme=None preserva o tema plotly_dark da figura dentro do Streamlit.
    # =========================================================================
    st.subheader("2. Linha individual: Santa Inês")
    df_santa_ines = df_tabela[df_tabela["NOMEUP"] == "Santa Ines"]
    fig_linha_santa_ines = px.line(
        df_santa_ines,
        x="ANO",
        y="IQVU",
        markers=True,
        title="Evolução do IQVU - Santa Inês (1994 a 2016)",
        template="plotly_dark",
    )
    fig_linha_santa_ines.update_traces(
        line_color="#00F5D4", line_width=3, marker_size=8
    )
    fig_linha_santa_ines.update_xaxes(type="category")
    st.plotly_chart(fig_linha_santa_ines, width="stretch", theme=None)

    # =========================================================================
    # QUESTAO 3 - BARRAS AGRUPADAS
    # color='NOMEUP' separa uma série de barras para cada bairro.
    # barmode='group' deixa as barras LADO A LADO em cada ano.
    # color_discrete_map=CORES vincula cada categoria à cor exigida.
    # color recebe o nome de uma coluna, e não uma cor hexadecimal.
    # Não é necessário groupby: a base já tem uma linha por bairro/ano.
    # =========================================================================
    st.subheader("3. Barras agrupadas: comparação por ano")
    fig_barras = px.bar(
        df_tabela,
        x="ANO",
        y="IQVU",
        color="NOMEUP",
        barmode="group",
        color_discrete_map=CORES,
        title="Comparativo anual de IQVU (barras agrupadas)",
        template="plotly_dark",
    )
    fig_barras.update_xaxes(type="category")
    st.plotly_chart(fig_barras, width="stretch", theme=None)

    # =========================================================================
    # QUESTAO 4 - BARRAS EMPILHADAS: CINCO DIMENSÕES EM 2016
    # A tabela longa dados_empilhado foi criada com melt no BLOCO 5.
    # x='Bairro' gera uma barra por bairro; y='Valor' fornece as alturas.
    # color='Dimensao' diferencia os cinco segmentos; 'stack' os empilha.
    # A altura é a SOMA das dimensões, não o IQVU oficial nem uma média.
    # Conferência: Taquaril soma 2.84; Santa Ines soma 3.78.
    # =========================================================================
    st.subheader("4. Barras empilhadas: dimensões em 2016")
    fig_empilhado = px.bar(
        dados_empilhado,
        x="Bairro",
        y="Valor",
        color="Dimensao",
        barmode="stack",
        title="Soma das cinco dimensões por bairro (2016)",
        template="plotly_dark",
    )
    st.plotly_chart(fig_empilhado, width="stretch", theme=None)
    st.caption("A altura soma as cinco notas; ela não representa o IQVU do bairro.")

    # =========================================================================
    # QUESTAO 5 - PIZZA: PROPORÇÃO RELATIVA EM 2016
    # Pizza usa names (nomes das fatias) e values (tamanhos), em vez de x/y.
    # textinfo='percent+label+value' exibe percentual + nome + número original.
    # O total é 0.568 + 0.756 = 1.324; cada percentual divide por ESSE total.
    # Taquaril ocupa aproximadamente 42.9%; Santa Ines, 57.1%.
    # Isso NÃO quer dizer que o IQVU de Taquaril é 42.9%: seu valor é 0.568.
    # =========================================================================
    st.subheader("5. Pizza: proporção relativa entre os dois índices")
    fig_pizza = px.pie(
        dados_pizza,
        names="Bairro",
        values="IQVU",
        color="Bairro",
        color_discrete_map=CORES,
        title="Proporção relativa dos valores de IQVU (2016)",
        template="plotly_dark",
    )
    fig_pizza.update_traces(textinfo="percent+label+value")
    st.plotly_chart(fig_pizza, width="stretch", theme=None)

    # =========================================================================
    # QUESTAO 6 - RADAR COM PLOTLY EXPRESS
    # Em coordenadas polares: r é a distância ao centro (nota); theta é o eixo
    # angular (dimensão). color separa os polígonos por bairro.
    # line_close=True liga o último ponto ao primeiro, fechando o polígono.
    # fill='toself' preenche a área dentro de cada polígono.
    # update_layout altera a estrutura da figura; o dicionário aninhado
    # polar -> radialaxis -> range fixa o eixo radial de 0 a 1.
    # Não confunda com update_xaxes: o radar tem eixos polares, não X/Y.
    # =========================================================================
    st.subheader("6. Radar: perfil das dimensões em 2016")
    fig_radar = px.line_polar(
        dados_radar,
        r="Nota",
        theta="Dimensao",
        color="Bairro",
        line_close=True,
        color_discrete_map=CORES,
        title="Perfil multidimensional dos bairros (2016)",
        template="plotly_dark",
    )
    fig_radar.update_traces(fill="toself")
    fig_radar.update_layout(
        polar=dict(radialaxis=dict(visible=True, range=[0, 1]))
    )
    st.plotly_chart(fig_radar, width="stretch", theme=None)

    # =========================================================================
    # QUESTAO 7 - ÁREA: EVOLUÇÃO E EMPILHAMENTO
    # px.area tem x/y/color como a linha, mas preenche e empilha as séries.
    # A borda SUPERIOR é a soma dos dois bairros em cada ano.
    # Em 2016, o topo é 1.324; isso não é o índice individual de um bairro.
    # Não usamos cumsum(): o exercício não pede soma ao longo dos anos.
    # O eixo categórico mantém apenas os anos existentes na base.
    # =========================================================================
    st.subheader("7. Área: evolução dos dois bairros")
    fig_area = px.area(
        df_tabela,
        x="ANO",
        y="IQVU",
        color="NOMEUP",
        color_discrete_map=CORES,
        title="Evolução em área do IQVU (1994 a 2016)",
        template="plotly_dark",
    )
    fig_area.update_xaxes(type="category")
    st.plotly_chart(fig_area, width="stretch", theme=None)

    # =========================================================================
    # QUESTAO 8 - DISPERSÃO COM BOLHAS
    # Cada linha de df_filtrado vira um ponto: precisamos das dimensões aqui.
    # df_tabela NÃO serve: ela só tem NOMEUP, ANO e IQVU.
    # x='Educacao' e y='Saude' cruzam dois índices numéricos.
    # size='IQVU' faz a área das bolhas variar proporcionalmente ao IQVU.
    # hover_data=['ANO'] inclui o ano ao passar o mouse; é uma LISTA de nomes.
    # Não force X categórico aqui: Educação é uma escala numérica.
    # =========================================================================
    st.subheader("8. Dispersão: Educação x Saúde, com bolhas de IQVU")
    fig_dispersao = px.scatter(
        df_filtrado,
        x="Educacao",
        y="Saude",
        color="NOMEUP",
        size="IQVU",
        hover_data=["ANO"],
        color_discrete_map=CORES,
        title="Educação x Saúde (tamanho da bolha = IQVU)",
        template="plotly_dark",
    )
    st.plotly_chart(fig_dispersao, width="stretch", theme=None)

    # =========================================================================
    # QUESTAO 9 - BOXPLOT: DISTRIBUIÇÃO DE IQVU EM TODOS OS ANOS
    # x='NOMEUP' forma os grupos; y='IQVU' fornece a distribuição numérica.
    # points='all' desenha TODAS as observações por cima das caixas.
    # A linha da caixa é a mediana; suas bordas são o 1º e o 3º quartis.
    # Atenção: os bigodes padrão usam o limite de 1.5 * IQR (Q3 - Q1).
    # Nem sempre são mínimo/máximo; eventuais valores fora aparecem como pontos.
    # Não filtre só 2016: são sete observações de cada bairro (1994 a 2016).
    # =========================================================================
    st.subheader("9. Boxplot: distribuição histórica de IQVU")
    fig_box = px.box(
        df_tabela,
        x="NOMEUP",
        y="IQVU",
        color="NOMEUP",
        points="all",
        color_discrete_map=CORES,
        title="Distribuição estatística do IQVU (1994 a 2016)",
        template="plotly_dark",
    )
    st.plotly_chart(fig_box, width="stretch", theme=None)

# O rodapé fica fora do if/elif para aparecer na tabela e nos gráficos.
# A base incluída é simulada: não a apresente como uma extração real da PBH.
st.divider()
st.caption(
    "Fonte desta atividade: dados simulados de modelo.py, fornecido pela professora. "
    "Contexto do modelo: dados abertos da Prefeitura de Belo Horizonte."
)
st.markdown("Portal citado no material: [Dados Abertos PBH](https://dados.pbh.gov.br/)")
