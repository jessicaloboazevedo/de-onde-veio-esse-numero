"""Conversa com o modelo pelo OpenRouter, com chamada de ferramentas e QC da resposta."""
import json
import os

import requests

import ferramentas
import qc_resposta

URL = "https://openrouter.ai/api/v1/chat/completions"
INSTRUCAO = """Você responde perguntas sobre as vendas de uma loja, em português, de forma curta.
Para qualquer número, chame uma ferramenta e use o valor que ela devolveu, sem arredondar, somar, subtrair nem calcular percentual.
Responda com uma frase completa e escreva os valores no formato brasileiro, como R$ 1.234,50.
Se nenhuma ferramenta responder à pergunta, diga que você não tem esse dado.
Se perguntarem se os dados são confiáveis, não responda sim nem não: diga quantas linhas foram lidas, quantas foram aproveitadas e quantas ficaram em quarentena, à espera de uma pessoa.
Categorias: {categorias}. Os dados vão de {inicio} a {fim}."""


def chamar_openrouter(mensagens):
    chave = os.getenv("OPENROUTER_API_KEY")
    if not chave:
        raise RuntimeError("Falta a chave. Copie .env.example para .env e preencha OPENROUTER_API_KEY.")
    r = requests.post(URL, headers={"Authorization": f"Bearer {chave}"}, timeout=90, json={
        "model": os.getenv("OPENROUTER_MODEL") or "openrouter/free", "messages": mensagens,
        "tools": ferramentas.ESPECIFICACOES, "temperature": 0})
    if not r.ok:
        raise RuntimeError(f"O OpenRouter respondeu com erro {r.status_code}. Se for 429, o limite gratuito acabou por agora.")
    dados = r.json()
    if not dados.get("choices"):
        raise RuntimeError("O modelo não devolveu resposta. Tente de novo.")
    return dados["choices"][0]["message"]


def perguntar(pergunta, df, relatorio, modelo=chamar_openrouter, max_rodadas=4):
    """Devolve a resposta, as ferramentas usadas e o parecer do QC."""
    mensagens = [{"role": "system", "content": INSTRUCAO.format(categorias=", ".join(sorted(df["categoria"].unique())),
                  inicio=df["data"].min().date(), fim=df["data"].max().date())},
                 {"role": "user", "content": pergunta}]
    chamadas = []
    for _ in range(max_rodadas):
        msg = modelo(mensagens)
        pedidos = msg.get("tool_calls") or []
        if not pedidos:
            texto = (msg.get("content") or "").strip() or "O modelo devolveu uma resposta vazia."
            parecer = qc_resposta.conferir(texto, pergunta, chamadas)
            if not parecer["ok"]:
                conta = qc_resposta.resultado_em_texto(chamadas)
                texto = "O QC barrou o texto da IA. " + (f"Este é o resultado calculado:\n\n{conta}" if conta else "Tente reformular a pergunta.")
            return {"texto": texto, "chamadas": chamadas, "qc": parecer}
        mensagens.append({"role": "assistant", "content": msg.get("content") or "", "tool_calls": pedidos})
        for p in pedidos:
            nome = p["function"]["name"]
            try:
                args = json.loads(p["function"].get("arguments") or "{}")
                resultado = ferramentas.executar(nome, args, df, relatorio)
            except (json.JSONDecodeError, AttributeError):
                args, resultado = {}, {"erro": "Argumentos em formato inválido"}
            chamadas.append({"ferramenta": nome, "argumentos": args, "resultado": resultado})
            mensagens.append({"role": "tool", "tool_call_id": p["id"], "content": json.dumps(resultado, ensure_ascii=False)})
    return {"texto": "Não consegui concluir a consulta. Este é o resultado calculado:\n\n" + qc_resposta.resultado_em_texto(chamadas),
            "chamadas": chamadas, "qc": {"ok": False, "sem_origem": [], "motivo": "O modelo não parou de pedir ferramentas"}}
