[English](fabric8_errors.en-US.md)

# Erros encontrados no Fabric8 e soluções no pyfabric

Lista dos erros encontrados no código-fonte do Fabric8 durante a migração, até a Sprint 9, e do que o pyfabric faz em cada caso. Os arquivos citados estão na pasta `Quellen` do Fabric8; o número depois do nome é a linha.

**Como cada erro foi verificado**

- **Executado:** a rotina original foi transcrita em Python e o erro apareceu com dados de teste.
- **Lido:** o erro foi identificado na leitura do código, sem executar a rotina.
- **Manual:** o resultado errado também aparece em uma imagem do programa original, no manual dele.

As imagens de todos os manuais `.doc` foram examinadas, em inglês e em alemão, inclusive as da pasta `Kopie`, de uma versão mais antiga. Elas confirmam 15 erros. Para a maioria dos outros, nenhuma imagem tem os dados necessários para conferir. Algumas imagens são do Fabric7, a versão anterior. O programa original (`Fabric8.exe`) não foi executado; isso está previsto para o final do projeto. Antes de citar um destes erros em uma publicação, convém confirmá-lo no programa.

A pasta `Kopie` também tem uma cópia mais antiga do código-fonte. Os erros 19, 51, 60, 67, 68 e 70 não estão nela, portanto vieram de mudanças posteriores. Nem todos os outros erros foram comparados: alguns arquivos não existem nessa cópia.

## Resumo

| Nº | Erro | Onde | Verificação |
|---|---|---|---|
| 1 | Mergulhos 0 e 90 e azimute 0 alterados ao abrir arquivos | `Dateien.pas:239` | Lido |
| 2 | Mergulhos acima de 87° viram 85° em arquivos de pares | `Dateien.pas:138` | Lido |
| 3 | Direção acima de 180° inverte o lado do mergulho | `Unit5.pas:664` | Executado |
| 4 | Plano que mergulha para leste passa a mergulhar para oeste | `Unit5.pas:638` | Executado |
| 5 | Clique na borda da rede mostra caimento 90° | `Unit12.pas:3039` | Lido |
| 6 | Constante 1,14148 no lugar de √2 | `Kalkulat.pas:372` | Executado |
| 7 | Média quase vertical perde o azimute | `Kalkulat.pas:413` | Executado |
| 8 | Média próxima de N ou S pode sair no sentido oposto | `Kalkulat.pas:412` | Executado |
| 9 | Cone de confiança com ângulo negativo | `Kalkulat.pas:398` | Executado |
| 10 | Arco da guirlanda sempre na projeção de Lambert | `Plotten.pas:501` | Lido |
| 11 | Alinhamentos com comprimento somados como se tivessem sentido | `Einausga.pas:376` | Executado |
| 12 | Direções com sentido tratadas como se não tivessem | `Einausga.pas:376` | Executado |
| 13 | Assimetria e curtose erradas | `Einausga.pas:374`, `386`, `407` | Executado, manual |
| 14 | Azimute 360 não é contado na roseta | `Rose.pas:115` | Executado |
| 15 | Intervalos flutuantes mais largos e com falha no norte | `Rose.pas:131-142` | Executado |
| 16 | Contornos no nível errado com menos de 100 medidas | `Isolinie1.pas:94` | Lido |
| 17 | Posição do máximo deslocada 3° | `Isolinie1.pas:66` | Executado, manual |
| 18 | Níveis manuais arredondados para inteiros | `Isolinie1.pas:80` | Lido |
| 19 | Faixas de cor não correspondem à legenda | `Plotten.pas:1118` | Lido, manual |
| 20 | A contagem às vezes pula um ponto da malha | `Iso.pas:35` | Executado |
| 21 | A média muda conforme a ordem das medidas | `Einausga.pas:376`, `Kalkulat.pas:365` | Executado |
| 22 | Limites do teste de significância na posição errada | `Unit77.pas:453-467` | Lido, manual; posições medidas na imagem |
| 23 | O Clodat ignora parte das medidas | `Clounit3.pas:66` | Executado |
| 24 | O Clodat reúne os grupos errados | `Clounit4.pas:154` | Executado |
| 25 | Duas ou mais reuniões de grupos | `Clounit4.pas:135-148` | Executado |
| 26 | Grupo sem resultados na lista | `Clounit3.pas:107` | Executado |
| 27 | Distâncias arredondadas mudam os grupos | `Clounit2.pas:43`, `108` | Executado, manual |
| 28 | Divisão por zero se λ1 for 0 | `Unit45.pas:608`, `Unit47.pas:617`, `Unit77.pas:506` | Lido |
| 29 | Fator de forma por iteração: polos convertidos duas vezes e lado do ângulo perdido | `Unit99.pas:742-743`, `Paleostress.pas:65` | Executado |
| 30 | Fator de forma direto: linha de mergulho no lugar do polo, e σ1 e σ3 trocados no Mohr | `Unit100.pas:739`, `797` | Executado |
| 31 | Ângulo da estria no plano errado em parte das direções | `FormFak.pas:143`, `Unit100.pas:776` | Executado |
| 32 | Método dos autovalores troca λ2 e λ3 no lugar errado | `Unit34.pas:911`, `930` | Executado |
| 33 | Linhas teóricas do Hoeppener giradas para o lado errado | `Kalkulat.pas:619` | Executado |
| 34 | Movimento invertido ao corrigir uma estria quase horizontal | `Kalkulat.pas:755` | Executado |
| 35 | Contornos dos diedros não correspondem à legenda | `Unit29.pas:1108` | Executado, manual |
| 36 | Estrias de falhas normais giradas como se apontassem para cima | `FormFak.pas:58` | Executado |
| 37 | Sentido da estria teórica invertido se σ1 estiver no plano da falha | `Kalkulat.pas:735` | Executado |
| 38 | Seta do Hoeppener sem lado definido em estrias horizontais | `Plotten.pas:713` | Lido |
| 39 | Divisão por zero no diagrama de Mohr | `Unit91.pas:619`, `691` | Lido |
| 40 | R negativo tratado como positivo no método direto | `Unit100.pas:785` | Executado |
| 41 | Linhas quase verticais viram verticais ao girar | `Kalkulat.pas:91` | Executado |
| 42 | σ1 e σ3 marcados com o mouse são lidos a 18 pixels do lugar | `Unit29.pas:2840`, `Unit33.pas:3135` | Executado, manual |
| 43 | Comprimentos convertidos como se fossem ângulos, em gon | `Unit92.pas:523`, `544` | Lido |
| 44 | Ângulos em gon usados como graus | `Unit4.pas:1361`, `Unit27.pas:512`, `Unit14.pas:410` | Lido |
| 45 | O comprimento da isógona é usado no lugar da espessura | `Unit69.pas:1348`, `1356` | Executado, manual |
| 46 | Uma dobra guarda espessuras da dobra anterior | `Unit69.pas:1472-1486` | Lido |
| 47 | A vergência funciona no sentido contrário ao do rótulo | `Fourier.pas:55` | Executado |
| 48 | Não é possível escolher isógonas a cada 5° | `Unit74.pas:1569` | Lido |
| 49 | Rf/φ: a direção média dos eixos longos sai errada em alguns casos | `RfPhi.pas:153` | Executado |
| 50 | Rf/φ: com média muito inclinada, a linha e a simetria saem erradas | `RfPhi.pas:154` | Executado |
| 51 | Rf/φ: objetos contados fora do lugar | `RfPhi.pas:223`, `224` | Executado |
| 52 | Rf/φ: classes do χ² fora do lugar | `RfPhi.pas:375`, `380` | Executado |
| 53 | Fry: a elipse calculada mostra o formato da imagem | `Unit67.pas:1351` | Executado |
| 54 | Fry: o ângulo da elipse calculada sai com o sinal trocado | `Unit67.pas:1381` | Executado |
| 55 | Fry: o raio dos polígonos sai grande demais | `Unit67.pas:826` | Executado |
| 56 | Rf/φ: falta o limite de simetria para alguns números de objetos | `RfPhi.pas:255` | Lido |
| 57 | Rf/φ: ângulos medidos em imagens são horários | `Unit87.pas:798` | Lido, manual |
| 58 | Fry: elipse horizontal causa erro | `Unit67.pas:1197`, `1915` | Lido |
| 59 | Hsü: a intensidade da deformação está invertida | `Unit98.pas:673` | Executado, manual |
| 60 | Caixa de cisalhamento: o achatamento é forte demais | `Unit59.pas:1057` | Executado, manual |
| 61 | Hsü: os pontos não seguem a grade | `Unit98.pas:753` | Executado |
| 62 | Flinn e Hsü: uma esfera causa erro | `Unit98.pas:612`, `673`, `674` | Lido |
| 63 | Flinn e Hsü: eixos longos podem ser grandes demais para o cálculo | `Unit98.pas:665` | Lido |
| 64 | Wellman: o centro da elipse sai do lugar | `Unit102.pas:1490`, `1491` | Executado |
| 65 | Wellman: a primeira elipse pode ter R menor que 1 | `Unit102.pas:1488`, `1489` | Executado |
| 66 | Wellman: elipse horizontal causa erro | `Unit102.pas:1337`, `1342`, `1967`, `2004` | Lido |
| 67 | Talbot: faltam parênteses na fórmula do estiramento | `Unit63.pas:1250` | Executado, manual |
| 68 | Talbot: os ângulos do encurtamento são medidos a partir do eixo errado | `Unit63.pas:1255`, `1256` | Executado |
| 69 | Talbot: veios esticados substituem os encurtados | `Unit63.pas:1373` | Executado |
| 70 | Talbot: dois eixos com os nomes trocados | `Plotten.pas:638-645` | Executado, manual |
| 71 | Mohr de deformação: escala vertical errada | `Unit91.pas:971` | Executado, manual |
| 72 | Talbot: o azimute 0 é sempre encurtamento | `Unit61.pas:306`, `410` | Lido |
| 73 | Talbot: azimutes digitados não são convertidos | `Unit61.pas:291`, `409` | Lido |
| 74 | Mohr de deformação: ângulo 0 causa erro | `Unit91.pas:968` | Lido |
| 75 | Estrias teóricas: a lista perde o sinal negativo | `Unit57.pas:1161` | Executado, manual |
| 76 | Mapa: longitudes desenhadas do tamanho das latitudes | `Unit81.Pas:825`, `990` | Executado |
| 77 | Mapa: áreas pequenas e estações isoladas ficam de fora | `Karte.pas:192-221`, `Unit81.Pas:699` | Executado |
| 78 | Mapa: planos e linhas trocados ao recortar o mapa | `Unit81.Pas:1397`, `1627`, `1847`, `1939` | Lido |
| 79 | Mapa: imagens PNG e coladas não se ajustam às margens | `Unit81.Pas:873`, `971` | Lido |
| 80 | Mapa: margens em metros nunca vão para dentro | `Unit81.Pas:778-781` | Lido |
| 81 | Cliques em um mapa: escala errada se a imagem vier de um arquivo | `Unit83.pas:620`, `981` | Executado |
| 82 | Cliques em um mapa: imagens coladas ficam fora do lugar | `Unit83.pas:576` | Lido |
| 83 | Cliques no verso de um mapa: espelhamento errado | `Unit83.pas:1358` | Lido |
| 84 | Excel: segundos errados nas coordenadas | `Unit84.pas:517`, `532` | Executado |
| 85 | Mapa a partir do Excel: gon e Brunton são ignorados | `Unit84.pas:566` | Lido |
| 86 | Roseta a partir de imagem: norte para baixo | `Unit78.pas:1138` | Lido |
| 87 | Cliques em fotos: divisão por zero | `Unit67.pas:1091`, `Unit68.pas:716`, `Unit69.pas:1283`, `Unit74.pas:1140`, `Unit102.pas:1271` | Lido |
| 88 | Leste e oeste alterados em 1° na conversão para direção | `Unit4.pas:1470` | Lido |
| 89 | Arquivos de Rf/φ: φ de 90 e 180 alterado, e objetos deixados de fora | `Unit88.pas:614` | Lido |
| 90 | Rf/φ: simetria igual ao limite é reprovada | `Unit88.pas:672` | Lido |
| 91 | Rf/φ: um grau de liberdade a mais | `RfPhi.pas:387`, `395` | Lido |

