[English](fabric8_errors.en-US.md)

# Erros encontrados no Fabric8 e soluções no pyfabric

Lista dos erros encontrados no código-fonte do Fabric8 durante a migração, até a Sprint 3, e do que o pyfabric faz em cada caso. Os arquivos citados estão na pasta `Quellen` do Fabric8; o número depois do nome é a linha.

**Como cada erro foi verificado**

- **Executado:** a rotina original foi transcrita em Python e o erro apareceu com dados de teste.
- **Lido:** o erro foi identificado na leitura do código, sem executar a rotina.

O programa original (`Fabric8.exe`) não foi executado. Antes de citar um destes erros em uma publicação, convém confirmá-lo no programa.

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
| 13 | Assimetria e curtose erradas | `Einausga.pas:374`, `386`, `407` | Executado |
| 14 | Azimute 360 não é contado na roseta | `Rose.pas:115` | Executado |
| 15 | Intervalos flutuantes mais largos e com falha no norte | `Rose.pas:131-142` | Executado |
| 16 | Contornos no nível errado com menos de 100 medidas | `Isolinie1.pas:94` | Lido |
| 17 | Posição do máximo deslocada 3° | `Isolinie1.pas:66` | Executado |
| 18 | Níveis manuais arredondados para inteiros | `Isolinie1.pas:80` | Lido |
| 19 | Faixas de cor não correspondem à legenda | `Plotten.pas:1118` | Lido |
| 20 | A contagem às vezes pula um ponto da malha | `Iso.pas:35` | Executado |
| 21 | A média muda conforme a ordem das medidas | `Einausga.pas:376`, `Kalkulat.pas:365` | Executado |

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
- **Solução:** `unproject` devolve 0° na borda. O clique no gráfico será feito na Sprint 10.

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
- **Solução:** é informada a posição do próprio ponto de maior densidade.

### 18. Níveis manuais
- **Erro:** o programa aceita níveis com uma casa decimal, mas os arredonda para inteiros nos contornos em linha.
- **Solução:** os níveis são usados como informados.

### 19. Faixas de cor
- **Erro:** no modo de faixas do método da calota, as cores mudam sempre em 1, 2, 4, 8 e 16 medidas. A legenda mostra outros valores.
- **Solução:** as cores e a legenda usam os mesmos níveis.

### 20. Pontos pulados na contagem
- **Erro:** a busca dos pontos da malha dentro da calota às vezes pula um ponto na borda. Foram 7 em cerca de 106 mil pontos testados; o efeito no gráfico é desprezível. Em 2 de 600 conjuntos testados, isso mudou a posição do máximo ou o seu valor em uma medida.
- **Solução:** a distância até cada medida é calculada em todos os pontos.

## Diferenças que não são erros

Escolhas do Fabric8 que o pyfabric mudou:

- **Arredondamento:** o Fabric8 arredonda azimute e mergulho para graus inteiros; o pyfabric não arredonda nos cálculos.
- **Malha dos contornos:** o Fabric8 desenha as linhas interpolando pontos a cada 3°; o pyfabric usa uma malha fina. O máximo, a posição e os níveis são calculados nos mesmos pontos do Fabric8 e coincidem.
- **Produto escalar:** o Fabric8 calcula a densidade média somando os pixels do desenho; o pyfabric usa o valor exato. A diferença é um fator constante, de até cerca de 3%.
- **Níveis manuais do produto escalar:** no Fabric8, são a soma direta dos cossenos elevados à potência; no pyfabric, múltiplos da distribuição uniforme. No método da calota, os dois usam a porcentagem de medidas dentro da calota.

## Erros na ajuda do Fabric8

O código está certo nestes casos:

- **Curtose:** a fórmula da ajuda tem `(1 − R̄)` onde deveria ter `R̄⁴`. A forma do código aparece em publicações sobre estatística circular.
- **Parâmetro de concentração:** a ajuda mostra `2 ≥ k ≥ ∞`; os sinais estão invertidos.

## Testes

Os erros marcados como "Executado" são verificados em [`tests/test_against_fabric8.py`](../tests/test_against_fabric8.py) e [`tests/test_statistics_against_fabric8.py`](../tests/test_statistics_against_fabric8.py), exceto o 17, conferido à parte.
