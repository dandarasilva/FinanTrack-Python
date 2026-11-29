"""Lê um PDF e descobre a página de cada título do relatório, para preencher o sumário.

Uso: python paginas_dos_titulos.py <relatorio.pdf> <titulos.json> <saida.json>
A busca começa depois da página do sumário, para não encontrar os títulos listados nele.
"""

import json
import re
import sys

from pypdf import PdfReader


def normalizar(texto):
    return re.sub(r"\s+", " ", texto).strip()


def main(pdf_path, titulos_path, saida_path):
    leitor = PdfReader(pdf_path)
    paginas = [normalizar(pagina.extract_text() or "") for pagina in leitor.pages]

    with open(titulos_path, encoding="utf-8") as arquivo:
        titulos = json.load(arquivo)

    pagina_sumario = next(i for i, texto in enumerate(paginas) if "SUMÁRIO" in texto)
    resultado = {}
    inicio = 0
    for titulo in titulos:
        alvo = normalizar(titulo)
        for i in range(inicio, len(paginas)):
            if i == pagina_sumario:  # a página do sumário repete todos os títulos
                continue
            if alvo in paginas[i]:
                resultado[titulo] = i + 1  # páginas começam em 1 no PDF
                inicio = i
                break
        else:
            resultado[titulo] = ""

    with open(saida_path, "w", encoding="utf-8") as arquivo:
        json.dump(resultado, arquivo, ensure_ascii=False, indent=1)

    total = len(leitor.pages)
    faltando = [t for t, p in resultado.items() if p == ""]
    print(f"PDF com {total} páginas; títulos encontrados: {len(resultado) - len(faltando)}/{len(resultado)}")
    if faltando:
        print("Não encontrados:", faltando)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3])
