[English](validation.en-US.md)

# Conferência com fontes independentes

O Fabric8 pode errar na teoria ou na programação. Por isso, os métodos do pyfabric também são comparados com outros programas e com publicações. Os erros do Fabric8 estão [neste relatório](fabric8_errors.pt-BR.md).

## Resultado

| Método | Fonte independente | Resultado |
|---|---|---|
| Ângulos, interseções, rotações | APSG 2.1.1 | Coincide (300 casos por operação) |
| Orientação média, *k*, cone de confiança | APSG 2.1.1; simulação | Coincide; o cone de 95% contém a média verdadeira em 93% a 96% dos sorteios |
| Autovalores e eixos | APSG 2.1.1 | Coincide |
| Cilindricidade | Parâmetro K de Woodcock (1977), calculado com o APSG | Coincide: cilindricidade de 50% equivale a K = 1, o limite entre agrupamento e guirlanda |
| Índices de Woodcock e de Vollmer | APSG 2.1.1 | Coincide |
| Limites do teste de significância | Valores de Woodcock e Naylor (1983), citados em outro trabalho | **Próximo**: limite de 95% de 2,08 para 50 medidas (2,09 citado) e 2,63 para 30 (2,72 citado). Os autovalores citados têm só duas casas decimais |
| Agrupamentos (Clodat) | Nenhuma encontrada para o método completo | Só comparado com o Fabric8 e com dados de grupos conhecidos |
| Abertura esférica | Desvio-padrão angular, 81°/√*k* | Quase igual em dados concentrados; contém cerca de 65% das medidas |
| Abertura circular | Guirlandas com abertura conhecida | **Menor que a abertura real** (ver abaixo) |
| Contagem por calota | mplstereonet 0.6.3, calota de 1% | Coincide em 3.721 pontos por conjunto |
| Produto escalar | Só a densidade média exata, que deve ser 1 | **Próxima, não igual**: segue o cálculo do Fabric8 (ver abaixo) |
| Média, assimetria e curtose de direções com sentido | astropy 8.0.3 e pycircstat2 0.1.15 | Coincide |
| Média de direções sem sentido | Método dos ângulos dobrados | **Próxima, não igual** em dados dispersos (ver abaixo) |
| Setores da roseta | Histograma do NumPy | Coincide |
| Platina universal (eixos) | Exemplo publicado por Langway (1958) | **Coincide na forma; a convenção precisa ser conferida** (ver abaixo) |
| Platina universal (polos) | Nenhuma encontrada | Só comparada com o Fabric8 |

## Cuidados na interpretação

**Abertura circular.** É um índice definido por Wallbrecher, `2·arcsen √(2λ₂)`, e não a abertura medida da guirlanda. Para polos distribuídos por igual em um arco:

| Abertura real | Abertura circular |
|---|---|
| 60° | 49° |
| 90° | 74° |
| 120° | 100° |
| 180° | cerca de 180° |

**Média de direções sem sentido.** O Fabric8 e o pyfabric invertem as medidas para o mesmo lado antes de somar. O método mais usado nas publicações dobra os ângulos. Com 40 direções, a diferença típica é de 0,03° para um desvio de 10°, 0,8° para 30° e 2,5° para 45°.

**Planos e linhas muito dispersos.** *k*, o cone e a abertura usam a distribuição de Fisher, feita para vetores com sentido. Para eixos, ela só é adequada em dados concentrados. O APSG recomenda as distribuições de Watson ou de Bingham. Por isso, o cone e a abertura não são calculados com *k* menor que 4.

**Teste de significância.** Ele só indica se os dados podem vir de uma distribuição uniforme. Várias famílias em direções diferentes, juntas, podem parecer aleatórias; por isso, um resultado baixo não prova que não há estrutura.

**Agrupamentos.**
- Os grupos dependem da densidade escolhida. Compare vários valores.
- "Sem separação" é uma regra prática: os círculos (cone + abertura) de dois grupos se sobrepõem. Não é um teste estatístico formal.
- Uma cadeia de medidas próximas forma um só grupo, mesmo que as pontas estejam distantes.

**Calota com menos de 100 medidas.** O tamanho de 100/n por cento é a regra do Fabric8. Não foi encontrada uma publicação que a justifique. Para usar 1%, informe `cell=1`.

**Produto escalar.** O pyfabric segue o Fabric8, que calcula a densidade média com os pixels do desenho, sem os da borda.
- Essa média difere da exata. Para uma medida qualquer, ela vai de 11% menor a 1% maior com `smoothing=4` (padrão), e até 36% menor com `smoothing=1`.
- O desvio é maior com linhas quase horizontais ou planos quase verticais. Nesses casos, as densidades ficam altas demais, na mesma proporção em todo o diagrama.
- Níveis escolhidos pelo usuário são a soma dos cossenos elevados à potência, e crescem com o número de medidas. Não servem para comparar conjuntos de tamanhos diferentes.

**Platina universal.**
- O exemplo publicado (A1 = 60°, A2 = 30° W) confirma que o caimento é igual à inclinação lida e que o azimute diminui quando A1 aumenta.
- O zero do azimute e o sinal da inclinação dependem da platina e da montagem da lâmina. O resultado pode ficar girado em 180°. Confira com um grão de orientação conhecida.
- A conversão vale para o eixo deitado, paralelo ao eixo E-W da platina (posição equatorial). Se o eixo foi posto na vertical (posição polar), use `90 − inclinação` e o lado oposto.
- A correção do índice de refração não é feita.

## Fontes

- Fisher, R. A. (1953). Dispersion on a sphere. *Proc. R. Soc. London A* 217, 295-305.
- Langway, C. C. (1958). [Ice fabrics and the universal stage](https://erdc-library.erdc.dren.mil/server/api/core/bitstreams/81b728f8-7e92-4ef8-e053-411ac80adeb3/content). SIPRE Technical Report 62.
- Woodcock, N. H. (1977). Specification of fabric shapes using an eigenvalue method. *Geol. Soc. Am. Bull.* 88, 1231-1236.
- Woodcock, N. H. and Naylor, M. A. (1983). [Randomness testing in three-dimensional orientation data](https://www.sciencedirect.com/science/article/abs/pii/0191814183900585). *J. Struct. Geol.* 5, 539-548.
- Limites citados desse trabalho: [Random variation of fabric eigenvalues](https://www.researchgate.net/publication/230522370_Random_variation_of_fabric_eigenvalues_Implications_for_the_use_of_A-axis_fabric_data_to_differentiate_till_facies).
- Ângulos dobrados: [Multimodal Distributions for Circular Axial Data](https://arxiv.org/pdf/2504.04681v2).
- Curtose circular: [arXiv 2601.19117](https://arxiv.org/pdf/2601.19117) e [arXiv 1712.01824](https://arxiv.org/pdf/1712.01824).
- Programas: [APSG](https://github.com/ondrolexa/apsg) e [mplstereonet](https://mplstereonet.readthedocs.io/en/latest/mplstereonet.html).

Fisher (1953), Woodcock (1977), Woodcock e Naylor (1983) e Wallbrecher (1986) não foram lidos no original. As fórmulas de Fisher e Woodcock foram conferidas por programas e trabalhos que os citam; as de Wallbrecher, pela ajuda do Fabric8.
