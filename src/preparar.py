"""Limpa a planilha, roda o QC e separa o que não é confiável. Uso: python src/preparar.py"""
import json
from pathlib import Path

import pandas as pd

import qc

RAIZ = Path(__file__).resolve().parent.parent
BRUTO = RAIZ / "dados" / "sales.csv"
LIMPO = RAIZ / "dados_tratados" / "sales_clean.csv"
QUARENTENA = RAIZ / "dados_tratados" / "quarentena.csv"
RELATORIO = RAIZ / "dados_tratados" / "qc.json"
REGRAS = RAIZ / "config" / "regras_vendas.yaml"
COLUNAS = "pedido_id data produto categoria cliente_id cidade canal quantidade preco_unitario status".split()


def preparar(df):
    """Devolve (vendas confiáveis, quarentena, relatório do QC)."""
    faltam = set(COLUNAS) - set(df.columns)
    if faltam:
        raise ValueError(f"Faltam colunas: {sorted(faltam)}")
    lidas = len(df)
    df = df[COLUNAS].fillna("").astype(str).apply(lambda s: s.str.strip())
    df["status"] = df["status"].str.lower()
    df = df.drop_duplicates().reset_index(drop=True)
    duplicadas = lidas - len(df)

    df["linha"] = [str(i) for i in range(len(df))]
    data = pd.to_datetime(df["data"], format="%Y-%m-%d", errors="coerce")
    qtd = pd.to_numeric(df["quantidade"], errors="coerce")
    preco = pd.to_numeric(df["preco_unitario"], errors="coerce")
    sim_nao = lambda s: s.map({True: "sim", False: "nao"})
    exame = df.assign(
        data_valida=sim_nao(data.notna()), quantidade_valida=sim_nao(qtd > 0), preco_valido=sim_nao(preco > 0),
        preco_sobre_mediana=(preco / preco.where(preco > 0).groupby(df["produto"]).transform("median")).fillna(0),
        pedido_em_conflito=sim_nao(df["pedido_id"].duplicated(keep=False)),
        categoria_habitual=sim_nao(df["categoria"] == df.groupby("produto")["categoria"].transform(lambda s: s.mode().iloc[0])))
    registros = exame.to_dict("records")
    falhas = qc.aplicar(qc.carregar_regras(REGRAS), registros, "venda", "linha")
    pedido = dict(zip(df["linha"], df["pedido_id"]))
    motivos = {}
    for f in falhas:
        if f["gravidade"] == "critica":
            motivos.setdefault(f["registro"], []).append(f"{f['regra']} {f['descricao']}")

    fora = df["linha"].isin(motivos)
    quarentena = df[fora].assign(motivo=df["linha"].map(lambda i: " | ".join(motivos.get(i, [])))).drop(columns="linha")
    bom = df[~fora].drop(columns="linha").assign(data=data[~fora], quantidade=qtd[~fora].astype("int64"), preco_unitario=preco[~fora])
    bom["receita"] = (bom["quantidade"] * bom["preco_unitario"]).round(2)
    relatorio = {"linhas_lidas": lidas, "duplicadas_removidas": duplicadas, "em_quarentena": int(fora.sum()),
                 "aproveitadas": len(bom), "taxa_aprovacao": qc.taxa_aprovacao(len(df), falhas),
                 "falhas": [{**f, "registro": pedido[f["registro"]]} for f in falhas]}
    return bom.sort_values("data").reset_index(drop=True), quarentena, relatorio


def carregar_limpo(caminho=LIMPO):
    return pd.read_csv(caminho, sep=";", decimal=",", parse_dates=["data"])


def main():
    bom, quarentena, relatorio = preparar(pd.read_csv(BRUTO, dtype=str, keep_default_na=False))
    LIMPO.parent.mkdir(exist_ok=True)
    bom.to_csv(LIMPO, sep=";", decimal=",", index=False)
    quarentena.to_csv(QUARENTENA, sep=";", index=False)
    RELATORIO.write_text(json.dumps(relatorio, ensure_ascii=False, indent=1), encoding="utf-8")
    print({k: v for k, v in relatorio.items() if k != "falhas"})


if __name__ == "__main__":
    main()
