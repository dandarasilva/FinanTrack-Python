"""Gera o relatório final do projeto FinanTrack em formato .docx, seguindo as regras da ABNT.

Formatação: margens esquerda e superior de 3 cm, direita e inferior de 2 cm; Arial 12 no texto;
espaçamento 1,5; parágrafos com recuo de 1,25 cm, justificados e com 10 pt depois.
Tabelas e código usam fonte menor, o que a ABNT permite nesses casos.

Uso: python gerar_relatorio.py  (gera Relatorio_FinanTrack.docx nesta mesma pasta)
"""

import os
import re

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

SAIDA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Relatorio_FinanTrack.docx")
FONTE = "Arial"


# ---------------------------------------------------------------- formatação base

def fixar_fonte(elemento, nome):
    """Remove temas de fonte do estilo ou da run para que o nome escolhido seja usado de fato.

    ``elemento`` é o XML do estilo (``estilo.element``) ou da run (``run._r``).
    """
    rpr = elemento.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    for atributo in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
        if rfonts.get(qn(atributo)) is not None:
            del rfonts.attrib[qn(atributo)]
    for atributo in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rfonts.set(qn(atributo), nome)


doc = Document()

secao = doc.sections[0]
secao.page_width, secao.page_height = Cm(21), Cm(29.7)
secao.top_margin = Cm(3)
secao.left_margin = Cm(3)
secao.right_margin = Cm(2)
secao.bottom_margin = Cm(2)
secao.different_first_page_header_footer = True  # capa e folha de rosto sem número

normal = doc.styles["Normal"]
normal.font.name = FONTE
normal.font.size = Pt(12)
fixar_fonte(normal.element, FONTE)
pf = normal.paragraph_format
pf.line_spacing = 1.5
pf.space_after = Pt(10)
pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
pf.first_line_indent = Cm(1.25)

for nome_estilo in ("Heading 1", "Heading 2"):
    estilo = doc.styles[nome_estilo]
    estilo.font.name = FONTE
    estilo.font.size = Pt(12)
    estilo.font.bold = True
    estilo.font.italic = False
    estilo.font.color.rgb = RGBColor(0, 0, 0)
    fixar_fonte(estilo.element, FONTE)
    fpf = estilo.paragraph_format
    fpf.line_spacing = 1.5
    fpf.space_before = Pt(12)
    fpf.space_after = Pt(10)
    fpf.first_line_indent = Cm(0)
    fpf.alignment = WD_ALIGN_PARAGRAPH.LEFT
    fpf.keep_with_next = True


def campo(paragrafo, instrucao, texto_inicial=""):
    """Insere um campo do Word (PAGE, TOC...) no parágrafo."""
    r1 = paragrafo.add_run()
    b = OxmlElement("w:fldChar")
    b.set(qn("w:fldCharType"), "begin")
    r1._r.append(b)
    r2 = paragrafo.add_run()
    it = OxmlElement("w:instrText")
    it.set(qn("xml:space"), "preserve")
    it.text = instrucao
    r2._r.append(it)
    r3 = paragrafo.add_run()
    s = OxmlElement("w:fldChar")
    s.set(qn("w:fldCharType"), "separate")
    r3._r.append(s)
    paragrafo.add_run(texto_inicial)
    r5 = paragrafo.add_run()
    e = OxmlElement("w:fldChar")
    e.set(qn("w:fldCharType"), "end")
    r5._r.append(e)


# Número de página no canto superior direito, a partir da segunda página.
cabecalho = secao.header.paragraphs[0]
cabecalho.alignment = WD_ALIGN_PARAGRAPH.RIGHT
cabecalho.paragraph_format.first_line_indent = Cm(0)
campo(cabecalho, "PAGE", "1")
for run in cabecalho.runs:
    run.font.size = Pt(10)

# Sumário atualizado automaticamente quando o Word abre o arquivo.
configuracoes = doc.settings.element
atualizar = OxmlElement("w:updateFields")
atualizar.set(qn("w:val"), "true")
configuracoes.append(atualizar)


# ---------------------------------------------------------------- blocos de conteúdo

def texto_com_formatacao(paragrafo, texto, fonte=None, tamanho=None):
    """Aceita **negrito** e *itálico* dentro do texto."""
    partes = re.split(r"(\*\*[^*]+\*\*|\*[^*]+\*)", texto)
    for parte in partes:
        if not parte:
            continue
        if parte.startswith("**"):
            run = paragrafo.add_run(parte[2:-2])
            run.bold = True
        elif parte.startswith("*"):
            run = paragrafo.add_run(parte[1:-1])
            run.italic = True
        else:
            run = paragrafo.add_run(parte)
        if fonte:
            run.font.name = fonte
            fixar_fonte(run._r, fonte)
        if tamanho:
            run.font.size = Pt(tamanho)
    return paragrafo


def h1(texto):
    doc.add_paragraph(texto, style="Heading 1")


def h2(texto):
    doc.add_paragraph(texto, style="Heading 2")


def p(texto):
    texto_com_formatacao(doc.add_paragraph(), texto)


def p_sem_recuo(texto):
    par = doc.add_paragraph()
    par.paragraph_format.first_line_indent = Cm(0)
    texto_com_formatacao(par, texto)


def p_simples(texto, alinhamento=WD_ALIGN_PARAGRAPH.JUSTIFY, tamanho=None, negrito=False):
    par = doc.add_paragraph()
    par.paragraph_format.line_spacing = 1.0
    par.paragraph_format.first_line_indent = Cm(0)
    par.paragraph_format.space_after = Pt(6)
    par.alignment = alinhamento
    texto_com_formatacao(par, texto, tamanho=tamanho)
    return par


def itens(lista):
    for item in lista:
        par = doc.add_paragraph()
        par.paragraph_format.left_indent = Cm(1.25)
        par.paragraph_format.first_line_indent = Cm(-0.5)
        par.paragraph_format.space_after = Pt(4)
        par.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        texto_com_formatacao(par, "– " + item)


def legenda(texto):
    par = doc.add_paragraph()
    par.paragraph_format.line_spacing = 1.0
    par.paragraph_format.first_line_indent = Cm(0)
    par.paragraph_format.space_before = Pt(8)
    par.paragraph_format.space_after = Pt(4)
    par.paragraph_format.keep_with_next = True
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER  # título de tabela: centralizado, Arial 10 negrito (manual)
    run = par.add_run(texto)
    run.bold = True
    run.font.size = Pt(10)


