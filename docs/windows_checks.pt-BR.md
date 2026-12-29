[English](windows_checks.en-US.md)

# Testes para fazer no programa original

Lista do que vale a pena testar no `Fabric8.exe`, no Windows, no final do projeto. Nada aqui foi executado no programa original ainda. Os valores "esperados" vêm de rotinas transcritas em Python ou da leitura do código.

Os erros 13, 17, 19, 22, 27, 35, 42, 45, 57, 59, 60, 67, 70, 71 e 75 já aparecem em imagens do programa original, nos manuais. Se o tempo for curto, eles podem ficar por último. Os erros 19, 51, 60, 67, 68 e 70 dependem da versão: uma mais antiga não os tinha.

**Antes de começar**

1. Anotar a versão mostrada pelo programa. O `.exe` pode ser diferente do código-fonte.
2. Usar graus inteiros: o Fabric8 não aceita decimais nos ângulos.
3. Em cada teste, guardar uma imagem da tela e os números.

## Possíveis erros

| Prioridade | Teste | O que fazer | Esperado no Fabric8 | PyFabric | Erro |
|---|---|---|---|---|---|
| Alta | Abrir arquivos | Gravar e reabrir planos com mergulhos 0 e 90 e azimute 0 | 0 vira 1, 90 vira 89 | Os mesmos valores | 1 |
| Alta | Conversão de direção | Converter um arquivo com direções acima de 180 | O plano mergulha para o lado oposto | O mesmo lado de quando se digita | 3 |
| Alta | Plano de simetria | Planos 090/50 e 270/50 | Plano horizontal | Plano vertical, 090/90 | 6 |
| Alta | Média de planos suaves | 056/05, 050/08, 062/04 e 056/06 | 000/06 | 055/06 | 7 |
| Alta | Ordem das medidas | Direções 020, 030, 080, 170; depois 080, 170, 020, 030 | 029 e depois 173 | 029 nas duas | 21 |
| Alta | Lineamentos com comprimento | 002, 178, 005 e 176, todos com comprimento 1 | Média 090 | Média 000 | 11 |
| Alta | Teste de significância | `data/joints.csv`, em graus inteiros; fotografar o diagrama | Posição das curvas: limite de 95% perto de 1,57 para 50 medidas | Perto de 2,08 | 22 |
| Alta | Clodat | `data/joints.csv`, em graus inteiros, densidade 2 | O grupo de 30 planos perto de 225/86 fica sem resultados | Média 225/86, *k* = 96 | 23, 26 |
| Alta | R por iteração | As 12 falhas abaixo, σ1 000/90, σ3 120/00 | R = 0,92, desvio médio 15,6° | R = 0,80, 0,2° | 29, 36 |
| Alta | R direto | As mesmas falhas | Usa só 3 falhas; R médio 0,83 | R = 0,80 | 30, 31 |
| Alta | R por autovalores | As mesmas falhas | R = 1,00 | R = 0,80 | 32 |
| Alta | Linhas teóricas do Hoeppener | σ1 030/00 e R = 0,4, com σ3 120/00 e depois 300/00 (o mesmo eixo) | Dois padrões diferentes | O mesmo padrão | 33 |
| Alta | σ1 com o mouse | Diedros com quaisquer falhas: clicar no centro da rede e escolher σ1 | 180/85, ou perto disso | Um eixo vertical é 000/90 | 42 |
| Alta | Espessura a partir de uma imagem | Abrir [esta dobra similar](windows_checks_similar_fold.png). Clicar nos dois pontos da charneira (0°) e depois nas duas pontas de cada linha | Razões perto de 1,00 em todos os mergulhos | 0,98 em 10°, 0,87 em 30° e 0,64 em 50° | 45 |
| Alta | Vergência | Fourier, digitado: vergência 20, pontos 144,120, 276,208 e 387,240. Repetir com −20 | b1 = 0,74 com +20 e 1,26 com −20 | 1,26 com 20 e 0,74 com −20 | 47 |
| Alta | Fry: elipse calculada | `data/centres.csv`, método convencional: desenhar uma elipse qualquer com os quatro cliques e ler a calculada | R = 1,5 | Não incluída. A deformação é 2,0 | 53 |
| Alta | Rf/φ: razão de deformação e simetria | Os 40 primeiros objetos de `data/ellipses.csv`, ângulos em graus inteiros, 5% | Rs = 1,7, simetria 0,60 | Rs = 2,2, simetria 0,80 | 51, 52 |
| Alta | Rf/φ: direção média | Rf 2,0, 2,4, 1,8, 2,2, 3,0 e 2,6, com φ −50, −55, −60, −65, −70 e −58 | Média 60, linha desenhada em −30, simetria 0,00 | Média −60, simetria 0,67 | 49, 50 |
| Alta | Wellman: centro e primeira elipse | Arquivo de texto `test.wel`: uma primeira linha qualquer e depois 520,279, 504,213, 393,224, 354,245 e 320,271, um ponto por linha. Abrir a opção de girar a elipse e apertar OK sem girá-la | Centro em 420,246 e R = 0,33 | Os pontos estão em uma elipse de centro 400,300, R = 2 e 30° | 64, 65 |
| Alta | Talbot: razões, estiramento | Qualquer arquivo de veios com os esticados no meio. Escolher "Extension" e clicar nas pontas da elipse. Anotar os pontos clicados | Para um cone de 24° e 22°, 7,7 e 2,2, como no manual | 15,6 e 1,1 | 67 |
| Alta | Talbot: razões, encurtamento | Veios encurtados no meio; escolher "Shortening" e clicar a cerca de 74° e 69° de Z | 1,2 e 1,65 | 1,5 e 3,0 | 68 |
| Alta | Talbot: eixos com veios misturados | Veios encurtados 000/80, 090/80, 180/80 e 270/80, cada um seguido do veio esticado 045/05. Escolher "Shortening" | Um eixo em 045/05, o veio esticado | Z em 000/90 | 69 |
| Média | Correção da estria | Digitar a falha 070/37, estria 165/−2 | 342/−1 | 342/+2, o mesmo movimento | 34 |
| Média | Legenda dos diedros | As 12 falhas abaixo | A linha "20%" fica onde 1 das 12 falhas concorda | Em 20% das falhas | 35 |
| Média | Diagrama de Mohr | σ1 100, σ2 20, ângulo 0 | Mensagem de erro ou programa fecha | σn 100, τ 0 | 39 |
| Média | Estria horizontal no Hoeppener | Falha 090/90, estrias 000/0 e 180/0 | A seta não muda de lado como deveria | Setas opostas | 38 |
| Média | Roseta | Medidas em 360; depois, intervalos flutuantes de 20° com passo de 4° | 360 não é contado; setores de 24° | 360 é igual a 0; setores de 20° | 14, 15 |
| Média | Posição do máximo de densidade | `data/foliation.csv`, em graus inteiros | 3° a mais no azimute e na inclinação que o ponto mais denso | O ponto mais denso | 17 |
| Média | Rotação de linha quase vertical | Linha 180/68, 20° em torno de 090/00 (o sentido da rotação importa) | 180/90 | 180/88 | 41 |
| Média | Direções com sentido | 080, 085, 090, 095, 100 e 270, sem comprimento, faixa de 0 a 360° | Grau de orientação 98% | 66%, com `polar=True` | 12 |
| Média | Assimetria e curtose | 060, 242, 065, 250, 071, 256 e 090, faixa de 0 a 180°. Calcular a estatística **antes** de desenhar a roseta, que muda os dados | Assimetria −19,7 e curtose −4618 | −2,61 e −0,10 | 13 |
| Média | Clodat: medidas de outro grupo | [Dados 24](windows_checks_clodat_24.csv), linhas, densidade 8 | Grupos 1 e 2 reunidos: 41 medidas, *k* = 3,5 | Grupos 1, 2 e 3 reunidos: 41 medidas, *k* = 16,7 | 24, 27 |
| Média | Clodat: duas reuniões | [Dados 25](windows_checks_clodat_25.csv), linhas, densidade 5 | Só a última reunião aparece, com 77 medidas, *k* = 3,0 | Duas reuniões, com 23 e 45 medidas | 25, 27 |
| Média | Clodat: arredondamento | [Dados 27](windows_checks_clodat_27.csv), linhas, densidade 8 | Dois grupos, com 10 e 8 medidas | Um grupo com 10 e um rejeitado com 7 | 27 |
| Média | R direto negativo | Só a falha 141/78, estria 172/−76, σ1 000/90, σ3 120/00 | R = 0,43 | Mensagem: nenhum R explica a falha | 40, 30 |
| Média | Pitch em gon | Ângulos em gon, sentido de mergulho: plano 100/50, pitch 50 horário | 047/36 | 035/30 | 44 |
| Média | Espessuras de outra dobra | A partir de uma imagem: uma dobra com 5 isógonas e uma nova com 2. Gravar e abrir o arquivo | A segunda dobra tem 5 espessuras | Ela tem 2 | 46 |
| Média | Fry: ângulo da elipse calculada | Clicar em pontos que preencham uma área alongada para cima e para a direita | Ângulo negativo | Não incluída | 54 |
| Média | Rf/φ: ângulo a partir de uma imagem | Clicar em uma elipse que sobe 30° para a direita | 150 | 30 | 57 |
| Média | Fry: elipse horizontal | Desenhar uma elipse com φ = 0 e mover o eixo longo | Mensagem de erro | Aceito | 58 |
| Média | Hsü: intensidade da deformação | Eixos 120/100/100 e 140/120/80 | O primeiro ponto na borda, em 1,32, e o segundo em 0,61. O primeiro valor está em uma imagem do manual | 0,15 e 0,41 | 59 |
| Média | Caixa de cisalhamento: achatamento | Retângulo ou imagem, achatar para 70% e depois para 40% | 45% da altura, como no manual; depois invertido, ou nada | 70% e 40% | 60 |
| Média | Hsü: grade | Eixos 140/120/80 | Ponto em 0,54 entre as linhas de ν | 0,45 | 61 |
| Média | Talbot: nomes dos eixos | Veios esticados 000/00, 040/00, 320/00, 000/10 e 180/10. Escolher "Extension" | Y em 000/90 e Z em 090/00 | Y em 090/00 e Z em 000/90 | 70 |
| Média | Mohr de deformação: escala vertical | e1 0,2, e2 −0,3, ângulo −23 | −0,48 na borda do círculo, como no manual | −0,67 | 71 |
| Média | Mapa: proporção | Coordenadas geográficas, setor NE. Planos 000/10 em 47°00.000' 007°00.000' e 000/20 em 47°30.000' 007°44.196' | A linha entre os dois símbolos fica em cerca de 056 | 045, a direção no terreno | 76 |
| Média | Mapa: uma só estação | Coordenadas geográficas, setor NE, plano 120/30 em 50°35.234' 007°40.534' | O símbolo não aparece no mapa | O símbolo no meio | 77 |
| Média | Mapa: recortar uma área | Digitar um plano, uma linha e um plano, de oeste para leste, e recortar o mapa sem o primeiro | A linha é desenhada como plano, e o plano como linha | Os tipos não mudam | 78 |
| Média | Cliques em um mapa | Abrir uma imagem quadrada de um arquivo, com margens de 4 × 4 minutos, e clicar no canto inferior direito | Cerca de 3,2 minutos a partir do canto superior esquerdo | 4 minutos | 81 |
| Média | Mapa a partir do Excel: segundos | Coordenadas como dd°mm'ss.s'', com 12.5 segundos | 12,2 segundos (0,203 minuto) | 12,5 (0,208 minuto) | 84 |
| Baixa | Arquivo de pares | Abrir um arquivo de falhas em que um plano tem mergulho 88 | 85 | 88 | 2 |
| Baixa | Plano para leste | Converter o arquivo com 090/30 para direção e de volta | 270/30 | 090/30 | 4 |
| Baixa | Clique na borda | Clicar no círculo externo, em Lambert | Caimento 90 | 0 | 5 |
| Baixa | Média perto do sul | Linhas 179/30, 180/30 e 180/31 | 000/30 | 180/30 | 8 |
| Baixa | Cone de confiança | Linhas 120/40 e 148/40, confiança de 99% | Ângulo de −42° | Não definido | 9 |
| Baixa | Arco da guirlanda | `data/fold.csv`, em graus inteiros, projeção igual-ângulo | O arco não acompanha os polos | O arco acompanha os polos | 10 |
| Baixa | Contornos com 50 medidas | `data/foliation.csv`, em graus inteiros, níveis automáticos | A linha "1" fica onde a densidade é 0,5 vez a uniforme | Onde a densidade é 1 vez a uniforme | 16 |
| Baixa | Níveis manuais | Contornos em linha com nível 2,0 e depois 2,4 | A mesma linha | Linhas diferentes | 18 |
| Baixa | Faixas de cor | Método da calota, em faixas, com níveis manuais 3, 6, 9, 12 e 15 | As cores mudam em 1, 2, 4, 8 e 16 medidas | Mudam nos níveis pedidos | 19 |
| Baixa | Autovalor zero | Diagrama de Woodcock com linhas muito parecidas, para que λ1 apareça como 0,000 | Mensagem de erro | Ponto no diagrama | 28 |
| Baixa | Sentido da estria teórica | Plano 120/68, σ1 030/00, σ3 120/00, R = 0,98 | Falha inversa | Falha normal | 37 |
| Baixa | Ângulo entre planos | 000/10 e 000/15 | 4 | 5 | – |
| Baixa | Comprimentos em gon | Excel, direções com comprimento, em gon: 50 com comprimento 5 e 150 com comprimento 15 | Comprimentos 4 e 14 | 5 e 15 | 43 |
| Baixa | Isógonas a cada 5° | Isógonas em uma imagem: escolher 5 na lista de ângulos | Mensagem de erro | Aceito | 48 |
| Baixa | Rf/φ: limite de simetria | Qualquer arquivo com exatamente 29 objetos | Um limite sem significado, ou um erro | 0,3 a 0,6, da tabela | 56 |
| Baixa | Fry: raio dos polígonos | Arquivo de polígonos com o quadrado 100,100, 200,100, 200,200 e 100,200 | Raio 70,7 | 50 | 55 |
| Baixa | Flinn e Hsü: esfera | Eixos 100/100/100 | Mensagem de erro | Ponto na origem | 62 |
| Baixa | Flinn e Hsü: eixos longos | Eixos 1500/1400/1300 | Mensagem de erro ou alongamentos errados | 0,07, 0,00 e −0,07 | 63 |
| Baixa | Wellman: elipse horizontal | Girar a elipse até φ = 0 e mover o eixo longo | Mensagem de erro | Aceita | 66 |
| Baixa | Talbot: azimute 0 | Digitar um veio esticado 000/20 | Aparece como encurtamento | Estiramento | 72 |
| Baixa | Talbot: gon e Brunton | Em gon, digitar o veio esticado 100/50 | Aparece em 100/45 | 090/45 | 73 |
| Baixa | Mohr de deformação: ângulo 0 | e1 0,2, e2 −0,3, ângulo 0 | Mensagem de erro | Alongamento de 20%, sem cisalhamento | 74 |
| Baixa | Estrias teóricas: sinal | σ1 080/35, σ3 180/10, R 0,5, e clicar no plano 159/78 | 238/44 na lista, −44 no arquivo gravado | Falha normal | 75 |
| Baixa | Mapa: imagens PNG e coladas | Um mapa que não seja quadrado, com uma imagem PNG e depois com uma colada | A imagem não se ajusta ao mapa | Ajusta-se | 79 |
| Baixa | Mapa: margens em UTM | Mover uma margem para dentro | O mapa aumenta | Diminui | 80 |
| Baixa | Cliques em um mapa colado | Colar uma imagem mais larga que alta, não recortar e clicar nos cantos | As latitudes não são as das margens | As margens | 82 |
| Baixa | Cliques no verso | Escolher "verso" e clicar em dois pontos de longitude conhecida | Longitudes erradas | As conhecidas | 83 |
| Baixa | Mapa a partir do Excel: gon | Escolher gon, com um plano 100/50 na planilha | 100/50 | 090/45 | 85 |
| Baixa | Roseta de imagem: norte | Uma imagem girada em 180°, com cliques nas pontas sul e norte | Continua invertida | É girada | 86 |
| Baixa | Fry: elipse vertical | Clicar nas duas pontas do eixo longo com o mesmo x | Mensagem de erro | Aceita | 87 |
| Baixa | Conversão para direção: leste | Digitar o plano 090/30 na conversão de sentido de mergulho para direção | 089/30 e 179/30 N | 090/30 e N-S/30E | 88 |
| Baixa | Rf/φ: abrir um arquivo | Salvar objetos com φ 90 e 180, fechar o programa e abrir o arquivo | φ 89 e −1 na lista | 90 e 0 (o mesmo que 180) | 89 |
| Baixa | Rf/φ: simetria igual ao limite | 20 objetos, 5%: dez com Rf 3 e φ 5, cinco com Rf 2 e φ 10, cinco com Rf 2 e φ −25 | Simetria 0,50 (0,50), provavelmente assimétrica | 0,50, simétrica | 90 |
| Baixa | Rf/φ: graus de liberdade | Os mesmos 20 objetos; calcular o χ² | 2 | 1 | 91 |
| Não testar | Ponto pulado na contagem | O efeito é raro e desprezível no gráfico | – | – | 20 |

