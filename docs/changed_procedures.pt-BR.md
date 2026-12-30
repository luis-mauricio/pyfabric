[English](changed_procedures.en-US.md)

# Procedimentos alterados no PyFabric

Onde o PyFabric calcula ou desenha de forma diferente do Fabric8, o que mudou e por quê. Os números são os do [relatório de erros](fabric8_errors.pt-BR.md), que traz os detalhes. Sem número, a mudança é uma escolha, e não a correção de um erro.

| Procedimento | Fabric8 | PyFabric | Por que mudou | Erro |
|---|---|---|---|---|
| Arredondamento | Arredonda azimute e mergulho para graus inteiros a cada etapa | Só arredonda o que é mostrado | Os arredondamentos se acumulam ao longo das etapas | – |
| Ângulo entre planos ou entre linhas | Arredonda a metade do ângulo e multiplica por 2; o resultado é sempre par | Não arredonda | Um ângulo de 5° aparecia como 4° | – |
| Leitura e conversão de dados | Altera alguns valores (0, 90 e acima de 87) e usa fórmulas diferentes ao digitar e ao converter arquivos | Mantém os valores, usa uma só conversão e mostra as linhas com valores impossíveis | O mesmo dado mudava conforme a forma de entrada | 1, 2, 3, 4, 88 |
| Clique na borda da rede | Mostra caimento 90° | `unproject` devolve 0° | A borda da rede é horizontal | 5 |
| Valores de um clique na rede | Mostra uma linha ou um plano, conforme o tipo de dado, em graus inteiros | Mostra os dois, a linha e o plano com esse polo, com uma casa decimal | Um clique tem os dois significados | – |
| Janelas | Um conjunto de telas para cada método; o gráfico vem depois de todas as escolhas | Uma só janela; o gráfico muda a cada escolha | Os mesmos dados podem ser vistos de várias formas sem abrir de novo | – |
| Salvar dados | Substitui o arquivo | Pergunta antes, se for o arquivo de onde os dados vieram. Todas as linhas são salvas, também as que um filtro deixou de fora | Os nomes das colunas podem mudar e as outras planilhas se perdem; em alguns tipos de dados, como dobras e contornos, as outras colunas também | – |
| Rotação de linhas quase verticais | Acima de 87,4°, o caimento vira 90° | Calcula o caimento em todos os casos | Erro de até 2,6° | 41 |
| Casos sem resposta única: interseção de planos paralelos, simetria de planos perpendiculares | Mostra um resultado assim mesmo | Mostra uma mensagem | Não há uma resposta única | – |
| Média de planos, linhas e direções | Compara cada medida com a soma das anteriores, uma só vez, com o limite 1,14148 | Parte de uma direção que não depende da ordem, usa o limite √2 e repete até nenhuma medida mudar de lado | A média mudava com a ordem dos dados, e o limite estava errado | 6, 21 |
| Azimute da média e dos eixos | Vira 0 se a direção for quase vertical; o quadrante é escolhido depois de arredondar | Calcula o azimute em todos os casos, sem arredondar | O azimute se perdia ou se invertia | 7, 8 |
| Cone e abertura de dados dispersos | Mostra 0 ou um ângulo negativo | Mostra "não definido" se *k* for menor que 4 ou se o cone passar de 90° | O número não tinha significado | 9 |
| Arco da guirlanda | Sempre na projeção de Lambert | Na projeção do gráfico | O arco ficava fora dos dados | 10 |
| Direções com comprimento ou com sentido | Decide como somar pela presença de comprimentos | Decide pela opção `polar`: eixos ou direções com sentido | Lineamentos opostos se anulavam, e correntes opostas se somavam | 11, 12, 13 |
| Setores da roseta | O intervalo flutuante soma um passo a mais; 360 não é contado | O setor tem a largura pedida, e a contagem passa pelo norte | Os setores tinham largura errada e perdiam dados | 14, 15 |
| Linhas dos contornos de densidade | Interpola pontos a cada 3° | Usa uma malha fina. O máximo e os níveis continuam nos pontos do Fabric8 | Linhas mais fiéis, com os mesmos valores | – |
| Unidade dos níveis automáticos | Número de medidas na calota | Múltiplos da distribuição uniforme | Com menos de 100 medidas, o nível ficava errado | 16 |
| Máximo de densidade e contagem | Posição com 3° a mais; às vezes pula um ponto da malha | Posição do próprio ponto; conta em todos os pontos | A posição informada não era a do máximo | 17, 20 |
| Máximo de densidade em vários pontos | Informa o último ponto da contagem | Informa o centro da maior área formada por esses pontos. O valor do máximo é o mesmo | Com poucas medidas, o último ponto pode estar na borda da área: tipicamente a 12° do centro com 10 polos, e a 1,5° com 20 ou 30 | – |
| Níveis e cores dos contornos | Arredonda os níveis manuais; as faixas de cor usam limites fixos | Usa os níveis informados nas linhas, nas cores e na legenda | O desenho não correspondia à legenda | 18, 19 |
| Limites do teste de significância | Curvas de uma imagem | Limites calculados por simulação; no mínimo 5 medidas | A imagem estava na posição errada | 22 |
| Ligação entre medidas no Clodat | Compara distâncias arredondadas para três casas e ignora parte das medidas | Compara os ângulos sem arredondar, com todas as medidas | Os grupos mudavam por causa do arredondamento e da direção | 23, 27 |
| Grupos do Clodat: aceitação e reunião | Alguns grupos ficam sem resultados; a reunião pode ler as medidas de outro grupo ou contá-las de novo | Cada grupo guarda as suas medidas; cada reunião é calculada separadamente | Os resultados podiam ser de outros dados | 24, 25, 26 |
| Margem de erro do eixo 1 de uma guirlanda, como o eixo de dobra | Não tem | Margem de 95%, opcional | Mostra a precisão do eixo | – |
| Diagramas de autovalores | Usam autovalores com três casas decimais | Usam as medidas diretamente | O menor autovalor podia virar 0 | 28 |
| Correção da estria | Mantém o sinal do caimento | Muda o sinal se a linha passar a cair para o outro lado | Para manter o mesmo movimento da capa | 34 |
| Diedros: σ1 e σ3 | O usuário marca com o mouse | Calcula o centro das melhores áreas; outros eixos podem ser digitados ou clicados | O resultado pode ser repetido | – |
| Diedros: contornos | Suaviza as contagens, com níveis entre o mínimo e o máximo | Desenha as contagens exatas, em porcentagem das falhas. A opção com cossenos ao quadrado continua disponível | Os níveis não correspondiam à legenda | 35 |
| R por iteração e pelo método direto | Usa ângulos entre azimutes, depois de girar os dados | Compara as direções como vetores, sem girar | Os polos, o lado do ângulo e o sentido se perdiam no caminho | 29, 30, 31, 36 |
| R direto: falhas usadas | Tira o sinal do R negativo e usa a falha | Deixa a falha de fora e informa quantas foram usadas | Nenhum R de 0 a 1 explica essas falhas | 40 |
| Sentido do movimento no cálculo de R | Não informa | O R continua sem considerar o sentido, como no Fabric8, mas o resultado diz quantas falhas se moveram contra o esperado | Ajuda a perceber eixos errados ou dados misturados | – |
| R por autovalores: troca de λ2 e λ3 | Troca se λ2 diminuir ou se uma primeira estimativa de R for 0,5 ou mais | Identifica cada um pelo seu eixo: mais próximo de σ1 ou de σ3 | A troca nem sempre ocorre em 0,5; depende dos planos medidos | 32 |
| R por autovalores: trecho da curva | Usa o último trecho em que λ2 ainda é menor que o medido | Usa o trecho mais próximo do ponto medido. A interpolação dentro dele é a mesma | Perto de R = 0 e R = 1 a curva pode voltar sobre si mesma, e o trecho escolhido era o errado | 32 |
| Linhas teóricas do Hoeppener | Calcula em um sistema fixo e gira até σ1 e σ3 | Calcula diretamente com σ1 e σ3 | A rotação podia ir para o lado errado | 33 |
| Estria teórica e seta do Hoeppener | O sentido e o lado vêm de comparações de ângulos ou de pixels | Vêm do vetor de tensão e do movimento da capa | O sentido se invertia em casos no limite | 37, 38 |
| Pontos do Mohr em 3D | Cada falha usa o seu próprio R, mas os círculos usam o R médio | `resolved_stress` usa o R que você informar. Nos exemplos, é o mesmo para todas as falhas | Com o mesmo R, os pontos sempre ficam entre os círculos | – |
| Escala do diagrama de Mohr | Divide pelo ângulo e pela maior tensão | A escala depende só das tensões informadas | Havia divisão por zero | 39 |
| σ1 e σ3 a partir de falhas: um segundo método | Só os diedros retos | O mesmo, por padrão. Também a inversão linear, com margens de erro opcionais | Nas simulações, os eixos ficaram mais perto dos verdadeiros, e as margens mostram a precisão deles | – |
| Eixos de encurtamento e extensão (P, T) | Não tem | Diagrama com os eixos de cada falha e os médios | Mostram a deformação das falhas, sem supor uma tensão | – |
| Ângulos em gon | O pitch, o seu plano e a abertura dos círculos mínimos não são convertidos; alguns comprimentos são | Converte todos os ângulos, e só os ângulos | Graus e gon ficavam misturados | 43, 44 |
| σ1 e σ3 por clique | Medidos a partir do meio da imagem, na projeção de Lambert | Medidos a partir do centro da rede, na projeção do gráfico | A posição ficava errada | 42 |
| Pontos do quarto de dobra | Números inteiros, com y sempre positivo | Decimais e valores negativos; uma sinforme dá a mesma forma que uma antiforme | Com valores negativos, b3 ficaria com o sinal errado | – |
| Ordem dos pontos do quarto de dobra | Não é conferida | Devem ir do ponto de inflexão até a charneira | Pontos fora de ordem dão uma forma sem significado | – |
| Vergência | Positiva para a esquerda no cálculo e para a direita no rótulo | Positiva para a direita | O rótulo e o cálculo discordavam | 47 |
| Diagrama de Fourier e gráfico de espessura | Pontos fora dos limites não aparecem; a curva é interrompida acima de 1,5 | Os eixos aumentam para mostrá-los | Dados sumiam sem aviso | – |
| Linhas do diagrama de Fourier | A versão impressa tem algumas linhas em outras posições | Usa sempre as da tela | As linhas da tela seguem melhor as formas ideais | – |
| Espessura que falta | Digitada como 0 | `None` ou `nan`; 0 não é aceito | 0 é uma espessura, e não um valor ausente | – |
| Espessura a partir do perfil | Comprimento da isógona, por cliques em uma imagem | Distância perpendicular à camada, a partir de pontos ao longo dos dois limites. Os pontos podem ser clicados em uma imagem | Dobras similares apareciam como paralelas | 45, 46 |
| Isógonas de mergulho | Desenhadas à mão, com uma linha que segue o mouse | Calculadas a partir de uma curva suave que passa pelos pontos de cada limite | Pode ser repetido e fornece a espessura | 48 |
| Desenho das calotas de contagem | Deixa de fora os nós das bordas direita e inferior e desenha alguns nós um pouco fora da rede | Desenha todos os nós dentro da rede, até a borda | O desenho não era simétrico; nenhum resultado depende dele | – |
| Rf/φ: ângulos medidos em imagens | Horários | Anti-horários, a partir da horizontal, como nos outros métodos | Os métodos não podiam ser comparados | 57 |
| Rf/φ: abertura de arquivos | Altera φ de 90 e 180 em 1° e deixa de fora razões menores que 1 | Mantém os ângulos e mostra uma mensagem para razões menores que 1 | Dados eram alterados ou perdidos sem aviso | 89 |
| Rf/φ: direção média e sua linha | Errada entre −45° e −90°; a linha fica a 90° do lugar acima de 45° | Calculada no quadrante certo | A direção da deformação saía errada | 49, 50 |
| Rf/φ: índice de simetria | Conta pixels do gráfico, fora do lugar | Compara os valores originais, pelo ângulo em relação à média | Dados simétricos eram rejeitados | 50, 51 |
| Rf/φ: limites do teste de simetria | Alguns números de objetos não têm limite | Pertencem à classe de baixo. A tabela é a mesma | O resultado não tinha significado | 56 |
| Rf/φ: simetria igual ao limite | Assimétrico | Simétrico, como em Lisle (1985) | Dados simétricos eram reprovados com mais frequência | 90 |
| Rf/φ: χ² | Classes fora do lugar; ângulos arredondados | Classes de mesma largura, sem arredondamento. O número de classes e as razões testadas são os mesmos | A razão de deformação saía baixa | 52 |
| Rf/φ: graus de liberdade do χ² | 8 ou 2 | 7 ou 1: o número de classes menos 3, como em Lisle (1985) | O ajuste parecia melhor do que é | 91 |
| Strain a partir de elipses: um segundo método | Só o menor χ² | O mesmo, por padrão. Também a média das matrizes de forma, com margens de erro opcionais | Dá a razão e a direção diretamente, sem passos de 0,1, e mostra a precisão delas | – |
| Fry: elipse calculada | Distância média entre todos os pares | Não incluída; a elipse é informada pelo usuário | Mostrava o formato da imagem | 53, 54 |
| Fry: elipse desenhada no gráfico | Quatro cliques, e eixos que podem ser movidos | Razão, ângulo e tamanho, digitados ou obtidos com cliques nas pontas dos dois eixos. Na janela, as pontas dos eixos podem ser arrastadas | Pode ser repetido | 58 |
| Fry normalizado | Divide pela média dos dois raios | Divide pela soma, como no manual do Fabric8 | Objetos que se tocam ficam à distância 1. A razão e o ângulo não mudam | – |
| Raio dos contornos | Distância até o vértice mais próximo | Distância até o lado mais próximo | O raio saía grande demais | 55 |
| Ângulo no método de projeção | De 1° a 180° | De −89° a 90°, que são os mesmos eixos | Os três métodos usam os mesmos ângulos | – |
| Hsü: intensidade da deformação | Fórmula invertida | Fórmula de Nádai (εs) | Os elipsoides menos deformados pareciam os mais deformados | 59 |
| Hsü: posição dos pontos | 2/3 · arctan ν | 30° · ν, como na grade | Os pontos não combinavam com a grade | 61 |
| Flinn e Hsü: entrada | Números inteiros; um tipo de dado por vez | Aceita decimais; os alongamentos são convertidos em eixos, como no Fabric8 | Mais preciso e sem limite de tamanho | 63 |
| Flinn e Hsü: esfera | Não considerada | Desenhada na origem | Causava erro | 62 |
| Caixa de cisalhamento: achatamento | Altura errada | A altura é a porcentagem informada | A área mudava | 60 |
| Caixa de cisalhamento: objetos | Linhas, círculos, retângulos e imagens na tela | Quaisquer pontos e imagens; cisalhamento para os dois lados | Também pode ser usado sem a janela | – |
| Wellman: cruzamento das linhas | Clicado na imagem | Calculado pelas direções das duas linhas, digitadas ou obtidas com cliques nas pontas | Pode ser repetido | – |
| Wellman: centro | Meio dos pontos extremos | Meio da linha de referência | A elipse saía do lugar | 64 |
| Wellman: elipse | Começa pelos pontos extremos; os eixos são movidos com o mouse | Razão e ângulo. Por padrão, passa pelos dois pontos da linha de referência, como a elipse de deformação | Um valor a menos para ajustar, e sem erro com 0° | 65, 66 |
| Talbot: pontas do cone | Dois cliques na rede | Duas linhas, ou dois ângulos a partir do eixo do cone. As linhas também podem ser clicadas na rede | Pode ser repetido | – |
| Talbot: razões dos eixos | Equação cúbica, sem parênteses ou com os ângulos a partir de outro eixo; ângulos arredondados para graus pares | Equação de segundo grau: 1 é sempre uma solução da cúbica e significa ausência de deformação. Ângulos sem arredondar | As razões saíam erradas | 67, 68 |
| Talbot: cones impossíveis | Dá um resultado assim mesmo | Mostra uma mensagem se os ângulos não forem compatíveis com volume constante | As razões não teriam significado | – |
| Talbot: veios do lado errado | Não informa | Informa quantos veios não concordam com o cone | Ajuda a escolher as pontas | – |
| Talbot: eixos | Usa alguns veios do outro tipo; dois nomes estão trocados | Usa só os veios de dentro do cone; Y é o eixo do meio | Os eixos ficavam fora do lugar | 69, 70 |
| Talbot: cone na rede | Elipse no plano do gráfico, girada até o lugar | O próprio cone calculado | Mostra exatamente o limite usado nas razões | – |
| Talbot: entrada | Azimutes negativos para encurtamento | Uma coluna com o tipo de deformação; as mesmas conversões das outras linhas | Alguns azimutes eram lidos com o tipo ou a unidade errada | 72, 73 |
| Mohr de deformação | Escala a partir do cisalhamento da linha escolhida; λ arredondado para duas casas | Escala a partir do círculo; sem arredondar | A escala estava errada, e 0° causava erro | 71, 74 |
| Estrias teóricas: sentido | Sinal do caimento, perdido na lista | Escrito como normal ou inversa | Falhas normais pareciam inversas | 75 |
| Mapa: proporção | Minutos de latitude e de longitude com o mesmo comprimento | Proporção certa na latitude média | As direções no mapa não combinavam com os símbolos | 76 |
| Mapa: margens | Arredondadas para minutos ou metros inteiros; podem ser movidas em passos | Sem arredondar; podem ser informadas como coordenadas. A folga continua sendo de 20% de cada lado | Áreas pequenas ficavam fora do mapa | 77, 80 |
| Mapa: recortar uma área | As estações de fora são apagadas dos dados | São apenas escondidas | Os tipos eram trocados | 78 |
| Mapa: imagem de fundo | Depende do formato | Sempre se ajusta às margens informadas | Algumas imagens ficavam fora do lugar | 79 |
| Mapa: seta de uma linha | A ponta fica na estação | O início fica na estação; `station="tip"` dá a seta do Fabric8 | A seta parte de onde a linha foi medida, como no [padrão americano](https://ngmdb.usgs.gov/fgdc_gds/geolsymstd/fgdc-geolsym-sec09.pdf) (FGDC) | – |
| Mapa: camadas horizontais, verticais e invertidas | O mesmo símbolo para todos os planos, e a mesma seta para todas as linhas | Símbolos do [padrão americano](https://ngmdb.usgs.gov/fgdc_gds/geolsymstd/fgdc-geolsym-sec06.pdf) para mergulhos e caimentos que se arredondam para 0 e 90, para as camadas marcadas como invertidas e para a foliação; `symbols="fabric8"` dá um só | Com um símbolo só, uma camada horizontal parece ter direção | – |
| Mapa: lado das coordenadas | Um setor (NE, NW, SE ou SW) para todos os dados | Cada coordenada pode ter sua letra ou sinal; `sector` vale para as que não têm | Permite áreas que cruzam o Equador ou Greenwich | – |
| Mapa: coordenadas de tabelas | Graus com minutos ou segundos; metros inteiros | Também graus decimais e metros com decimais | Comuns em arquivos de GPS | 84, 85 |
| Mapa: diagramas | Arquivos GIF, com o raio em mm | Estereograma ou roseta desenhados direto no mapa, com o diâmetro em mm | Não é preciso salvar uma imagem antes | – |
| Cliques em imagens | Em cada tela | Uma só janela, `click_points`, aberta por um script. Os cálculos são funções separadas, que também aceitam pontos digitados | Os pontos podem ser gravados, e o cálculo, repetido. Um notebook não consegue abrir a janela | – |
| Foto que não está nivelada | A imagem é girada | Os pontos são girados, e não a imagem | Exato, em qualquer ângulo | 87 |
| Reconstrução: nível da imagem | O centro fica na altura do segundo clique | Uma imagem inclinada é corrigida com as duas pontas do diâmetro leste-oeste | Uma imagem digitalizada pode não estar nivelada | – |
| Reconstrução: valores | Graus inteiros. Um ponto na altura do centro é movido em 1 pixel, para evitar divisão por zero | Sem arredondar nem mover | Mais preciso | – |
| Reconstrução: pontos fora do círculo | Ignorados | Até 2% fora, movidos para a borda; além disso, mensagem de erro | É fácil clicar um pouco fora em linhas horizontais | – |
| Roseta a partir de imagem | Primeiro a ponta da seta, depois o início; comprimento dividido por 5 e arredondado | Primeiro o início, depois a ponta; comprimento em pixels | A ordem mais comum | 86 |
| Cliques em um mapa | O tipo e os ângulos são digitados depois de cada clique | As medidas e os pontos são informados separadamente | Podem vir de uma tabela | 81, 82, 83 |
| Janela: falhas que não se ajustam | Apagadas dos dados com um clique no Hoeppener | Desmarcadas com um clique ou na tabela; saem dos cálculos, ficam em cinza e podem ser marcadas de novo | Nenhuma medida se perde, e a escolha pode ser revista | – |
| Janela: σ2 no diagrama de Mohr | Arrastado com o mouse | O valor de R é digitado, e os círculos acompanham | O mesmo valor pode ser repetido | – |
| Janela: desvio de cada falha | Só a média (flutuação) | Também uma coluna com o ângulo de cada falha | Mostra quais falhas não se ajustam | – |
| Janela: vergência na foto (Fourier) | A foto é cisalhada até o plano axial ficar vertical | A foto não é cisalhada: as linhas-guia a 1/3 e 2/3 é que ficam inclinadas, e a vergência entra no cálculo | A foto não é deformada | – |
| Janela: isógonas na foto | Desenhadas uma a uma, arrastando linhas até a tangente | Calculadas a partir de pontos clicados nos dois limites da camada, com curvas suaves que podem se afastar dos pontos até o erro informado (2 pixels para cliques) | Pode ser repetido, e os pontos podem ser salvos | – |
| Janela: elipse de Fry e Wellman | Um menu para cada ajuste (eixo longo, eixo curto, tamanho, rotação em passos) | As pontas dos eixos e a linha são arrastadas diretamente, ou R, φ e o comprimento são digitados | Menos passos, e os mesmos valores podem ser repetidos | – |
| Janela: primeira elipse de Wellman | Tirada da extensão dos pontos; R pode ficar abaixo de 1 | Um círculo que passa pelos dois pontos de referência, com aviso de que não é resultado | Não sugere um valor, e R nunca fica abaixo de 1 | 65 |
| Janela: cruzamentos de Wellman | O usuário clica em cada cruzamento das linhas | Calculados a partir das duas linhas de cada objeto | Retira um clique, e o erro dele, de cada objeto | – |
| Janela: primeira elipse de Fry | Definida com quatro cliques | Um círculo, para arrastar | O mesmo resultado com menos cliques | – |
| Janela: cone de Talbot | Dois cliques, primeiro a ponta longa e depois a curta; para mudar, é preciso recomeçar | Dois cliques em qualquer ordem: cada ponta vai para o eixo mais próximo. As pontas podem ser arrastadas ou digitadas | Os ângulos ficam certos mesmo se o clique não cair exatamente no eixo, e os valores podem ser repetidos | – |
| Janela: precisão do Talbot | Não é mostrada | As razões de todos os cones, de 1° em 1°, com o mesmo número de veios do lado errado ou menos | Vários cones separam os veios igualmente bem: em `veins.csv`, os que deixam até 3 veios do lado errado têm X/Y de 2,4 a 4,9 | – |
| Janela: Flinn e Hsü | Um tipo de dado por vez | Todos os dados marcados juntos, também o resultado do Talbot | Podem ser comparados | – |
| Janela: caixa de cisalhamento | Cada deformação substitui os objetos da tela | O original e o resultado lado a lado, na mesma escala. Várias deformações podem ser feitas em sequência e desfeitas | O original não se perde | – |
| Janela: strain na caixa de cisalhamento | Só γ | Também R e φ da elipse em que um círculo se transforma, se o strain é igual em todas as alturas | Pode ser comparado com os outros métodos | – |
| Janela: estações clicadas em um mapa | O tipo e os ângulos são digitados depois de cada clique | Igual, ou os lugares são dados às linhas de dados já abertos | Medidas que já estão em uma tabela não precisam ser digitadas de novo | – |
| Janela: diagramas no mapa | Arquivos GIF | Desenhados a partir dos dados, com as opções das abas *Stereonet* e *Rose diagram*. Podem ser arrastados | Acompanham as correções feitas nos dados | – |
| Janela: norte dos lineamentos | A imagem é girada pixel por pixel | Só o desenho na tela é girado; os azimutes são calculados com os pixels do arquivo. Sem o norte, o alto da imagem é o norte | A imagem não perde qualidade, e qualquer ângulo funciona | 86 |
| Janela: diâmetro do estereograma publicado | A imagem é recortada no círculo depois dos cliques | A imagem não é recortada. Um círculo tracejado pelos dois cliques mostra se eles estão certos | Dá para ver um diâmetro errado, ou uma imagem com escalas diferentes nas duas direções | – |
| Janela: declinação magnética | Não encontrada no código-fonte | Uma correção opcional dos azimutes, ao abrir um arquivo ou depois. Os resultados e os arquivos salvos informam o valor aplicado | As bússolas medem a partir do norte magnético. Sem a correção, os valores não mudam | – |
| Janela: outras colunas de um arquivo | Um filtro por elas não foi encontrado no código-fonte | São mostradas, podem ser corrigidas e são salvas. Um filtro pelos valores delas, ou um conjunto de dados para cada valor. Os resultados informam o filtro | Medidas de rochas ou afloramentos diferentes, juntas, podem dar uma média ou um eixo de dobra que não existe. Sem filtro, os valores não mudam | – |
| Janela: arquivo de projeto | Guarda algumas configurações em `Fabric.ini`, como as pastas e o idioma. Um arquivo com todo o trabalho não foi encontrado no código-fonte | Um arquivo com os dados, as correções, as opções e os ajustes feitos à mão | Para continuar o trabalho em outro dia. Os valores não mudam | – |
