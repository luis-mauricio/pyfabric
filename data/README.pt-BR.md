[English](README.md)

# Dados de exemplo

Dados **sintéticos**, gerados por `generate_data.py`. Não são medidas de campo. Cada arquivo foi criado espalhando medidas em volta de uma orientação escolhida, como no campo.

| Arquivo | Conteúdo | Valor usado para gerar os dados |
|---|---|---|
| `foliation.csv` | 50 planos concentrados (Fisher, κ = 50) | Plano médio 120/30 |
| `lineation.csv` | 50 linhas concentradas (Fisher, κ = 40) | Linha média 210/25 |
| `fold.csv` | 60 planos de uma dobra cilíndrica (ruído de 4°) | Eixo 040/20 |
| `fractures.csv` | 80 direções em duas famílias (desvio de 8°) | Direções 045 e 135 |
| `joints.csv` | 85 planos: três famílias (Fisher, κ = 80) de 30, 25 e 20 planos, e 10 em qualquer direção | 225/85, 140/80 e 330/25 |
| `faults.csv` | 40 falhas com estrias (ruído de 5°). Caimento negativo indica falha normal | σ1 030/00, σ3 120/00, R = 0,4 |
| `fold_upper.csv`, `fold_lower.csv` | 21 pontos ao longo de cada limite de uma camada dobrada (erro de 0,5) | Dobra similar, espessura 100 na charneira |
| `quarter_folds.csv` | 4 quartos de dobra, com três pontos cada | Chevron, senoide, parábola inclinada 20° para a direita e semielipse |
| `ellipses.csv` | Forma e direção de 80 objetos elípticos | Razão de deformação 2, eixo longo a 30° |
| `centres.csv` | 121 círculos de vários tamanhos após a deformação: centro e menor raio | A mesma deformação |
| `outlines.csv` | Contornos de 60 objetos elípticos, com 16 vértices cada | A mesma deformação |
| `markers.csv` | Direções de duas linhas em 12 fósseis, perpendiculares antes da deformação (erro de 1°) | A mesma deformação |
| `ellipsoids.csv` | Eixos de 15 seixos deformados | X/Y = 1,5 e Y/Z = 2, com dispersão de 8% |

Por causa da dispersão, a média das medidas fica próxima desse valor, mas não é idêntica. O plano médio de `foliation.csv`, por exemplo, é 124/29, tanto no Fabric8 quanto no pyfabric.

Colunas: `dip_direction` (sentido de mergulho), `dip` (mergulho), `trend` (sentido de caimento), `plunge` (caimento) e `strike` (direção), em graus. Nos arquivos de dobras, `x` é para a direita, `y` é para cima, e `vergence` (vergência) é em graus. Nos arquivos de strain, `ratio` é o eixo longo dividido pelo curto, e os ângulos são medidos a partir da horizontal, no sentido anti-horário.
