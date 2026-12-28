"""Uma função por pergunta de negócio. Tudo sobre pedidos concluídos, menos a taxa de cancelamento."""


def filtrar(df, categoria=None, inicio=None, fim=None):
    if categoria:
        df = df[df["categoria"] == categoria]
    if inicio:
        df = df[df["data"] >= inicio]
    if fim:
        df = df[df["data"] <= fim]
    return df


def concluidos(df):
    return df[df["status"] == "concluido"]


def receita_total(df):
    return round(float(concluidos(df)["receita"].sum()), 2)


def total_pedidos(df):
    return int(concluidos(df)["pedido_id"].nunique())


def ticket_medio(df):
    n = total_pedidos(df)
    return round(receita_total(df) / n, 2) if n else 0.0


def clientes_unicos(df):
    return int(concluidos(df)["cliente_id"].nunique())


def receita_por_cliente(df):
    n = clientes_unicos(df)
    return round(receita_total(df) / n, 2) if n else 0.0


def taxa_cancelamento(df):
    n = df["pedido_id"].nunique()
    return round(100 * df.loc[df["status"] == "cancelado", "pedido_id"].nunique() / n, 1) if n else 0.0


def receita_mensal(df):
    s = concluidos(df).groupby(df["data"].dt.strftime("%Y-%m"))["receita"].sum().round(2)
    return {k: float(v) for k, v in s.items()}


def ranking(df, coluna, n):
    s = concluidos(df).groupby(coluna)["receita"].sum().round(2).sort_values(ascending=False).head(n)
    return {k: float(v) for k, v in s.items()}
