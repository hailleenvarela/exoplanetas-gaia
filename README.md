# Exoplanetas do Gaia DR4

**App:** https://hailleenvarela-exoplanetas-gaia.share.connect.posit.cloud/

O que o Gaia acrescenta ao mapa dos exoplanetas? Este projeto analisa os 9.595 candidatos a
exoplaneta publicados no **Gaia DR4** (ESA, dezembro de 2026) e os compara com os planetas já
confirmados do **NASA Exoplanet Archive**. O resultado é um app interativo feito com
**Shiny for Python** e publicado no **Posit Connect Cloud**.

## Principais resultados

- **A astrometria passa de 10 para milhares.** Em toda a história, só 10 planetas confirmados foram
  descobertos por astrometria; o DR4 traz 2.390 candidatos classificados como prováveis planetas
  por essa técnica.
- **O Gaia não achou um tipo novo de planeta: multiplicou um tipo raro.** Um modelo de mistura
  gaussiana ajustado aos planetas confirmados mostra que os candidatos caem quase todos em duas
  populações de gigantes de período longo (~2,6 e ~6,6 anos). Só 3% dos prováveis planetas caem
  fora das populações conhecidas; o "território novo" de verdade é das anãs marrons (91%).
- **Os dois métodos olham para estrelas diferentes.** A astrometria encontra estrelas menores, mais
  frias e próximas (~190 pc); o trânsito, estrelas parecidas com o Sol e mais distantes (~550 pc).
- **Validação:** 59 planetas conhecidos reencontrados pela astrometria (período a ~2% do da NASA);
  raio dos planetas em trânsito estimado a 1,01× o da NASA; a ligação DR4 → DR3 bateu com o
  cruzamento oficial da NASA em 760 de 760 casos.

## Como foi feito

1. **Coleta** (`scripts/01` a `04`): consultas ADQL ao ESA Gaia Archive (DR4 e DR3) e ao NASA
   Exoplanet Archive, salvas em Parquet. Inclui um contorno para um defeito no formato VOTable de
   uma tabela do DR4 (resultados pedidos em CSV).
2. **Limpeza e EDA** (`notebooks/01_eda.ipynb`): junção das tabelas, variáveis derivadas (método,
   qualidade da solução, novidade), distância, massas, raio dos planetas em trânsito, semieixo pela
   3ª lei de Kepler, insolação e zona habitável (Kopparapu et al. 2014).
3. **Validação** (`notebooks/02_aprofundamento.ipynb`): cruzamento com a NASA, massa verdadeira ×
   massa mínima, períodos e harmônicos dos trânsitos, planeta × anã marrom.
4. **Populações** (`notebooks/03_populacoes.ipynb`): modelo de mistura gaussiana (número de
   componentes pelo BIC) e projeção dos candidatos do Gaia.
5. **App** (`app/`): 8 páginas, incluindo um explorador de sistemas com consulta ao vivo ao Gaia
   Archive (com tempo limite e volta aos dados salvos).

Detalhes, limitações e referências estão na página **Metodologia** do app.

## Estrutura

```
exogaia/     fórmulas físicas (fisica.py), num lugar só
tests/       testes das fórmulas contra Sol, Terra e Júpiter
scripts/     coleta de dados (consultas ADQL) e preparação do app
notebooks/   EDA, validação, populações, incertezas (Monte Carlo) e viés de seleção
dados/       metadados/ e processados/ (brutos/ fica fora do git)
app/         app Shiny: app.py, gráficos, tema (cores) e dados que ele lê
```

## Como rodar

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Coleta (opcional: os dados processados já estão no repositório)
python3 scripts/01_explorar_tabelas.py
python3 scripts/02_baixar_candidatos.py
python3 scripts/03_baixar_detalhes.py
python3 scripts/04_baixar_estrela_dr3.py
python3 scripts/06_baixar_erros_estrela.py   # barras de erro das estrelas (para o notebook 04)
# depois, rodar os notebooks 01 a 05 em ordem

# Testes das fórmulas físicas
python3 -m pytest

# App
python3 scripts/05_preparar_app.py
cd app
shiny run --reload --launch-browser app.py
```

## Fontes

- ESA Gaia Archive — Gaia DR4 e DR3: https://gea.esac.esa.int/archive/
- NASA Exoplanet Archive — Planetary Systems Composite Table: https://doi.org/10.26133/NEA13
- Imagem do Gaia-4b: ESA/Gaia/DPAC/M. Marcussen

## Autora

Hailleen Varela — [GitHub](https://github.com/hailleenvarela)
