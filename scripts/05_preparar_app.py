"""
Passo 5 — Copiar os dados processados para dentro do app.

O app só lê arquivos de app/dados/. Rode este script sempre que os notebooks
gerarem dados novos.

Rodar a partir da raiz do projeto:
    python3 scripts/05_preparar_app.py
"""

import shutil
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
ORIGEM = RAIZ / "dados" / "processados"
DESTINO = RAIZ / "app" / "dados"
DESTINO.mkdir(parents=True, exist_ok=True)

ARQUIVOS = [
    "candidatos_gaia_final.parquet",   # notebook 03
    "planetas_nasa_final.parquet",     # notebook 03
    "populacoes_elipses.parquet",      # notebook 03
    "populacoes_resumo.parquet",       # notebook 03
    "cruzamento_nasa.parquet",         # notebook 02
]

for nome in ARQUIVOS:
    origem = ORIGEM / nome
    if not origem.exists():
        raise SystemExit(f"Falta {origem}. Rode os notebooks 01, 02 e 03 antes.")
    shutil.copy2(origem, DESTINO / nome)
    print(f"  {nome}: {origem.stat().st_size / 1e6:.1f} MB")

print(f"Dados copiados para {DESTINO}")
