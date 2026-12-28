"""QC da resposta da IA: todo número do texto precisa existir no que as ferramentas devolveram.

Se aparecer um número sem origem, o app não mostra o texto da IA. Mostra a conta do Python.
"""
import json
import re

NUMERO = re.compile(r"(?<![\w])-?\d+(?:[.,]\d+)*")


def _valores(texto):
    """Lê 1.234,56 (Brasil), 1,234.56 (EUA) e 1234.56. Um caso ambíguo, como 1.234, vale pelas duas leituras."""
    corridos = []
    for bruto in NUMERO.findall(texto):
        leituras = set()
        for t in (bruto.replace(".", "").replace(",", "."), bruto.replace(",", "")):
            try:
                leituras.add(float(t))
            except ValueError:
                pass
        corridos.append((bruto, leituras))
    return corridos


def _numeros_de(obj):
    if isinstance(obj, bool) or obj is None:
        return set()
    if isinstance(obj, (int, float)):
        return {float(obj)}
    if isinstance(obj, str):
        return {v for _, leituras in _valores(obj.replace("-", " ")) for v in leituras}
    if isinstance(obj, dict):
        return set().union(*(_numeros_de(k) | _numeros_de(v) for k, v in obj.items()), set())
    return set().union(*(_numeros_de(x) for x in obj), set())


def conferir(resposta, pergunta, chamadas):
    """Devolve {"ok": bool, "sem_origem": [...], "motivo": str}."""
    if not chamadas:
        tem_numero = bool(_valores(resposta))
        return {"ok": not tem_numero, "sem_origem": [b for b, _ in _valores(resposta)],
                "motivo": "A IA citou números sem consultar os dados" if tem_numero else ""}
    if all("erro" in c["resultado"] for c in chamadas) and _valores(resposta):
        return {"ok": False, "sem_origem": [b for b, _ in _valores(resposta)], "motivo": "A consulta falhou, mas a IA citou números"}
    origem = _numeros_de(pergunta) | _numeros_de([c["argumentos"] for c in chamadas]) | _numeros_de([c["resultado"] for c in chamadas])
    # Arredondar é aceito (12.345,67 vira 12.346), porque é o mesmo número com menos casas.
    aceitos = origem | {round(v, 1) for v in origem} | {float(round(v)) for v in origem}
    texto = re.sub(r"(?m)^\s*\d+[.)]\s", "", resposta)  # numeração de lista não é dado
    sem = [b for b, leituras in _valores(texto) if not leituras & aceitos]
    return {"ok": not sem, "sem_origem": sem, "motivo": "Há números que não vieram dos dados" if sem else ""}


def resultado_em_texto(chamadas):
    return "\n\n".join(f"{c['ferramenta']}: {json.dumps(c['resultado'], ensure_ascii=False)}" for c in chamadas)