## Leitura e conversão de dados

### 1. Valores alterados ao abrir arquivos
- **Erro:** mergulho 90 vira 89, mergulho 0 vira 1 e azimute 0 vira 1, sem aviso.
- **Solução:** os valores são lidos como estão. Valores impossíveis geram uma mensagem com o número da linha.

### 2. Mergulhos altos em arquivos de pares
- **Erro:** na primeira medida de cada par, um valor acima de 87° vira 85°.
- **Solução:** nenhum valor é alterado.

### 3. Direção acima de 180°
- **Erro:** ao converter um arquivo de direção para sentido de mergulho, o plano mergulha para o lado oposto se a direção for maior que 180°. Digitando os mesmos dados, o resultado é certo.
- **Solução:** a mesma conversão correta em todas as formas de entrada.

### 4. Plano que mergulha exatamente para leste
- **Erro:** `090/30`, convertido para direção e de volta, vira `270/30`.
- **Solução:** o lado do mergulho é conservado nos 360 azimutes testados.

### 5. Clique na borda da rede
- **Erro:** na projeção igual-área, um clique na borda mostra caimento 90° em vez de 0°.
- **Solução:** `unproject` devolve 0° na borda, e a janela usa essa função.

### 43. Comprimentos em gon
- **Erro:** ao ler do Excel direções com comprimento, em gon, o comprimento também é multiplicado por 0,9 e arredondado, como se fosse um ângulo. Digitando os dados, o resultado é certo.
- **Efeito:** os comprimentos 5, 10 e 15 viram 4, 9 e 14. As proporções mudam mais nos comprimentos pequenos.
- **Solução:** só os ângulos são convertidos.

### 44. Ângulos em gon usados como graus
- **Erro:** com ângulos em gon e a notação de sentido de mergulho, o plano não é convertido antes de o pitch ser usado. O pitch nunca é convertido, nem a abertura do círculo mínimo.
- **Exemplo:** para o plano 100/50 e o pitch 50, em gon, a linha sai 047/36. O certo, em graus, é 035/30.
- **Solução:** todos os ângulos são convertidos.

## Rotação

