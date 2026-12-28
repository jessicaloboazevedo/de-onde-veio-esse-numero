import csv
import json
import sys
from pathlib import Path

import pandas as pd
import pytest

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))
import chat, ferramentas, metricas as m, preparar, qc_resposta  # noqa: E402


@pytest.fixture(scope="module")
def base():
    return preparar.preparar(pd.read_csv(preparar.BRUTO, dtype=str, keep_default_na=False))


def test_qc_acha_todos_os_erros_plantados_e_so_eles(base):
    _, _, rel = base
    gabarito = {tuple(l) for l in csv.reader((RAIZ / "dados/gabarito.csv").open(encoding="utf-8"))} - {("pedido_id", "erro_plantado")}
    assert {(f["registro"], f["regra"]) for f in rel["falhas"]} == {g for g in gabarito if g[1] != "DUPLICADA"}
    assert rel["duplicadas_removidas"] == sum(g[1] == "DUPLICADA" for g in gabarito)


def test_nenhuma_linha_some(base):
    bom, quarentena, rel = base
    assert len(bom) + len(quarentena) + rel["duplicadas_removidas"] == rel["linhas_lidas"]


def test_metricas_batem_com_conta_feita_a_mao(base):
    linhas = [l for l in base[0].to_dict("records") if l["status"] == "concluido"]
    receita = sum(round(l["quantidade"] * l["preco_unitario"], 2) for l in linhas)
    assert m.receita_total(base[0]) == pytest.approx(receita, abs=0.01)
    assert sum(m.receita_mensal(base[0]).values()) == pytest.approx(receita, abs=0.05)
    assert m.ticket_medio(base[0]) == pytest.approx(receita / len({l["pedido_id"] for l in linhas}), abs=0.01)


def test_arquivo_limpo_volta_igual(base, tmp_path):
    base[0].to_csv(tmp_path / "x.csv", sep=";", decimal=",", index=False)
    assert m.receita_total(preparar.carregar_limpo(tmp_path / "x.csv")) == m.receita_total(base[0])


@pytest.mark.parametrize("nome,args", [("nao_existe", {}), ("resumo_vendas", {"categoria": "Carros"}), ("resumo_vendas", {"inicio": "ontem"}),
                                       ("ranking_receita", {}), ("ranking_receita", {"por": "cidade", "quantos": 99}), ("resumo_vendas", {"x": 1})])
def test_argumento_errado_vira_erro(base, nome, args):
    assert "erro" in ferramentas.executar(nome, args, base[0], base[2])


CH = [{"ferramenta": "resumo_vendas", "argumentos": {"inicio": "2025-01-01"}, "resultado": {"receita_total": 12345.67, "taxa": 12.5}}]


@pytest.mark.parametrize("texto,ok", [
    ("A receita foi de R$ 12.345,67.", True), ("A receita foi de R$ 12.346, com 12,5% de taxa.", True), ("Foram 12345.67 em 2025.", True),
    ("A receita foi de R$ 12.945,67.", False), ("Cresceu 30%.", False), ("Não tenho esse dado.", True), ("1. Receita: R$ 12.345,67", True)])
def test_qc_da_resposta(texto, ok):
    assert qc_resposta.conferir(texto, "qual a receita?", CH)["ok"] is ok


def test_numero_sem_consulta_e_barrado():
    assert not qc_resposta.conferir("Foram 500 pedidos.", "quantos pedidos?", [])["ok"]


def falso_modelo(resposta_final):
    def f(mensagens):
        if mensagens[-1]["role"] == "user":
            return {"tool_calls": [{"id": "1", "type": "function", "function": {"name": "resumo_vendas", "arguments": "{}"}}]}
        return {"content": resposta_final(json.loads(mensagens[-1]["content"]))}
    return f


def test_conversa_completa_e_igual_ao_painel(base):
    r = chat.perguntar("qual a receita?", base[0], base[2], falso_modelo(lambda d: f"Receita de {d['receita_total']}"))
    assert r["qc"]["ok"] and r["chamadas"][0]["resultado"]["receita_total"] == m.receita_total(base[0])


def test_conversa_com_numero_inventado_mostra_a_conta(base):
    r = chat.perguntar("qual a receita?", base[0], base[2], falso_modelo(lambda d: "Receita de 987654321"))
    assert not r["qc"]["ok"] and "987654321" not in r["texto"] and str(m.receita_total(base[0])) in r["texto"]


@pytest.mark.parametrize("menu", ["Painel", "Conversa", "Qualidade dos dados"])
def test_telas_abrem_sem_erro(menu):
    from streamlit.testing.v1 import AppTest
    app = AppTest.from_file(str(RAIZ / "src/app.py"), default_timeout=30).run()
    app.sidebar.radio[0].set_value(menu).run()
    assert not app.exception
