[English](README.md)

# pyfabric

Código Python aberto para análise de dados de geologia estrutural, a partir dos métodos do Fabric8.

> **Em desenvolvimento.** Já disponível: leitura e gravação de dados, ângulos, interseções, rotações, estereogramas, estatística, rosetas, contornos de densidade, diagramas de forma da trama, teste de significância, agrupamentos, análise de falhas, análise de dobras, mapas estruturais, medidas a partir de imagens e strain (métodos Rf/φ, Fry, de projeção, de Wellman e de Talbot, diagramas de Flinn, Hsü e Mohr, caixa de cisalhamento). Veja o [plano](PRD.md).

## Como usar

Requer Python 3.12 ou mais novo. Baixe o projeto, abra um terminal na pasta e execute:

**Mac e Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m pytest
```

**Windows (PowerShell)**

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m pytest
```

Se os testes passarem, está tudo pronto.

## Exemplo

Execute na pasta do projeto:

```python
from pyfabric import Plane, intersection, read_planes

print(intersection(Plane(120, 30), Plane(270, 60)))  # 187.4/12.5

foliation = read_planes("data/foliation.csv")
```

Um estereograma:

```python
from pyfabric import Stereonet

net = Stereonet()
net.poles(foliation, label="Foliação")
net.save("stereonet.png")
```

Contornos de densidade e uma roseta:

```python
from pyfabric import RoseDiagram, mean_orientation, read_directions

net = Stereonet()
net.contours(foliation)
print(mean_orientation(foliation))

RoseDiagram(read_directions("data/fractures.csv")).save("rose.png")
```

Agrupamentos e forma da trama:

```python
from pyfabric import WoodcockDiagram, significance

joints = read_planes("data/joints.csv")
net = Stereonet()
print(net.clusters(joints))
print(significance(joints))
WoodcockDiagram({"Foliação": foliation, "Juntas": joints}).save("woodcock.png")
```

Falhas: direções de σ1 e σ3 e fator de forma R:

```python
from pyfabric import read_faults, stress_ratio

faults = read_faults("data/faults.csv")
net = Stereonet()
axes = net.dihedra(faults)
print(axes)
print(stress_ratio(faults, axes.sigma1, axes.sigma3))
net.save("dihedra.png")
```

Dobras: forma, espessura da camada e isógonas de mergulho:

```python
from pyfabric import FourierDiagram, ThicknessDiagram, dip_isogons, read_folds, read_profile

FourierDiagram(read_folds("data/quarter_folds.csv")).save("fourier.png")
isogons = dip_isogons(read_profile("data/fold_upper.csv"), read_profile("data/fold_lower.csv"))
print(isogons)
diagram = ThicknessDiagram()
diagram.add(*isogons.limb("right"))
diagram.save("thickness.png")
```

Strain (deformação), a partir da forma, dos contornos ou dos centros de objetos:

```python
from pyfabric import (
    FryDiagram, projection_strain, read_centres, read_ellipses, read_outlines, rf_phi,
)

print(rf_phi(*read_ellipses("data/ellipses.csv")))
print(projection_strain(read_outlines("data/outlines.csv")))
diagram = FryDiagram(*read_centres("data/centres.csv", radii=True))
diagram.ellipse(ratio=2, angle=30, long_axis=4)
diagram.save("fry.png")
```

Forma de elipsoides de deformação:

```python
from pyfabric import HsuDiagram, ellipsoid_shape, read_ellipsoids

print(ellipsoid_shape(read_ellipsoids("data/ellipsoids.csv")))
diagram = HsuDiagram()
diagram.add(read_ellipsoids("data/ellipsoids.csv"))
diagram.save("hsu.png")
```

Deformação em três dimensões, a partir de veios esticados e encurtados:

```python
from pyfabric import read_veins, talbot

veins, extended = read_veins("data/veins.csv")
strain = talbot(veins, extended, inside="extension", long_end=50, short_end=30)
print(strain)
net = Stereonet()
net.veins(veins, extended)
net.strain_cone(strain)
net.save("talbot.png")
```

Mapa estrutural, com as medidas nos lugares onde foram feitas:

```python
from pyfabric import StructuralMap, read_stations

planes, lines = read_stations("data/stations.csv", "both")
area = StructuralMap()
area.planes(planes, label="Foliação")
area.lines(lines, label="Lineação")
area.legend()
area.save("map.png")
```

Medidas a partir da imagem de um estereograma. Os pontos são em pixels; para clicar neles, execute `python examples/click_on_a_picture.py`:

```python
from pyfabric import stereonet_points

points = [(350, 117), (313, 369), (182, 235)]
print(stereonet_points(points, west=(40, 260), east=(460, 260)))
```

Para guias passo a passo, execute `jupyter lab` e abra os notebooks de `examples/` que terminam em `pt-BR`.

## Janela

Para trabalhar com o mouse em vez de escrever código, instale mais uma biblioteca e abra a janela:

```bash
pip install -r requirements-gui.txt
python -m pyfabric.gui
```

Use *File > Open* para ler um arquivo CSV ou Excel, como os de `data/`. É possível corrigir os valores na tabela e clicar no estereograma para ver uma orientação e o seu círculo máximo. A janela, com os textos em inglês, tem estereogramas, estatística, contornos de densidade, agrupamentos, rosetas e os diagramas de forma da trama (Woodcock, Vollmer, R%-G% e significância). O menu *Calculate* tem ângulos, interseções, plano por duas linhas, pitch, rotações, estrias teóricas e a tensão em um plano.

Arquivos com falhas abrem na aba *Faults*: estrias, diagrama de Hoeppener, diedros retos, razão de tensões e diagrama de Mohr. σ1 e σ3 vêm dos diedros, de valores digitados ou de cliques na rede. No diagrama de Hoeppener, um clique em uma falha a retira dos cálculos, sem apagá-la.

A aba *Folds* tem o diagrama de Fourier, as isógonas de mergulho e a espessura relativa. Os pontos vêm de arquivos, de valores digitados ou de cliques em uma imagem, como `data/fold.png`.

A aba *Strain* tem os métodos Rf/φ, Fry, projeção e Wellman. Os objetos vêm de arquivos, de valores digitados ou de cliques em uma imagem, como `data/objects.png` e `data/fossils.png`. Nos diagramas de Fry e Wellman, arraste os quadrados vermelhos até a elipse se ajustar ou digite os valores dela.

Sobre uma imagem, o ponteiro é uma cruz, e uma lupa mostra o lugar ampliado 4 vezes. Ela pode ser desligada.

Por enquanto, os outros métodos estão disponíveis no código e nos notebooks.

## Pastas

| Pasta | Conteúdo |
|---|---|
| `pyfabric/` | Código |
| `tests/` | Testes |
| `examples/` | Notebooks, em inglês e português, e um script para clicar em uma imagem |
| `data/` | Dados sintéticos de exemplo |
| `docs/` | [Erros encontrados no Fabric8](docs/fabric8_errors.pt-BR.md) e suas soluções; [procedimentos alterados](docs/changed_procedures.pt-BR.md); [testes para o Windows](docs/windows_checks.pt-BR.md); [o que foi lido e migrado](docs/coverage.pt-BR.md); [conferência com fontes independentes](docs/validation.pt-BR.md) |

## Crédito

O Fabric8 foi desenvolvido pelo Prof. Dr. Eckart Wallbrecher e outros. A família abriu o código em 2017, em sua homenagem, sob licença MIT. O pyfabric é um projeto independente e não tem relação com o Microsoft Fabric.

## Licença

[MIT](LICENSE)