### 41. Linhas quase verticais
- **Erro:** depois de uma rotação, toda linha com caimento acima de cerca de 87,4° recebe caimento 90°.
- **Efeito:** até 2,6° de diferença, além do arredondamento. Exemplo: a linha `180/68`, girada 20° em torno de `090/00`, deveria ir para `180/88`, mas vai para `180/90`. O mesmo vale para planos quase horizontais, cujos polos são quase verticais.
- **Solução:** o caimento é calculado em todos os casos.

## Estatística de planos e linhas

### 6. Constante 1,14148
- **Erro:** para somar medidas sem sentido, o programa inverte os vetores que estão a mais de 90° da média parcial. O limite correto é √2 = 1,41421; o código usa 1,14148, provável erro de digitação. Os vetores entre 90° e 110,4° não são invertidos.
- **Efeito:** nenhum em dados agrupados. Em dados muito dispersos, a média muda. O plano de simetria entre dois planos também pode sair errado: para `090/50` e `270/50`, é horizontal em vez de vertical.
- **Solução:** critério exato de 90°. Além disso, a inversão começa no autovetor principal e se repete até estabilizar; assim, a média não depende da ordem dos dados.

### 7. Média quase vertical
- **Erro:** com caimento médio acima de cerca de 82°, o azimute é trocado por 0. O mesmo ocorre com planos de mergulho médio abaixo de cerca de 8°, porque o polo é quase vertical.
- **Exemplo:** acamamento com média `056/05` sai como `000/05`.
- **Solução:** o azimute é calculado em todos os casos. A mesma troca nos autovetores (`Kalkulat.pas:265`, acima de 87°) também foi eliminada.

### 8. Média próxima de norte ou sul
- **Erro:** o azimute é arredondado antes da escolha do quadrante. Uma média de 179,7 vira 0, e uma de 359,7 vira 180. Só afeta médias a menos de 0,5° de N ou S, de um dos lados. Os autovetores têm o mesmo código (`Kalkulat.pas:264`).
- **Solução:** o quadrante é determinado sem arredondar.

### 9. Cone de confiança negativo
- **Erro:** com 2 ou 3 medidas dispersas, o ângulo do cone pode sair negativo, por exemplo −31,5°.
- **Solução:** o cone aparece como "não definido" quando passa de 90°. O cone e a abertura também são "não definidos" quando *k* é menor que 4; o Fabric8 mostra 0 nesse caso.

### 10. Arco da guirlanda
- **Erro:** o arco da abertura circular é sempre desenhado na projeção de Lambert. Nas outras três projeções, ele fica fora dos dados.
- **Solução:** o arco usa a projeção do gráfico.

## Estatística circular

### 11. Alinhamentos com comprimento
- **Erro:** direções com comprimento, como fotolineamentos, são somadas como se tivessem sentido, mesmo na faixa de 0 a 180°.
- **Exemplo:** lineamentos em torno de N-S, com azimutes como 002 e 178, dão média 090.
- **Solução:** `polar=False` (padrão) trata as medidas como eixos, com ou sem comprimento. O grau de orientação usa a fórmula dos eixos, `(πR̄ − 2)/(π − 2)`; o Fabric8 usa `R̄` neste caso.

### 12. Direções com sentido
- **Erro:** a opção de 0 a 360° não é usada no cálculo. Paleocorrentes opostas são invertidas e somadas como se fossem iguais.
- **Exemplo:** em um teste, a média foi 076 em vez de 101, e o grau de orientação foi negativo.
- **Solução:** `polar=True` soma as direções sem inverter nenhuma. O grau de orientação é `R̄`, como o Fabric8 faz nas direções com comprimento.

### 13. Assimetria e curtose
- **Erro:** três causas independentes:
  - ao inverter uma direção, o programa inverte também o termo do ângulo duplo, que não deveria mudar (linhas 386-387);
  - os comprimentos não entram nesse termo, embora o resultado seja dividido pela soma deles (linhas 374-375);
  - a assimetria é calculada antes da correção do quadrante e pode sair com o sinal trocado (linha 407).
- **Exemplo:** o mesmo conjunto, com metade das medidas anotada no sentido oposto, deu curtose −1670 em vez de 2,96.
- **No manual:** duas telas mostram curtose −227,66 (`Circular_measures.doc`) e −36,60 (`Masszahlen_zirkular.doc`). Por essa fórmula, ela nunca pode ser menor que −4.
- **Solução:** as três causas foram corrigidas. Inverter uma medida não altera o resultado, e um comprimento 3 equivale a três medidas.

### 21. A média muda conforme a ordem das medidas
- **Erro:** cada medida é comparada só com a soma das anteriores, e o programa não volta para conferir as primeiras. Com dados dispersos, a mesma lista em outra ordem dá outra média. Vale para direções (0 a 180°) e também para planos e linhas.
- **Exemplo:** as direções 020, 030, 080 e 170 dão média 029. Na ordem 080, 170, 020, 030, dão 173.
- **Efeito:** nenhum em dados concentrados. Em testes com 30 direções, a ordem mudou a média do Fabric8 em 1% dos conjuntos com desvio de 20° e em 36% com desvio de 30°.
- **Solução:** a inversão começa em uma direção que não depende da ordem e se repete até nenhuma medida mudar de lado. A soma vetorial obtida é, em geral, a maior possível, mas isso não é garantido em dados muito dispersos.

## Roseta

### 14. Azimute 360
- **Erro:** uma medida digitada como 360 não entra em nenhum setor.
- **Solução:** 360 é igual a 0.

### 15. Intervalos flutuantes
- **Erro:** com intervalo de 20° e passo de 4°, cada setor soma 24°. Na roseta de 0 a 360°, os setores próximos do norte perdem dados.
- **Solução:** cada setor tem exatamente a largura pedida, e a contagem continua através do norte.

## Contornos de densidade

### 16. Menos de 100 medidas
- **Erro:** a calota aumenta para conter, em média, uma medida, mas o nível dos contornos não acompanha. Com 50 medidas, a linha "1" representa 0,5 vez a distribuição uniforme.
- **Solução:** a densidade é sempre calculada em múltiplos da distribuição uniforme, com qualquer número de medidas.

### 17. Posição do máximo
- **Erro:** a posição informada tem 3° a mais no azimute e 3° a mais na inclinação. Além disso, o centro da rede (vertical) não entra na busca do máximo.
- **No manual:** `Isolinien.doc` dá o máximo em 171/21 para os 100 planos listados em `Plot_data.doc`. A posição certa é 168/24.
- **Solução:** é informada a posição do próprio ponto de maior densidade.

### 18. Níveis manuais
- **Erro:** o programa aceita níveis com uma casa decimal, mas os arredonda para inteiros nos contornos em linha.
- **Solução:** os níveis são usados como informados.

### 19. Faixas de cor
- **Erro:** no modo de faixas do método da calota, as cores mudam sempre em 1, 2, 4, 8 e 16 medidas. A legenda mostra outros valores.
- **No manual:** em `Isolinien.doc`, a última cor deveria começar em 14,4 vezes a distribuição uniforme. Lugares com 15 das 99 medidas (15,2 vezes) ainda têm a cor anterior. Em uma tela do Fabric7 (`Contour_lines.doc`), as cores seguem a legenda.
- **Solução:** as cores e a legenda usam os mesmos níveis.

