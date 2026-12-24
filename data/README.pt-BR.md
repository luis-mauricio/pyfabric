[English](README.md)

# Dados de exemplo

Dados **sintéticos**, gerados por `generate_data.py`. Não são medidas de campo. Cada arquivo foi criado espalhando medidas em volta de uma orientação escolhida, como no campo.

| Arquivo | Conteúdo | Valor usado para gerar os dados |
|---|---|---|
| `foliation.csv` | 50 planos concentrados (Fisher, κ = 50) | Plano médio 120/30 |
| `lineation.csv` | 50 linhas concentradas (Fisher, κ = 40) | Linha média 210/25 |
| `fold.csv` | 60 planos de uma dobra cilíndrica (ruído de 4°) | Eixo 040/20 |
| `fractures.csv` | 80 direções em duas famílias (desvio de 8°) | Direções 045 e 135 |

Por causa da dispersão, a média das medidas fica próxima desse valor, mas não é idêntica. O plano médio de `foliation.csv`, por exemplo, é 124/29, tanto no Fabric8 quanto no pyfabric.

Colunas: `dip_direction` (sentido de mergulho), `dip` (mergulho), `trend` (sentido de caimento), `plunge` (caimento) e `strike` (direção), em graus.
