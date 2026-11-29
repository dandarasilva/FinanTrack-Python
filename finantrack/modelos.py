"""Estruturas de dados do FinanTrack (versão Python).

Cada classe corresponde a uma entidade do projeto original (Java/C#), com os mesmos campos
essenciais. Valores monetários usam ``Decimal`` para evitar erros de arredondamento de ``float``.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal


@dataclass
class Categoria:
    id: int
    nome: str
    cor: str
    tipo: str  # "receita" ou "despesa"


@dataclass
class Transacao:
    id: int
    data: date
    descricao: str
    valor: Decimal
    categoria_id: int
    efetivada: bool  # False = pendente: ainda não entrou no saldo


@dataclass
class Orcamento:
    id: int
    categoria_id: int
    mes: date  # sempre o dia 1 do mês de referência
    limite: Decimal


@dataclass
class Cartao:
    id: int
    apelido: str
    final: str
    bandeira: str
    fechamento: int  # dia do mês em que a fatura fecha
    vencimento: int  # dia do mês em que a fatura vence
    limite: Decimal


@dataclass
class Compra:
    id: int
    cartao_id: int
    descricao: str
    data: date
    total: Decimal
    parcelas: int
    cancelada: bool = False


@dataclass
class Pagamento:
    cartao_id: int
    mes: date  # mês da fatura paga
    valor: Decimal
