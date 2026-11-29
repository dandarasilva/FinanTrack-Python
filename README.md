# FinanTrack (versão Python)

Versão do FinanTrack em Python, com Flask. Reaproveita o design do frontend original
(cores, tipografia, layout de menu e cartões) e porta as regras de negócio do backend.

## Como executar

Requer Python 3.11 ou superior.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```

Abra **http://localhost:5090** no navegador. Na tela de login, digite qualquer e-mail
e qualquer senha. Não há cadastro.

Os dados são fictícios, ficam na memória do processo e voltam ao estado inicial ao reiniciar.

## Testes

```powershell
pytest
```

## Estrutura

| Arquivo | Conteúdo |
|---|---|
| `finantrack/logica.py` | Regras de negócio: divisão de parcelas, datas de fatura, limite, estado do orçamento |
| `finantrack/modelos.py` | Estruturas de dados (dataclasses) |
| `finantrack/dados.py` | Armazenamento em memória, dados fictícios e operações (nova compra, pagamento) |
| `finantrack/__init__.py` | Rotas Flask, login e formatação de moeda e datas |
| `finantrack/templates/` | Páginas HTML (Jinja2) |
| `finantrack/static/css/` | `app.css` e `fonts.css` vindos do frontend original; `ui.css` com o layout do porte |
| `tests/` | Testes das regras e das rotas |

## Correspondência com o projeto original

| Python | Original (C#/Java) |
|---|---|
| `logica.dividir_parcelas` | `InstallmentSplitter.split` |
| `logica.mes_referencia`, `data_vencimento` | `InvoiceCalendar` |
| `logica.limite_em_uso` | `CardLimitCalculator` |
| `logica.estado_orcamento` | `BudgetState.of` |
| `logica.percentual_usado` | `BudgetService.toResponse` |
| `logica.variacao_percentual` | `DashboardService.change` |

## Limitações desta versão

- Sem banco de dados: os dados são perdidos ao reiniciar.
- Sem verificação de e-mail, recuperação de senha, metas, contas recorrentes nem relatórios.
- Ícones não foram incluídos, para o app funcionar sem internet e sem fontes externas.
