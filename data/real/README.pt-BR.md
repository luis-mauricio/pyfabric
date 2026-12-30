[English](README.md)

# Dados reais

Medidas publicadas, com a fonte e as condições de uso. **A licença MIT do PyFabric não se aplica a estes arquivos.** Se você usar ou distribuir os dados, mantenha a referência à fonte.

## Weissenstein, Jura suíço

| Arquivo | Conteúdo |
|---|---|
| `weissenstein_beds.csv` | 719 camadas, com sentido de mergulho, mergulho, latitude e longitude (WGS 84). `polarity` (polaridade): 572 normais (`upright`), 133 invertidas (`overturned`) e 14 não informadas (`not given`). `sheet`: número da folha do mapa |
| `weissenstein_thrusts.csv` | Azimute e comprimento, em metros, de 139 traços de falhas de empurrão desenhados no mesmo mapa |

**Fonte:** © swisstopo, Departamento Federal de Topografia da Suíça. [GeoCover](https://data.geo.admin.ch/api/stac/v0.9/collections/ch.swisstopo.geologie-geocover), folhas 1106 (Moutier), 1107 (Balsthal), 1126 (Büren an der Aare) e 1127 (Solothurn), baixadas em 29 de dezembro de 2026.

**Condições:** os [termos do swisstopo](https://www.swisstopo.admin.ch/en/terms-of-use-free-geodata-and-geoservices) permitem usar, processar e distribuir os seus geodados gratuitos, com a referência à fonte.

**O que foi mudado**

- Só a área de 47,22° a 47,28° N e de 7,40° a 7,60° E.
- As camadas sem sentido de mergulho ou sem mergulho ficaram de fora. As outras mantêm os valores do mapa.
- As coordenadas suíças (LV95) foram convertidas com as fórmulas aproximadas do swisstopo, com erros de cerca de 1 m.
- Os nomes em alemão foram traduzidos.
- Empurrões: cada traço virou uma linha reta, do primeiro ao último ponto dentro da área. Os menores que 50 m ficaram de fora.

O notebook [12](../../examples/12_real_fold.pt-BR.ipynb) usa estes dados.