### 20. Pontos pulados na contagem
- **Erro:** a busca dos pontos da malha dentro da calota às vezes pula um ponto na borda. Foram 7 em cerca de 106 mil pontos testados; o efeito no gráfico é desprezível. Em 2 de 600 conjuntos testados, isso mudou a posição do máximo ou o seu valor em uma medida.
- **Solução:** a distância até cada medida é calculada em todos os pontos.

## Teste de significância

### 22. Limites na posição errada
- **Erro:** as curvas de 90, 95 e 99% são uma imagem, esticada sobre eixos que não correspondem a ela. A borda esquerda da imagem, que equivale a cerca de 5 medidas, é desenhada perto de 1. Por isso, os limites ficam baixos demais.
- **Efeito:** dados aleatórios parecem significativos com frequência. Em simulações com 20 a 100 medidas, cerca de metade dos conjuntos aleatórios ficou acima da curva de 95%, em vez de 5%.

| Número de medidas | Limite de 95% de λ3/λ1 no Fabric8 | Simulado |
|---|---|---|
| 10 | 2,85 | 6,75 |
| 20 | 2,05 | 3,39 |
| 50 | 1,57 | 2,08 |
| 100 | 1,37 | 1,67 |

- **No manual:** as curvas de `Test_of_Significance.doc` estão no mesmo lugar errado: o limite de 95% fica em 2,88 para 10 medidas e em 1,57 para 50.
- **Solução:** os limites foram calculados por simulação, o método de Woodcock e Naylor (1983), e são desenhados nos mesmos eixos dos dados.

## Agrupamentos (Clodat)

### 23. Medidas ignoradas
- **Erro:** uma medida só entra na conta se a soma das três componentes do seu vetor for menor que 1,01. Ficam de fora linhas com caimento menor que cerca de 13° para nordeste e planos quase verticais que mergulham para sudoeste. Elas continuam contadas em *n*. O motivo dessa condição não é conhecido.
- **Efeito:** os resultados de um agrupamento dependem da sua direção. Com 30 juntas em torno de 225/85 (`data/joints.csv`), só 8 foram usadas, e o grupo ficou sem resultados.
- **Solução:** todas as medidas são usadas.

### 24. Reunião dos grupos errados
- **Erro:** grupos sem separação significativa são reunidos para calcular uma estatística comum. Se um agrupamento foi rejeitado antes deles, a numeração se desloca, e o programa lê as medidas de outro agrupamento.
- **Efeito:** em 1.500 conjuntos simulados, 223 tiveram grupos reunidos, e 82 destes tinham um número errado.
- **Solução:** cada grupo guarda as suas próprias medidas.

### 25. Duas ou mais reuniões
- **Erro:** a contagem de medidas não é zerada, e a segunda reunião conta também as medidas da primeira. Além disso, a lista de grupos é apagada a cada vez, e só a última reunião aparece.
- **Solução:** cada reunião é calculada separadamente, e todas aparecem.

### 26. Grupo sem resultados
- **Erro:** quando a abertura esférica não pode ser calculada (*k* abaixo de cerca de 2), o programa sai da rotina, mas o grupo continua contado. Ele fica com número e sem resultados. Nos testes, isso praticamente só aconteceu por causa do erro 23.
- **Solução:** agrupamentos dispersos são rejeitados, e guirlandas sempre aparecem.

### 27. Distâncias arredondadas
- **Erro:** a distância entre duas medidas e o limite para ligá-las são arredondados para três casas decimais. Isso torna o limite maior que o escolhido, principalmente com muitas medidas.
- **Efeito:** em 400 conjuntos simulados com graus inteiros, 3% das medidas, em média, entraram ou saíram de um agrupamento, e o número de agrupamentos mudou em 27% dos conjuntos. Para o múltiplo 2:

| Número de medidas | Limite correto | Limite do Fabric8 |
|---|---|---|
| 50 | 16,2° | 16,4° |
| 500 | 5,1° | 5,7° |
| 5000 | 1,6° | 2,6° |

- **No manual:** `Clodat-E.doc` mostra 79 medidas em agrupamentos para o múltiplo 10. Os mesmos dados dão 79 com arredondamento e 77 sem ele. Os dados são os 99 planos de `DEMO.PLA`, listados em `Daten_plotten.doc`, da pasta `Kopie`.
- **Solução:** os ângulos são comparados sem arredondar.

## Diagramas de autovalores

### 28. Menor autovalor igual a 0
- **Erro:** os autovalores são dados com três casas decimais. Em uma trama muito forte, λ1 pode ser arredondado para 0, e ln(λ3/λ1) tem uma divisão por zero.
- **Solução:** os diagramas usam as medidas diretamente. Se um autovalor digitado for 0, uma mensagem pede mais casas decimais.

## Falhas

### 29. Fator de forma por iteração
- **Erro:** os planos já foram convertidos em polos, mas a fórmula os converte de novo. Além disso, os ângulos das estrias acima de 90° são dobrados, e perde-se o lado para o qual a estria se inclina.
- **Efeito:** com estrias simuladas perfeitas, em 45 conjuntos:

| R verdadeiro | R do Fabric8 | Desvio médio do Fabric8 | R do pyfabric |
|---|---|---|---|
| 0,20 | 0,12 a 0,30 | 4° a 7° | 0,20 |
| 0,50 | 0,34 a 0,75 | 8° a 19° | 0,50 |
| 0,80 | 0,55 a 1,00 | 11° a 20° | 0,80 |

- **Solução:** o ângulo entre a estria medida e a teórica é calculado com vetores.

### 30. Fator de forma direto
- **Erro:** a fórmula precisa do polo do plano, mas recebe a linha de mergulho. No diagrama de Mohr, a tensão normal também usa a direção de σ3 onde deveria usar a de σ1.
- **Efeito:** nos mesmos conjuntos, só 8% das falhas tiveram um R a menos de 0,05 do verdadeiro. A média para R = 0,80 foi de 0,11 a 0,73. O pyfabric dá de 0,78 a 0,81.
- **Solução:** o R e as tensões são calculados com vetores, a partir do polo.

### 31. Ângulo da estria no plano
- **Erro:** o ângulo entre a direção do plano e a estria depende da comparação de dois azimutes, que só funciona em algumas direções. Ele também varia de 2 em 2 graus.
- **Efeito:** em 44% das falhas simuladas, o ângulo teve erro maior que 10°. Isso afeta o método direto e a primeira estimativa do método dos autovalores.
- **Solução:** a mesma do número 30.

### 32. Troca dos autovalores
- **Erro:** de R = 0 a R = 1, os dois maiores autovalores trocam de lugar. O Fabric8 decide onde pelos valores: quando λ2 diminui, ou quando a primeira estimativa de R é 0,5 ou mais. Isso nem sempre corresponde à troca real.
- **Efeito:** com estrias perfeitas e a primeira estimativa correta, 15% de 1.080 conjuntos tiveram erro acima de 0,05 no R.
- **Solução:** cada autovalor é identificado pela direção do seu eixo, mais próxima de σ1 ou de σ3. É usado o trecho da curva teórica mais próximo do ponto medido, porque a curva pode voltar sobre si mesma perto de R = 0 e R = 1. A interpolação dentro do trecho é a do Fabric8.

