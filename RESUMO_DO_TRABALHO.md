# Resumo do trabalho

Este arquivo resume o que foi feito no projeto e separa as tarefas realizadas.

## Visão geral

O FinanTrack é um sistema de finanças pessoais. O projeto original (`FinanTrack-main`) tem backend em
Java com Spring Boot e frontend em C# com Blazor. Esta pasta (`FinanTrack-Python`) é uma versão
reduzida em Python com Flask, que reaproveita o design do frontend original e as regras de negócio
do backend.

Os dados são fictícios. O personagem da demonstração é Rômulo de Araújo Silva, um estudante que faz
estágio, paga aluguel e tem um cartão de crédito.

## Tarefas realizadas

### 1. Identificação de lógica e estruturas de dados (projeto original)

- Localização dos trechos com lógica de programação nos serviços do backend.
- Identificação das estruturas de dados usadas: mapas, listas, records, enums, entidades JPA e pipelines de Streams.
- Seleção de seis pontos de lógica para o relatório: divisão de parcelas, datas de fatura, limite do cartão,
  limitador de requisições, estado do orçamento e dashboard.

### 2. Preparação do projeto original para entrega

- Análise de como o login afeta a avaliação. Decidiu-se manter o login e oferecer a demonstração pública.
- Ajuste do `README.md` com um bloco "Para avaliação", indicando que a demonstração aceita qualquer e-mail e senha.
- Verificação de que o login local depende do backend na porta 8080, o que explica a mensagem de erro de conexão.

### 3. Versão Python (`FinanTrack-Python`)

- **Regras de negócio** (`finantrack/logica.py`): divisão de parcelas em centavos, cálculo de datas de fatura,
  limite em uso do cartão, estado do orçamento, percentuais e variações do dashboard.
- **Estruturas de dados** (`finantrack/modelos.py`): dataclasses para categoria, transação, orçamento,
  cartão, compra e pagamento.
- **Armazenamento e operações** (`finantrack/dados.py`): armazenamento em memória, dados fictícios,
  registro de compra com verificação de limite e pagamento de fatura.
- **Aplicação web** (`finantrack/__init__.py`): login, rotas do dashboard, transações, orçamentos e cartões,
  e formatação de moeda e datas no padrão brasileiro.
- **Interface** (`finantrack/templates/` e `finantrack/static/css/`): telas em Jinja2 com o CSS original
  (`app.css`) e a camada de layout criada para o porte (`ui.css`), com as mesmas cores do tema original.
- **Testes** (`tests/`): 48 testes das regras e das rotas, incluindo casos portados dos testes Java.
- **Documentação**: `README.md` com instruções de execução e tabela de correspondência com o original.
- **Ambiente**: Python 3.12 instalado, ambiente virtual em `.venv` e dependências em `requirements.txt`.
- **Demonstração**: servidor na porta 5090, com dados do personagem fictício.

## Como executar

```powershell
cd C:\Users\romul\Documents\GitHub\FinanTrack-Python
.\.venv\Scripts\Activate.ps1
python app.py
```

Abra http://localhost:5090 e entre com qualquer e-mail e senha.

Para rodar os testes:

```powershell
pytest
```

## Limitações conhecidas

- Os dados ficam em memória e voltam ao estado inicial ao reiniciar o servidor.
- Não foram portadas as metas, as contas recorrentes, os relatórios, o cadastro e a recuperação de senha.
- Os ícones do MudBlazor não foram portados.
- O layout para celular foi escrito, mas não foi testado em tela pequena.
