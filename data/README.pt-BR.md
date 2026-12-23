[English](README.md)

# Dados de exemplo

Dados **sintéticos**, gerados por `generate_data.py`. Não são medidas de campo. A resposta certa foi definida antes de gerar as medidas, o que permite conferir os cálculos.

| Arquivo | Conteúdo | Resposta certa |
|---|---|---|
| `foliation.csv` | 50 planos concentrados (Fisher, κ = 50) | Plano médio 120/30 |
| `lineation.csv` | 50 linhas concentradas (Fisher, κ = 40) | Linha média 210/25 |
| `fold.csv` | 60 planos de uma dobra cilíndrica (ruído de 4°) | Eixo 040/20 |
| `fractures.csv` | 80 direções em duas famílias (desvio de 8°) | Direções 045 e 135 |

Como são amostras com dispersão, o valor calculado fica próximo da resposta certa, não idêntico.

Colunas: `dip_direction` (sentido de mergulho), `dip` (mergulho), `trend` (sentido de caimento), `plunge` (caimento) e `strike` (direção), em graus.