### 33. Linhas teóricas do Hoeppener
- **Erro:** a última rotação usa o ângulo até σ3 sem o sentido e, por isso, pode girar para o lado errado.
- **Efeito:** as linhas podem ficar cerca de 25° erradas. Isso aconteceu com σ1 060/00 e σ3 000/90, e com σ3 300/00, mas não com 120/00, que é o mesmo eixo. Essas linhas servem para escolher as medidas a eliminar; portanto, dados bons poderiam ser descartados.
- **Solução:** as linhas são calculadas diretamente a partir dos eixos de tensão.

### 34. Correção da estria
- **Erro:** a estria é levada para a direção mais próxima dentro do plano. Se ela passar a cair para o outro lado, o sinal continua o mesmo, e o movimento se inverte.
- **Efeito:** só em estrias quase horizontais; 1% dos dados simulados. Para o plano 070/37 e a estria 165/−2, o resultado é 342/−1, o movimento oposto.
- **Solução:** o sentido muda junto com o lado, e o movimento é mantido.

### 35. Contornos dos diedros
- **Erro:** os níveis são distribuídos entre o mínimo e o máximo, mas a legenda mostra 20, 40, 60, 80 e 95%.
- **Efeito:** com 40 falhas, as linhas ficam em cerca de 2, 27, 51, 75 e 99%.
- **No manual:** `Palaeo-Stress.doc` tem uma linha de "95%", mas no máximo 102 das 118 falhas concordam, ou seja, 86%.
- **Solução:** cada cor começa na porcentagem de falhas mostrada na legenda.

### 36. Rotação das estrias de falhas normais
- **Erro:** o sinal negativo indica falha normal, mas a rotação o lê como uma linha que aponta para cima. Por isso, a iteração e o método dos autovalores giram outra linha.
- **Solução:** o sentido é separado da orientação da estria.

### 37. Sentido da estria teórica
- **Erro:** o sentido depende de o polo estar a mais ou a menos de 90° de σ1. Se σ1 estiver no plano da falha, o ângulo é exatamente 90°, e o sentido pode sair invertido.
- **Efeito:** 6 de 1.408 planos simulados. A direção da estria sai certa.
- **Solução:** o sentido vem da tensão de cisalhamento.

### 38. Seta do Hoeppener em estrias horizontais
- **Erro:** o lado da seta é escolhido pela ponta mais próxima do centro. Em uma estria horizontal, as duas pontas estão à mesma distância, e o arredondamento em pixels decide.
- **Solução:** a seta segue o movimento da capa.

### 39. Diagrama de Mohr com zero
- **Erro:** há divisão por zero se o ângulo ou a maior tensão for 0. Se a maior tensão for negativa, a escala fica invertida.
- **Solução:** todos os ângulos e tensões são aceitos.

### 40. R negativo no método direto
- **Erro:** se a fórmula dá um R negativo, nenhum valor de 0 a 1 explica a estria. O Fabric8 tira o sinal e usa o valor na média. Em outra rotina com a mesma fórmula (`FormFak.pas:152`), os valores negativos são descartados.
- **Efeito:** nenhum com estrias perfeitas. Com erros de 8° nas estrias, a rotina usaria sem razão 25% das falhas se R = 0,1 e 4% se R = 0,5. A média muda pouco, até 0,01. Esses números isolam este erro, sem os de número 30 e 31.
- **Solução:** essas falhas ficam fora da média, e o resultado informa quantas foram usadas.

### 42. σ1 e σ3 marcados com o mouse
- **Erro:** nos diedros e no diagrama de Hoeppener, o clique é medido a partir do meio da imagem, mas o centro da rede fica 18 pixels abaixo. Além disso, o caimento é sempre calculado para a projeção de Lambert, mesmo que o Hoeppener use outra.
- **Efeito:** os eixos ficam em média a 4,8° do ponto clicado, e até a 7°. Um clique no centro dá 180/85 em vez de um eixo vertical. O erro passa para tudo o que é calculado com esses eixos.
- **No manual:** em `Palaeo-Stress.doc`, σ1 e σ3 estão desenhados em 166/24 e 260/10, mas o programa lê 167/19 e 256/8. O código dá exatamente esses valores.
- **Solução:** σ1 e σ3 são calculados ou digitados. O clique, previsto para a Sprint 10, usará o centro e a projeção da rede.

## Dobras

### 45. Comprimento da isógona no lugar da espessura
- **Erro:** a espessura do método t'α/α é a distância entre as duas tangentes, perpendicular à camada. Quando os pontos vêm de uma imagem, o Fabric8 mede a reta entre os dois pontos de tangência, que é o comprimento da isógona. Os dois só são iguais em dobras paralelas. Os textos do Fabric8 discordam entre si: o manual descreve a distância entre as tangentes, e a ajuda, o comprimento da isógona.
- **Efeito:** em uma dobra similar, todas as isógonas têm o mesmo comprimento, e a razão é sempre 1. O gráfico mostra uma dobra **paralela** em vez de similar. Espessuras digitadas não são afetadas.
- **No manual:** em `Talpha-E.doc`, a isógona de 70° tem razão 0,758. Na imagem, o comprimento dela dá 0,75, e a espessura dá 0,66.
- **Solução:** é usada a distância perpendicular. Os comprimentos também estão disponíveis, com outro nome.

### 46. Espessuras da dobra anterior
- **Erro:** a lista de isógonas não é apagada ao começar outra dobra. Se a nova tiver menos isógonas, os valores restantes são os da dobra anterior. O gráfico da mesma sessão não os mostra, mas eles são gravados e aparecem quando o arquivo é aberto.
- **Solução:** cada dobra tem os seus próprios valores.

### 47. Sentido da vergência
- **Erro:** o rótulo da tela diz que a vergência para a direita é positiva. A dica do mesmo campo diz que a esquerda é positiva, e o cálculo segue a dica. Com uma dobra inclinada para a direita e um valor positivo, ela é inclinada para o lado errado e fica com o dobro da inclinação.
- **Exemplo:** para os pontos 144,120, 276,208 e 387,240 (uma senoide inclinada 20° para a direita), +20 dá b1 = 0,74, e −20 dá o valor certo, 1,26.
- **Solução:** positivo é para a direita, como no rótulo, e a correção segue essa convenção.

### 48. Isógonas a cada 5°
- **Erro:** o primeiro item da lista de ângulos, 5°, nunca é lido. Sem outro item selecionado, não há valor, e a conversão falha.
- **Solução:** qualquer intervalo é aceito.

## Strain (deformação)

### 49. Rf/φ: a direção média dos eixos longos sai errada em alguns casos
- **Erro:** quando a média está entre −45° e −90°, o sinal é trocado.
- **Efeito:** seis objetos com ângulos entre −50° e −70° têm média +60° em vez de −60°.
- **Solução:** o ângulo é calculado no quadrante certo.

### 50. Rf/φ: com média muito inclinada, a linha e a simetria saem erradas
- **Erro:** se a média passa de 45°, a linha é desenhada a 90° do lugar, e os objetos são contados acima e abaixo dessa linha errada. Além disso, ângulos dos dois lados da vertical (89° e −89°) são tratados como distantes.
- **Efeito:** em 50 amostras simuladas com média 60°, o índice de simetria ficou em média abaixo de 0,3; o certo é perto de 0,9.
- **Solução:** os objetos são contados pelo ângulo em relação à média.