def borda(celula, lados):
    """Adiciona bordas horizontais à célula (o manual pede só linhas horizontais, sem bordas verticais)."""
    tc_pr = celula._tc.get_or_add_tcPr()
    bordas = OxmlElement("w:tcBorders")
    for lado in lados:
        el = OxmlElement(f"w:{lado}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "6")
        el.set(qn("w:color"), "000000")
        bordas.append(el)
    tc_pr.append(bordas)


def tabela(cabecalho, linhas, larguras, fonte_sem=None):
    tab = doc.add_table(rows=1, cols=len(cabecalho))
    tab.alignment = WD_TABLE_ALIGNMENT.CENTER
    tab.autofit = False
    for i, titulo in enumerate(cabecalho):
        celula = tab.rows[0].cells[i]
        celula.width = Cm(larguras[i])
        par = celula.paragraphs[0]
        par.paragraph_format.line_spacing = 1.0
        par.paragraph_format.first_line_indent = Cm(0)
        par.paragraph_format.space_after = Pt(0)
        par.alignment = WD_ALIGN_PARAGRAPH.LEFT
        run = par.add_run(titulo)
        run.bold = True
        run.font.size = Pt(10)
        borda(celula, ["top", "bottom"])
    for linha in linhas:
        cells = tab.add_row().cells
        for i, valor in enumerate(linha):
            cells[i].width = Cm(larguras[i])
            par = cells[i].paragraphs[0]
            par.paragraph_format.line_spacing = 1.0
            par.paragraph_format.first_line_indent = Cm(0)
            par.paragraph_format.space_after = Pt(0)
            par.alignment = WD_ALIGN_PARAGRAPH.LEFT
            texto_com_formatacao(par, valor, tamanho=10)
    for celula in tab.rows[-1].cells:
        borda(celula, ["bottom"])  # fecha a tabela com uma linha horizontal
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def codigo(texto):
    for linha in texto.strip("\n").split("\n"):
        par = doc.add_paragraph()
        par.paragraph_format.line_spacing = 1.0
        par.paragraph_format.first_line_indent = Cm(0)
        par.paragraph_format.space_after = Pt(0)
        par.paragraph_format.left_indent = Cm(0.5)
        par.alignment = WD_ALIGN_PARAGRAPH.LEFT
        run = par.add_run(linha if linha else " ")
        run.font.name = "Courier New"
        fixar_fonte(run._r, "Courier New")
        run.font.size = Pt(9)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def referencia(texto):
    par = doc.add_paragraph()
    par.paragraph_format.first_line_indent = Cm(0)
    par.paragraph_format.left_indent = Cm(0)
    par.paragraph_format.line_spacing = 1.0
    par.paragraph_format.space_after = Pt(12)
    par.alignment = WD_ALIGN_PARAGRAPH.LEFT
    texto_com_formatacao(par, texto)


def quebra():
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


# ---------------------------------------------------------------- capa e folha de rosto

def centralizado(texto, tamanho=12, negrito=False, depois=6):
    par = doc.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    par.paragraph_format.first_line_indent = Cm(0)
    par.paragraph_format.line_spacing = 1.0
    par.paragraph_format.space_after = Pt(depois)
    run = par.add_run(texto)
    run.font.size = Pt(tamanho)
    run.bold = negrito
    return par


for _ in range(3):
    centralizado("")
centralizado("Curso de Engenharia de Software (EAD)", depois=4)
centralizado("Universidade Santo Amaro (Unisa)", depois=0)
centralizado("Campus Santo Amaro", depois=4)
for _ in range(5):
    centralizado("")
centralizado("FinanTrack: programa de finanças pessoais em Python, com identificação de lógica de programação e estruturas de dados",
             tamanho=14, negrito=True, depois=24)
for _ in range(5):
    centralizado("")
centralizado("Dandara Pereira da Silva", depois=2)
centralizado("RA 5829976", depois=2)
centralizado("Repositório do código-fonte: https://github.com/dandarasilva/FinanTrack-Python", depois=2)
centralizado("Demonstração online: https://finantrack-vi7z.onrender.com/login", depois=2)
centralizado("")
centralizado("VÍDEO DE APRESENTAÇÃO DO PROJETO (assista aqui):", negrito=True, depois=2)
centralizado("https://drive.google.com/file/d/1nTFUWbQaI2leLVUy0YesWi4FmqzrO8Ny/view?usp=drive_link", tamanho=10, negrito=True, depois=2)
for _ in range(4):
    centralizado("")
centralizado("São Paulo", depois=2)
centralizado("2026", depois=0)
quebra()

centralizado("Dandara Pereira da Silva", depois=2)
centralizado("RA 5829976", depois=2)
for _ in range(4):
    centralizado("")
centralizado("FinanTrack: programa de finanças pessoais em Python, com identificação de lógica de programação e estruturas de dados",
             tamanho=14, negrito=True, depois=24)
par = doc.add_paragraph()
par.paragraph_format.left_indent = Cm(8)
par.paragraph_format.first_line_indent = Cm(0)
par.paragraph_format.line_spacing = 1.0
par.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
texto_com_formatacao(par, "Relatório final do projeto, apresentado ao curso de Engenharia de Software (EAD) como requisito de avaliação.")
par = doc.add_paragraph()
par.paragraph_format.left_indent = Cm(8)
par.paragraph_format.first_line_indent = Cm(0)
par.paragraph_format.line_spacing = 1.0
texto_com_formatacao(par, "Orientador: Prof. Patrick Araújo")
for _ in range(8):
    centralizado("")
centralizado("São Paulo", depois=2)
centralizado("2026", depois=0)
quebra()

# ---------------------------------------------------------------- resumo e abstract

h1("RESUMO")
p_simples(
    "Este relatório descreve o desenvolvimento do FinanTrack, um sistema de finanças pessoais voltado ao controle financeiro de um pequeno comércio de salgados da zona sul de São Paulo, e a identificação "
    "de lógica de programação e estruturas de dados em seu projeto original, escrito em Java e C#. A partir dessa "
    "análise, foi construída uma versão em Python com o framework Flask. Ela reaproveita o design do frontend original "
    "e implementa as regras de negócio mais representativas: divisão de compras parceladas em centavos exatos, cálculo "
    "das datas de fatura de cartão de crédito, limite em uso, estado de orçamento e indicadores do painel inicial. Os "
    "valores monetários são tratados com aritmética decimal exata. O programa possui 56 testes automatizados, que passam,"
    "e é executado com um único comando. Para a demonstração, os dados são fictícios e pertencem a um personagem fictício, Rômulo. "
    "Conclui-se que a escolha de estruturas de dados adequadas e a separação entre regras e interface tornam o código "
    "testável e de fácil manutenção, e que a versão reduzida atende ao objetivo de demonstrar a lógica do sistema, "
    "embora não substitua as funcionalidades que não foram portadas."
)
p_simples("**Palavras-chave:** Lógica de programação. Estruturas de dados. Finanças pessoais. Flask.")
quebra()

h1("ABSTRACT")
p_simples(
    "This report describes the development of FinanTrack, a personal finance system aimed at the financial control of a small snack shop in the south zone of São Paulo, and the identification of "
    "programming logic and data structures in its original project, written in Java and C#. Based on this analysis, a "
    "Python version was built with the Flask framework. It reuses the design of the original frontend and implements the "
    "most representative business rules: splitting installment purchases into exact cents, calculating credit card "
    "invoice dates, computing the credit limit in use, classifying budget status and computing the dashboard indicators. "
    "Monetary values are handled with exact decimal arithmetic. The program has 56 automated tests, all passing, and runs "
    "with a single command. For the demonstration, the data is fictitious and belongs to a fictional character, Rômulo. The "
    "conclusion is that suitable data structures and the separation between rules and interface make the code testable "
    "and easy to maintain, and that the reduced version meets the goal of demonstrating the system's logic, although it "
    "does not replace the features that were not ported."
)
p_simples("**Keywords:** Programming logic. Data structures. Personal finance. Flask.")
quebra()

# ---------------------------------------------------------------- sumário

par = doc.add_paragraph()
par.alignment = WD_ALIGN_PARAGRAPH.LEFT
par.paragraph_format.first_line_indent = Cm(0)
par.paragraph_format.line_spacing = 1.5
r = par.add_run("SUMÁRIO")
r.bold = True
campo(doc.add_paragraph(), 'TOC \\o "1-2" \\h \\z \\u',
      "Sumário será atualizado ao abrir o arquivo. Se não aparecer, clique com o botão direito e escolha Atualizar campo.")
quebra()

# ---------------------------------------------------------------- 1 introdução

h1("1 INTRODUÇÃO")
p(
    "O controle das finanças pessoais é uma tarefa recorrente, que envolve registrar receitas e despesas, acompanhar "
    "limites de gasto e entender compromissos futuros, como as faturas de cartão de crédito. Sistemas de finanças pessoais "
    "automatizam esses cálculos e apresentam os resultados em painéis de acompanhamento. O FinanTrack é um sistema desse "
    "tipo, com contas, transações, categorias, orçamentos, metas, cartões de crédito parcelados, contas recorrentes, "
    "painel inicial e relatórios."
)
p(
    "O projeto original foi desenvolvido com um backend em Java e Spring Boot e um frontend em C# com Blazor WebAssembly. "
    "Por ser grande, a parte do código que implementa as regras de negócio fica distribuída entre dezenas de classes. Para "
    "a atividade proposta, o interesse está justamente nessa parte, pois é nela que aparecem a lógica de programação, isto "
    "é, as sequências de passos, decisões e repetições que transformam dados em resultados, e as estruturas de dados, que "
    "são as formas de organizar as informações na memória para que as operações sejam feitas com eficiência."
)
p(
    "Segundo Cormen et al. (2012), um algoritmo é um procedimento bem definido que recebe uma entrada e produz uma saída, e "
    "a escolha das estruturas de dados faz parte central do seu projeto. Este relatório aplica esses conceitos a um caso "
    "real. Primeiro, identificam-se os trechos do projeto original em que estão essas regras. Em seguida, implementa-se uma "
    "versão executável em Python, com documentação e testes automatizados."
)
p(
    "O programa foi pensado para o financeiro de um pequeno comércio de salgados da zona sul de São Paulo. Negócios desse "
    "porte costumam acompanhar o caixa, as compras de insumos e as parcelas de equipamentos em anotações dispersas, o que "
    "dificulta saber, ao fim do mês, se o período foi lucrativo. Esse contexto motivou o desenvolvimento de um sistema que "
    "reúne esses controles em um só lugar."
)
p(
    "A escolha do tema também se relaciona à experiência profissional. A atuação como estagiária de software aproxima o "
    "estudo da prática, pois a lógica de programação e as estruturas de dados aparecem no dia a dia da construção e da "
    "manutenção de sistemas. Essa vivência motivou a aplicação dos mesmos conceitos ao FinanTrack, de modo que o estudo "
    "das regras de negócio e das estruturas de dados tivesse relação direta com a prática."
)
p(
    "O problema de pesquisa é: como representar as regras de um sistema de finanças, como o cálculo de parcelas, as datas de "
    "fatura e os limites de crédito, de modo que sejam compreensíveis, testáveis e aplicáveis ao controle financeiro de um "
    "pequeno comércio? A justificativa está na importância de pequenos negócios disporem de controles financeiros confiáveis, "
    "e na oportunidade de tratar, com um exemplo concreto, a lógica de programação e as estruturas de dados que sustentam esses controles."
)
p(
    "O tema é, portanto, o desenvolvimento de um programa de computador com foco em lógica de programação e estruturas de "
    "dados. Os objetivos, a fundamentação teórica, o escopo, a metodologia, o desenvolvimento, os resultados e as "
    "considerações finais são apresentados nas seções seguintes."
)

# ---------------------------------------------------------------- 2 objetivos

h1("2 OBJETIVOS")
h2("2.1 Objetivo geral")
p(
    "Identificar a lógica de programação e as estruturas de dados do sistema FinanTrack e desenvolver, para o controle financeiro de um pequeno comércio de salgados, uma versão "
    "executável em Python que demonstre essas regras, com código documentado e testes automatizados."
)
h2("2.2 Objetivos específicos")
itens([
    "Analisar o projeto original para localizar os trechos que contêm lógica de programação.",
    "Identificar as estruturas de dados usadas nos serviços, nas entidades e nas consultas do projeto.",
    "Selecionar as regras mais representativas para implementação, considerando cálculo, datas e valores monetários.",
    "Implementar as entidades, as regras e as telas em Python, reaproveitando o design visual do frontend original.",
    "Verificar o comportamento das regras por meio de testes automatizados e de conferência manual dos resultados.",
    "Relacionar as funcionalidades do programa às necessidades financeiras de um comércio de salgados.",
    "Documentar o código e as instruções de execução, para que o programa possa ser executado por terceiros.",
])

# ---------------------------------------------------------------- 3 revisão bibliográfica

h1("3 REVISÃO BIBLIOGRÁFICA")
h2("3.1 Algoritmos e lógica de programação")
p(
    "Um algoritmo é uma sequência finita de instruções que resolve um problema. A lógica de programação trata da construção "
    "dessas sequências a partir de três estruturas básicas: sequência, decisão e repetição. Cormen et al. (2012) apresentam "
    "a análise de algoritmos como forma de comparar soluções pelo custo de execução em função do tamanho da entrada, usando "
    "a notação assintótica. No projeto estudado, essa análise aparece de forma prática: o custo de agregar os gastos por "
    "categoria cresce com o número de transações do mês, e não com o número total de registros do sistema."
)
h2("3.2 Estruturas de dados")
p(
    "Estruturas de dados organizam informações para que operações como busca, inserção e remoção sejam eficientes. Cormen et "
    "al. (2012) tratam de vetores, listas encadeadas, pilhas, filas, árvores e tabelas de dispersão. As tabelas de dispersão, "
    "conhecidas em Python como dicionários, permitem acesso por chave em tempo médio constante, o que as torna adequadas para "
    "agregações por identificador, como o total de faturas de cada cartão. Listas são usadas quando a ordem importa, como nas "
    "transações ordenadas por data."
)
h2("3.3 Arquitetura de aplicações")
p(
    "Fowler (2002) descreve padrões para aplicações corporativas, entre eles a separação em camadas de apresentação, lógica de "
    "domínio e acesso a dados. Essa separação permite testar as regras sem depender da interface. O autor contrasta o padrão "
    "Transaction Script, em que cada operação é um procedimento, com o Domain Model, em que as regras ficam em objetos do "
    "domínio. Neste trabalho, adota-se uma solução intermediária: as regras são funções sem efeitos colaterais, que recebem "
    "dados e devolvem resultados, e as entidades são estruturas de dados simples."
)
h2("3.4 Representação de valores monetários")
p(
    "Números de ponto flutuante binário não representam exatamente frações decimais como 0,1. Em operações sucessivas, isso "
    "gera diferenças de centavos, inaceitáveis em aplicações financeiras. A biblioteca padrão do Python oferece o módulo "
    "decimal, que implementa aritmética decimal com precisão configurável e modos de arredondamento explícitos (PYTHON SOFTWARE "
    "FOUNDATION, [s.d.])."
)
h2("3.5 Fatura de cartão de crédito")
p(
    "A fatura de cartão de crédito reúne as compras feitas em um período delimitado pela data de fechamento e tem data de "
    "vencimento posterior. O Banco Central do Brasil exige que o destaque da fatura informe o valor total, a data de vencimento "
    "e o limite de crédito total (BANCO CENTRAL DO BRASIL, 2023). A regra que define em qual fatura cada compra é lançada, "
    "segundo a data de fechamento, está documentada no próprio projeto original e serviu de base para as funções de datas "
    "implementadas nesta versão."
)
h2("3.6 Ferramentas utilizadas")
p(
    "As classes de dados (*dataclasses*), definidas pela PEP 557, geram automaticamente construtores e comparações para classes "
    "que apenas armazenam dados (PYTHON SOFTWARE FOUNDATION, 2017). O Flask é um framework web minimalista, com roteamento por "
    "decoradores, sessões e renderização de templates Jinja2 (PALLETS, [s.d.])."
)

# ---------------------------------------------------------------- 4 escopo

h1("4 ESCOPO DO PROJETO")
p(
    "O escopo define o que a versão Python entrega e o que fica de fora. A delimitação foi feita para que o programa "
    "demonstrasse o núcleo de regras do sistema original, e não para replicá-lo integralmente."
)
h2("4.1 Requisitos funcionais")
legenda("Tabela 1 – Requisitos funcionais da versão Python")
tabela(
    ["Código", "Requisito", "Situação"],
    [
        ["RF01", "Autenticar o usuário por e-mail e senha", "Implementado (versão de demonstração)"],
        ["RF02", "Exibir o painel inicial com saldo, receitas, despesas, resultado e variação mensal", "Implementado"],
        ["RF03", "Listar, registrar, editar e excluir transações, marcadas como efetivadas ou pendentes", "Implementado"],
        ["RF04", "Calcular orçamentos mensais por categoria, com estado normal, alerta ou excedido", "Implementado"],
        ["RF05", "Exibir cartões com limite em uso e limite disponível", "Implementado"],
        ["RF06", "Registrar compra parcelada no cartão, verificando o limite", "Implementado"],
        ["RF07", "Registrar pagamento parcial ou total de uma fatura", "Implementado"],
        ["RF08", "Navegar entre meses na tela de orçamentos", "Implementado"],
        ["RF09", "Definir o limite mensal de gasto de cada categoria de despesa", "Implementado"],
        ["RF10", "Filtrar as transações pelo painel, por categoria e por mês", "Implementado"],
    ],
    [2.2, 9.3, 4.5],
)
p_simples("Fonte: dados do próprio projeto.", tamanho=10)
h2("4.2 Requisitos não funcionais")
legenda("Tabela 2 – Requisitos não funcionais da versão Python")
tabela(
    ["Código", "Requisito", "Situação"],
    [
        ["RNF01", "Precisão monetária, sem erros de arredondamento de ponto flutuante", "Atendido (aritmética decimal)"],
        ["RNF02", "Execução com um único comando, a partir de um ambiente virtual", "Atendido"],
        ["RNF03", "Testes automatizados das regras e das rotas", "Atendido (56 testes)"],
        ["RNF04", "Separação entre regras de negócio e interface", "Atendido"],
        ["RNF05", "Funcionamento sem acesso à internet", "Atendido (fontes locais; ícones não portados)"],
        ["RNF06", "Documentação do código e das instruções de execução", "Atendido"],
    ],
    [2.2, 9.3, 4.5],
)
p_simples("Fonte: dados do próprio projeto.", tamanho=10)
h2("4.3 Itens fora do escopo")
p(
    "Ficam fora do escopo desta versão: metas financeiras, contas recorrentes, relatórios exportáveis, cadastro de usuários, "
    "verificação de e-mail, recuperação de senha, cadastro e edição de categorias, auditoria e notificações. Esses itens "
    "existem no projeto original e podem ser portados em trabalhos futuros."
)

h2("4.4 Contexto de aplicação: comércio de salgados")
p(
    "O programa foi concebido para o financeiro de um pequeno comércio de salgados da zona sul de São Paulo. O público-alvo "
    "são os responsáveis pelo financeiro desse tipo de negócio. A Tabela 3 "
    "relaciona as necessidades desse tipo de negócio aos recursos da versão Python, com o benefício esperado de cada um."
)
legenda("Tabela 3 – Necessidades de um comércio de salgados e recursos do programa")
tabela(
    ["Necessidade do comércio", "Recurso do programa", "Benefício esperado"],
    [
        ["Registrar vendas e despesas por data", "Transações com data, categoria e situação (efetivada ou pendente)", "Registro organizado do caixa; valores a receber ficam visíveis como pendentes"],
        ["Controlar gastos com insumos, embalagens e gás", "Orçamentos mensais por categoria", "Alerta a partir de 80% do limite, antes de o gasto estourar o planejado"],
        ["Saber se o mês deu lucro", "Painel com receitas, despesas e resultado, com variação em relação ao mês anterior", "Leitura rápida da situação do negócio e comparação entre meses"],
        ["Comprar equipamentos, como forno, freezer ou balança, em parcelas", "Compra parcelada com divisão exata em centavos e distribuição nas faturas", "Previsão do valor pago em cada mês, sem erro de centavos"],
        ["Acompanhar a fatura do cartão usado pelo negócio", "Limite em uso, limite disponível e pagamento parcial ou total de fatura", "Evitar que a fatura venha maior do que o previsto"],
        ["Conferir totais com precisão", "Aritmética decimal em todos os cálculos monetários", "Totais que batem com a conta feita à mão"],
    ],
    [4.6, 6.0, 5.4],
)
p_simples("Fonte: elaboração do próprio trabalho.", tamanho=10)
p(
    "Para o comércio, a visão de conjunto é o principal ganho. O painel mostra, em poucos segundos, se o mês fechou com resultado "
    "positivo, e a tela de orçamentos antecipa estouros de gasto antes que eles aconteçam. O cálculo exato de parcelas e de faturas "
    "evita que um equipamento comprado a prazo surpreenda o caixa em um mês posterior."
)
p(
    "O programa foi apresentado ao comércio selecionado, e os responsáveis gostaram muito da ideia, o que reforça a "
    "relevância da proposta para o público-alvo."
)
p(
    "Os dados usados na demonstração não são do comércio. Eles pertencem a um personagem fictício e tratam de finanças pessoais, "
    "por isso as categorias atuais precisariam ser trocadas por categorias do negócio, como insumos e embalagens. Para o uso real, "
    "também faltam recursos que não fazem parte desta versão: controle de estoque, emissão de documentos fiscais, integração com "
    "maquininhas e meios de pagamento, e acesso de mais de um usuário ao mesmo tempo. Essas adaptações são tratadas como sugestões "
    "na seção de considerações finais."
)

# ---------------------------------------------------------------- 5 metodologia

h1("5 METODOLOGIA")
p(
    "O trabalho foi conduzido como um desenvolvimento aplicado, em etapas sequenciais. Em cada etapa, o resultado foi verificado "
    "antes de avançar para a seguinte."
)
itens([
    "**Análise documental do projeto original:** leitura dos serviços de cartão, orçamento, dashboard e segurança, e da "
    "documentação de regras financeiras, com a identificação dos trechos que contêm lógica de programação e das estruturas de dados.",
    "**Seleção das regras:** foram escolhidas as regras que envolvem cálculo, datas ou valores monetários, por serem as mais "
    "representativas da lógica de programação do sistema.",
    "**Implementação incremental:** primeiro, as estruturas de dados; depois, as regras como funções puras; em seguida, o "
    "armazenamento e as operações; por fim, as rotas e as telas.",
    "**Testes automatizados:** casos escritos com o framework pytest, incluindo os casos de borda portados dos testes do projeto original.",
    "**Verificação manual:** conferência dos totais exibidos pelo programa com cálculos feitos à mão, e inspeção visual das telas no navegador.",
])
p(
    "Os dados de demonstração são fictícios e pertencem ao personagem fictício Rômulo de Araújo Silva, criado para que o "
    "professor possa visualizar o programa. Não foram usados dados financeiros reais, nem do comércio nem de pessoas. "
    "O programa não foi avaliado por usuários externos, o que limita "
    "as conclusões sobre usabilidade."
)

# ---------------------------------------------------------------- 6 desenvolvimento

h1("6 DESENVOLVIMENTO")
h2("6.1 Arquitetura da versão Python")
p(
    "O programa foi organizado em camadas, com dependências em um único sentido: as rotas usam a loja de dados, a loja usa as "
    "regras e as regras usam as estruturas de dados. Assim, as regras não conhecem a interface, e podem ser testadas isoladamente."
)
legenda("Tabela 4 – Organização dos módulos da versão Python")
tabela(
    ["Módulo", "Responsabilidade"],
    [
        ["finantrack/modelos.py", "Estruturas de dados (classes de dados): categoria, transação, orçamento, cartão, compra e pagamento"],
        ["finantrack/logica.py", "Regras de negócio em funções puras: parcelas, datas, faturas, limite, orçamento e percentuais"],
        ["finantrack/dados.py", "Armazenamento em memória, dados fictícios e operações: nova compra e pagamento de fatura"],
        ["finantrack/__init__.py", "Aplicação Flask: login, rotas, formatação de moeda e datas"],
        ["finantrack/templates/", "Telas em Jinja2: login, painel, transações, orçamentos e cartões"],
        ["finantrack/static/css/", "Folhas de estilo: app.css e fonts.css do original, e ui.css com o layout da versão Python"],
        ["tests/", "Testes das regras (test_logica.py) e das rotas (test_app.py)"],
    ],
    [5.2, 10.8],
)
p_simples("Fonte: dados do próprio projeto.", tamanho=10)

h2("6.2 Identificação da lógica no projeto original")
p(
    "A análise do projeto original localizou seis trechos com lógica de programação relevante. Eles estão listados na "
    "Tabela 5, com a função que cada um cumpre e as estruturas de dados que utiliza."
)
legenda("Tabela 5 – Trechos do projeto original com lógica de programação")
tabela(
    ["Trecho (classe)", "Função", "Lógica principal", "Estruturas de dados"],
    [
        ["InstallmentSplitter", "Dividir um total em parcelas", "Arredondamento para baixo; diferença na primeira parcela", "BigDecimal; lista"],
        ["InvoiceCalendar", "Calcular mês de referência, fechamento e vencimento", "Decisões condicionais; dia inexistente vira o último do mês", "LocalDate; YearMonth"],
        ["CardLimitCalculator", "Calcular o limite em uso por cartão", "Soma por fatura, com saldo nunca negativo", "Map; Collectors.toMap"],
        ["RateLimiter", "Limitar requisições por janela de tempo", "Janela fixa; limpeza de registros expirados", "ConcurrentHashMap; record"],
        ["BudgetState e BudgetService", "Classificar o orçamento e calcular percentuais", "Comparação por multiplicação; truncamento", "enum; Map; Comparator"],
        ["DashboardService", "Montar séries e variações do painel", "Dias sem movimento preenchidos com zero; base absoluta", "Map de datas; List"],
    ],
    [3.4, 4.0, 4.8, 3.8],
)
p_simples("Fonte: dados do próprio projeto.", tamanho=10)
p(
    "Entre os seis trechos, cinco foram implementados na versão Python. O limitador de requisições não foi portado, porque "
    "depende de um controle de tráfego real que não faz sentido em uma demonstração local. Ele permanece como exemplo de "
    "estrutura de dados compartilhada entre requisições concorrentes."
)

h2("6.3 Regras implementadas")
h2("6.3.1 Divisão de parcelas")
p(
    "A divisão de uma compra parcelada precisa ter soma exata. Por isso, a parcela regular é calculada com truncamento para "
    "centavos e a diferença de arredondamento é somada à primeira parcela. O trecho abaixo mostra a implementação."
)
codigo("""
regular = (total / quantidade).quantize(CENTAVO, rounding=ROUND_DOWN)
if regular == 0:
    return []
primeira = total - regular * (quantidade - 1)
return [primeira] + [regular] * (quantidade - 1)
""")
p(
    "Para uma compra de R$ 100,00 em três vezes, a parcela regular é R$ 33,33, e a primeira parcela recebe a diferença, "
    "R$ 33,34. A soma sempre resulta no total. Se a parcela regular for zero, a função devolve uma lista vazia, o que sinaliza "
    "que a compra não pode ser dividida."
)
h2("6.3.2 Datas da fatura")
p(
    "A data de fechamento determina a fatura de cada compra. Uma compra feita até o dia do fechamento, inclusive, entra na "
    "fatura do mês. Depois dele, entra na fatura seguinte. Quando o dia não existe no mês, como 31 em fevereiro, usa-se o último dia."
)
codigo("""
def mes_referencia(data_compra, dia_fechamento):
    mes = primeiro_dia(data_compra)
    if data_compra > data_fechamento(mes, dia_fechamento):
        return adicionar_meses(mes, 1)
    return mes
""")
p(
    "Uma compra feita em 16 de março, com fechamento no dia 15, pertence à fatura de abril. O vencimento segue a mesma lógica: "
    "se o dia de vencimento for maior que o dia de fechamento, ele cai no mesmo mês do fechamento; caso contrário, cai no mês seguinte."
)
h2("6.3.3 Limite em uso")
p(
    "O limite em uso é a soma do que ainda falta pagar em todas as faturas, inclusive das parcelas futuras. Cada fatura tem um "
    "restante calculado como total menos pago, limitado a zero, para que um pagamento maior que a fatura não gere saldo negativo. "
    "O limite disponível é o limite do cartão menos o limite em uso. Uma nova compra só é aceita se o total não ultrapassar o disponível."
)
h2("6.3.4 Estado do orçamento")
p(
    "O estado do orçamento é definido por comparação entre o valor utilizado e o limite. A comparação é feita por multiplicação, "
    "sem arredondamento, para que um gasto de 79,99% do limite seja normal, e um gasto de 100,01% seja excedido."
)
codigo("""
usado_x100 = usado * CEM
if usado_x100 > limite * CEM:
    return EXCEDIDO
if usado_x100 >= limite * PERCENTUAL_ALERTA:
    return ALERTA
return NORMAL
""")
h2("6.3.5 Percentuais e variações")
p(
    "O percentual de uso é truncado para duas casas decimais, para que 79,996% não apareça como 80,00%. A variação entre dois "
    "meses usa o valor absoluto da base de comparação, para que um resultado anterior negativo não inverta o sinal da variação. "
    "Quando a base é zero, a variação não é calculada."
)
codigo("""
if anterior == 0:
    return None
return ((atual - anterior) / abs(anterior) * CEM).quantize(UM_DECIMO, rounding=ROUND_HALF_UP)
""")

h2("6.4 Estruturas de dados")
p(
    "As entidades do sistema foram representadas por classes de dados, com campos tipados. Os valores monetários usam "
    "Decimal, e as datas usam date. A Tabela 6 resume as estruturas e a Tabela 7 mostra as agregações feitas com dicionários."
)
legenda("Tabela 6 – Entidades representadas como classes de dados")
tabela(
    ["Entidade", "Campos principais", "Observação"],
    [
        ["Categoria", "id, nome, cor, tipo", "tipo é receita ou despesa"],
        ["Transacao", "id, data, descricao, valor, categoria_id, efetivada", "pendente não entra no saldo"],
        ["Orcamento", "id, categoria_id, mes, limite", "mes é sempre o dia 1"],
        ["Cartao", "id, apelido, final, bandeira, fechamento, vencimento, limite", "dias de fechamento e vencimento"],
        ["Compra", "id, cartao_id, descricao, data, total, parcelas, cancelada", "compra cancelada não gera fatura"],
        ["Pagamento", "cartao_id, mes, valor", "pagamento de uma fatura"],
        ["Fatura", "mes, total, pago, vencimento", "imutável; calcula o restante"],
        ["Loja", "listas de todas as entidades e contador de identificadores", "concentra as operações"],
    ],
    [2.8, 7.4, 5.8],
)
p_simples("Fonte: dados do próprio projeto.", tamanho=10)
legenda("Tabela 7 – Agregações e estruturas auxiliares")
tabela(
    ["Consulta", "Estrutura auxiliar", "Uso"],
    [
        ["Totais de receitas e despesas do mês", "Somas acumuladas em variáveis", "Painel e variação mensal"],
        ["Gastos por categoria", "Dicionário de categoria para total", "Gráfico de barras e percentuais"],
        ["Faturas de um cartão", "Dicionário de mês para total e de mês para pagamento", "Fatura e limite em uso"],
        ["Orçamentos do mês", "Lista de resultados ordenada pelo nome da categoria", "Tela de orçamentos"],
    ],
    [5.2, 6.0, 4.8],
)
p_simples("Fonte: dados do próprio projeto.", tamanho=10)
p(
    "A escolha por dicionários nas agregações permite acumular os totais em uma única passagem pelos dados. Já as listas são "
    "ordenadas quando a apresentação exige, como nas transações mais recentes. Em relação ao custo de execução, a agregação de "
    "gastos por categoria percorre as transações do mês uma vez, enquanto a busca de categoria por identificador é linear, pois "
    "a lista de categorias é pequena. O cálculo dos orçamentos, por outro lado, chama para cada orçamento uma função que percorre "
    "todas as transações do mês, o que resulta em custo proporcional ao produto entre o número de orçamentos e o número de "
    "transações. Para o volume de uma demonstração, esse custo é irrelevante, mas indexar as categorias e agrupar as transações "
    "uma única vez seriam as melhorias naturais em uma versão de produção."
)

h2("6.5 Interface e reaproveitamento do design")
p(
    "A interface foi reconstruída com templates Jinja2, mantendo a identidade visual do frontend original. As folhas de estilo "
    "app.css e fonts.css foram reaproveitadas. As variáveis de cor do tema original foram transpostas para o arquivo ui.css, "
    "que também define o layout de menu lateral e de cartões. A Tabela 8 relaciona cada tela original à sua versão."
)
legenda("Tabela 8 – Correspondência entre telas do frontend original e da versão Python")
tabela(
    ["Original (Blazor)", "Versão Python", "Observação"],
    [
        ["Login.razor e AuthLayout.razor", "login.html e base.html", "Demonstração aceita qualquer e-mail e senha"],
        ["MainLayout.razor e NavMenu.razor", "base.html", "Menu lateral e barra superior"],
        ["Home.razor (painel)", "dashboard.html", "Indicadores, gastos e últimas movimentações"],
        ["Transactions (lista)", "transacoes.html", "Situação efetivada ou pendente"],
        ["Budgets.razor", "orcamentos.html", "Navegação entre meses e estados"],
        ["Cards.razor e CardDetails.razor", "cartoes.html e cartao.html", "Faturas, compras e pagamento"],
        ["FinanTrackTheme.cs", "ui.css", "Mesmas cores do modo escuro"],
    ],
    [5.2, 4.8, 6.0],
)
p_simples("Fonte: dados do próprio projeto.", tamanho=10)
p(
    "Os ícones do MudBlazor não foram portados, para que a aplicação funcione sem acesso à internet. A versão original também "
    "carregava a fonte Inter localmente, e essa característica foi mantida."
)

h2("6.6 Testes")
p(
    "Os testes foram escritos com o pytest e divididos em dois arquivos. O arquivo test_logica.py verifica as regras isoladamente, "
    "incluindo os casos de borda portados dos testes Java do projeto original. O arquivo test_app.py verifica as rotas e as "
    "operações da loja. A Tabela 9 resume os grupos de testes."
)
legenda("Tabela 9 – Grupos de testes automatizados")
tabela(
    ["Grupo", "Quantidade", "O que verifica"],
    [
        ["Divisão de parcelas", "10", "Diferença na primeira parcela, parcela única, valor zero, soma exata e entrada inválida"],
        ["Datas de fatura", "16", "Dias limites do fechamento, meses curtos, virada de ano e vencimento"],
        ["Faturas e limite", "4", "Distribuição de parcelas, soma do restante, compra cancelada e pagamento excedente"],
        ["Orçamento e percentuais", "6", "Limites exatos de 80% e 100%, truncamento e base zero"],
        ["Dashboard", "2", "Variação com base negativa e variação sem base"],
        ["Rotas e operações", "18", "Login, rotas protegidas, painel, orçamento excedido, compra acima do limite, compra válida, pagamento, formatação, edição e exclusão de transações, limite por categoria e filtros"],
        ["Total", "56", "Todos passam na última execução"],
    ],
    [4.2, 2.6, 9.2],
)
p_simples("Fonte: dados do próprio projeto.", tamanho=10)
p(
    "Durante a escrita dos testes de rotas, um erro foi identificado: os testes assumiam que o cartão de demonstração teria "
    "identificador 1, mas o identificador é gerado por uma sequência única para todas as entidades, e o cartão recebeu outro "
    "número. A correção foi obter o identificador a partir da própria loja, o que tornou o teste independente da ordem de criação."
)

h2("6.7 Documentação e execução")
p(
    "O código possui documentação em três níveis. No nível dos módulos, cada arquivo começa com uma explicação de sua "
    "responsabilidade. Nas funções de regra, a docstring descreve a decisão tomada e os casos especiais. No nível do projeto, o "
    "arquivo README.md explica como criar o ambiente virtual, instalar as dependências, executar o programa e rodar os testes, "
    "e inclui uma tabela de correspondência com o projeto original. As dependências são declaradas em requirements.txt, e a "
    "configuração do pytest está em pytest.ini."
)
p(
    "A execução exige apenas Python 3.11 ou superior. Após criar o ambiente virtual e instalar as dependências, o comando "
    "python app.py inicia o servidor na porta 5090, e a aplicação pode ser acessada pelo navegador. A porta padrão foi escolhida "
    "para não entrar em conflito com o frontend .NET do projeto original, que usa a porta 5080."
)

h2("6.8 Acesso à demonstração e alteração dos dados")
p(
    "Para acessar as telas da demonstração, basta digitar qualquer e-mail e qualquer senha na tela de login. Não há cadastro, "
    "verificação de e-mail nem armazenamento seguro de senhas, porque a autenticação é apenas demonstrativa e não deve ser "
    "usada em produção."
)
p(
    "A versão publicada na internet, sem necessidade de instalação, está disponível em "
    "https://finantrack-vi7z.onrender.com/login. O código-fonte está no repositório "
    "https://github.com/dandarasilva/FinanTrack-Python."
)
p(
    "O professor pode testar o programa alterando os dados. Compras e pagamentos de fatura podem ser registrados diretamente "
    "na tela do cartão, e os valores exibidos são recalculados pelas regras descritas nas seções anteriores. Os dados iniciais "
    "do personagem Rômulo estão definidos na função criar_loja, no arquivo finantrack/dados.py, e podem ser editados para testar "
    "outros cenários, como novas transações, orçamentos e cartões. Ao reiniciar o servidor, os dados voltam ao estado inicial "
    "definido nesse arquivo."
)
p(
    "Além disso, pela própria interface, é possível criar, editar e excluir movimentações, marcar cada uma como efetivada ou "
    "pendente, alterar o limite mensal de gasto de cada categoria de despesa e clicar em uma categoria do painel para ver "
    "apenas as movimentações dela. Na versão publicada, as alterações ficam salvas enquanto a aplicação estiver em execução."
)
p(
    "Um vídeo de apresentação do projeto, com a demonstração das telas e a explicação das regras de negócio, está disponível em "
    "https://drive.google.com/file/d/1nTFUWbQaI2leLVUy0YesWi4FmqzrO8Ny/view?usp=drive_link. Recomenda-se assisti-lo antes "
    "de testar a demonstração, pois ele mostra o fluxo completo das telas."
)

# ---------------------------------------------------------------- 7 resultados

h1("7 RESULTADOS")
p(
    "A execução do programa com os dados fictícios do personagem Rômulo permitiu verificar as regras em um cenário completo. Os valores "
    "a seguir foram calculados pelo programa na data de referência de 28 de novembro de 2026 e conferidos manualmente."
)
legenda("Tabela 10 – Indicadores do painel inicial")
tabela(
    ["Indicador", "Valor", "Variação em relação a outubro"],
    [
        ["Saldo total (contas, valores efetivados)", "R$ 4.030,55", "não se aplica"],
        ["Receitas do mês", "R$ 2.650,00", "0,0%"],
        ["Despesas do mês", "R$ 2.423,00", "+3,3%"],
        ["Resultado do mês", "R$ 227,00", "-25,2%"],
    ],
    [7.0, 3.6, 5.4],
)
p_simples("Fonte: resultados da execução do programa.", tamanho=10)
p(
    "O saldo total resulta do saldo inicial de R$ 3.500,00, somado às receitas efetivadas e subtraído das despesas efetivadas "
    "desde o início dos registros. As despesas do mês, por categoria, ficaram distribuídas da seguinte forma: moradia com R$ "
    "1.200,00 (49,5%), educação com R$ 450,00 (18,6%), alimentação com R$ 400,70 (16,5%), transporte com R$ 292,30 (12,1%) e "
    "lazer com R$ 80,00 (3,3%)."
)
legenda("Tabela 11 – Estado dos orçamentos do mês")
tabela(
    ["Categoria", "Utilizado", "Limite", "Percentual", "Estado"],
    [
        ["Moradia", "R$ 1.200,00", "R$ 1.300,00", "92,30%", "Perto do limite"],
        ["Educação", "R$ 450,00", "R$ 500,00", "90,00%", "Perto do limite"],
        ["Alimentação", "R$ 400,70", "R$ 500,00", "80,14%", "Perto do limite"],
        ["Transporte", "R$ 292,30", "R$ 300,00", "97,43%", "Perto do limite"],
        ["Lazer", "R$ 279,90", "R$ 200,00", "139,95%", "Limite excedido"],
    ],
    [3.2, 3.0, 3.0, 2.8, 4.0],
)
p_simples("Fonte: resultados da execução do programa.", tamanho=10)
p(
    "O orçamento de lazer foi excedido, porque o jogo comprado no mês e o cinema somam R$ 279,90, acima do limite de R$ 200,00. "
    "Essa situação mostra que a regra de comparação por multiplicação identifica corretamente o excesso. Os demais orçamentos "
    "ficaram na faixa de alerta, a partir de 80% do limite, o que valida a classificação em três estados."
)
legenda("Tabela 12 – Situação do cartão de crédito")
tabela(
    ["Indicador", "Valor"],
    [
        ["Limite do cartão", "R$ 8.000,00"],
        ["Limite em uso", "R$ 5.350,00 (66,87%)"],
        ["Limite disponível", "R$ 2.650,00"],
        ["Fatura de outubro (vencida, com R$ 200,00 restantes)", "R$ 600,00 de total, R$ 400,00 pagos"],
        ["Fatura de novembro (vencida, sem pagamento)", "R$ 750,00"],
    ],
    [9.0, 7.0],
)
p_simples("Fonte: resultados da execução do programa.", tamanho=10)
p(
    "O limite em uso de R$ 5.350,00 corresponde ao restante da fatura de outubro (R$ 200,00), mais a fatura de novembro (R$ 750,00), "
    "mais as onze parcelas futuras do notebook, de R$ 400,00 cada, que totalizam R$ 4.400,00. A conferência confirmou que as "
    "parcelas futuras entram no limite, conforme a regra do projeto original. As faturas de outubro e novembro aparecem como "
    "vencidas, porque a data de referência é posterior aos vencimentos de 25 de outubro e 25 de novembro."
)
p(
    "Os resultados mostram que as regras funcionam em conjunto. Uma alteração em uma compra, por exemplo, afeta simultaneamente o "
    "limite disponível, as faturas futuras e a classificação do cartão, o que comprova a dependência entre as funções de cálculo."
)

# ---------------------------------------------------------------- 8 considerações finais

h1("8 CONSIDERAÇÕES FINAIS")
p(
    "O trabalho identificou a lógica de programação e as estruturas de dados do sistema FinanTrack e entregou uma versão "
    "executável em Python. Foram implementadas as regras de divisão de parcelas, de datas de fatura, de limite em uso, de estado "
    "de orçamento e de percentuais, além das telas principais, com o design do frontend original. O programa possui 56 testes "
    "automatizados, que passam, e uma documentação que permite sua execução."
)
p(
    "Quanto ao objetivo prático, o programa foi concebido para o financeiro de um pequeno comércio de salgados da zona sul de "
    "São Paulo. A demonstração indica que as regras de parcelas, faturas, limite e orçamento funcionam para esse tipo de "
    "controle. A adoção no negócio, porém, depende das adaptações descritas na seção 4.4, e não foi testada com dados reais do comércio."
)
p(
    "Alguns problemas foram resolvidos durante o desenvolvimento. O ambiente não tinha Python instalado, e a instalação foi feita "
    "com um ambiente virtual isolado. A porta padrão entrou em conflito com o frontend .NET do projeto original, e por isso a "
    "versão Python passou a usar a porta 5090, configurável. Os testes de rotas assumiam um identificador fixo, e foram corrigidos "
    "para obter o identificador a partir da loja. Por fim, a dependência de ícones e fontes externas foi evitada, para que a "
    "aplicação funcione sem internet."
)
p(
    "O trabalho tem limitações que precisam ser declaradas. Os dados ficam na memória e são perdidos ao reiniciar o servidor. A "
    "autenticação é apenas demonstrativa: qualquer senha é aceita, e a chave de sessão padrão é local. Essa versão não deve ser "
    "usada em produção. Também não foram portadas metas, contas recorrentes, relatórios, cadastro e recuperação de senha."
)
p(
    "Como sugestões para trabalhos futuros, indicam-se: a persistência dos dados em um banco relacional, como o SQLite; a "
    "autenticação com senhas armazenadas de forma segura, usando hash com sal; a indexação das categorias e o agrupamento das "
    "transações em uma única passagem, para reduzir o custo do cálculo de orçamentos; o porte das metas, das contas recorrentes "
    "e dos relatórios; e a inclusão de testes de interface, para verificar as telas automaticamente."
)

# ---------------------------------------------------------------- modelo de pôster (antes das referências)

def poster(blocos):
    """Monta o modelo de pôster em uma tabela de uma coluna, com caixas no estilo do modelo da Unisa."""
    tab = doc.add_table(rows=0, cols=1)
    tab.alignment = WD_TABLE_ALIGNMENT.CENTER
    tab.autofit = False
    total = len(blocos)
    for indice, (tipo, texto) in enumerate(blocos):
        celula = tab.add_row().cells[0]
        celula.width = Cm(16)
        par = celula.paragraphs[0]
        par.paragraph_format.first_line_indent = Cm(0)
        par.paragraph_format.line_spacing = 1.0
        par.paragraph_format.space_before = Pt(3)
        par.paragraph_format.space_after = Pt(3)
        if tipo == "titulo":
            par.alignment = WD_ALIGN_PARAGRAPH.CENTER
            texto_com_formatacao(par, "**" + texto + "**", tamanho=12)
        elif tipo == "info":
            par.alignment = WD_ALIGN_PARAGRAPH.CENTER
            texto_com_formatacao(par, texto, tamanho=9)
        elif tipo == "cab":
            par.alignment = WD_ALIGN_PARAGRAPH.CENTER
            texto_com_formatacao(par, "**" + texto + "**", tamanho=10)
        elif tipo == "ref":
            par.alignment = WD_ALIGN_PARAGRAPH.LEFT
            texto_com_formatacao(par, texto, tamanho=8.5)
        else:
            par.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            texto_com_formatacao(par, texto, tamanho=9)
        lados = ["left", "right"]
        if tipo == "cab":
            lados += ["top", "bottom"]
        if indice == 0:
            lados.append("top")
        if indice == total - 1:
            lados.append("bottom")
        borda(celula, lados)
    doc.add_paragraph().paragraph_format.space_after = Pt(0)


quebra()
h1("MODELO DE PÔSTER")
poster([
    ("titulo", "FinanTrack: programa de finanças pessoais em Python, com identificação de lógica de programação e estruturas de dados"),
    ("info", "**Aluno:** Dandara Pereira da Silva (RA 5829976)"),
    ("info", "**Orientador:** Prof. Patrick Araújo"),
    ("info", "**Curso:** Engenharia de Software (EAD)"),
    ("info", "**Universidade:** Universidade Santo Amaro (UNISA), Campus Santo Amaro"),
    ("info", "**Cidade:** São Paulo – SP"),
    ("info", "**Código-fonte:** https://github.com/dandarasilva/FinanTrack-Python"),
    ("info", "**Demonstração:** https://finantrack-vi7z.onrender.com/login"),
    ("info", "**Vídeo:** https://drive.google.com/file/d/1nTFUWbQaI2leLVUy0YesWi4FmqzrO8Ny/view?usp=drive_link"),
    ("cab", "INTRODUÇÃO"),
    ("txt", "O FinanTrack é uma aplicação web de controle financeiro pessoal. Ele foi portado do projeto original, feito em Java e C#, "
            "para Python com Flask, reaproveitando o design do frontend. O trabalho identifica a lógica de programação e as estruturas "
            "de dados usadas, como divisão de parcelas, cálculo de faturas e classificação de orçamentos."),
    ("cab", "OBJETIVO"),
    ("txt", "Desenvolver um programa em Python que reproduza as regras de negócio do projeto original, com testes automatizados "
            "(56 testes, sendo 38 de regras e 18 de rotas) e documentação do código."),
    ("cab", "METODOLOGIA"),
    ("txt", "As regras puras ficaram em um módulo sem dependência de Flask, os modelos são dataclasses e os dados ficam em um "
            "repositório em memória. As telas são Jinja2 e os valores de demonstração, com dados fictícios do personagem Rômulo de "
            "Araújo Silva, foram conferidos manualmente."),
    ("cab", "RESULTADO E DISCUSSÃO"),
    ("txt", "No painel de novembro de 2026, o saldo foi de R$ 4.030,55, as receitas somaram R$ 2.650,00 e as despesas R$ 2.423,00. "
            "O orçamento de lazer foi excedido (R$ 279,90 contra R$ 200,00), o que mostra que a classificação em três estados "
            "funciona. O limite em uso do cartão foi de R$ 5.350,00, equivalente a 66,87%."),
    ("cab", "CONCLUSÃO"),
    ("txt", "O programa atende às regras definidas e serve de base para evoluções, como persistência em banco de dados e "
            "autenticação real. A demonstração online e o vídeo de apresentação permitem verificar o funcionamento."),
    ("cab", "REFERÊNCIAS"),
    ("ref", "CORMEN, Thomas H. *et al.* **Algoritmos: teoria e prática.** 3. ed. Rio de Janeiro: Elsevier, 2012."),
    ("ref", "FOWLER, Martin. **Patterns of enterprise application architecture.** Boston: Addison-Wesley, 2002."),
    ("ref", "PALLETS. **Flask documentation.** [S. l.]: Pallets, [s.d.]. Disponível em: https://flask.palletsprojects.com/."),
])

# ---------------------------------------------------------------- referências

quebra()
h1("REFERÊNCIAS")
referencia("BANCO CENTRAL DO BRASIL. **Voto 183/2023-BCB, de 14 de dezembro de 2023.** Brasília, DF: Banco Central do Brasil, 2023. Disponível em: https://normativos.bcb.gov.br/Votos/BCB/2023183/Voto_do_BC_183_2023.pdf. Acesso em: 28 nov. 2026.")
referencia("CORMEN, Thomas H. *et al.* **Algoritmos: teoria e prática.** 3. ed. Rio de Janeiro: Elsevier, 2012.")
referencia("FOWLER, Martin. **Patterns of enterprise application architecture.** Boston: Addison-Wesley, 2002.")
referencia("PALLETS. **Flask documentation.** [S. l.]: Pallets, [s.d.]. Disponível em: https://flask.palletsprojects.com/. Acesso em: 28 nov. 2026.")
referencia("PYTHON SOFTWARE FOUNDATION. **decimal: Decimal fixed-point and floating-point arithmetic.** In: PYTHON SOFTWARE FOUNDATION. *Python 3.12 documentation*. [S. l.]: PSF, [s.d.]. Disponível em: https://docs.python.org/3/library/decimal.html. Acesso em: 28 nov. 2026.")
referencia("PYTHON SOFTWARE FOUNDATION. **PEP 557: Data Classes.** [S. l.]: PSF, 2017. Disponível em: https://peps.python.org/pep-0557/. Acesso em: 28 nov. 2026.")

# ---------------------------------------------------------------- apêndice

quebra()
h1("APÊNDICE A – MAPA DOS ARQUIVOS DO PROGRAMA")
p(
    "O código-fonte completo está na pasta do projeto, que contém o programa executável e os testes. Este apêndice indica "
    "onde está cada parte do programa."
)
legenda("Quadro A.1 – Localização dos arquivos")
tabela(
    ["Arquivo", "Conteúdo"],
    [
        ["app.py", "Ponto de entrada; inicia o servidor na porta 5090"],
        ["finantrack/modelos.py", "Classes de dados das entidades"],
        ["finantrack/logica.py", "Regras de negócio em funções puras"],
        ["finantrack/dados.py", "Loja em memória, dados fictícios e operações"],
        ["finantrack/__init__.py", "Aplicação Flask, rotas e formatação"],
        ["finantrack/templates/*.html", "Telas da aplicação"],
        ["finantrack/static/css/ui.css", "Layout e variáveis de cor"],
        ["tests/test_logica.py", "Testes das regras"],
        ["tests/test_app.py", "Testes das rotas e das operações"],
        ["README.md", "Instruções de execução e correspondência com o original"],
        ["requirements.txt", "Dependências: Flask e pytest"],
    ],
    [6.0, 10.0],
)
p_simples("Fonte: dados do próprio projeto.", tamanho=10)

# ---------------------------------------------------------------- último anexo (formulário da biblioteca, enviado pela autora)

quebra()
par = doc.add_paragraph()
par.alignment = WD_ALIGN_PARAGRAPH.CENTER
par.paragraph_format.first_line_indent = Cm(0)
par.paragraph_format.line_spacing = 1.0
par.add_run().add_picture(os.path.join(os.path.dirname(os.path.abspath(__file__)), "anexo_formulario_biblioteca.png"),
                          width=Cm(16))

doc.save(SAIDA)
print("Relatório gerado em:", SAIDA)
