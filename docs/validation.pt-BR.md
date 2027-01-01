[English](validation.en-US.md)

# Conferência com fontes independentes

O Fabric8 pode errar na teoria ou na programação. Por isso, os métodos do PyFabric também são comparados com outros programas e com publicações. Os erros do Fabric8 estão [neste relatório](fabric8_errors.pt-BR.md).

## Resultado

| Método | Fonte independente | Resultado |
|---|---|---|
| Ângulos, interseções, rotações | APSG 2.1.1 | Coincide (300 casos por operação) |
| Declinação magnética | Regra da [NOAA](https://www.ngdc.noaa.gov/geomag/calculators/help/bearingHelp.html): azimute verdadeiro = azimute magnético + declinação, positiva para leste; rotação em torno de um eixo vertical | Igual (300 planos e 300 linhas) |
| Conversão de coordenadas | Fórmulas da projeção UTM (série de Krüger) e os parâmetros do [IBGE](https://geoftp.ibge.gov.br/metodos_e_outros_documentos_de_referencia/outros_documentos_tecnicos/pmrg/revista_ponto_de_referencia.pdf) de SAD 69 para SIRGAS 2000, escritos de novo nos testes | Igual, com até 2 mm de diferença (3 lugares no Brasil). Dados reais da Suíça: até 1,5 m das fórmulas aproximadas do swisstopo |
| Orientação média, *k*, cone de confiança | APSG 2.1.1; simulação | Coincide; o cone de 95% contém a média verdadeira em 93% a 96% dos sorteios |
| Autovalores e eixos | APSG 2.1.1 | Coincide |
| Cilindricidade | Parâmetro K de Woodcock (1977), calculado com o APSG | Coincide: cilindricidade de 50% equivale a K = 1, o limite entre agrupamento e guirlanda |
| Índices de Woodcock e de Vollmer | APSG 2.1.1 | Coincide |
| Limites do teste de significância | Valores de Woodcock e Naylor (1983), citados em outro trabalho | **Próximo**: limite de 95% de 2,08 para 50 medidas (2,09 citado) e 2,63 para 30 (2,72 citado). Os autovalores citados têm só duas casas decimais |
| Agrupamentos (Clodat) | Lineações dos Alpes Apuanos na tabela 2 de Wallbrecher (1978): 167 das 201 medidas, em 11 grupos | Mesmo ângulo de ligação (6,60°). Os 9 grupos com 5 medidas ou mais são ligados da mesma forma; com 99% de confiança, a regra do Fabric8 rejeita 3 deles, com 6 e 7 medidas (veja os limites). Nos 11 grupos, R%, *k* e o cone coincidem até a segunda casa decimal, e as médias, no grau inteiro |
| Margem de erro do eixo de dobra | 400 amostras simuladas para cada caso, com 10 a 60 polos em 120° ou 180° e erros de 5° ou 10° | A margem de 95% contém o eixo verdadeiro em 90% a 96% das amostras com 15 a 60 polos, e em 89% a 92% com 10 |
| Diedros retos | APSG 2.1.1 | Coincide (40 falhas, 2.000 direções) |
| Estrias teóricas (Bott, 1959) | Fórmula usada pelo Fabric8, comparada com a tensão de cisalhamento calculada com vetores | Coincide, exceto por arredondamento |
| Fator de forma R | Estrias simuladas com R conhecido | Recuperado pelos três métodos; com erro de 8° nas estrias e 60 falhas, o erro típico de R é de 0,02 a 0,04 na iteração e nos autovalores, e até 0,07 no método direto |
| Inversão de tensões: eixos | Dois locais com falhas reais em Angelier (1990), em Creta: AVB (33) e TYM (38) | AVB: 078/75 e 334/04, e os dele são 076/72 e 331/05. TYM: 228/84 e 335/02, e os dele são 232/80 e 325/00 |
| Inversão de tensões: R | Os mesmos dois locais | Mais baixo: 0,15 e 0,13. Os dois métodos dele dão 0,47 e 0,30 em AVB, e 0,23 e 0,07 em TYM. Veja os limites abaixo |
| Inversão de tensões: outro programa | 11 falhas reais do Rifte Albertino, invertidas com o Win-Tensor por Kwagalakwe e outros (2025) | 307/84, 213/00 e R = 0,44, e os deles são 294/79, 031/01 e 0,48 ± 0,13: σ1 a 5° e σ3 a 3°. Com os centros dos diedros, R é 0,85 |
| Estrias fora do plano da falha | As mesmas 11 estrias, a até 13° dos seus planos, medidas na figura 1e do artigo | As estrias corrigidas do PyFabric ficam a até 0,4° das desenhadas pelo Win-Tensor |
| Margens de erro da inversão | 300 amostras simuladas para cada caso, com erros de 8° ou 15° e 10 a 60 falhas | As margens de 95% contêm σ1 e σ3 verdadeiros em 92% a 95% das amostras, e o R verdadeiro em 96% a 98% |
| Eixos de encurtamento e extensão | Falhas isoladas com resposta conhecida, e 45° até o plano e até o movimento | Coincide |
| Coeficientes de Fourier de dobras | Solução exata para pontos a 1/3, 2/3 e 1 da distância | Iguais; chevron, senoide, parábola, semielipse e caixa caem nas linhas esperadas do diagrama |
| Espessura e isógonas de mergulho | Geometria de dobras ideais: círculos concêntricos e parábolas deslocadas | Iguais: t'α = 1 na dobra paralela e cos α na similar. Com erros de 1% da espessura nos pontos, o maior erro de t'α é tipicamente 0,03 |
| Espessura de várias camadas: dobra real | As 8 camadas da figura 14 de Nabavi e Fossen (2021), traçadas de novo na foto por outra pessoa; 57 valores lidos no flanco direito e 39 no esquerdo | Diferença típica de t'α (mediana): 0,04 no direito e 0,06 no esquerdo; 9 em cada 10 ficam até 0,11 no direito. No esquerdo, as camadas 5 e 6 diferem em 0,23 e 0,37, e em 0,05 se forem trocadas: elas **parecem** estar trocadas na figura. 40 de 51 classes são iguais no direito, e 16 de 34 no esquerdo (23 com a troca) |
| Espessura de várias camadas: outro programa | Os mesmos traços, em um programa que não é totalmente independente: as isógonas dele seguem as mesmas páginas de Ramsay (1967); 108 valores | Diferença mediana de 0,004, e no máximo 0,08 |
| Rf/φ: razão de deformação | Elipses simuladas com deformação conhecida | Recuperada em média. Com deformação 2,5 e orientação inicial uniforme, o erro típico é 0,3 para 30 a 60 objetos e 0,13 para 200 |
| Rf/φ: limites do teste de simetria | Simulação de dados simétricos (400 amostras para cada caso) | A tabela é igual à de Lisle (1985). A simulação dá valores **próximos**: diferenças de até 0,07, e de até 0,2 para deformação 1,5 com menos de 50 objetos |
| Strain pelas matrizes de forma | Três matrizes médias da tabela I de Shimamoto e Ikeda (1976); deformações exatas e simuladas | As três razões coincidem (1,045, 1,066 e 1,089). Os ângulos da tabela estão a 90° dos da equação 5 do artigo: são os do eixo curto. Com deformações conhecidas, o eixo longo sai na direção certa |
| Margens de erro do strain pelas matrizes | 400 amostras simuladas para cada caso, com deformações 1,5, 2,5 e 4 | As margens de 95% contêm a razão verdadeira em 91% a 96% das amostras com 15 a 150 objetos, e em 88% a 89% com 10. A direção: 89% a 96%, e 88% a 90% |
| Diagrama de Fry | Pontos simulados com deformação conhecida | A área vazia tem a forma da elipse de deformação |
| Método de projeção | Elipses de forma conhecida e objetos simulados | Igual para elipses idênticas; para 500 objetos em qualquer direção e deformação 2, R de 1,9 a 2,1 |
| Diagrama de Wellman | Linhas com deformação conhecida | Todos os pontos ficam na elipse de deformação |
| Diagramas de Flinn e Hsü | Valores calculados à mão; alongamentos de 7 elipsoides em uma imagem do manual do Fabric8; fórmulas do [structr](https://tobiste.github.io/structr/reference/hsu_plot.html) | Iguais |
| Cisalhamento simples e achatamento | Solução exata para um círculo; deslocamento de cada pixel no Fabric8, com e sem cisalhamento crescente | Iguais à solução; diferenças de até 1% em relação ao Fabric8 |
| Método de Talbot | Dez elipsoides com forma conhecida e volume constante | As razões são recuperadas exatamente a partir dos ângulos certos do cone |
| Diagrama de Mohr para deformação | Um ângulo reto deformado com uma matriz | Igual |
| Mapa estrutural | Dois lugares em uma direção conhecida no terreno; símbolos do Fabric8 | Mesma direção no mapa; mesma forma dos símbolos |
| Reconstrução de um estereograma | Pontos desenhados em posições conhecidas, nas quatro projeções e nos dois hemisférios, em imagens niveladas e inclinadas | Recuperados |
| Direções e coordenadas a partir de imagens | Desenhos com direções conhecidas, girados a cada 15° | Recuperadas |
| Abertura esférica | Fórmula em Wang et al. (2002); desvio-padrão angular, 81°/√*k* | Mesma fórmula. Quase igual ao desvio-padrão em dados concentrados; contém cerca de 65% das medidas |
| Abertura circular | Guirlandas com abertura conhecida | **Menor que a abertura real** (ver abaixo) |
| Contagem por calota | mplstereonet 0.6.3, calota de 1% | Coincide em 3.721 pontos por conjunto |
| Produto escalar | Só a densidade média exata, que deve ser 1 | **Próxima, não igual**: segue o cálculo do Fabric8 (ver abaixo) |
| Média, assimetria e curtose de direções com sentido | astropy 8.0.3 e pycircstat2 0.1.15 | Coincide |
| Média de direções sem sentido | Método dos ângulos dobrados | **Próxima, não igual** em dados dispersos (ver abaixo) |
| Setores da roseta | Histograma do NumPy | Coincide |
| Platina universal (eixos) | Exemplo publicado por Langway (1958) | **Coincide na forma; a convenção precisa ser conferida** (ver abaixo) |
| Platina universal (polos) | Nenhuma encontrada | Só comparada com o Fabric8 |

## Resultados mostrados pelo programa original

Os manuais do Fabric8 têm imagens do programa com dados e resultados. O PyFabric foi comparado com elas, e os valores são verificados em [`tests/test_manual_pictures.py`](../tests/test_manual_pictures.py). Algumas imagens são do Fabric7, a versão anterior.

| Método | Dados nas imagens | Resultado |
|---|---|---|
| Orientação média, autovalores, cilindricidade e aberturas | 100 planos, e 99 planos em uma versão mais antiga | Coincide, em todos os valores mostrados |
| Rotação | 65 linhas, em 5 casos | Coincide, exceto por arredondamento |
| Interseção de planos | 13 pares | Coincide, exceto por arredondamento |
| Coeficientes de Fourier de dobras | 6 dobras | Coincide |
| Tensão em um plano (Mohr) | 2 casos | Coincide |
| Deformação de uma linha (Mohr) | 1 caso | Mesmos valores; a escala difere por causa do erro 71 |
| Método de Talbot | 2 cones | Coincide com a versão mais antiga (4,8 e 1,6); a atual difere por causa do erro 67 |
| Rf/φ: médias e simetria | 37 objetos, lidos no gráfico | Coincide |
| Estrias teóricas no diagrama de Hoeppener | Cerca de 290 traços, medidos na imagem | Coincide: diferença típica de 1,2°, a precisão da medida |
| Estrias teóricas | 18 planos | Coincide: diferenças de até 1,9°, porque os planos da imagem estão arredondados. Os sinais diferem por causa do erro 75 |
| Reconstrução de um estereograma | 52 pontos em 5 telas, medidos na imagem | Coincide: diferenças de até 1,0°, por causa dos graus inteiros da lista e da medida |
| Contornos de densidade | 100 e 99 planos | Mesmo máximo (19% e 18%); a posição difere por causa do erro 17 |
| Agrupamentos | 99 planos | Mesmos grupos com densidade 3; diferentes com 10, por causa do erro 27 |

Os 100 planos são do arquivo `Grane-ss.PLA`, de E. Wallbrecher, listado no manual `Plot_data.doc`.

## Cuidados na interpretação

**Abertura esférica.** É comparável a um desvio-padrão, não ao raio da área com dados. Wang et al. (2002) a descrevem como o raio de um círculo com dados distribuídos por igual e o mesmo R%, mas a fórmula dá menos: 21,5° para um círculo de 30°.

**Abertura circular.** É um índice definido por Wallbrecher, `2·arcsen √(2λ₂)`, e não a abertura medida da guirlanda. Para polos distribuídos por igual em um arco:

| Abertura real | Abertura circular |
|---|---|
| 60° | 49° |
| 90° | 74° |
| 120° | 100° |
| 180° | cerca de 180° |

**Média de direções sem sentido.** O Fabric8 e o PyFabric invertem as medidas para o mesmo lado antes de somar. O método mais usado nas publicações dobra os ângulos. Com 40 direções, a diferença típica é de 0,03° para um desvio de 10°, 0,8° para 30° e 2,5° para 45°.

**Planos e linhas muito dispersos.** *k*, o cone e a abertura usam a distribuição de Fisher, feita para vetores com sentido. Para eixos, ela só é adequada em dados concentrados. O APSG recomenda as distribuições de Watson ou de Bingham. Por isso, o cone e a abertura não são calculados com *k* menor que 4.

**Teste de significância.** Ele só indica se os dados podem vir de uma distribuição uniforme. Várias famílias em direções diferentes, juntas, podem parecer aleatórias; por isso, um resultado baixo não prova que não há estrutura.

**Agrupamentos.**
- Os grupos dependem da densidade escolhida. Compare vários valores.
- O artigo de 1978 aceita grupos com 4 medidas e compara só os cones de confiança. O PyFabric segue o código do Fabric8: no mínimo 5 medidas, e cone + abertura.
- O Fabric8 também rejeita os agrupamentos com cone maior que a abertura, regra que não foi encontrada no artigo. Na prática, um agrupamento precisa de pelo menos 8 medidas com 99% de confiança, 6 com 95% e 5 com 90%, mesmo que elas sejam quase paralelas. Para ver grupos pequenos, use 90%.
- "Sem separação" é uma regra prática: os círculos (cone + abertura) de dois grupos se sobrepõem. Não é um teste estatístico formal.
- Uma cadeia de medidas próximas forma um só grupo, mesmo que as pontas estejam distantes.

**Falhas e tensões.**
- Os diedros mostram áreas onde σ1 e σ3 podem estar, não uma solução única, e [não dão o R](https://en.wikipedia.org/wiki/Paleostress_inversion). Com 60 falhas simuladas, o centro das áreas ficou tipicamente de 2° a 7° dos eixos verdadeiros. Poucas falhas, ou falhas com direções parecidas, dão áreas maiores.
- O R depende de σ1 e σ3. Se eles estiverem errados, o R também estará.
- As estrias teóricas supõem que a falha desliza na direção da maior tensão de cisalhamento, e que todas as falhas tiveram a mesma tensão. [Modelos numéricos](https://opac.geologie.ac.at/ais312/dokumente/EGU/EGU2014-4103.pdf) mostram que nem sempre é assim.
- A flutuação não considera o sentido, como no Fabric8. O PyFabric informa quantas falhas se moveram contra o sentido esperado.
- O método direto deixa de fora as falhas que nenhum R explica e tende a 0,5 se os dados forem dispersos. Prefira a iteração.
- A inversão supõe que todas as falhas tiveram a mesma tensão, e tensões cisalhantes de tamanho parecido. As margens de erro mostram só a dispersão dos dados: não mostram uma mistura de eventos.
- O R depende do que se considera o melhor ajuste. Nas falhas de AVB, R de 0,10 a 0,30 dá quase a mesma flutuação (8,1° a 8,6°), e a margem de 95% vai de 0,03 a 0,40. O 0,47 de Angelier está fora dela.
- Se R estiver perto de 0, σ2 e σ3 podem trocar de lugar, e a margem de σ3 fica larga: 47° em TYM. Se R estiver perto de 1, o mesmo acontece com σ1 e σ2.
- Os eixos de encurtamento e extensão mostram deformação, não tensão. Todas as falhas têm o mesmo peso, porque os seus deslocamentos não são conhecidos.

**Dobras.**
- Três pontos descrevem só a forma geral de um quarto de dobra. Escolha com cuidado o ponto de inflexão e a charneira: eles mudam b3 mais do que os outros pontos.
- A espessura precisa de uma seção perpendicular ao eixo da dobra. Em uma seção oblíqua, a forma e a espessura mudam.
- A definição de espessura como a [distância entre as duas tangentes](https://psgt.earth.lsa.umich.edu/chapter/8/folds_sm.html) e a espessura na charneira da própria camada como referência foram conferidas em Ramsay (1967, p. 360). Hudleston (1973) não foi lido no original.

**Deformação a partir de objetos.**
- Os três métodos supõem que, antes da deformação, os objetos não tinham orientação preferencial ou tinham espaçamento uniforme. Eles medem a deformação dos objetos, que pode ser menor que a da rocha se a matriz for menos resistente.
- "Symmetrical" (simétrico) no método Rf/φ não prova isso. Em simulações com deformação 2, objetos já alinhados com a deformação, ou perpendiculares a ela, passaram no teste em 78% a 100% das amostras, e a razão de deformação variou de 1,2 a 4,9.
- A média das matrizes de forma tem o mesmo limite: os objetos não podem ter tido orientação preferencial antes da deformação. As margens de erro não mostram esse problema.
- Com deformação fraca, a média das matrizes sai alta em média: sem nenhuma deformação, 60 objetos dão 1,05. As margens de erro começam então em 1,00, e o programa avisa que pode não haver deformação. Com deformação 1,1 e 10 objetos, as margens contêm a razão verdadeira em só 82% das amostras.
- A média harmônica de Rf fica sempre acima da razão de deformação, principalmente em deformações pequenas.
- No método de Fry, a elipse é ajustada a olho. Duas pessoas podem encontrar valores diferentes.
- Lisle (1985) foi lido no original: o índice de simetria, as médias e os 50 limites da tabela 4.1 são iguais. Ele usa 5, 10 ou 20 classes no χ², conforme o número de objetos. O PyFabric mantém as 4 ou 10 do Fabric8: em simulações com deformação 2, o resultado médio ficou entre 1,99 e 2,01 com qualquer uma delas.
- Fry (1979), Erslev (1988) e Panozzo (1984) não foram lidos no original.

**Calota com menos de 100 medidas.** O tamanho de 100/n por cento é a regra do Fabric8. Não foi encontrada uma publicação que a justifique. Para usar 1%, informe `cell=1`.

**Produto escalar.** O PyFabric segue o Fabric8, que calcula a densidade média com os pixels do desenho, sem os da borda.
- Essa média difere da exata. Para uma medida qualquer, ela vai de 11% menor a 1% maior com `smoothing=4` (padrão), e até 36% menor com `smoothing=1`.
- O desvio é maior com linhas quase horizontais ou planos quase verticais. Nesses casos, as densidades ficam altas demais, na mesma proporção em todo o diagrama.
- Níveis escolhidos pelo usuário são a soma dos cossenos elevados à potência, e crescem com o número de medidas. Não servem para comparar conjuntos de tamanhos diferentes.

**Platina universal.**
- O exemplo publicado (A1 = 60°, A2 = 30° W) confirma que o caimento é igual à inclinação lida e que o azimute diminui quando A1 aumenta.
- O zero do azimute e o sinal da inclinação dependem da platina e da montagem da lâmina. O resultado pode ficar girado em 180°. Confira com um grão de orientação conhecida.
- A conversão vale para o eixo deitado, paralelo ao eixo E-W da platina (posição equatorial). Se o eixo foi posto na vertical (posição polar), use `90 − inclinação` e o lado oposto.
- A correção do índice de refração não é feita.

**Wellman, Flinn e Hsü, e caixa de cisalhamento.**
- O método de Wellman supõe que a deformação é a mesma em todos os fósseis e que as duas linhas eram perpendiculares. Se os pontos não formarem uma elipse, uma dessas condições não é verdadeira. Linhas próximas da linha de referência dão pontos perto das pontas dela, que informam pouco sobre a elipse.
- A intensidade da deformação e a forma não dependem do volume. Os alongamentos dependem: eles supõem que o volume não mudou. Por isso, podem ser diferentes dos que estão no arquivo.
- Na caixa de cisalhamento, `factor` só mostra o aspecto de um cisalhamento que cresce para cima. É a fórmula do Fabric8, sem significado físico.
- Wellman (1962), Flinn (1962), Hossack (1968) e Hsu (1966) não foram lidos no original.

**Método de Talbot.**
- As razões mudam muito com os dois ângulos. Em simulações com X/Y = 3 e Y/Z = 1,5, um erro de 2° em cada ângulo deu X/Y de 2,6 a 3,4 em 80% dos casos. Perto de um cone de 24° e 22°, como no manual, 2° levam X/Y de 12 a 20.
- Os eixos precisam de veios em todas as direções. Com 60 veios em todas as direções e erro de 2°, o erro típico foi de 8° para X com os veios esticados no meio, e de 15° para Z com os encurtados. Os outros dois eixos foram menos certos, com 11° a 32°. Se os afloramentos esconderem algumas direções, o erro é maior.
- Se o cone for quase redondo, os outros dois eixos não são definidos.
- O método supõe volume constante e que os veios acompanham a rocha. Veios mais resistentes que a rocha podem mostrar menos deformação, por isso o resultado é um mínimo. Um veio que primeiro encurtou e depois esticou deve ficar de fora.
- Talbot (1970) foi lido no original. As fórmulas dele dão as mesmas razões que o PyFabric em 1.560 elipsoides.
- Talbot marca na rede principalmente os **polos** dos veios. O Fabric8 e o PyFabric usam **linhas**: as direções dos veios na superfície do afloramento. Ele considera as linhas mais adequadas na teoria, mas mais demoradas de medir. Com polos, as razões sairiam erradas.

**Mapa estrutural.**
- Todos os dados de um mapa devem usar o mesmo sistema de coordenadas, com o mesmo fuso e datum. `convert_coordinates` muda o sistema, o que o Fabric8 não faz. Os arquivos CSV e Excel não trazem o datum: ele precisa ser informado. Os arquivos GeoJSON e GeoPackage o trazem.
- Os arquivos escritos por `write_stations` foram lidos pelo GDAL 3.12.4, a biblioteca que o QGIS usa, e os arquivos escritos pelo GDAL foram lidos pelo PyFabric, com 719 pontos no sistema suíço. As coordenadas e os mergulhos foram iguais. Os arquivos GeoPackage também passaram no validador do GDAL. Os arquivos não foram abertos no próprio QGIS.
- Dois shapefiles escritos pelo GDAL com os mesmos 719 pontos, com codificações diferentes das letras, foram lidos pelo PyFabric. As coordenadas, os mergulhos e as direções de mergulho foram iguais. Um shapefile sem o arquivo `.prj` é lido como latitude e longitude se todas as coordenadas couberem em 90° e 180°; senão, o sistema precisa ser informado.
- A precisão de uma conversão é a do método disponível. SAD 69 e Córrego Alegre 1970-72 têm 5 m; as grades do IBGE, que são melhores, só são usadas se estiverem instaladas no pyproj.
- Com latitude e longitude, a proporção só é exata na latitude média. Isso basta para mapas locais e regionais, mas não para continentes.
- Em UTM e Gauss-Krüger, o norte do mapa é o da quadrícula. As medidas de bússola se referem ao norte magnético; corrija-as com a declinação magnética, ao abrir o arquivo ou no menu *Calculate*. Para esses mapas, use o ângulo entre o norte da quadrícula e o norte magnético.
- A seta mostra o norte verdadeiro no meio do mapa, e os símbolos não são girados. O ângulo foi comparado com o do PROJ em cinco lugares, em UTM e no sistema suíço, com diferenças abaixo de 0,001°. Um fuso UTM sem datum basta para calculá-lo.
- A barra de escala dá comprimentos no terreno, no meio do mapa, de leste a oeste. Em latitude e longitude, a escala de norte a sul pode diferir em até cerca de 0,7%, porque a proporção do mapa é a de uma esfera.
- Uma imagem de fundo precisa ter o norte para cima e as mesmas coordenadas do mapa. Um mapa digitalizado em UTM não se ajusta exatamente a margens em latitude e longitude.
- Na janela, um mapa mostra os dados de um só sistema de coordenadas: o dos dados selecionados. O relatório diz quais dados ficaram de fora. Dados com o mesmo nome de sistema não são conferidos quanto ao datum.
- Efeito dos cliques em um mapa, em 300 simulações para cada caso, com `data/map.png` (740 × 600 pixels para 6,9 × 5,6 km). Os erros estão nos dois cantos e nas estações. Com 1, 2 e 3 pixels, 95% das estações ficaram a menos de 21, 40 e 62 m do lugar certo. Um pixel tem 9 m.

**Medidas a partir de imagens.**
- A precisão é a dos cliques. Em um estereograma com raio de 200 pixels, 1 pixel equivale a cerca de 0,4° no centro. Na borda de uma rede ortográfica, a precisão é muito pior. Use uma imagem grande.
- Pontos sobrepostos em um estereograma contam como um só; por isso, a estatística de uma reconstrução pode ser diferente da dos dados originais.
- A imagem deve ter a mesma escala nas duas direções. As fotos devem ser tiradas perpendicularmente ao plano medido; o PyFabric não corrige a perspectiva.
- Efeito dos cliques no strain, em 300 simulações para cada caso, com R verdadeiro de 2 a 30°. As faixas têm 90% dos resultados. Com 15 objetos de `data/objects.png` e erro de 2 pixels, R ficou entre 1,7 e 2,2 com elipses e entre 1,7 e 2,1 com contornos, e φ entre 24° e 36°. Com erro de 1 pixel, a faixa é quase a mesma: ela vem do pequeno número de objetos. Com os 12 fósseis de `data/fossils.png` e erro de 2 pixels, R ficou entre 1,8 e 2,2.
- Efeito dos cliques em um estereograma, em 300 simulações para cada caso, com `data/stereonet.png` (raio de 210 pixels). Os erros estão no diâmetro e nos pontos. Com 1, 2 e 3 pixels, 95% das linhas ficaram a menos de 0,9°, 1,9° e 2,8° das certas, e o eixo do grupo a menos de 0,8°, 1,5° e 2,3°.
- Efeito dos cliques em lineamentos, em 300 simulações para cada caso, com `data/lineaments.png`. Os erros estão na seta do norte, que tem só 60 pixels, e nos lineamentos. Com 1, 2 e 3 pixels, 95% dos azimutes ficaram a menos de 2,3°, 4,4° e 6,1° dos certos, em grande parte por causa da seta curta. Use a linha de norte mais longa da imagem, como um meridiano.
- Os contornos só precisam de 6 a 8 cantos. Em objetos com 30 pixels de diâmetro e erro de 2 pixels, um R verdadeiro de 2 virou 1,9 com 8 cantos e 1,6 com 20, porque os erros aumentam o contorno em todas as direções.
- A janela foi testada em um Mac, com cliques simulados. Não foi testada em Windows nem em Linux.

## Fontes

- Angelier, J. (1990). Inversion of field data in fault tectonics to obtain the regional stress. III. *Geophys. J. Int.* 103, 363-376. Só as tabelas com os dados e os resultados foram lidas.
- Bott, M. H. P. (1959). The mechanics of oblique slip faulting. *Geol. Mag.* 96, 109-117.
- Fisher, R. A. (1953). Dispersion on a sphere. *Proc. R. Soc. London A* 217, 295-305.
- Kwagalakwe, A. e outros (2025). [Constraining the Kinematics of the Victoria Microplate and the Northern Western Branch of the East African Rift System](https://doi.org/10.1029/2025GL116301). *Geophys. Res. Lett.* 52(20), e2025GL116301. O texto, a figura 1e e o Text S1 foram lidos na parte da inversão.
- Langway, C. C. (1958). [Ice fabrics and the universal stage](https://erdc-library.erdc.dren.mil/server/api/core/bitstreams/81b728f8-7e92-4ef8-e053-411ac80adeb3/content). SIPRE Technical Report 62.
- Lisle, R. J. (1985). *Geological Strain Analysis: A Manual for the Rf/φ Method*. Pergamon.
- Marrett, R. e Allmendinger, R. W. (1990). Kinematic analysis of fault-slip data. *J. Struct. Geol.* 12, 973-986. As partes sobre o método foram lidas.
- Michael, A. J. (1984). Determination of stress from slip data: faults and folds. *J. Geophys. Res.* 89(B13), 11517-11526. As partes sobre o método foram lidas.
- Michael, A. J. (1987). [Use of focal mechanisms to determine stress: a control study](https://doi.org/10.1029/JB092iB01p00357). *J. Geophys. Res.* 92(B1), 357-368. Só os trechos sobre as margens de erro foram lidos.
- Nabavi, S. T.; Fossen, H. (2021). [Fold geometry and folding: a review](https://doi.org/10.1016/j.earscirev.2021.103812). *Earth-Science Reviews* 222, 103812. Foram lidas as partes sobre a geometria e a classificação das camadas dobradas, e os valores da figura 14.
- Mulchrone, K. F., O'Sullivan, F. e Meere, P. A. (2003). [Finite strain estimation using the mean radial length of elliptical objects with bootstrap confidence intervals](https://doi.org/10.1016/S0191-8141(02)00049-4). *J. Struct. Geol.* 25, 529-539. Só os trechos sobre as margens de erro foram lidos.
- Shimamoto, T. e Ikeda, Y. (1976). [A simple algebraic method for strain estimation from deformed ellipsoidal objects. 1. Basic theory](https://doi.org/10.1016/0040-1951(76)90107-4). *Tectonophysics* 36, 315-337. A parte em duas dimensões foi lida.
- Talbot, C. J. (1970). [The minimum strain ellipsoid using deformed quartz veins](https://doi.org/10.1016/0040-1951(70)90027-2). *Tectonophysics* 9, 47-76.
- Wallbrecher, E. (1978). [Ein Cluster-Verfahren zur richtungsstatistischen Analyse tektonischer Daten](https://doi.org/10.1007/BF01983240). *Geol. Rundsch.* 67, 840-857. Foram lidos o método, o exemplo e os seus resultados.
- Wallbrecher, E., Fritz, H. and Unzog, W. (1996). Estimation of the shape factor of a palaeostress ellipsoid by comparison with theoretical slickenline patterns and application of an eigenvalue method. *Tectonophysics* 255, 177.
- Wang, Y. et al. (2002). [A vertical girdle fabric in the NorthGRIP deep ice core](https://doi.org/10.3189/172756402781817301). *Ann. Glaciol.* 35, 515-520. Traz as fórmulas de R% (de Wallbrecher, 1978) e da abertura esférica.
- Woodcock, N. H. (1977). Specification of fabric shapes using an eigenvalue method. *Geol. Soc. Am. Bull.* 88, 1231-1236.
- Woodcock, N. H. and Naylor, M. A. (1983). [Randomness testing in three-dimensional orientation data](https://www.sciencedirect.com/science/article/abs/pii/0191814183900585). *J. Struct. Geol.* 5, 539-548.
- Limites citados desse trabalho: [Random variation of fabric eigenvalues](https://www.researchgate.net/publication/230522370_Random_variation_of_fabric_eigenvalues_Implications_for_the_use_of_A-axis_fabric_data_to_differentiate_till_facies).
- Ângulos dobrados: [Multimodal Distributions for Circular Axial Data](https://arxiv.org/pdf/2504.04681v2).
- Curtose circular: [arXiv 2601.19117](https://arxiv.org/pdf/2601.19117) e [arXiv 1712.01824](https://arxiv.org/pdf/1712.01824).
- Programas: [APSG](https://github.com/ondrolexa/apsg) e [mplstereonet](https://mplstereonet.readthedocs.io/en/latest/mplstereonet.html).

Bott (1959), Fisher (1953), Woodcock (1977), Woodcock e Naylor (1983) e Wallbrecher (1986) não foram lidos no original. As fórmulas de Fisher e Woodcock foram conferidas por programas e trabalhos que os citam; as de R% e da abertura esférica, em Wang et al. (2002); a abertura circular, só pela ajuda do Fabric8.
