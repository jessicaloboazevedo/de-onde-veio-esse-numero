"""Data Pilot com QC. Uso: streamlit run src/app.py"""
import json

import pandas as pd
import plotly.express as px
import streamlit as st
from dotenv import load_dotenv

import chat
import metricas as m
import preparar

load_dotenv(preparar.RAIZ / ".env")
st.set_page_config(page_title="Data Pilot com QC", layout="wide")


def br(v, casas=2):
    return f"{v:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


if not preparar.LIMPO.exists() or not preparar.RELATORIO.exists():
    preparar.main()
df = preparar.carregar_limpo()
relatorio = json.loads(preparar.RELATORIO.read_text(encoding="utf-8"))

st.sidebar.title("Data Pilot")
menu = st.sidebar.radio("Menu", ["Painel", "Conversa", "Qualidade dos dados"])
st.sidebar.caption(f"{relatorio['aproveitadas']} vendas aproveitadas e {relatorio['em_quarentena']} em quarentena. Dados fictícios.")

if menu == "Painel":
    st.title("Painel de vendas")
    categoria = st.selectbox("Categoria", ["Todas", *sorted(df["categoria"].unique())])
    f = m.filtrar(df, None if categoria == "Todas" else categoria)
    colunas = [*st.columns(3), *st.columns(3)]  # três por linha, para o valor em reais caber inteiro
    for coluna, (rotulo, valor) in zip(colunas, [
            ("Receita total", f"R$ {br(m.receita_total(f))}"), ("Pedidos", br(m.total_pedidos(f), 0)),
            ("Ticket médio", f"R$ {br(m.ticket_medio(f))}"), ("Receita por cliente", f"R$ {br(m.receita_por_cliente(f))}"),
            ("Clientes únicos", br(m.clientes_unicos(f), 0)), ("Cancelamento", f"{br(m.taxa_cancelamento(f), 1)}%")]):
        coluna.metric(rotulo, valor)
    mensal = pd.DataFrame(m.receita_mensal(f).items(), columns=["Mês", "Receita"])
    fig = px.bar(mensal, x="Mês", y="Receita", title="Receita por mês (R$)")
    fig.update_xaxes(type="category")
    fig.update_layout(separators=",.", yaxis_tickformat=",.0f")
    st.plotly_chart(fig, width="stretch")
    cidades = pd.DataFrame(m.ranking(f, "cidade", 5).items(), columns=["Cidade", "Receita"])
    fig2 = px.bar(cidades[::-1], x="Receita", y="Cidade", orientation="h", title="Cinco cidades que mais vendem (R$)")
    fig2.update_layout(separators=",.", xaxis_tickformat=",.0f")
    st.plotly_chart(fig2, width="stretch")

elif menu == "Conversa":
    st.title("Converse com os dados")
    st.caption("O Python calcula e a IA explica. Antes de aparecer aqui, cada número da resposta é conferido com o cálculo.")
    historico = st.session_state.setdefault("historico", [])

    def mostrar(r):
        st.markdown(r["texto"].replace("$", "\\$"))
        if r["qc"]["ok"]:
            st.caption("QC: todos os números conferem com os dados" if r["chamadas"] else "QC: resposta sem números e sem consulta aos dados")
        else:
            st.warning(f"QC: {r['qc']['motivo']}. {', '.join(r['qc']['sem_origem'])}".strip())
        if r["chamadas"]:
            with st.expander("Como a resposta foi calculada"):
                st.json(r["chamadas"])

    for item in historico:
        st.chat_message("user").write(item["pergunta"])
        with st.chat_message("assistant"):
            mostrar(item["resposta"])
    pergunta = st.chat_input("Ex.: quais cidades mais venderam no primeiro semestre?")
    if pergunta:
        st.chat_message("user").write(pergunta)
        with st.chat_message("assistant"):
            try:
                with st.spinner("Consultando os dados..."):
                    r = chat.perguntar(pergunta, df, relatorio)
                mostrar(r)
                historico.append({"pergunta": pergunta, "resposta": r})
            except Exception as erro:  # rede, limite ou chave: a pessoa precisa ver o motivo
                st.error(str(erro))

else:
    st.title("Qualidade dos dados")
    for coluna, (rotulo, valor) in zip(st.columns(4), [
            ("Linhas lidas", relatorio["linhas_lidas"]), ("Cópias removidas", relatorio["duplicadas_removidas"]),
            ("Em quarentena", relatorio["em_quarentena"]), ("Taxa de aprovação", f"{br(relatorio['taxa_aprovacao'], 1)}%")]):
        coluna.metric(rotulo, valor)
    falhas = pd.DataFrame(relatorio["falhas"])
    if falhas.empty:
        st.success("Nenhuma regra falhou.")
    else:
        st.subheader("O que falhou, por regra")
        st.dataframe(falhas.groupby(["regra", "descricao", "gravidade"]).size().reset_index(name="linhas"), hide_index=True, width="stretch")
        st.subheader("Linhas em quarentena, para uma pessoa decidir")
        st.dataframe(pd.read_csv(preparar.QUARENTENA, sep=";", dtype=str), hide_index=True, width="stretch")
