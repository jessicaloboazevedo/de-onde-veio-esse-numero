"""As funções que o modelo pode chamar. Ele escolhe qual; quem calcula é o Python."""
from datetime import date

import metricas as m

FILTROS = {
    "categoria": {"type": "string", "description": "Categoria exata do produto. Omitir para considerar todas."},
    "inicio": {"type": "string", "description": "Data inicial, AAAA-MM-DD. Omitir se a pergunta não citar período."},
    "fim": {"type": "string", "description": "Data final, AAAA-MM-DD. Omitir se a pergunta não citar período."}}


def _spec(nome, descricao, extras=None, obrigatorios=()):
    return {"type": "function", "function": {"name": nome, "description": descricao, "parameters": {
        "type": "object", "properties": {**(extras or {}), **FILTROS}, "required": list(obrigatorios), "additionalProperties": False}}}


ESPECIFICACOES = [
    _spec("resumo_vendas", "Receita total, número de pedidos, ticket médio, clientes únicos, receita média por cliente e taxa de cancelamento."),
    _spec("receita_por_mes", "Receita de cada mês. Usar para evolução, melhor mês e pior mês."),
    _spec("ranking_receita", "Quem mais vende: receita por cidade, produto, categoria ou canal, do maior para o menor.",
          {"por": {"type": "string", "enum": ["cidade", "produto", "categoria", "canal"]},
           "quantos": {"type": "integer", "description": "Quantas posições mostrar, de 1 a 20. O padrão é 5."}}, ["por"]),
    {"type": "function", "function": {"name": "qualidade_dos_dados",
     "description": "Resultado do QC: linhas lidas, em quarentena, taxa de aprovação e erros por regra. Usar quando perguntarem se os dados são confiáveis.",
     "parameters": {"type": "object", "properties": {}, "additionalProperties": False}}},
]
NOMES = {e["function"]["name"]: e["function"] for e in ESPECIFICACOES}


def executar(nome, argumentos, df, relatorio):
    """Roda a ferramenta. Argumento errado vira mensagem de erro para o modelo, e não um número errado."""
    if nome not in NOMES:
        return {"erro": f"Ferramenta inexistente: {nome}"}
    a = {k: v for k, v in (argumentos or {}).items() if v not in (None, "")}
    estranhos = set(a) - set(NOMES[nome]["parameters"]["properties"])
    if estranhos:
        return {"erro": f"Parâmetro desconhecido: {sorted(estranhos)}"}
    if nome == "qualidade_dos_dados":
        por_regra = {}
        for f in relatorio["falhas"]:
            chave = f"{f['regra']} {f['descricao']}"
            por_regra[chave] = por_regra.get(chave, 0) + 1
        return {**{k: v for k, v in relatorio.items() if k != "falhas"}, "erros_por_regra": por_regra}
    categorias = sorted(df["categoria"].unique())
    if a.get("categoria") and a["categoria"] not in categorias:
        return {"erro": f"Categoria inexistente. Opções: {categorias}"}
    for k in ("inicio", "fim"):
        if k in a:
            try:
                date.fromisoformat(a[k])
            except (TypeError, ValueError):
                return {"erro": f"Data inválida em {k}. Usar AAAA-MM-DD"}
    f = m.filtrar(df, a.get("categoria"), a.get("inicio"), a.get("fim"))
    if f.empty:
        return {"aviso": "Não há vendas com esse filtro"}
    if nome == "resumo_vendas":
        return {"receita_total": m.receita_total(f), "pedidos_concluidos": m.total_pedidos(f), "ticket_medio": m.ticket_medio(f),
                "clientes_unicos": m.clientes_unicos(f), "receita_media_por_cliente": m.receita_por_cliente(f),
                "taxa_cancelamento_percentual": m.taxa_cancelamento(f)}
    if nome == "receita_por_mes":
        return m.receita_mensal(f)
    if a.get("por") not in ("cidade", "produto", "categoria", "canal"):
        return {"erro": "O parâmetro 'por' deve ser cidade, produto, categoria ou canal"}
    quantos = a.get("quantos", 5)
    if not isinstance(quantos, int) or not 1 <= quantos <= 20:
        return {"erro": "O parâmetro 'quantos' deve ser um número inteiro de 1 a 20"}
    return m.ranking(f, a["por"], quantos)
