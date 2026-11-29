"""Regras de negócio do FinanTrack.

Porte das regras do backend Java (InstallmentSplitter, InvoiceCalendar, BudgetState,
CardLimitCalculator, BudgetService, DashboardService). Cada função é pura: recebe dados
e devolve resultado, sem acessar banco ou tela. Isso facilita testar cada regra isolada.
"""

from __future__ import annotations

import calendar
from dataclasses import dataclass
from datetime import date
from decimal import ROUND_DOWN, ROUND_HALF_UP, Decimal
from enum import Enum
from typing import Iterable, Optional

from .modelos import Compra, Pagamento

CENTAVO = Decimal("0.01")
UM_DECIMO = Decimal("0.1")
CEM = Decimal("100")
PERCENTUAL_ALERTA = Decimal("80")


# ---------------------------------------------------------------- parcelas

def dividir_parcelas(total: Decimal, quantidade: int) -> list[Decimal]:
    """Divide o total em parcelas de centavos exatos.

    A diferença do arredondamento vai para a primeira parcela, então a soma é sempre o total.
    Devolve lista vazia se o total não comporta ao menos um centavo por parcela.
    """
    if quantidade < 1:
        raise ValueError("A quantidade de parcelas deve ser pelo menos 1.")
    regular = (total / quantidade).quantize(CENTAVO, rounding=ROUND_DOWN)
    if regular == 0:
        return []
    primeira = total - regular * (quantidade - 1)
    return [primeira] + [regular] * (quantidade - 1)


# ---------------------------------------------------------------- datas de fatura

def primeiro_dia(data: date) -> date:
    return data.replace(day=1)


def adicionar_meses(mes: date, quantidade: int) -> date:
    """Soma meses a uma data que cai no dia 1; trata a virada de ano."""
    indice = mes.year * 12 + (mes.month - 1) + quantidade
    return date(indice // 12, indice % 12 + 1, 1)


def dia_do_mes(mes: date, dia: int) -> date:
    """Dia inexistente no mês (ex.: 31 em fevereiro) vira o último dia do mês."""
    ultimo = calendar.monthrange(mes.year, mes.month)[1]
    return date(mes.year, mes.month, min(dia, ultimo))


def data_fechamento(mes: date, dia_fechamento: int) -> date:
    return dia_do_mes(mes, dia_fechamento)


def mes_referencia(data_compra: date, dia_fechamento: int) -> date:
    """Compra até o dia do fechamento (inclusive) entra na fatura do mês; depois, na seguinte."""
    mes = primeiro_dia(data_compra)
    if data_compra > data_fechamento(mes, dia_fechamento):
        return adicionar_meses(mes, 1)
    return mes


def data_vencimento(mes: date, dia_fechamento: int, dia_vencimento: int) -> date:
    """Vencimento depois do fechamento cai no mesmo mês; caso contrário, no seguinte."""
    base = mes if dia_vencimento > dia_fechamento else adicionar_meses(mes, 1)
    return dia_do_mes(base, dia_vencimento)


# ---------------------------------------------------------------- faturas e limite

@dataclass(frozen=True)
class Fatura:
    mes: date
    total: Decimal
    pago: Decimal
    vencimento: date

    @property
    def restante(self) -> Decimal:
        return max(self.total - self.pago, Decimal("0"))

    def status(self, hoje: date) -> str:
        if self.restante == 0:
            return "Paga"
        if hoje > self.vencimento:
            return "Vencida"
        return "Aberta"


def calcular_faturas(compras: Iterable[Compra], pagamentos: Iterable[Pagamento],
                     fechamento: int, vencimento: int) -> list[Fatura]:
    """Distribui cada compra nas faturas: a parcela i cai i meses depois da primeira fatura."""
    totais: dict[date, Decimal] = {}
    for compra in compras:
        if compra.cancelada:
            continue
        primeira = mes_referencia(compra.data, fechamento)
        for indice, parcela in enumerate(dividir_parcelas(compra.total, compra.parcelas)):
            mes = adicionar_meses(primeira, indice)
            totais[mes] = totais.get(mes, Decimal("0")) + parcela

    pagos: dict[date, Decimal] = {}
    for pagamento in pagamentos:
        pagos[pagamento.mes] = pagos.get(pagamento.mes, Decimal("0")) + pagamento.valor

    return [
        Fatura(mes, total, pagos.get(mes, Decimal("0")), data_vencimento(mes, fechamento, vencimento))
        for mes, total in sorted(totais.items())
    ]


def limite_em_uso(faturas: Iterable[Fatura]) -> Decimal:
    """Soma do que falta pagar em cada fatura, inclusive das parcelas futuras."""
    return sum((fatura.restante for fatura in faturas), Decimal("0"))


# ---------------------------------------------------------------- orçamento

class EstadoOrcamento(Enum):
    NORMAL = "Dentro do limite"
    ALERTA = "Perto do limite"
    EXCEDIDO = "Limite excedido"


def estado_orcamento(usado: Decimal, limite: Decimal) -> EstadoOrcamento:
    """Compara por multiplicação, sem arredondar: 79,99% é normal e 100,01% excedeu."""
    usado_x100 = usado * CEM
    if usado_x100 > limite * CEM:
        return EstadoOrcamento.EXCEDIDO
    if usado_x100 >= limite * PERCENTUAL_ALERTA:
        return EstadoOrcamento.ALERTA
    return EstadoOrcamento.NORMAL


def percentual_usado(usado: Decimal, limite: Decimal) -> Decimal:
    """Percentual truncado para exibição: 79,996% nunca aparece como 80,00%."""
    if limite == 0:
        return Decimal("0")
    return (usado * CEM / limite).quantize(CENTAVO, rounding=ROUND_DOWN)


# ---------------------------------------------------------------- dashboard

def variacao_percentual(atual: Decimal, anterior: Decimal) -> Optional[Decimal]:
    """Usa o valor absoluto da base, pois o resultado anterior pode ser negativo."""
    if anterior == 0:
        return None
    return ((atual - anterior) / abs(anterior) * CEM).quantize(UM_DECIMO, rounding=ROUND_HALF_UP)


def percentual_da_parte(parte: Decimal, total: Decimal) -> Decimal:
    if total == 0:
        return Decimal("0")
    return (parte / total * CEM).quantize(UM_DECIMO, rounding=ROUND_HALF_UP)
