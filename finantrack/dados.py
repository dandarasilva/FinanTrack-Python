"""Armazenamento em memória e dados fictícios de demonstração.

Os dados ficam na memória do processo: ao reiniciar o servidor, voltam ao estado inicial.
Todos os valores são inventados, apenas para mostrar o sistema funcionando.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal

from . import logica
from .modelos import Cartao, Categoria, Compra, Orcamento, Pagamento, Transacao


@dataclass
class Loja:
    saldo_inicial: Decimal
    categorias: list[Categoria] = field(default_factory=list)
    transacoes: list[Transacao] = field(default_factory=list)
    orcamentos: list[Orcamento] = field(default_factory=list)
    cartoes: list[Cartao] = field(default_factory=list)
    compras: list[Compra] = field(default_factory=list)
    pagamentos: list[Pagamento] = field(default_factory=list)
    _ultimo_id: int = 0

    def _novo_id(self) -> int:
        self._ultimo_id += 1
        return self._ultimo_id

    # ---- consultas

    def categoria(self, categoria_id: int) -> Categoria:
        return next(c for c in self.categorias if c.id == categoria_id)

    def cartao(self, cartao_id: int) -> Cartao:
        return next(c for c in self.cartoes if c.id == cartao_id)

    def transacoes_do_mes(self, mes: date) -> list[Transacao]:
        return [t for t in self.transacoes if logica.primeiro_dia(t.data) == mes]

    def totais_do_mes(self, mes: date) -> tuple[Decimal, Decimal]:
        """Receitas e despesas efetivadas do mês. Pendentes ficam de fora do resultado."""
        receitas = Decimal("0")
        despesas = Decimal("0")
        for t in self.transacoes_do_mes(mes):
            if not t.efetivada:
                continue
            if self.categoria(t.categoria_id).tipo == "receita":
                receitas += t.valor
            else:
                despesas += t.valor
        return receitas, despesas

    def saldo_total(self) -> Decimal:
        """Posição atual da conta: saldo inicial mais tudo que já foi efetivado."""
        saldo = self.saldo_inicial
        for t in self.transacoes:
            if not t.efetivada:
                continue
            sinal = 1 if self.categoria(t.categoria_id).tipo == "receita" else -1
            saldo += sinal * t.valor
        return saldo

    def gastos_por_categoria(self, mes: date) -> list[tuple[Categoria, Decimal, Decimal]]:
        """Despesas efetivadas agrupadas por categoria, da maior para a menor."""
        totais: dict[int, Decimal] = {}
        for t in self.transacoes_do_mes(mes):
            categoria = self.categoria(t.categoria_id)
            if t.efetivada and categoria.tipo == "despesa":
                totais[categoria.id] = totais.get(categoria.id, Decimal("0")) + t.valor
        soma = sum(totais.values(), Decimal("0"))
        resultado = [
            (self.categoria(cid), valor, logica.percentual_da_parte(valor, soma))
            for cid, valor in totais.items()
        ]
        return sorted(resultado, key=lambda item: item[1], reverse=True)

    def usado_no_orcamento(self, categoria_id: int, mes: date) -> Decimal:
        """Orçamento mede o comprometido: inclui despesas pendentes, não só as efetivadas."""
        return sum(
            (t.valor for t in self.transacoes_do_mes(mes)
             if t.categoria_id == categoria_id and self.categoria(t.categoria_id).tipo == "despesa"),
            Decimal("0"),
        )

    def orcamentos_do_mes(self, mes: date) -> list[dict]:
        itens = []
        for orc in self.orcamentos:
            if orc.mes != mes:
                continue
            usado = self.usado_no_orcamento(orc.categoria_id, mes)
            itens.append({
                "categoria": self.categoria(orc.categoria_id),
                "limite": orc.limite,
                "usado": usado,
                "restante": orc.limite - usado,
                "percentual": logica.percentual_usado(usado, orc.limite),
                "estado": logica.estado_orcamento(usado, orc.limite),
            })
        return sorted(itens, key=lambda item: item["categoria"].nome)

    def faturas(self, cartao: Cartao) -> list[logica.Fatura]:
        compras = [c for c in self.compras if c.cartao_id == cartao.id]
        pagamentos = [p for p in self.pagamentos if p.cartao_id == cartao.id]
        return logica.calcular_faturas(compras, pagamentos, cartao.fechamento, cartao.vencimento)

    def limite_em_uso(self, cartao: Cartao) -> Decimal:
        return logica.limite_em_uso(self.faturas(cartao))

    # ---- operações

    def adicionar_compra(self, cartao_id: int, descricao: str, total: Decimal,
                         parcelas: int, data: date) -> Compra:
        cartao = self.cartao(cartao_id)
        if not descricao.strip():
            raise ValueError("Informe a descrição da compra.")
        if total <= 0:
            raise ValueError("O valor da compra precisa ser maior que zero.")
        if not 1 <= parcelas <= 24:
            raise ValueError("A compra pode ser parcelada de 1 a 24 vezes.")
        if self.limite_em_uso(cartao) + total > cartao.limite:
            raise ValueError("Limite insuficiente para esta compra.")
        compra = Compra(self._novo_id(), cartao_id, descricao.strip(), data, total, parcelas)
        self.compras.append(compra)
        return compra

    def pagar_fatura(self, cartao_id: int, mes: date, valor: Decimal) -> None:
        cartao = self.cartao(cartao_id)
        fatura = next((f for f in self.faturas(cartao) if f.mes == mes), None)
        if fatura is None:
            raise ValueError("Fatura não encontrada.")
        if valor <= 0:
            raise ValueError("O valor do pagamento precisa ser maior que zero.")
        if valor > fatura.restante:
            raise ValueError("O pagamento é maior que o valor restante da fatura.")
        self.pagamentos.append(Pagamento(cartao_id, mes, valor))


    def _validar_categoria(self, categoria_id: int) -> Categoria:
        try:
            return self.categoria(categoria_id)
        except StopIteration:
            raise ValueError("Escolha uma categoria válida.")

    def _transacao(self, transacao_id: int) -> Transacao:
        try:
            return next(t for t in self.transacoes if t.id == transacao_id)
        except StopIteration:
            raise ValueError("Transação não encontrada.")

    def _validar_transacao(self, descricao: str, valor: Decimal, categoria_id: int) -> str:
        if not descricao.strip():
            raise ValueError("Informe a descrição da transação.")
        if valor <= 0:
            raise ValueError("O valor precisa ser maior que zero.")
        self._validar_categoria(categoria_id)
        return descricao.strip()

    def adicionar_transacao(self, descricao: str, valor: Decimal, categoria_id: int,
                            data: date, efetivada: bool) -> Transacao:
        descricao = self._validar_transacao(descricao, valor, categoria_id)
        transacao = Transacao(self._novo_id(), data, descricao, valor, categoria_id, efetivada)
        self.transacoes.append(transacao)
        return transacao

    def editar_transacao(self, transacao_id: int, descricao: str, valor: Decimal,
                         categoria_id: int, data: date, efetivada: bool) -> None:
        descricao = self._validar_transacao(descricao, valor, categoria_id)
        transacao = self._transacao(transacao_id)
        transacao.descricao, transacao.valor = descricao, valor
        transacao.categoria_id, transacao.data, transacao.efetivada = categoria_id, data, efetivada

    def excluir_transacao(self, transacao_id: int) -> None:
        transacao = self._transacao(transacao_id)
        self.transacoes.remove(transacao)

    def definir_limite(self, categoria_id: int, mes: date, limite: Decimal) -> None:
        """Cria o orçamento do mês ou altera o limite existente."""
        categoria = self._validar_categoria(categoria_id)
        if categoria.tipo != "despesa":
            raise ValueError("Orçamentos valem só para categorias de despesa.")
        if limite <= 0:
            raise ValueError("O limite precisa ser maior que zero.")
        existente = next((o for o in self.orcamentos
                          if o.categoria_id == categoria_id and o.mes == mes), None)
        if existente:
            existente.limite = limite
        else:
            self.orcamentos.append(Orcamento(self._novo_id(), categoria_id, mes, limite))


def criar_loja(hoje: date | None = None) -> Loja:
    """Monta a loja com dados fictícios relativos ao mês atual.

    Personagem fictício: Rômulo de Araújo Silva, estudante de tecnologia que faz estágio,
    divide um apartamento alugado e tem um cartão de crédito. Nenhum dado é real.
    """
    hoje = hoje or date.today()
    mes = logica.primeiro_dia(hoje)
    mes_anterior = logica.adicionar_meses(mes, -1)

    def em(mes_ref: date, dia: int) -> date:
        data = logica.dia_do_mes(mes_ref, dia)
        return min(data, hoje) if mes_ref == mes else data  # nada no futuro

    loja = Loja(saldo_inicial=Decimal("3500.00"))

    loja.categorias = [
        Categoria(1, "Estágio", "#20C997", "receita"),
        Categoria(2, "Freelance", "#4DA3FF", "receita"),
        Categoria(3, "Moradia", "#7C4DFF", "despesa"),
        Categoria(4, "Alimentação", "#FFB547", "despesa"),
        Categoria(5, "Transporte", "#FF647C", "despesa"),
        Categoria(6, "Lazer", "#B14DDB", "despesa"),
        Categoria(7, "Compras", "#B39BFF", "despesa"),
        Categoria(8, "Educação", "#2EC4B6", "despesa"),
    ]

    D = Decimal
    seed = [
        # descricao, valor, categoria_id, data, efetivada
        ("Bolsa de estágio", D("2200.00"), 1, em(mes_anterior, 5), True),
        ("Site para a padaria do bairro", D("450.00"), 2, em(mes_anterior, 20), True),
        ("Aluguel do apartamento", D("1200.00"), 3, em(mes_anterior, 10), True),
        ("Mensalidade da faculdade", D("450.00"), 8, em(mes_anterior, 5), True),
        ("Mercado do mês", D("480.45"), 4, em(mes_anterior, 7), True),
        ("Lanche na faculdade", D("96.00"), 4, em(mes_anterior, 18), True),
        ("Show com amigos", D("120.00"), 6, em(mes_anterior, 22), True),
        ("Bolsa de estágio", D("2200.00"), 1, em(mes, 5), True),
        ("Site para a padaria (1ª parcela)", D("450.00"), 2, em(mes, 12), True),
        ("Aluguel do apartamento", D("1200.00"), 3, em(mes, 10), True),
        ("Mensalidade da faculdade", D("450.00"), 8, em(mes, 5), True),
        ("Mercado do mês", D("310.80"), 4, em(mes, 8), True),
        ("Café e almoço", D("89.90"), 4, em(mes, 3), True),
        ("Combustível do carro", D("250.00"), 5, em(mes, 4), True),
        ("Uber até o estágio", D("42.30"), 5, em(mes, 9), True),
        ("Cinema com amigos", D("80.00"), 6, em(mes, 6), True),
        ("Jogo novo", D("199.90"), 6, em(mes, 10), False),
        ("Site para a padaria (2ª parcela)", D("450.00"), 2, em(mes, 26), False),
    ]
    loja.transacoes = [
        Transacao(loja._novo_id(), data, descricao, valor, categoria_id, efetivada)
        for descricao, valor, categoria_id, data, efetivada in seed
    ]

    loja.orcamentos = [
        Orcamento(loja._novo_id(), 3, mes, D("1300.00")),  # Moradia
        Orcamento(loja._novo_id(), 4, mes, D("500.00")),   # Alimentação
        Orcamento(loja._novo_id(), 5, mes, D("300.00")),   # Transporte
        Orcamento(loja._novo_id(), 6, mes, D("200.00")),   # Lazer
        Orcamento(loja._novo_id(), 8, mes, D("500.00")),   # Educação
    ]

    loja.cartoes = [Cartao(loja._novo_id(), "Cartão Visa do Rômulo", "1234", "Visa",
                           fechamento=15, vencimento=25, limite=D("8000.00"))]
    cartao = loja.cartoes[0]
    loja.compras = [
        Compra(loja._novo_id(), cartao.id, "Notebook para a faculdade (12x)", em(mes, 3), D("4800.00"), 12),
        Compra(loja._novo_id(), cartao.id, "Mercado online", em(mes, 4), D("350.00"), 1),
        Compra(loja._novo_id(), cartao.id, "Fone e teclado", em(mes_anterior, 5), D("600.00"), 1),
    ]
    loja.pagamentos = [Pagamento(cartao.id, mes_anterior, D("400.00"))]
    return loja
