"""Motor de QC. Lê regras de um arquivo YAML e aplica em qualquer tabela (lista de dicionários).

O mesmo motor serve para outras bases: basta trocar o arquivo de regras.
"""
import yaml

GRAVIDADES = ("critica", "alta", "media", "baixa")


def _numero(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _texto(v):
    return "" if v is None else str(v).strip()


def _comparar(teste):
    def f(v, alvo, _reg):
        a, b = _numero(v), _numero(alvo)
        return a is not None and b is not None and teste(a, b)
    return f


OPERADORES = {
    "igual": lambda v, alvo, reg: _texto(v) == _texto(alvo),
    "diferente": lambda v, alvo, reg: _texto(v) != _texto(alvo),
    "vazio": lambda v, alvo, reg: _texto(v) == "",
    "preenchido": lambda v, alvo, reg: _texto(v) != "",
    "maior": _comparar(lambda a, b: a > b),
    "maior_ou_igual": _comparar(lambda a, b: a >= b),
    "menor": _comparar(lambda a, b: a < b),
    "tamanho_menor": lambda v, alvo, reg: len(_texto(v)) < alvo,
    "em": lambda v, alvo, reg: _texto(v) in [_texto(x) for x in alvo],
    "fora_de": lambda v, alvo, reg: _texto(v) not in [_texto(x) for x in alvo],
    "igual_campo": lambda v, alvo, reg: _texto(v).lower() == _texto(reg.get(alvo)).lower(),
}


def carregar_regras(caminho):
    with open(caminho, encoding="utf-8") as f:
        regras = yaml.safe_load(f)
    vistos = set()
    for r in regras:
        if r["id"] in vistos:
            raise ValueError(f"Regra repetida: {r['id']}")
        vistos.add(r["id"])
        if r["gravidade"] not in GRAVIDADES:
            raise ValueError(f"{r['id']}: gravidade desconhecida '{r['gravidade']}'")
        for c in r["falha_quando"]:
            if c["op"] not in OPERADORES:
                raise ValueError(f"{r['id']}: operador desconhecido '{c['op']}'")
    return regras


def aplicar(regras, registros, aplica_em, chave):
    """Devolve uma falha para cada regra que cada registro descumpre."""
    falhas = []
    for reg in registros:
        for r in regras:
            if r["aplica_em"] != aplica_em:
                continue
            for c in r["falha_quando"]:
                if c["campo"] not in reg:
                    # Campo ausente é erro de configuração, e não aprovação silenciosa.
                    raise KeyError(f"{r['id']}: o campo '{c['campo']}' não existe nos dados")
            if all(OPERADORES[c["op"]](reg[c["campo"]], c.get("valor"), reg) for c in r["falha_quando"]):
                falhas.append({"regra": r["id"], "descricao": r["descricao"],
                               "gravidade": r["gravidade"], "registro": _texto(reg[chave])})
    return falhas


def taxa_aprovacao(total, falhas):
    """Percentual de registros sem falha crítica ou alta. Sem registros, não há taxa."""
    if not total:
        return None
    reprovados = {f["registro"] for f in falhas if f["gravidade"] in ("critica", "alta")}
    return round(100 * (total - len(reprovados)) / total, 1)
