# Metodologia

## Dados

- **Candidatos:** tabela `gaiadr4.gaia_exoplanet_candidates` do ESA Gaia Archive (Gaia DR4, publicado em 2 de dezembro de 2026, com 66 meses de observações), com 9.595 candidatos. Detalhes de cada um vêm de `nss_masses` (massas), `nss_two_body_orbit` e `nss_multiple_orbits` (órbitas), `vari_planetary_transit` (trânsitos) e `gaia_source` (posição, paralaxe, brilho).
- **Parâmetros das estrelas** (raio, temperatura, massa, luminosidade e suas barras de erro): Gaia DR3 (`astrophysical_parameters`), ligados ao DR4 pela tabela `gaiadr4.dr3_neighbourhood`, já que o DR4 não publica esses parâmetros.
- **Planetas confirmados:** tabela `pscomppars` do NASA Exoplanet Archive, com o `gaia_dr4_id` publicado pelo arquivo em 11 de dezembro de 2026.
- Os dados foram baixados por consultas ADQL e processados em notebooks Python (código no repositório do projeto).

## Cruzamentos

- **DR4 → DR3:** usamos o vizinho marcado como `probable_match`; sem ele, o mais próximo, com o caso marcado como incerto.
- **Gaia → NASA:** pelo `gaia_dr4_id` da NASA; quando falta, pela ponte DR3 e pelo nome do sistema. Nos 760 planetas que podiam ser ligados pelos dois caminhos, a ponte DR3 chegou à mesma estrela do cruzamento oficial em 760 casos.
- **Mesmo planeta:** mesma estrela e razão entre os períodos do Gaia e da NASA entre 0,8 e 1,25.

## Grandezas calculadas

- **Distância:** inverso da paralaxe (só paralaxes positivas); quando a `gaia_source` não traz paralaxe, usamos a da solução orbital. O diagrama cor × magnitude usa só estrelas com paralaxe pelo menos 10 vezes maior que o erro, onde a simples inversão é confiável.
- **Massa da estrela:** `m1` do DR4; sem ela, a massa FLAME do DR3; sem esta, a partir do log g e do raio (g = GM/R²).
- **Massa do companheiro:** `m2` do Gaia, convertida para massas de Júpiter; quando só existe o percentil 84, mostramos como limite superior.
- **Massa e órbita do mesmo companheiro:** uma estrela pode ter várias soluções orbitais. Escolhemos a órbita cujo tipo aparece no catálogo de candidatos para aquela estrela (depois, a de maior significância) e a massa com o mesmo `solution_id` dessa órbita; cada candidato fica rotulado como "mesma solução", "única solução" ou "ambígua", e a consistência é conferida comparando a assinatura prevista pela massa com a medida pela órbita.
- **Raio dos planetas em trânsito:** profundidade convertida de milimagnitudes para fração do fluxo, δ = 1 − 10^(−0,4·Δm), e raio = raio da estrela × √δ.
- **Semieixo maior:** terceira lei de Kepler, a partir do período e das massas da estrela e do companheiro.
- **Insolação:** fluxo médio ao longo da órbita, ⟨S⟩ = L / (a² √(1 − e²)), em unidades do fluxo que a Terra recebe. A excentricidade só entra quando é significativa (e > 2,45 σ_e); senão, a órbita é tratada como circular.
- **Zona habitável:** limites de insolação de Kopparapu et al. (2014), válidos para estrelas de 2.600 a 7.200 K. Conservadora: entre o efeito estufa descontrolado e o efeito estufa máximo. Otimista: entre "Vênus recente" e "Marte primitivo". Esses limites vêm de modelos de clima para planetas rochosos: "na zona habitável" aqui significa só que a insolação está nessa faixa, não que o objeto seja habitável.
- **Planeta ou anã marrom:** o catálogo dá a probabilidade de o companheiro ter menos de 20 M_J (`exoplanet_candidate_hrd_proba`) e menos de 80 M_J (`lowmass_candidate_hrd_proba`), calculadas pela posição da estrela no diagrama HR (Gaia Collaboration, Ségransan et al. 2026). As classes do app usam esses cortes: "provável < 20 M_J" (P ≥ 50%), "provável 20–80 M_J" e "incerto". A probabilidade de **planeta** (abaixo de 13 M_J, a queima de deutério) é calculada à parte, pela distribuição da massa, no Monte Carlo. Nem 13 M_J é uma fronteira universal: o limite da queima de deutério varia com a composição, entre ~11 e ~16 M_J.
- **O Sol nos diagramas HR:** no diagrama cor × magnitude, BP − RP = 0,818 e M_G = 4,614, estimados pelo Gaia a partir de estrelas análogas ao Sol (Creevey et al. 2023).