### 51. Rf/φ: objetos contados fora do lugar
- **Erro:** para contar os objetos de cada lado das médias, as posições são calculadas 5 pixels à esquerda e 10 pixels acima de onde eles são desenhados.
- **Efeito:** objetos próximos das médias vão para o lado errado, e o índice de simetria diminui.
- **No manual:** a contagem em `Rf-Phi-Method(engl).doc` está certa (simetria 0,97, como no pyfabric). Com os mesmos objetos, o código atual dá 0,81. Uma cópia mais antiga do código (pasta `Kopie`) não tem esse erro, que portanto entrou em uma mudança posterior.
- **Solução:** são comparados os valores originais, e não os pixels.

### 52. Rf/φ: classes do χ² fora do lugar
- **Erro:** o número da classe é arredondado em vez de truncado. A primeira classe fica com metade da largura, e parte da última é deixada de fora.
- **Efeito:** a razão de deformação sai baixa, principalmente com menos de 50 objetos: 3,4 em média para uma deformação de 4,0 e 30 objetos.
- **Solução:** todas as classes têm a mesma largura.

### 53. Fry: a elipse calculada mostra o formato da imagem
- **Erro:** a elipse é calculada com a distância média entre todos os pares de objetos em cada direção. Isso depende do contorno da imagem, e não da deformação.
- **Efeito:** pontos sem deformação em uma imagem de 600 × 300 dão R perto de 2; uma deformação de 2 em uma imagem quadrada dá cerca de 1,2. A elipse desenhada com os quatro cliques não tem esse problema.
- **No manual:** `Fry-Method(english).doc` mostra R = 1,39 e −20° na elipse calculada, e até 1,62 e −39° na desenhada à mão. Em simulações com uma imagem do mesmo tamanho, pontos sem deformação deram de 1,4 a 1,5. Isso concorda com o erro, mas não o prova.
- **Solução:** a elipse calculada não foi incluída. A elipse é comparada a olho com a área vazia, como no artigo de Fry.

### 54. Fry: o ângulo da elipse calculada sai com o sinal trocado
- **Erro:** a coordenada vertical de uma imagem cresce para baixo, e o sinal não é trocado.
- **Efeito:** pontos em uma área alongada a +30° dão −29°. A curva da elipse desenhada à mão, no mesmo gráfico, tem o sinal certo, e as duas não podem ser comparadas.
- **Solução:** a elipse calculada não foi incluída (erro 53).

### 55. Fry: o raio dos polígonos sai grande demais
- **Erro:** o raio deveria ser a menor distância do centro até a borda, mas só os vértices são medidos, e o último fica de fora.
- **Efeito:** em um quadrado de lado 100, dá 70,7 em vez de 50.
- **Solução:** é calculada a distância até os lados.

### 56. Rf/φ: falta o limite de simetria para alguns números de objetos
- **Erro:** com exatamente 28, 29, 47, 80 ou 150 objetos, ou com média harmônica exatamente 2, 3, 4 ou 5, nenhuma classe é escolhida, e o limite é lido fora da linha da tabela.
- **Efeito:** o resultado do teste de simetria não tem significado.
- **Solução:** esses valores pertencem à classe de baixo.

### 57. Rf/φ: ângulos medidos em imagens são horários
- **Erro:** o ângulo é calculado sem considerar que a coordenada vertical cresce para baixo. Nos métodos de Fry e de projeção, os ângulos são anti-horários.
- **Efeito:** um eixo longo que sobe 30° para a direita aparece como 150° e é desenhado a −30°.
- **No manual:** em `Rf-Phi-Methode.doc`, quase todas as 37 elipses sobem para a direita, entre 6° e 48°. A lista mostra ângulos como 141, 158 e 172, e a média é −22° em vez de +22°.
- **Solução:** todos os ângulos são anti-horários.

### 58. Fry: elipse horizontal causa erro
- **Erro:** para mover um eixo da elipse, o ângulo é dividido pelo seu próprio valor absoluto. Com 0°, é uma divisão por zero. O mesmo acontece se os dois cliques do eixo longo estiverem na mesma vertical (linha 1091).
- **Efeito:** mensagem de erro.
- **Solução:** a elipse é desenhada a partir da razão, do ângulo e do tamanho.

