"""Converte o Relatorio_FinanTrack.docx em HTML com margens ABNT, para imprimir em PDF pelo navegador.

Lê o .docx na ordem do documento (parágrafos e tabelas), preserva alinhamento, recuos, espaçamento,
negrito, itálico, quebras de página e fontes. O sumário é montado a partir dos títulos, com os números
de página lidos de um PDF gerado numa primeira passagem.

Uso: python docx_para_html.py <entrada.docx> <saida.html> [paginas.json]
"""

import html
import json
import os
import sys

from docx import Document
from docx.oxml.ns import qn
from docx.table import Table
from docx.text.paragraph import Paragraph
from docx.enum.text import WD_ALIGN_PARAGRAPH

ALINHAMENTO = {
    WD_ALIGN_PARAGRAPH.JUSTIFY: "justify",
    WD_ALIGN_PARAGRAPH.CENTER: "center",
    WD_ALIGN_PARAGRAPH.LEFT: "left",
    WD_ALIGN_PARAGRAPH.RIGHT: "right",
}


def cm(valor):
    return None if valor is None else f"{valor.cm:.2f}cm"


def estilo_paragrafo(par, padrao_espacamento=None):
    pf = par.paragraph_format
    estilos = []
    if par.alignment is not None:
        estilos.append(f"text-align:{ALINHAMENTO.get(par.alignment, 'justify')}")
    elif par.style.name not in ("Heading 1", "Heading 2"):
        estilos.append("text-align:justify")
    if pf.first_line_indent is not None:
        estilos.append(f"text-indent:{cm(pf.first_line_indent)}")
    if pf.left_indent is not None:
        estilos.append(f"margin-left:{cm(pf.left_indent)}")
    if pf.line_spacing is not None and isinstance(pf.line_spacing, float):
        estilos.append(f"line-height:{pf.line_spacing}")
    if pf.space_after is not None:
        estilos.append(f"margin-bottom:{pf.space_after.pt}pt")
    if pf.space_before is not None:
        estilos.append(f"margin-top:{pf.space_before.pt}pt")
    if pf.keep_with_next:
        estilos.append("page-break-after:avoid")
    return ";".join(estilos)


def run_html(run):
    texto = html.escape(run.text)
    if not texto:
        return ""
    estilos = []
    if run.font.name:
        estilos.append(f"font-family:'{run.font.name}'")
    if run.font.size is not None:
        estilos.append(f"font-size:{run.font.size.pt}pt")
    if run.bold:
        estilos.append("font-weight:bold")
    if run.italic:
        estilos.append("font-style:italic")
    if run.font.color is not None and run.font.color.rgb is not None:
        estilos.append(f"color:#{run.font.color.rgb}")
    marcado = texto
    if estilos:
        marcado = f'<span style="{";".join(estilos)}">{texto}</span>'
    return marcado


def tem_quebra_de_pagina(par):
    for br in par._p.iter(qn("w:br")):
        if br.get(qn("w:type")) == "page":
            return True
    return False


def tem_campo_sumario(par):
    for instr in par._p.iter(qn("w:instrText")):
        if instr.text and instr.text.strip().startswith("TOC"):
            return True
    return False


_DOC = None
_PASTA = "."


def imagem_html(par):
    """Extrai a imagem do parágrafo para a pasta do HTML e devolve a tag <img> com a largura original."""
    blip = par._p.find(".//" + qn("a:blip"))
    rid = blip.get(qn("r:embed"))
    parte = _DOC.part.related_parts[rid]
    nome = f"img_{rid}.{parte.partname.ext or 'png'}"
    with open(os.path.join(_PASTA, nome), "wb") as arquivo:
        arquivo.write(parte.blob)
    extensao = par._p.find(".//" + qn("wp:extent"))
    largura = int(extensao.get("cx")) / 360000  # EMU para centímetros
    return (f'<p style="text-align:center;text-indent:0;line-height:1.0">'
            f'<img src="{nome}" style="width:{largura:.2f}cm"></p>')


