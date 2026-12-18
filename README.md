# Exoplanetas Gaia DR4

O que o Gaia acrescenta ao mapa dos exoplanetas? Análise dos candidatos do
Gaia DR4 (ESA, dez/2026) comparados aos planetas confirmados do NASA
Exoplanet Archive. Site feito com Shinylive (Shiny for Python no navegador).

## Estrutura

```
scripts/     pipeline de dados (consultas ADQL, limpeza, cruzamento)
notebooks/   análise exploratória
dados/       brutos/ (parquet, fora do git) e metadados/
app/         app Shiny (app.py) + dados/ que ele lê + www/imagens/
```

## Como rodar

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

python3 scripts/01_explorar_tabelas.py
```

## Fontes

- ESA Gaia Archive — Gaia DR4: https://gea.esac.esa.int/archive/
- NASA Exoplanet Archive: https://exoplanetarchive.ipac.caltech.edu/

## App

```bash
python3 scripts/05_preparar_app.py     # copia dados/processados -> app/dados
cd app
shiny run --reload app.py              # abre em http://127.0.0.1:8000
```

As cores ficam todas em `app/tema.py` (dicionário `CORES`).