### 59. Hsü: a intensidade da deformação está invertida
- **Erro:** a fórmula de εs tem a raiz no denominador e usa e1 − e3 duas vezes, em vez de e1 − e2.
- **Efeito:** o elipsoide menos deformado fica mais longe da origem. Na imagem do manual (`Flinn-Hsu-E.doc`, Fig. 6), o elipsoide 120/100/100 está na borda do diagrama, em 1,32; o valor correto é 0,15.
- **Solução:** εs = √[((e1 − e2)² + (e2 − e3)² + (e3 − e1)²) / 3], com deformações naturais. É a fórmula de Nádai, usada também pelo [structr](https://tobiste.github.io/structr/reference/hsu_plot.html).

### 60. Caixa de cisalhamento: o achatamento é forte demais
- **Erro:** a base da nova imagem é calculada a partir da nova altura, e não da base da caixa.
- **Efeito:** na imagem do manual (`Shear_box.doc`, Fig. 7), um achatamento para 70% resulta em 45% da altura, com a largura de 70%, e a área muda. Abaixo de cerca de 50%, a altura é negativa, e a imagem sairia invertida.
- **Solução:** a altura é a porcentagem informada, e a área não muda.

### 61. Hsü: os pontos não seguem a grade
- **Erro:** as linhas de ν têm espaçamento uniforme, mas os pontos usam 2/3 · arctan ν.
- **Efeito:** pontos a até 2,7° do seu valor na grade. Com ν = 0,45, o ponto fica em 0,54.
- **Solução:** os pontos seguem a grade, como no structr.

### 62. Flinn e Hsü: uma esfera causa erro
- **Erro:** não há teste para eixos iguais (X = Y = Z), e a diferença entre eles é um divisor. No diagrama de Flinn em escala linear, isso acontece se todos os elipsoides forem esferas.
- **Efeito:** mensagem de erro.
- **Solução:** εs é 0, o ponto fica na origem, e ν e k aparecem como `nan` (sem valor).

### 63. Flinn e Hsü: eixos longos podem ser grandes demais para o cálculo
- **Erro:** os três eixos são multiplicados como números inteiros. Acima de cerca de 1290 em cada eixo, o produto não cabe em 32 bits. Depende de como o programa foi compilado.
- **Efeito:** alongamentos errados ou mensagem de erro.
- **Solução:** números decimais, sem esse limite.

### 64. Wellman: o centro da elipse sai do lugar
- **Erro:** o centro fica no meio dos pontos extremos. Pela construção, ele é o meio da linha de referência. Os pontos do lado oposto são desenhados a partir desse centro errado.
- **Efeito:** em simulações com deformação 2 a 30° da linha de referência, o centro ficou tipicamente deslocado em 20% da meia linha com 5 objetos e em 6% com 10.
- **Solução:** o centro é o meio da linha de referência.

### 65. Wellman: a primeira elipse pode ter R menor que 1
- **Erro:** a altura do conjunto de pontos é sempre usada como eixo longo.
- **Efeito:** se os pontos formarem um conjunto mais largo que alto, R é menor que 1 até o usuário mudar a elipse.
- **Solução:** R menor que 1 não é aceito.

### 66. Wellman: elipse horizontal causa erro
- **Erro:** o mesmo do erro 58: o ângulo é dividido pelo seu próprio valor absoluto para mover um eixo.
- **Efeito:** mensagem de erro com 0°.
- **Solução:** a elipse é desenhada a partir da razão e do ângulo.

### 67. Talbot: faltam parênteses na fórmula do estiramento
- **Erro:** o comprimento de um dos eixos é calculado com `t1*ll/(ll-1)+t1*ll` em vez de `t1*ll/(ll-1+t1*ll)`. A linha de baixo, do outro eixo, está certa.
- **Efeito:** as duas razões saem erradas. Com X/Y = 3 e Y/Z = 1,5, o resultado é 4,5 e 1,3.
- **No manual:** `Talbot-Methode.doc` mostra 7,7 e 2,2 para um cone de 24° e 22°. O código dá exatamente isso; os valores certos são 15,6 e 1,1. Uma imagem de uma versão mais antiga (pasta `Kopie`) mostra 4,8 e 1,6 para 42° e 25°, o que está certo; portanto, o erro entrou em uma mudança posterior.
- **Solução:** a fórmula correta. Ela recupera exatamente as deformações conhecidas.

### 68. Talbot: os ângulos do encurtamento são medidos a partir do eixo errado
- **Erro:** com os veios encurtados no meio, os ângulos são medidos a partir de Z, mas a fórmula precisa deles a partir de X e de Y, como na ajuda.
- **Efeito:** as duas razões saem erradas. Com X/Y = 1,5 e Y/Z = 3, o resultado é 1,2 e 1,65.
- **Solução:** os ângulos a partir de Z são usados com a fórmula que corresponde a eles.

### 69. Talbot: veios esticados substituem os encurtados
- **Erro:** falta um `begin` depois do teste dos veios encurtados. Cada veio esticado é gravado em cima do último encurtado.
- **Efeito:** os eixos são calculados com os veios errados se os dois tipos estiverem misturados na lista. Em 300 simulações com 60 veios, Z ficou tipicamente (mediana) a mais de 30° do lugar. Se todos os encurtados vierem no final, não há efeito.
- **Solução:** só são usados os veios do tipo escolhido.

### 70. Talbot: dois eixos com os nomes trocados
- **Erro:** o eixo com o menor autovalor é sempre chamado de Y. No estiramento ele é Z, e no encurtamento é X, porque os veios se espalham mais para o lado de Y. As razões não dependem dos nomes.
- **Efeito:** o gráfico mostra Y no lugar de Z (estiramento) ou de X (encurtamento).
- **No manual:** em uma imagem da versão mais antiga (pasta `Kopie`), o eixo com o autovalor do meio, 137/03, é Y, o que está certo. Em `Talbot_Method.doc`, Y é o do menor.
- **Solução:** Y tem o autovalor do meio. Se as pontas do cone forem informadas como linhas, Y fica do lado da ponta mais distante.

### 71. Mohr de deformação: escala vertical errada
- **Erro:** os números do eixo vertical são calculados com o cisalhamento da linha escolhida, mas são desenhados como frações do raio do círculo.
- **Efeito:** a escala só está certa para uma linha a 45°. Os valores na lista à direita estão corretos.
- **No manual:** `Mohr´s_Circle.doc` mostra −0,48 na borda do círculo, onde o valor certo é −0,67.
- **Solução:** a escala não depende do ângulo.

### 72. Talbot: o azimute 0 é sempre encurtamento
- **Erro:** ao digitar os dados, um azimute negativo indica encurtamento, e o teste do estiramento é "maior que 0".
- **Efeito:** um veio esticado com azimute 0 é tratado como encurtado. Com 360, fica certo.
- **Solução:** o tipo do veio tem a sua própria coluna.

### 73. Talbot: azimutes digitados não são convertidos
- **Erro:** em gon, o azimute de um veio esticado não é convertido, embora o caimento seja. Com direção e lado (Brunton), a lista mostra o azimute convertido, mas é usado o digitado.
- **Efeito:** direções erradas. Um veio esticado digitado como 100/50 gon é usado como 100/45, e não 090/45.
- **Solução:** a mesma conversão é usada em todos os casos.

### 74. Mohr de deformação: ângulo 0 causa erro
- **Erro:** o mesmo do erro 39: o ângulo é dividido pelo seu próprio valor absoluto para numerar o eixo.
- **Efeito:** mensagem de erro com 0°.
- **Solução:** a escala não depende do ângulo.

### 75. Estrias teóricas: a lista perde o sinal negativo
- **Erro:** o caimento é cortado nos dois últimos caracteres, e −44 vira 44. Caimentos de um dígito, como −5, mantêm o sinal.
- **Efeito:** no Fabric8 o sinal negativo indica falha normal; por isso, falhas normais parecem inversas na lista. O arquivo gravado mantém o sinal.
- **No manual:** `Reconstruction.doc` e `Rekonstruktion.doc` mostram 16 valores positivos em 18, como 238/44, e só −2 e −5 negativos. O código calcula −44.
- **Solução:** o sentido é escrito ao lado de cada estria.

### 76. Mapa: longitudes desenhadas do tamanho das latitudes
- **Erro:** 1 minuto de longitude tem o mesmo comprimento que 1 minuto de latitude. No terreno ele é menor, pelo cosseno da latitude.
- **Efeito:** o mapa fica esticado de leste a oeste: 1,09 vez a 23° e 1,47 vez a 47°. Os símbolos mantêm seus ângulos e não combinam com o mapa: a 47°, dois lugares alinhados em 045 aparecem em 056. Gauss-Krüger e UTM não são afetados.
- **Solução:** o mapa tem a proporção certa na sua latitude média.

### 77. Mapa: áreas pequenas e estações isoladas ficam de fora
- **Erro:** as margens são arredondadas para minutos inteiros (ou metros), e a folga de 20% também.
- **Efeito:** com uma só estação, ou com estações a menos de cerca de 1 minuto uma da outra (1,8 km), o mapa pode ficar sem largura, e os símbolos ficam de fora. Um mapa de 1 grau sai certo.
- **Solução:** as margens não são arredondadas, e há um tamanho mínimo.

### 78. Mapa: planos e linhas trocados ao recortar o mapa
- **Erro:** quando algumas estações são retiradas, as coordenadas e os ângulos sobem na lista, mas o tipo (plano ou linha) não. Os nomes dos diagramas também não.
- **Efeito:** em arquivos com planos e linhas, alguns planos podem ser desenhados como linhas, e o contrário. Arquivos com um só tipo não são afetados.
- **Solução:** as margens só escondem as estações; os dados não mudam.

### 79. Mapa: imagens PNG e coladas não se ajustam às margens
- **Erro:** uma imagem PNG é esticada para um quadrado de 660 × 660, e não para o tamanho do mapa. Uma imagem colada não é ajustada. Os outros formatos estão certos. A cópia mais antiga do código não abre PNG.
- **Efeito:** se o mapa não for quadrado, os símbolos ficam fora do lugar na imagem.
- **Solução:** imagens de todos os formatos se ajustam às margens informadas.

### 80. Mapa: margens em metros nunca vão para dentro
- **Erro:** a escolha entre para dentro e para fora só é usada com latitude e longitude.
- **Efeito:** em Gauss-Krüger e UTM, mover uma margem para dentro aumenta o mapa.
- **Solução:** as margens são informadas diretamente.

### 81. Cliques em um mapa: escala errada se a imagem vier de um arquivo
- **Erro:** a imagem é desenhada em um espaço de 760 × 526, mas as coordenadas são calculadas para 660 × 660. A cópia mais antiga do código não tem os números 760 e 526 nesse lugar.
- **Efeito:** no canto inferior direito de uma imagem de 4 × 3 minutos, as distâncias até o canto superior esquerdo saem 15% maiores. Com uma imagem quadrada, saem 20% menores.
- **Solução:** as coordenadas são calculadas a partir de dois cantos do mapa na própria imagem; o tamanho dela na tela não importa.

### 82. Cliques em um mapa: imagens coladas ficam fora do lugar
- **Erro:** uma imagem colada é centralizada, mas o cálculo supõe que ela começa no canto superior esquerdo.
- **Efeito:** coordenadas erradas, a menos que a imagem seja quadrada. Se a imagem for recortada na tela, ela vai para o canto, e o erro não ocorre.
- **Solução:** a mesma do erro 81.

### 83. Cliques no verso de um mapa: espelhamento errado
- **Erro:** o clique é espelhado com a largura em minutos ou metros, e não em pixels. A cópia mais antiga do código faz o mesmo.
- **Efeito:** longitudes erradas na opção "verso".
- **Solução:** em uma imagem espelhada, o canto noroeste é informado à direita, e o cálculo é o mesmo.

### 84. Excel: segundos errados nas coordenadas
- **Erro:** as casas decimais são tiradas do lugar errado: o dígito depois do ponto é trocado pelo que está antes dele.
- **Efeito:** 12,5" é lido como 12,2", um erro de até 0,9" (28 m). Segundos sem casas decimais, ou com duas, causam mensagem de erro.
- **Solução:** os segundos são lidos como foram escritos.

### 85. Mapa a partir do Excel: gon e Brunton são ignorados
- **Erro:** a tela permite escolher gon e a bússola Brunton, mas os ângulos do Excel nunca são convertidos.
- **Efeito:** direções e mergulhos errados, sem aviso.
- **Solução:** as mesmas conversões são usadas em todas as formas de entrada.

### 86. Roseta a partir de imagem: norte para baixo
- **Erro:** a imagem é girada com o arco tangente de duas diferenças, que não informa qual ponta é o norte.
- **Efeito:** se o norte da imagem aponta para baixo, ela continua invertida, e as direções com sentido saem erradas em 180°. Se o norte é horizontal, há divisão por zero.
- **Solução:** são informados o início e a ponta da seta de norte, e o ângulo é calculado no quadrante certo.

### 87. Cliques em fotos: divisão por zero
- **Erro:** o ângulo entre dois cliques é calculado com uma divisão, sem teste para zero.
- **Efeito:** mensagem de erro se o eixo longo no diagrama de Fry ou a linha entre os pontos de inflexão for vertical, se a linha de referência do método de Wellman for vertical, ou se a linha entre as charneiras for horizontal.
- **Solução:** uma só função gira os pontos de uma imagem e aceita todos os ângulos.

### 88. Conversão para direção: leste e oeste
- **Erro:** quando um sentido de mergulho ou de caimento é digitado para ser convertido em direção, 090 vira 089 e 270 vira 269. O valor alterado também é o que fica guardado. A tela só tem N ou S para o lado do mergulho, e nenhum dos dois serve para um plano que mergulha exatamente para leste ou oeste.
- **Efeito:** 1° de diferença, só nesses dois sentidos.
- **Solução:** nada é alterado. A notação com direção também aceita E e W: `090/30` é `N-S/30E`.

### 89. Arquivos de Rf/φ: dados alterados e ausentes
- **Erro:** ao abrir um arquivo, φ = 90 vira 89 e φ = 180 vira 179. Objetos com razão menor que 1 são deixados de fora sem aviso.
- **Efeito:** 1° de diferença nesses ângulos. Se os eixos foram trocados em algumas linhas, o resultado usa menos objetos e o usuário não fica sabendo.
- **Solução:** os ângulos são mantidos, e uma razão menor que 1 gera uma mensagem de erro.

### 90. Rf/φ: simetria igual ao limite
- **Erro:** os dados são chamados de assimétricos se o índice de simetria for menor que o limite ou igual a ele. Em Lisle (1985), a fonte da tabela, só valores menores são reprovados.
- **Efeito:** dados simétricos são reprovados com mais frequência. Em simulações com deformação 2, no nível de 5%: 6% em vez de 2% com 20 objetos, e 10% em vez de 7% com 100 ou 200.
- **Solução:** um valor igual ao limite é simétrico.

### 91. Rf/φ: graus de liberdade
- **Erro:** a tela mostra 8 graus de liberdade para 10 classes, e 2 para 4 classes. Os valores críticos de Lisle (1985, tabela 4.3) são os de 7 graus para 10 classes: o número de classes menos 3.
- **Efeito:** o ajuste parece um pouco melhor do que é. A razão de deformação não muda.
- **Solução:** 7 e 1. Lisle não usa 4 classes: o valor 1 vem da mesma regra. Em simulações, a média do χ² foi 1,1 para 4 classes e 6 para 10.

## Procedimentos alterados

O que o pyfabric faz de forma diferente, e por quê, está [nesta lista](changed_procedures.pt-BR.md). Os testes previstos para o programa original estão [em outra](windows_checks.pt-BR.md).

## Erros na ajuda do Fabric8

O código está certo nestes casos:

- **Curtose:** a fórmula da ajuda tem `(1 − R̄)` onde deveria ter `R̄⁴`. A forma do código aparece em publicações sobre estatística circular.
- **Clodat:** o manual pede no mínimo 4 medidas por agrupamento e compara só as aberturas. O código pede 5 e usa o cone de confiança mais a abertura. O pyfabric segue o código.
- **Parâmetro de concentração:** a ajuda mostra `2 ≥ k ≥ ∞`; os sinais estão invertidos.
- **Fator de forma:** um arquivo antigo da ajuda diz que R = 0,5 se σ2 = (σ1 − σ3)/2. O correto é (σ1 + σ3)/2, como na ajuda mais nova.

## Testes

Os erros marcados como "Executado" são verificados em [`tests/test_against_fabric8.py`](../tests/test_against_fabric8.py), [`tests/test_clusters.py`](../tests/test_clusters.py), [`tests/test_ellipsoid_shear.py`](../tests/test_ellipsoid_shear.py), [`tests/test_faults.py`](../tests/test_faults.py), [`tests/test_folds.py`](../tests/test_folds.py), [`tests/test_manual_pictures.py`](../tests/test_manual_pictures.py), [`tests/test_maps.py`](../tests/test_maps.py), [`tests/test_pictures.py`](../tests/test_pictures.py), [`tests/test_strain.py`](../tests/test_strain.py), [`tests/test_records.py`](../tests/test_records.py), [`tests/test_talbot.py`](../tests/test_talbot.py) e [`tests/test_statistics_against_fabric8.py`](../tests/test_statistics_against_fabric8.py), exceto o 36, conferido à parte.
