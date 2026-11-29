"""Aplicação web do FinanTrack (versão Python, com Flask)."""

from __future__ import annotations

import os
import re
from datetime import date
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from functools import wraps

from flask import (Flask, abort, current_app, flash, redirect, render_template,
                   request, session, url_for)

from . import dados, logica
from .logica import EstadoOrcamento

MENU = [
    ("/", "Dashboard"),
    ("/transacoes", "Transações"),
    ("/orcamentos", "Orçamentos"),
    ("/cartoes", "Cartões"),
]

MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho",
         "agosto", "setembro", "outubro", "novembro", "dezembro"]

EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def criar_app(loja: dados.Loja | None = None) -> Flask:
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.environ.get("FINANTRACK_SECRET", "desenvolvimento-local")
    app.extensions["loja"] = loja or dados.criar_loja()

    @app.context_processor
    def contexto_global():
        return {"menu": MENU, "hoje": date.today(), "estado_enum": EstadoOrcamento}

    app.jinja_env.filters["moeda"] = moeda
    app.jinja_env.filters["data"] = data_br
    app.jinja_env.filters["mes_nome"] = mes_por_extenso

    def exige_login(view):
        @wraps(view)
        def protegida(*args, **kwargs):
            if "usuario" not in session:
                return redirect(url_for("login", proxima=request.path))
            return view(*args, **kwargs)
        return protegida

    @app.get("/login")
    def login_form():
        if "usuario" in session:
            return redirect(url_for("dashboard"))
        return render_template("login.html", titulo="Entrar", erro=None, email="")

    @app.post("/login")
    def login():
        email = request.form.get("email", "").strip()
        senha = request.form.get("senha", "")
        if not EMAIL.match(email):
            erro = "Informe um e-mail válido."
        elif not senha:
            erro = "Informe a senha."
        else:
            # Demonstração: qualquer e-mail e senha entram. Não há cadastro nem verificação.
            # O usuário exibido é o personagem fictício dos dados de demonstração.
            session["usuario"] = {"email": email, "nome": "Rômulo de Araújo Silva"}
            return redirect(request.args.get("proxima") or url_for("dashboard"))
        return render_template("login.html", titulo="Entrar", erro=erro, email=email), 400

    @app.get("/sair")
    def sair():
        session.clear()
        return redirect(url_for("login_form"))

    @app.get("/")
    @exige_login
    def dashboard():
        loja = _loja()
        hoje = date.today()
        mes = logica.primeiro_dia(hoje)
        anterior = logica.adicionar_meses(mes, -1)
        receitas, despesas = loja.totais_do_mes(mes)
        receitas_ant, despesas_ant = loja.totais_do_mes(anterior)
        resultado, resultado_ant = receitas - despesas, receitas_ant - despesas_ant
        resumo = {
            "saldo": loja.saldo_total(),
            "receitas": receitas, "despesas": despesas, "resultado": resultado,
            "var_receitas": logica.variacao_percentual(receitas, receitas_ant),
            "var_despesas": logica.variacao_percentual(despesas, despesas_ant),
            "var_resultado": logica.variacao_percentual(resultado, resultado_ant),
        }
        recentes = sorted(loja.transacoes_do_mes(mes), key=lambda t: t.data, reverse=True)[:5]
        return render_template("dashboard.html", titulo="Dashboard", resumo=resumo,
                               gastos=loja.gastos_por_categoria(mes), recentes=recentes,
                               orcamentos=loja.orcamentos_do_mes(mes), mes=mes, loja=loja)

    @app.get("/transacoes")
    @exige_login
    def transacoes():
        loja = _loja()
        mes = _mes_da_url()
        base = loja.transacoes_do_mes(mes) if mes else list(loja.transacoes)
        categoria_filtro = None
        categoria_id = request.args.get("categoria", type=int)
        if categoria_id:
            categoria_filtro = next((c for c in loja.categorias if c.id == categoria_id), None)
            base = [t for t in base if t.categoria_id == categoria_id]
        lista = sorted(base, key=lambda t: t.data, reverse=True)
        return render_template("transacoes.html", titulo="Transações", transacoes=lista, loja=loja,
                               hoje_iso=date.today().isoformat(), mes=mes,
                               categoria_filtro=categoria_filtro)

    @app.get("/orcamentos")
    @exige_login
    def orcamentos():
        loja = _loja()
        mes = _mes_da_url() or logica.primeiro_dia(date.today())
        itens = loja.orcamentos_do_mes(mes)
        total_limite = sum((i["limite"] for i in itens), Decimal("0"))
        total_usado = sum((i["usado"] for i in itens), Decimal("0"))
        return render_template("orcamentos.html", titulo="Orçamentos", mes=mes, itens=itens,
                               total_limite=total_limite, total_usado=total_usado,
                               mes_anterior=_texto_mes(logica.adicionar_meses(mes, -1)),
                               mes_seguinte=_texto_mes(logica.adicionar_meses(mes, 1)))

    @app.get("/cartoes")
    @exige_login
    def cartoes():
        loja = _loja()
        return render_template("cartoes.html", titulo="Cartões", loja=loja)

    @app.get("/cartoes/<int:cartao_id>")
    @exige_login
    def cartao(cartao_id: int):
        loja = _loja()
        cartao_obj = _cartao_ou_404(loja, cartao_id)
        faturas = loja.faturas(cartao_obj)
        compras = sorted((c for c in loja.compras if c.cartao_id == cartao_id),
                         key=lambda c: c.data, reverse=True)
        em_uso = logica.limite_em_uso(faturas)
        return render_template("cartao.html", titulo=cartao_obj.apelido, cartao=cartao_obj,
                               faturas=faturas, compras=compras, em_uso=em_uso,
                               disponivel=cartao_obj.limite - em_uso,
                               percentual=logica.percentual_usado(em_uso, cartao_obj.limite),
                               hoje_iso=date.today().isoformat())

    @app.post("/cartoes/<int:cartao_id>/compras")
    @exige_login
    def nova_compra(cartao_id: int):
        loja = _loja()
        _cartao_ou_404(loja, cartao_id)
        try:
            loja.adicionar_compra(
                cartao_id,
                descricao=request.form.get("descricao", ""),
                total=_decimal(request.form.get("valor", "")),
                parcelas=int(request.form.get("parcelas", "1") or 1),
                data=date.fromisoformat(request.form.get("data", "")),
            )
            flash("Compra registrada.", "ok")
        except (ValueError, InvalidOperation) as erro:
            flash(str(erro) if str(erro) else "Revise os dados da compra.", "erro")
        return redirect(url_for("cartao", cartao_id=cartao_id))

    @app.post("/cartoes/<int:cartao_id>/pagamentos")
    @exige_login
    def pagar(cartao_id: int):
        loja = _loja()
        _cartao_ou_404(loja, cartao_id)
        try:
            mes = date.fromisoformat((request.form.get("mes") or "")[:7] + "-01")
            loja.pagar_fatura(cartao_id, mes, _decimal(request.form.get("valor", "")))
            flash("Pagamento registrado.", "ok")
        except (ValueError, InvalidOperation) as erro:
            flash(str(erro) if str(erro) else "Revise o pagamento.", "erro")
        return redirect(url_for("cartao", cartao_id=cartao_id))

    @app.post("/transacoes/nova")
    @exige_login
    def nova_transacao():
        loja = _loja()
        try:
            loja.adicionar_transacao(**_dados_transacao())
            flash("Transação registrada.", "ok")
        except ValueError as erro:
            flash(str(erro), "erro")
        return redirect(url_for("transacoes"))

    @app.post("/transacoes/<int:transacao_id>/editar")
    @exige_login
    def editar_transacao(transacao_id: int):
        loja = _loja()
        try:
            loja.editar_transacao(transacao_id, **_dados_transacao())
            flash("Transação atualizada.", "ok")
        except ValueError as erro:
            flash(str(erro), "erro")
        return redirect(url_for("transacoes"))

    @app.post("/transacoes/<int:transacao_id>/excluir")
    @exige_login
    def excluir_transacao(transacao_id: int):
        loja = _loja()
        try:
            loja.excluir_transacao(transacao_id)
            flash("Transação excluída.", "ok")
        except ValueError as erro:
            flash(str(erro), "erro")
        return redirect(url_for("transacoes"))

    @app.post("/orcamentos/<int:categoria_id>/limite")
    @exige_login
    def definir_limite(categoria_id: int):
        loja = _loja()
        try:
            mes = _mes_do_formulario()
            loja.definir_limite(categoria_id, mes, _valor_do_formulario("limite"))
            flash("Limite atualizado.", "ok")
        except ValueError as erro:
            flash(str(erro), "erro")
            mes = None
        destino = _texto_mes(mes) if mes else None
        return redirect(url_for("orcamentos", mes=destino) if destino else url_for("orcamentos"))

    return app


