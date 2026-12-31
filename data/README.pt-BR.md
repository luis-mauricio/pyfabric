[English](README.md)

# Dados de exemplo

Os dados reais estão em [`real/`](real/README.pt-BR.md).

Dados **sintéticos**, gerados por `generate_data.py`. Não são medidas de campo. Cada arquivo foi criado espalhando medidas em volta de uma orientação escolhida, como no campo.

| Arquivo | Conteúdo | Valor usado para gerar os dados |
|---|---|---|
| `foliation.csv` | 50 planos concentrados (Fisher, κ = 50) | Plano médio 120/30 |
| `outcrops.csv` | 50 planos em 10 afloramentos, cinco em cada um, de duas rochas (Fisher, κ = 80) | Xisto (*schist*) 120/30, gnaisse (*gneiss*) 200/60 |
| `lineation.csv` | 50 linhas concentradas (Fisher, κ = 40) | Linha média 210/25 |
| `fold.csv` | 60 planos de uma dobra cilíndrica (ruído de 4°) | Eixo 040/20 |
| `fractures.csv` | 80 direções em duas famílias (desvio de 8°) | Direções 045 e 135 |
| `joints.csv` | 85 planos: três famílias (Fisher, κ = 80) de 30, 25 e 20 planos, e 10 em qualquer direção | 225/85, 140/80 e 330/25 |
| `faults.csv` | 40 falhas com estrias (ruído de 5°). Caimento negativo indica falha normal | σ1 030/00, σ3 120/00, R = 0,4 |
| `fold_upper.csv`, `fold_lower.csv` | 21 pontos ao longo de cada limite de uma camada dobrada (erro de 0,5) | Dobra similar, espessura 100 na charneira |
| `horizons.csv` | Cinco limites de quatro camadas dobradas, de cima para baixo, com 25 pontos cada (erro de 0,03) | Classes 1B, 1C, 2 e 3 de Ramsay. Espessura na charneira de 40, 40, 50 e 40 |
| `quarter_folds.csv` | 4 quartos de dobra, com três pontos cada | Chevron, senoide, parábola inclinada 20° para a direita e semielipse |
| `ellipses.csv` | Forma e direção de 80 objetos elípticos | Razão de deformação 2, eixo longo a 30° |
| `centres.csv` | 121 círculos de vários tamanhos após a deformação: centro e menor raio | A mesma deformação |
| `outlines.csv` | Contornos de 60 objetos elípticos, com 16 vértices cada | A mesma deformação |
| `markers.csv` | Direções de duas linhas em 12 fósseis, perpendiculares antes da deformação (erro de 1°) | A mesma deformação |
| `ellipsoids.csv` | Eixos de 15 seixos deformados | X/Y = 1,5 e Y/Z = 2, com dispersão de 8% |
| `veins.csv` | 120 veios em qualquer direção (erro de 2°). `strain` é 1 para os esticados (22) e 0 para os encurtados (98) | X 060/20, Y 150/00, X/Y = 3 e Y/Z = 1,5, volume constante |
| `stations.csv` | 24 planos e 8 linhas, com latitude e longitude, em uma dobra de uma área imaginária (ruído de 4°). Nos planos, `azimuth` é o sentido de mergulho | Eixo 040/20 |
| `map_planes.csv` | Os 6 planos da imagem `map.png`, na ordem dos números dela e sem coordenadas | Linhas 1, 3, 4, 6, 7 e 10 de `stations.csv` |
| `lineaments.csv` | Azimute e comprimento, em pixels, dos 12 lineamentos da imagem `lineaments.png`, na ordem dos números dela | Duas famílias, perto de 030 e 110 |
| `fold.png` | Imagem de uma camada dobrada, girada 10° no sentido anti-horário. As cruzes são os pontos de inflexão do limite superior | Senoide: b1 = 1,26 e b3 = 0. Dobra similar: espessura relativa igual ao cosseno do mergulho |
| `objects.png` | Imagem de 140 objetos elípticos, com 30 a 38 pixels de largura antes da deformação e razão axial de até 2 | Razão de strain 2, eixo longo a 30° |
| `fossils.png` | Imagem de 12 fósseis, cada um com duas linhas que eram perpendiculares antes da deformação | A mesma deformação |
| `map.png`, `map_back.png` | Imagem de um mapa com 6 estações numeradas, e do verso dele, que é espelhado. Moldura: 43°02'W a 42°58'W e 22°31,5'S a 22°28,5'S | Lugares das mesmas linhas de `stations.csv` |
| `lineaments.png` | Imitação de uma imagem de satélite, com 12 lineamentos numerados. A seta do norte está inclinada 12° para a direita | Valores de `lineaments.csv` |
| `stereonet.png` | Imagem de um estereograma de áreas iguais com 10 linhas. As pontas do diâmetro leste-oeste estão em (40, 260) e (460, 260), em pixels | 8 linhas em torno de 040/20, e 150/40 e 290/62 |

Por causa da dispersão, a média das medidas fica próxima desse valor, mas não é idêntica. O plano médio de `foliation.csv`, por exemplo, é 124/29, tanto no Fabric8 quanto no PyFabric.

Colunas: `dip_direction` (sentido de mergulho), `dip` (mergulho), `trend` (sentido de caimento), `plunge` (caimento) e `strike` (direção), em graus. Nos arquivos de dobras, `x` é para a direita, `y` é para cima, e `vergence` (vergência) é em graus. Nos arquivos de strain, `ratio` é o eixo longo dividido pelo curto, e os ângulos são medidos a partir da horizontal, no sentido anti-horário.