def bordas_celula(celula):
    """Converte as bordas horizontais definidas no .docx em bordas CSS da célula."""
    estilos = []
    tc_pr = celula._tc.tcPr
    if tc_pr is not None:
        for bordas in tc_pr.iter(qn("w:tcBorders")):
            for lado in bordas:
                nome = lado.tag.split("}")[1]
                if lado.get(qn("w:val")) == "single":
                    estilos.append(f"border-{nome}:1px solid #000")
    return ";".join(estilos)


def paragrafo_html(par):
    if par._p.findall(".//" + qn("w:drawing")):
        return imagem_html(par)
    conteudo = "".join(run_html(r) for r in par.runs)
    if not conteudo.strip():
        # Parágrafo vazio é espaçamento de layout (capa, folha de rosto): mantém a altura.
        return f'<p style="{estilo_paragrafo(par)}">&nbsp;</p>'
    return f'<p style="{estilo_paragrafo(par)}">{conteudo}</p>'


def tabela_html(tab):
    linhas = []
    for linha in tab.rows:
        celulas = []
        for celula in linha.cells:
            largura = cm(celula.width) if celula.width else None
            conteudo = "".join(paragrafo_html(p) for p in celula.paragraphs)
            partes_estilo = [f"width:{largura}" if largura else "", bordas_celula(celula)]
            estilo = f' style="{";".join(p for p in partes_estilo if p)}"' if any(partes_estilo) else ""
            celulas.append(f"<td{estilo}>{conteudo}</td>")
        linhas.append("<tr>" + "".join(celulas) + "</tr>")
    return '<table class="tabela">' + "".join(linhas) + "</table>"


def gerar(entrada, saida, paginas):
    global _DOC, _PASTA
    doc = Document(entrada)
    _DOC = doc
    _PASTA = os.path.dirname(os.path.abspath(saida))
    corpo = doc.element.body
    partes = ['<div class="semnum">']  # capa e folha de rosto: sem número de página
    titulos = []  # (nivel, texto)
    codigo_aberto = False
    quebras = 0
    semnum_fechado = False

    for filho in corpo.iterchildren():
        if filho.tag == qn("w:tbl"):
            partes.append(tabela_html(Table(filho, doc)))
            continue
        if filho.tag != qn("w:p"):
            continue
        par = Paragraph(filho, doc)

        if tem_quebra_de_pagina(par) and not par.text.strip():
            quebras += 1
            if quebras == 1:
                partes.append('<div class="quebra"></div>')  # capa -> folha de rosto
            elif not semnum_fechado:
                partes.append("</div>")  # fim da folha de rosto: a próxima página é numerada
                semnum_fechado = True
            else:
                partes.append('<div class="quebra"></div>')
            continue

        if tem_campo_sumario(par):
            partes.append("@@SUMARIO@@")
            continue

        if par.text.strip() == "SUMÁRIO":
            continue  # o título do sumário é gerado junto com a lista

        fonte_codigo = any(r.font.name == "Courier New" for r in par.runs)
        if fonte_codigo:
            if not codigo_aberto:
                partes.append('<div class="codigo">')
                codigo_aberto = True
            partes.append(f'<div class="linha">{"".join(run_html(r) for r in par.runs) or "&nbsp;"}</div>')
            continue
        if codigo_aberto:
            partes.append("</div>")
            codigo_aberto = False

        nome = par.style.name
        if nome in ("Heading 1", "Heading 2"):
            nivel = 1 if nome == "Heading 1" else 2
            texto = par.text.strip()
            titulos.append((nivel, texto))
            ancora = f"t{len(titulos)}"
            partes.append(f'<h{nivel} id="{ancora}">{html.escape(texto)}</h{nivel}>')
            continue

        marcado = paragrafo_html(par)
        if marcado:
            partes.append(marcado)

    if codigo_aberto:
        partes.append("</div>")

    sumario = ['<div class="sumario"><p class="titulo-sumario"><b>SUMÁRIO</b></p>']
    for i, (nivel, texto) in enumerate(titulos, start=1):
        pagina = paginas.get(texto, "")
        sumario.append(
            f'<div class="toc n{nivel}"><span class="rotulo">{html.escape(texto)}</span>'
            f'<span class="pontos"></span><span class="pag">{pagina}</span></div>'
        )
    sumario.append("</div>")

    corpo_html = "\n".join(partes).replace("@@SUMARIO@@", "".join(sumario))

    modelo = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<title>Relatório FinanTrack</title>