# ---------------------------------------------------------------- auxiliares

def _loja() -> dados.Loja:
    return current_app.extensions["loja"]


def _cartao_ou_404(loja: dados.Loja, cartao_id: int):
    try:
        return loja.cartao(cartao_id)
    except StopIteration:
        abort(404)


def _valor_do_formulario(campo: str) -> Decimal:
    try:
        return _decimal(request.form.get(campo, ""))
    except InvalidOperation:
        raise ValueError("Informe um valor válido.")


def _mes_do_formulario() -> date:
    try:
        return date.fromisoformat((request.form.get("mes") or "")[:7] + "-01")
    except ValueError:
        raise ValueError("Informe um mês válido.")


def _dados_transacao() -> dict:
    """Campos do formulário de transação, já convertidos. Erros saem como ValueError em português."""
    try:
        categoria_id = int(request.form.get("categoria_id", ""))
    except ValueError:
        raise ValueError("Escolha uma categoria válida.")
    try:
        data = date.fromisoformat(request.form.get("data", ""))
    except ValueError:
        raise ValueError("Informe uma data válida.")
    return {
        "descricao": request.form.get("descricao", ""),
        "valor": _valor_do_formulario("valor"),
        "categoria_id": categoria_id,
        "data": data,
        "efetivada": request.form.get("efetivada") == "on",
    }


def _mes_da_url() -> date | None:
    texto = request.args.get("mes")
    if not texto:
        return None
    try:
        return date.fromisoformat(texto + "-01") if len(texto) == 7 else None
    except ValueError:
        return None


def _texto_mes(mes: date) -> str:
    """Formato usado na URL: AAAA-MM."""
    return mes.strftime("%Y-%m")


def _decimal(texto: str) -> Decimal:
    """Aceita '1.234,56' e '1234.56'."""
    texto = texto.strip().replace(" ", "")
    if "," in texto:
        texto = texto.replace(".", "").replace(",", ".")
    return Decimal(texto)


def moeda(valor) -> str:
    valor = Decimal(valor).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    texto = f"{abs(valor):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"-R$ {texto}" if valor < 0 else f"R$ {texto}"


def data_br(valor) -> str:
    return valor.strftime("%d/%m/%Y")


def mes_por_extenso(valor: date) -> str:
    return f"{MESES[valor.month - 1].capitalize()} de {valor.year}"