## Populações (modelo de mistura gaussiana)

Um GMM foi ajustado ao log do período e ao log da massa dos planetas confirmados; o número de componentes (escolhido pelo critério BIC) descreve a distribuição observada, mas cada componente é estatístico e não prova uma população física distinta. Para muitos planetas de velocidade radial, a NASA publica só a massa mínima (M sin i); antes do ajuste, ela foi desprojetada estatisticamente, sorteando inclinações de órbitas orientadas ao acaso (mediana de 1/sin i ≈ 1,15), e o notebook 03 compara o resultado com e sem essa correção. Os candidatos do Gaia com massa medida foram projetados no modelo: o componente mais provável e a densidade do modelo naquele ponto. "Território novo" significa densidade abaixo do percentil 5 dos próprios planetas confirmados: uma região pouco ocupada no catálogo, que pode ser só pouco observada.

## Incertezas (notebook 04)

- **Calibração:** nos 59 planetas conhecidos que o Gaia reencontrou, comparamos Gaia e NASA em unidades de σ. Os erros de período publicados pelo Gaia estão subestimados por um fator ~1,4 (desvio robusto de z = 1,44).
- **Número esperado de planetas:** soma das probabilidades de cada candidato, com incerteza da distribuição de Poisson-binomial, em vez da contagem dos que passam de 50%.
- **Monte Carlo:** para os candidatos de astrometria com massa e período medidos, 1.000 sorteios da massa do companheiro, massa da estrela, período, excentricidade, luminosidade e temperatura, dentro das barras de erro (percentis 16 e 84; normal dividida em log quando a barra é assimétrica). O erro do período é ampliado pelo fator de calibração medido contra a NASA; quando não há erro publicado, usamos o erro relativo típico (ausência de erro publicado não é erro zero). Com 1.000 sorteios, o erro do próprio Monte Carlo numa probabilidade é no máximo 1,6%. Daí saem as probabilidades de ser planeta e de estar na zona habitável e o intervalo da insolação mostrados no Explorador. Para os trânsitos, o intervalo do raio inclui só o erro do raio da estrela.
- **Excentricidades:** teste de Lucy & Sweeney (1971): uma excentricidade só é distinguível de zero se e > 2,45 σ_e.

## Viés de seleção (notebook 05)

- **Assinatura astrométrica:** α = (M_p / (M★ + M_p)) · a / d, supondo companheiro escuro. O Gaia mede o fotocentro, que se move a₀ = |M₂/(M₁+M₂) − F₂/(F₁+F₂)| · a; para planetas e anãs marrons a razão de fluxo F₂/(F₁+F₂) é desprezível e a₀ ≈ α, o que só deixa de valer para companheiros estelares. Para as órbitas do Gaia, a₀ é medido diretamente pelos elementos de Thiele-Innes (Halbwachs et al. 2023).
- **Limite empírico de detecção:** percentil 5 das assinaturas detectadas em cada faixa de 1 magnitude G, sem diminuir para estrelas mais fracas. É o limite inferior da amostra selecionada, não o do instrumento: inclui ruído, cadência, geometria de varredura e os cortes de qualidade do catálogo. Janela de período: percentis 1 e 99 dos períodos detectados.
- **Validação:** fração de planetas conhecidos reencontrados em função de α / α_mín.
- **Comparação de populações:** distância de variação total entre a mistura de componentes dos candidatos do Gaia com massa medida abaixo de 13 M_J e a dos planetas confirmados abaixo de 13 M_J que o Gaia conseguiria detectar.

## Limitações

- **Candidato não é planeta confirmado.** Parte dos candidatos deve se revelar estrela binária ou anã marrom.
- **Raio dos trânsitos:** estimativa de primeira ordem pela profundidade (R★ √δ); não considera diluição por outras estrelas, parâmetro de impacto nem escurecimento de limbo, que exigiriam ajustar a curva de luz.
- **Cruzamento com a NASA:** pelo período mais próximo na mesma estrela; em sistemas com vários planetas, a associação pode ser ambígua.
- **Barras de erro otimistas:** os erros publicados pelo Gaia parecem subestimados, e o Monte Carlo sorteia as grandezas como independentes, embora a massa do companheiro e a da estrela sejam correlacionadas.
- **Excentricidade e insolação:** só 46% das órbitas têm excentricidade distinguível de zero; as demais entram como circulares no cálculo da insolação. Os limites de zona habitável foram feitos para órbitas circulares e planetas rochosos.
- **Excentricidade:** só 46% das órbitas têm excentricidade distinguível de zero. As órbitas do Gaia saem mais excêntricas (mediana 0,45) que as de planetas confirmados de período longo (0,16), e parte disso vem de órbitas mal medidas; quanto, não foi possível determinar.
- **Períodos longos:** órbitas mais longas que os ~5,5 anos de dados do DR4 são mal determinadas.
- **O modelo de populações** aprende a população *observada*: regiões vazias podem ser só difíceis de observar. O notebook 05 corrige a comparação com o Gaia por esse efeito, mas não as populações em si.
- **Limite de detecção empírico:** não modela binárias, RUWE nem a geometria de varredura do Gaia, e o catálogo de candidatos deixa de fora parte dos planetas detectáveis.
- **Extinção:** as magnitudes absolutas não foram corrigidas pela poeira interestelar.