## O que deve ser igual

| Teste | Esperado nos dois |
|---|---|
| Média de `data/foliation.csv`, em graus inteiros | 124/29, R% 96,5, *k* 56,3, cone 3,4°, abertura 10,8° |
| Círculos e eixos no estereograma, nas quatro projeções | A mesma figura |
| Contornos de densidade, pelos dois métodos | O mesmo máximo e os mesmos níveis, exceto pelos erros 16 a 19 |
| Diagramas de Woodcock, Vollmer e R%-G% | As mesmas posições |
| Diedros das 12 falhas: máximo e mínimo | 12 e 0, com possível diferença de 1 |
| Fourier, digitado: vergência 0, pontos 100,100, 200,200 e 300,300 | b1 = 1,30, b3 = −0,17 e b5 = 0,09 |
| Método de projeção: um polígono, 100,200, 300,100, 320,140 e 120,240 | R = 4,91, Theta 38° |
| Platina universal: um grão de orientação conhecida | A mesma conversão; só foi possível compará-la com o código |

## Falhas simuladas

Em [`windows_checks_faults.csv`](windows_checks_faults.csv): falhas normais criadas com σ1 000/90, σ3 120/00 e R = 0,80. O sinal negativo indica falha normal.

| Plano | Estria |
|---|---|
| 090/47 | 133/−38 |
| 087/70 | 163/−33 |
| 322/66 | 260/−46 |
| 276/85 | 005/−14 |
| 297/73 | 323/−71 |
| 079/78 | 165/−19 |
| 005/78 | 278/−13 |
| 197/59 | 127/−30 |
| 127/59 | 107/−57 |
| 092/57 | 146/−42 |
| 315/68 | 259/−54 |
| 356/42 | 300/−27 |
