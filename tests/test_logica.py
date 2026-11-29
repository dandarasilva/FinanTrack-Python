"""Testes das regras de negócio. Os casos de parcelas e datas são portados dos testes Java do projeto original."""

from datetime import date
from decimal import Decimal

import pytest

from finantrack import logica
from finantrack.logica import EstadoOrcamento
from finantrack.modelos import Compra, Pagamento


def dinheiro(texto: str) -> Decimal:
    return Decimal(texto)


# ---------------------------------------------------------------- parcelas

def test_diferenca_do_arredondamento_vai_para_a_primeira_parcela():
    assert logica.dividir_parcelas(dinheiro("100.00"), 3) == [
        dinheiro("33.34"), dinheiro("33.33"), dinheiro("33.33")]


def test_parcela_unica_e_o_proprio_total():
    assert logica.dividir_parcelas(dinheiro("59.90"), 1) == [dinheiro("59.90")]


def test_devolve_lista_vazia_quando_a_parcela_daria_zero():
    assert logica.dividir_parcelas(dinheiro("0.02"), 3) == []


@pytest.mark.parametrize("total, quantidade", [
    ("100.00", 3), ("0.03", 3), ("1000.01", 7), ("9999.99", 48), ("0.48", 48), ("1234567.89", 12),
])
def test_parcelas_sempre_somam_exatamente_o_total(total, quantidade):
    partes = logica.dividir_parcelas(dinheiro(total), quantidade)

    assert len(partes) == quantidade
    assert all(p > 0 for p in partes)
    assert sum(partes, Decimal("0")) == dinheiro(total)


def test_quantidade_invalida_gera_erro():
    with pytest.raises(ValueError):
        logica.dividir_parcelas(dinheiro("10"), 0)


# ---------------------------------------------------------------- datas de fatura

@pytest.mark.parametrize("compra, fechamento, esperado", [
    (date(2026, 3, 14), 15, date(2026, 3, 1)),
    (date(2026, 3, 15), 15, date(2026, 3, 1)),   # no dia do fechamento ainda entra no mês
    (date(2026, 3, 16), 15, date(2026, 4, 1)),
    (date(2026, 12, 20), 15, date(2027, 1, 1)),  # virada de ano
    (date(2027, 2, 28), 31, date(2027, 2, 1)),
    (date(2028, 2, 29), 31, date(2028, 2, 1)),
    (date(2027, 2, 28), 28, date(2027, 2, 1)),
    (date(2027, 3, 1), 31, date(2027, 3, 1)),
])
def test_compra_cai_na_fatura_esperada(compra, fechamento, esperado):
    assert logica.mes_referencia(compra, fechamento) == esperado


def test_dia_de_fechamento_em_mes_curto_usa_o_ultimo_dia():
    assert logica.data_fechamento(date(2027, 2, 1), 31) == date(2027, 2, 28)
    assert logica.data_fechamento(date(2028, 2, 1), 31) == date(2028, 2, 29)
    assert logica.data_fechamento(date(2027, 4, 1), 31) == date(2027, 4, 30)


@pytest.mark.parametrize("mes, fechamento, vencimento, esperado", [
    (date(2026, 3, 1), 5, 15, date(2026, 3, 15)),
    (date(2026, 3, 1), 25, 5, date(2026, 4, 5)),
    (date(2026, 3, 1), 10, 10, date(2026, 4, 10)),
    (date(2026, 12, 1), 25, 5, date(2027, 1, 5)),
    (date(2027, 1, 1), 25, 31, date(2027, 1, 31)),
    (date(2027, 1, 1), 31, 28, date(2027, 2, 28)),
])
def test_vencimento_acompanha_o_fechamento(mes, fechamento, vencimento, esperado):
    assert logica.data_vencimento(mes, fechamento, vencimento) == esperado


def test_compra_parcelada_se_espalha_pelas_faturas_seguintes():
    compra = Compra(1, 1, "Notebook", date(2026, 11, 3), dinheiro("300.00"), 3)

    faturas = logica.calcular_faturas([compra], [], fechamento=15, vencimento=25)

    assert [f.mes for f in faturas] == [date(2026, 11, 1), date(2026, 12, 1), date(2027, 1, 1)]
    assert [f.total for f in faturas] == [dinheiro("100.00")] * 3


# ---------------------------------------------------------------- limite e faturas

def test_limite_em_uso_soma_o_restante_de_todas_as_faturas():
    compras = [Compra(1, 1, "Notebook", date(2026, 11, 3), dinheiro("300.00"), 3)]
    pagamentos = [Pagamento(1, date(2026, 11, 1), dinheiro("60.00"))]

    faturas = logica.calcular_faturas(compras, pagamentos, 15, 25)

    assert logica.limite_em_uso(faturas) == dinheiro("240.00")


def test_compra_cancelada_nao_entra_nas_faturas():
    compra = Compra(1, 1, "Estornada", date(2026, 11, 3), dinheiro("90.00"), 1, cancelada=True)

    assert logica.calcular_faturas([compra], [], 15, 25) == []


def test_pagamento_maior_que_a_fatura_nao_deixa_restante_negativo():
    compra = Compra(1, 1, "Teste", date(2026, 11, 3), dinheiro("50.00"), 1)
    pagamentos = [Pagamento(1, date(2026, 11, 1), dinheiro("80.00"))]

    fatura = logica.calcular_faturas([compra], pagamentos, 15, 25)[0]

    assert fatura.restante == 0


def test_status_da_fatura():
    antes = logica.Fatura(date(2026, 10, 1), dinheiro("100"), dinheiro("0"), date(2026, 10, 25))
    assert antes.status(date(2026, 10, 20)) == "Aberta"
    assert antes.status(date(2026, 10, 26)) == "Vencida"
    assert logica.Fatura(date(2026, 10, 1), dinheiro("100"), dinheiro("100"), date(2026, 10, 25)) \
        .status(date(2026, 10, 26)) == "Paga"


# ---------------------------------------------------------------- orçamento

@pytest.mark.parametrize("usado, limite, esperado", [
    ("79.99", "100", EstadoOrcamento.NORMAL),
    ("80.00", "100", EstadoOrcamento.ALERTA),
    ("100.00", "100", EstadoOrcamento.ALERTA),   # exatamente no limite ainda é alerta
    ("100.01", "100", EstadoOrcamento.EXCEDIDO),
])
def test_estado_do_orcamento_usa_comparacao_exata(usado, limite, esperado):
    assert logica.estado_orcamento(dinheiro(usado), dinheiro(limite)) == esperado


def test_percentual_e_truncado_e_nao_arredondado():
    assert logica.percentual_usado(dinheiro("79.996"), dinheiro("100")) == dinheiro("79.99")


def test_percentual_com_limite_zero_nao_quebra():
    assert logica.percentual_usado(dinheiro("10"), dinheiro("0")) == 0


# ---------------------------------------------------------------- dashboard

def test_variacao_usa_base_absoluta_quando_o_anterior_e_negativo():
    assert logica.variacao_percentual(dinheiro("-50"), dinheiro("-100")) == dinheiro("50.0")


def test_variacao_sem_base_anterior_e_none():
    assert logica.variacao_percentual(dinheiro("10"), dinheiro("0")) is None