## Referências

### Dados e catálogos

- Gaia Collaboration, Brown, A. G. A., Vallenari, A., et al. (2026). *Gaia Data Release 4: Content and Properties*. [arXiv:2612.06191](https://arxiv.org/abs/2612.06191)
- Gaia Collaboration, Sozzetti, A., Pinamonti, M., et al. (2026). *Gaia Data Release 4: The Exoplanet Candidate Catalogue*. [arXiv:2612.15775](https://arxiv.org/abs/2612.15775)
- Sahlmann, J., Delisle, J.-B., Holl, B., et al. (2026). *Gaia Data Release 4: Astrometric orbit determination for exoplanet discovery*. [arXiv:2612.02820](https://arxiv.org/abs/2612.02820)
- Binnenfeld, A., Zucker, S., Mazeh, T., et al. (2026). *Gaia Data Release 4: New transiting planet candidates and Gaia's view of known exoplanets*. [arXiv:2612.03385](https://arxiv.org/abs/2612.03385)
- Gaia Collaboration, Ségransan, D., Delisle, J.-B., et al. (2026). *Gaia Data Release 4: Exploring the brown-dwarf desert and the architectures of multiple systems from stellar companions down to giant planets*. [arXiv:2612.06171](https://arxiv.org/abs/2612.06171)
- Gaia Collaboration, Prusti, T., et al. (2016). *The Gaia mission*. A&A, 595, A1. [DOI 10.1051/0004-6361/201629272](https://doi.org/10.1051/0004-6361/201629272)
- NASA Exoplanet Science Institute. *Planetary Systems Composite Table*. IPAC. [DOI 10.26133/NEA13](https://doi.org/10.26133/NEA13), acessado em dezembro de 2026.

### Métodos

- Gaia Collaboration, Creevey, O. L., et al. (2023). *Gaia Data Release 3: A golden sample of astrophysical parameters*. A&A, 674, A39. [DOI 10.1051/0004-6361/202243800](https://doi.org/10.1051/0004-6361/202243800)
- Halbwachs, J.-L., et al. (2023). *Gaia Data Release 3: Astrometric binary star processing*. A&A, 674, A9. [DOI 10.1051/0004-6361/202243969](https://doi.org/10.1051/0004-6361/202243969)
- Kipping, D. M. (2013). *Parametrizing the exoplanet eccentricity distribution with the Beta distribution*. MNRAS, 434, L51–L55. [DOI 10.1093/mnrasl/slt075](https://doi.org/10.1093/mnrasl/slt075)
- Kopparapu, R. K., et al. (2014). *Habitable Zones around Main-sequence Stars: Dependence on Planetary Mass*. ApJL, 787, L29. [DOI 10.1088/2041-8205/787/2/L29](https://doi.org/10.1088/2041-8205/787/2/L29)
- Lucy, L. B. & Sweeney, M. A. (1971). *Spectroscopic binaries with circular orbits*. AJ, 76, 544. [DOI 10.1086/111159](https://doi.org/10.1086/111159)
- Pedregosa, F., et al. (2011). *Scikit-learn: Machine Learning in Python*. JMLR, 12, 2825–2830. [jmlr.org](https://jmlr.org/papers/v12/pedregosa11a.html)
- Perryman, M., et al. (2014). *Astrometric exoplanet detection with Gaia*. ApJ, 797, 14. [DOI 10.1088/0004-637X/797/1/14](https://doi.org/10.1088/0004-637X/797/1/14)
- Schwarz, G. (1978). *Estimating the Dimension of a Model*. Annals of Statistics, 6(2), 461–464. [DOI 10.1214/aos/1176344136](https://doi.org/10.1214/aos/1176344136)

### Imagens

Imagens da ESA usadas com crédito, conforme a licença indicada em cada uma.
