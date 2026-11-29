# FinanTrack (versão Python)

[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Flask](https://img.shields.io/badge/Flask-3.x-000000?logo=flask&logoColor=white)](https://flask.palletsprojects.com/)
[![Tests](https://img.shields.io/badge/testes-56%20passando-brightgreen)](#testes)

Aplicação web de controle financeiro pessoal implementada em Python com Flask. Porta para Python
o backend do FinanTrack original (C#/Java) e reaproveita o frontend original (cores, tipografia,
layout de menu e cartões), com foco em regras de negócio testáveis e separadas da camada web.

## Funcionalidades

- **Dashboard** com resumo do mês e variação em relação ao período anterior
- **Transações** com listagem, criação, edição e exclusão; cada uma pode ser marcada como efetivada ou pendente, e a lista pode ser filtrada por mês e por categoria (inclusive a partir de um clique no painel)
- **Orçamentos** com estado por categoria (dentro do limite, em alerta ou estourado), percentual consumido e alteração do limite mensal de cada categoria de despesa
- **Cartões de crédito** com limite, limite em uso, datas de fechamento e vencimento de fatura
- **Compras parceladas**, com divisão automática das parcelas por mês de fatura
- **Pagamento de fatura** que atualiza o limite disponível do cartão
- **Autenticação simulada** para fins de demonstração, sem cadastro de usuários

## Stack

| Camada | Tecnologia |
|---|---|
| Linguagem | Python 3.11+ |
| Framework web | Flask 3 |
| Templates | Jinja2 |
| Testes | pytest 8 |
| Armazenamento | Em memória (`finantrack/dados.py`) |
| Frontend | HTML, CSS e fontes locais (Inter), sem CDN |

## Arquitetura

O projeto separa regras de negócio, modelos, persistência e apresentação:

```
app.py                      Ponto de entrada (cria a aplicação e sobe o servidor)
finantrack/
├── __init__.py             Fábrica da aplicação (criar_app), rotas, autenticação e filtros Jinja
├── logica.py               Regras de negócio puras, sem dependência de Flask
├── modelos.py              Dataclasses do domínio
├── dados.py                Repositório em memória, dados de exemplo e operações de escrita
├── static/                 CSS, fontes e ícones
└── templates/              Páginas Jinja2 (base, dashboard, cartões, orçamentos, transações)
tests/
├── test_logica.py          Testes unitários das regras de negócio
└── test_app.py             Testes de integração das rotas Flask
relatorio/                  Geração do relatório técnico (DOCX e PDF)
```

A função `criar_app(loja=...)` aceita um repositório injetável, o que permite usar outra
implementação de armazenamento nos testes ou em uma futura camada de banco de dados.

## Como executar

Requer Python 3.11 ou superior.

```powershell
git clone https://github.com/dandarasilva/FinanTrack-Python.git
cd FinanTrack-Python

python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

python app.py
```

Abra **http://localhost:5090** no navegador. Na tela de login, informe qualquer e-mail e qualquer
senha; não há cadastro.

A porta pode ser alterada pela variável de ambiente `PORT`:

```powershell
$env:PORT = "8000"; python app.py
```

> A porta 5080 é evitada de propósito: é a porta do frontend .NET do projeto original, e as duas
> versões podem rodar ao mesmo tempo.

## Demonstração online

Versão publicada, pronta para uso: **https://finantrack-vi7z.onrender.com/login**. Para entrar, basta
digitar qualquer e-mail e qualquer senha. A primeira abertura pode demorar um pouco mais.

A aplicação pode ser publicada no [Render](https://render.com) (plano gratuito) a partir do
arquivo `render.yaml`, sem configuração manual:

1. Crie uma conta no Render e conecte-a ao GitHub.
2. Em **New > Blueprint**, escolha este repositório.
3. Confirme. O Render instala as dependências e inicia a aplicação com `gunicorn`.

O endereço público aparece no painel do serviço (formato `https://finantrack-xxxx.onrender.com`).
No plano gratuito, o serviço "dorme" após ~15 minutos sem acesso. Para mantê-lo disponível, o
workflow `.github/workflows/keep-alive.yml` acessa a aplicação a cada 10 minutos pelo GitHub Actions.

## Testes

```powershell
pytest
```

A suíte cobre as regras de negócio (`test_logica.py`) e o comportamento das rotas, incluindo
autenticação, operações de compra e pagamento, edição de transações e limites (`test_app.py`).
Resultado atual: **56 testes passando** (38 de regras e 18 de rotas).

## Correspondência com o projeto original

| Python (`logica.py`) | Original (C#/Java) |
|---|---|
| `dividir_parcelas` | `InstallmentSplitter.split` |
| `mes_referencia`, `data_vencimento` | `InvoiceCalendar` |
| `limite_em_uso` | `CardLimitCalculator` |
| `estado_orcamento` | `BudgetState.of` |
| `percentual_usado` | `BudgetService.toResponse` |
| `variacao_percentual` | `DashboardService.change` |

## Limitações conhecidas

- **Sem persistência:** os dados ficam na memória do processo e voltam ao estado inicial ao reiniciar.
- **Sem autenticação real:** o login aceita qualquer credencial, por se tratar de demonstração.
- **Sem recursos de produção:** não há verificação de e-mail, recuperação de senha, metas, contas recorrentes nem exportação de relatórios.
- **Ícones externos removidos:** o app roda sem internet e sem CDNs.
- **Servidor de desenvolvimento:** `app.run(debug=True)` não deve ser usado em produção.

## Documentação complementar

- [`RESUMO_DO_TRABALHO.md`](RESUMO_DO_TRABALHO.md): resumo do trabalho realizado
- [`relatorio/Relatorio_FinanTrack.pdf`](relatorio/Relatorio_FinanTrack.pdf): relatório técnico completo