<style>
@page {{
  size: A4;
  margin: 3cm 2cm 2cm 3cm;
  @top-right {{ content: counter(page); font-family: Arial, sans-serif; font-size: 10pt; }}
}}
@page semnum {{
  @top-right {{ content: none; }}
}}
.semnum {{ page: semnum; }}
body {{
  font-family: Arial, sans-serif;
  font-size: 12pt;
  line-height: 1.5;
  color: #000;
  margin: 0;
  text-align: justify;
}}
p {{
  margin: 0 0 10pt 0;
  text-indent: 1.25cm;
}}
p[style*="text-indent:0"] {{ text-indent: 0; }}
h1, h2 {{
  font-family: Arial, sans-serif;
  font-size: 12pt;
  font-weight: bold;
  color: #000;
  margin: 12pt 0 10pt 0;
  line-height: 1.5;
  text-align: left;
  page-break-after: avoid;
}}
h2 {{ margin-left: 0; }}
.quebra {{ page-break-after: always; break-after: page; height: 0; }}
.tabela {{
  border-collapse: collapse;
  width: 100%;
  margin: 4pt 0 8pt 0;
  font-size: 10pt;
  page-break-inside: auto;
}}
.tabela td {{
  padding: 3pt 4pt;
  vertical-align: middle;
  text-indent: 0;
  text-align: left;
  line-height: 1.0;
  font-size: 10pt;
}}
.tabela td p {{ margin: 0; text-indent: 0; line-height: 1.0; font-size: 10pt; text-align: left; }}
.tabela tr {{ page-break-inside: avoid; }}
.codigo {{
  font-family: 'Courier New', monospace;
  font-size: 9pt;
  line-height: 1.15;
  margin: 4pt 0 10pt 0.5cm;
  white-space: pre;
  text-align: left;
}}
.codigo .linha {{ min-height: 1em; }}
.titulo-sumario {{ text-indent: 0; line-height: 1.5; margin-bottom: 14pt; }}
.toc {{
  display: flex;
  align-items: baseline;
  line-height: 1.5;
  margin-bottom: 6pt;
  text-align: left;
}}
.toc.n2 {{ margin-left: 1cm; }}
.toc .rotulo {{ white-space: nowrap; }}
.toc .pontos {{ flex: 1; border-bottom: 1px dotted #000; margin: 0 4pt; transform: translateY(-3pt); }}
.toc .pag {{ min-width: 1cm; text-align: right; }}
</style>
</head>
<body>
{corpo_html}
</body>
</html>
"""
    with open(saida, "w", encoding="utf-8") as arquivo:
        arquivo.write(modelo)
    return titulos


if __name__ == "__main__":
    entrada, saida = sys.argv[1], sys.argv[2]
    paginas = {}
    if len(sys.argv) > 3:
        with open(sys.argv[3], encoding="utf-8") as arquivo:
            paginas = json.load(arquivo)
    titulos = gerar(entrada, saida, paginas)
    with open(saida + ".titulos.json", "w", encoding="utf-8") as arquivo:
        json.dump([texto for _, texto in titulos], arquivo, ensure_ascii=False, indent=1)
    print(f"HTML gerado: {saida} ({len(titulos)} títulos no sumário)")
