"""Ponto de entrada: python app.py, depois abra http://localhost:5090

A porta pode ser trocada com a variável de ambiente PORT. A 5080 fica de fora de propósito:
é a porta do frontend .NET do projeto original, e as duas versões podem rodar juntas.
"""

import os

from finantrack import criar_app

app = criar_app()

if __name__ == "__main__":
    app.run(debug=True, port=int(os.environ.get("PORT", "5090")))
