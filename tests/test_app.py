"""Testes das rotas e das operações da loja, com dados fictícios fixos."""

from datetime import date
from decimal import Decimal

import pytest

from finantrack import criar_app, dados


@pytest.fixture
def loja():
    return dados.criar_loja(hoje=date(2026, 11, 28))


@pytest.fixture
def client(loja):
    app = criar_app(loja)
    app.config["TESTING"] = True
    return app.test_client()


def entrar(client):
    return client.post("/login", data={"email": "teste@exemplo.com", "senha": "qualquer"})


def test_rotas_protegidas_redirecionam_para_o_login(client):
    resposta = client.get("/")
    assert resposta.status_code == 302
    assert "/login" in resposta.headers["Location"]


def test_login_aceita_qualquer_senha_com_email_valido(client):
    resposta = entrar(client)
    assert resposta.status_code == 302
    assert client.get("/").status_code == 200


def test_login_recusa_email_invalido(client):
    resposta = client.post("/login", data={"email": "nao-e-email", "senha": "x"})
    assert resposta.status_code == 400
    assert "Informe um e-mail válido" in resposta.get_data(as_text=True)


def test_dashboard_mostra_totais_do_mes(client):
    entrar(client)
    corpo = client.get("/").get_data(as_text=True)
    assert "Saldo total" in corpo
    assert "Gastos por categoria" in corpo


def test_orcamento_com_limite_excedido_aparece_como_excedido(client):
    entrar(client)
    corpo = client.get("/orcamentos?mes=2026-11").get_data(as_text=True)
    assert "Limite excedido" in corpo  # Lazer: 279,90 contra limite de 200,00


def test_nova_compra_que_estoura_o_limite_mostra_erro(loja, client):
    entrar(client)
    cartao_id = loja.cartoes[0].id
    resposta = client.post(f"/cartoes/{cartao_id}/compras", data={
        "descricao": "Viagem", "valor": "9000,00", "parcelas": "1", "data": "2026-11-20",
    }, follow_redirects=True)
    assert "Limite insuficiente" in resposta.get_data(as_text=True)


def test_nova_compra_valida_entra_na_fatura(loja, client):
    entrar(client)
    antes = len(loja.compras)
    client.post(f"/cartoes/{loja.cartoes[0].id}/compras", data={
        "descricao": "Livro", "valor": "120,00", "parcelas": "2", "data": "2026-11-20",
    })
    assert len(loja.compras) == antes + 1
    assert loja.compras[-1].descricao == "Livro"


def test_pagamento_acima_do_restante_e_recusado(loja, client):
    entrar(client)
    cartao_id = loja.cartoes[0].id
    fatura = next(f for f in loja.faturas(loja.cartao(cartao_id)) if f.restante > 0)
    antes = len(loja.pagamentos)
    client.post(f"/cartoes/{cartao_id}/pagamentos", data={
        "mes": fatura.mes.isoformat(), "valor": str(fatura.restante + Decimal("1")),
    })
    assert len(loja.pagamentos) == antes  # nada foi registrado


def test_parse_de_valor_brasileiro():
    from finantrack import _decimal
    assert _decimal("1.234,56") == Decimal("1234.56")
    assert _decimal("1234.56") == Decimal("1234.56")


def test_formatacao_de_moeda():
    from finantrack import moeda
    assert moeda(Decimal("1234.5")) == "R$ 1.234,50"
    assert moeda(Decimal("-20")) == "-R$ 20,00"


def test_nova_transacao_aparece_na_lista(loja, client):
    entrar(client)
    client.post("/transacoes/nova", data={
        "descricao": "Venda de bolo", "valor": "150,00", "categoria_id": "2",
        "data": "2026-11-20", "efetivada": "on",
    })
    assert any(t.descricao == "Venda de bolo" and t.valor == Decimal("150.00") for t in loja.transacoes)
    assert b"Venda de bolo" in client.get("/transacoes").data


def test_transacao_sem_valor_valido_mostra_erro(loja, client):
    entrar(client)
    antes = len(loja.transacoes)
    resposta = client.post("/transacoes/nova", data={
        "descricao": "Teste", "valor": "", "categoria_id": "2", "data": "2026-11-20",
    }, follow_redirects=True)
    assert len(loja.transacoes) == antes
    assert "Informe um valor válido.".encode() in resposta.data


def test_editar_e_excluir_transacao(loja, client):
    entrar(client)
    alvo = loja.transacoes[0]
    client.post(f"/transacoes/{alvo.id}/editar", data={
        "descricao": "Bolsa ajustada", "valor": "2300,00", "categoria_id": "1",
        "data": "2026-11-05", "efetivada": "on",
    })
    assert alvo.descricao == "Bolsa ajustada"
    assert alvo.valor == Decimal("2300.00")
    client.post(f"/transacoes/{alvo.id}/excluir")
    assert alvo not in loja.transacoes


def test_definir_limite_cria_ou_altera_orcamento(loja, client):
    entrar(client)
    mes = date(2026, 11, 1)
    client.post("/orcamentos/4/limite", data={"mes": "2026-11", "limite": "650,00"})
    orc = next(o for o in loja.orcamentos if o.categoria_id == 4 and o.mes == mes)
    assert orc.limite == Decimal("650.00")
    antes = len(loja.orcamentos)
    client.post("/orcamentos/4/limite", data={"mes": "2026-11", "limite": "700"})
    assert len(loja.orcamentos) == antes
    assert orc.limite == Decimal("700")


def test_limite_de_categoria_de_receita_e_recusado(loja, client):
    entrar(client)
    antes = len(loja.orcamentos)
    client.post("/orcamentos/1/limite", data={"mes": "2026-11", "limite": "100"})
    assert len(loja.orcamentos) == antes


def test_paginas_de_edicao_renderizam(client):
    entrar(client)
    assert client.get("/transacoes").status_code == 200
    assert client.get("/orcamentos?mes=2026-11").status_code == 200


def test_dashboard_liga_categorias_e_movimentacoes(client):
    entrar(client)
    html = client.get("/").data.decode()
    assert "/transacoes?mes=" in html and "&amp;categoria=" in html
    assert "/transacoes#editar-" in html


def test_filtro_de_categoria_e_mes_nas_transacoes(loja, client):
    entrar(client)
    html = client.get("/transacoes?mes=2026-11&categoria=3").data.decode()
    assert "Limpar filtro" in html
    moradia = [t for t in loja.transacoes_do_mes(date(2026, 11, 1)) if t.categoria_id == 3]
    assert moradia and all(t.categoria_id == 3 for t in moradia)
    assert "Aluguel do apartamento" in html
    assert "Mercado do mês" not in html
