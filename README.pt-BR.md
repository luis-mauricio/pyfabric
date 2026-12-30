[English](README.md)

# PyFabric

Código Python aberto para análise de dados de geologia estrutural, a partir dos métodos do Fabric8. Pode ser usado com o mouse, em uma janela, ou escrevendo código Python.

> **Versão 0.9.** Os métodos do Fabric8 previstos no plano já estão disponíveis no código. A janela tem quase todos: só no código estão os círculos menores em torno de um eixo qualquer e as correções da platina universal. Os resultados foram comparados com o código-fonte e os manuais do Fabric8, mas ainda não com o programa em execução no Windows; a versão 1.0 virá depois disso. Veja as [mudanças](CHANGELOG.pt-BR.md) e o [plano](PRD.md).

## O que faz

| Assunto | Métodos | Janela | Código |
|---|---|---|---|
| Orientações | Ângulos, interseções, plano por duas linhas, pitch, rotações, declinação magnética | Sim | Sim |
| Estereograma | Planos, polos, linhas, contornos de densidade, estatística, agrupamentos. Círculos menores em torno de qualquer eixo, só no código | Sim | Sim |
| Roseta | Direções, com estatística circular | Sim | Sim |
| Forma da trama | Woodcock, Vollmer, R%-G% e significância | Sim | Sim |
| Falhas | Estrias, Hoeppener, diedros retos, inversão de tensões com margens de erro, razão de tensões, eixos de encurtamento e extensão (P, T), diagrama de Mohr | Sim | Sim |
| Dobras | Diagrama de Fourier, isógonas de mergulho, espessura da camada | Sim | Sim |
| Strain (deformação) | Rf/φ (também por matrizes de forma, com margens de erro), Fry, projeção, Wellman, Flinn, Hsü, Talbot, diagrama de Mohr, caixa de cisalhamento | Sim | Sim |
| Imagens | Dobras, objetos de strain e estações de um mapa clicados em uma imagem | Sim | Sim |
| Imagens | Lineamentos e pontos de um estereograma clicados em uma imagem | Sim | Sim |
| Mapa estrutural | Símbolos de planos e linhas nas suas estações, com imagem, estereogramas e rosetas | Sim | Sim |

## Instalar

É preciso ter o [Python](https://www.python.org/downloads/) 3.12 ou mais novo. Nesta página, escolha *Code > Download ZIP* e extraia o arquivo. Depois abra um terminal na pasta do projeto, a que contém o `requirements.txt`, e execute os comandos do seu sistema.

**Mac e Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt -r requirements-gui.txt
```

**Windows (PowerShell)**

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt -r requirements-gui.txt
```

Se o PowerShell não aceitar o segundo comando, execute `Set-ExecutionPolicy -Scope Process RemoteSigned` e tente de novo.

**conda**, em qualquer sistema, no lugar dos comandos acima:

```bash
conda env create -f environment.yml
conda activate pyfabric
```

São três arquivos porque a janela é opcional:

| Arquivo | O que instala |
|---|---|
| `requirements.txt` | O necessário para o código, os notebooks e os testes |
| `requirements-gui.txt` | O PySide6, uma biblioteca grande que só a janela usa. Deixe de fora se for apenas escrever código |
| `environment.yml` | Tudo, para quem usa conda. Ele lê os dois arquivos acima |

## Rodar

A instalação é feita uma vez só. Depois, sempre que abrir um terminal novo, vá até a pasta do projeto e ative o ambiente:

| Sistema | Comando |
|---|---|
| Mac e Linux | `source .venv/bin/activate` |
| Windows | `.venv\Scripts\Activate.ps1` |
| conda | `conda activate pyfabric` |

Em seguida, escolha como trabalhar:

| Para usar | Execute |
|---|---|
| A janela | `python -m pyfabric.gui` |
| Os notebooks | `jupyter lab examples` |
| O seu próprio código | `python meu_script.py`, com o arquivo salvo na pasta do projeto |

Para conferir a instalação, execute `python -m pytest`. Leva um ou dois minutos, e todos os testes devem passar.

## Janela

Os textos da janela são em inglês.

1. Abra a janela com `python -m pyfabric.gui`.
2. Escolha *File > Open* e um dos arquivos de `data/`, como `foliation.csv`. São aceitos arquivos CSV e Excel, com ponto ou vírgula decimal, e também os arquivos GeoJSON, GeoPackage e shapefile de programas de SIG, como o QGIS.
3. Os dados aparecem em uma tabela, onde podem ser corrigidos, e nos diagramas. Para tirar um conjunto de dados de um diagrama, desmarque-o na lista.
4. Escolha o diagrama nas abas e as opções dele no painel da direita.
5. Salve a figura em PNG, SVG ou PDF, e os dados em CSV ou Excel, no menu *File*. Dados com coordenadas também podem ser salvos como GeoPackage ou GeoJSON.
6. Para parar e continuar outro dia, escolha *File > Save project*. O arquivo `.pyfabric` guarda os dados, as correções, os filtros, as opções de todas as abas, os ajustes feitos à mão e o mapa com a imagem. Ele não guarda o histórico do desfazer, o zoom, as fotos das janelas em que você clica pontos nem os valores digitados no menu *Calculate*. Abra-o com *File > Open* ou *File > Open recent*.
7. Em *File > Settings*, escolha o modo claro, o modo escuro ou as cores do sistema, que são o padrão. Os diagramas são sempre brancos, como nas figuras salvas.

| Aba | Arquivos para experimentar | Com o mouse |
|---|---|---|
| *Stereonet*, *Rose diagram*, *Fabric shape* | `foliation.csv`, `lineation.csv`, `fractures.csv`, `joints.csv` | Clique no estereograma para ver uma orientação e o seu círculo máximo; clique nos pontos de um estereograma publicado, como `stereonet.png`, e nos lineamentos de uma imagem de satélite, como `lineaments.png` |
| *Faults* | `faults.csv` | Clique na rede para posicionar σ1 e σ3, ou em uma falha do diagrama de Hoeppener para retirá-la dos cálculos |
| *Folds* | `quarter_folds.csv`; `fold_upper.csv` com `fold_lower.csv` | Clique nos pontos de uma dobra em uma imagem, como `fold.png` |
| *Strain* | `ellipses.csv`, `outlines.csv`, `centres.csv`, `markers.csv`, `ellipsoids.csv`, `veins.csv` | Clique nos objetos de uma imagem, como `objects.png` e `fossils.png`; arraste os quadrados vermelhos para ajustar a elipse ou o cone |
| *Map* | `stations.csv` | Coloque estereogramas e rosetas no mapa e arraste-os; clique nas estações da imagem de um mapa, como `map.png` |

O menu *Calculate* tem os cálculos entre planos e linhas, as rotações, a tensão em um plano, a deformação ao longo de uma linha, a conversão de coordenadas e a caixa de cisalhamento (*Shear box*), que deforma desenhos e imagens.

## Código

Salve isto como `meu_script.py` na pasta do projeto e execute:

```python
from pyfabric import Plane, Stereonet, intersection, mean_orientation, read_planes

print(intersection(Plane(120, 30), Plane(270, 60)))  # 187.4/12.5

foliation = read_planes("data/foliation.csv")
print(mean_orientation(foliation))

net = Stereonet()
net.contours(foliation)
net.poles(foliation, label="Foliação")
net.legend()
net.save("stereonet.png")
```

Falhas, com as direções de σ1 e σ3 e o fator de forma R:

```python
from pyfabric import Stereonet, read_faults, stress_ratio

faults = read_faults("data/faults.csv")
net = Stereonet()
axes = net.dihedra(faults)
print(axes)
print(stress_ratio(faults, axes.sigma1, axes.sigma3))
net.save("dihedra.png")
```

Os notebooks explicam cada assunto passo a passo:

| | Notebook |
|---|---|
| 1 | [Planos e linhas](examples/01_planes_and_lines.pt-BR.ipynb) |
| 2 | [Estereogramas](examples/02_stereonets.pt-BR.ipynb) |
| 3 | [Estatística, rosetas e contornos](examples/03_statistics.pt-BR.ipynb) |
| 4 | [Forma da trama, significância e agrupamentos](examples/04_clusters_and_fabric_shape.pt-BR.ipynb) |
| 5 | [Falhas e tensões](examples/05_faults.pt-BR.ipynb) |
| 6 | [Forma das dobras](examples/06_folds.pt-BR.ipynb) |
| 7 | [Strain a partir de objetos](examples/07_strain_from_objects.pt-BR.ipynb) |
| 8 | [Diagramas de Wellman, Flinn e Hsü e caixa de cisalhamento](examples/08_wellman_flinn_hsu_shear.pt-BR.ipynb) |
| 9 | [Método de Talbot e diagrama de Mohr de strain](examples/09_talbot_and_strain_mohr.pt-BR.ipynb) |
| 10 | [Mapa estrutural](examples/10_structural_map.pt-BR.ipynb) |
| 11 | [Medidas a partir de imagens](examples/11_pictures.pt-BR.ipynb) |
| 12 | [Uma dobra real, no Jura suíço](examples/12_real_fold.pt-BR.ipynb) |
| 13 | [Falhas reais, no Rifte Albertino](examples/13_real_faults.pt-BR.ipynb) |

## Seus dados

Os planos são escritos como direção de mergulho e mergulho (`120/30`), e as linhas, como sentido e caimento. A notação de quadrante, como `N30E/30SE`, também é aceita. As colunas de cada tipo de arquivo estão descritas em [`data/README.pt-BR.md`](data/README.pt-BR.md).

As bússolas medem a partir do norte magnético. Para corrigir os azimutes, digite a declinação magnética do lugar e do ano ao abrir o arquivo, ou use *Calculate > Magnetic declination*. E é somada, e W é subtraída. No código: `correct_declination(foliation, -21.5)` para 21,5° W.

As outras colunas do arquivo, como o afloramento e a litologia, são mantidas. Na janela, escolha uma delas em *Filter* para usar só alguns dos valores em todos os diagramas e resultados, ou *Separate* para criar um conjunto de dados para cada valor. Experimente com `outcrops.csv`. Ao salvar, o arquivo sempre leva todas as linhas.

Os arquivos GeoJSON e GeoPackage trazem o sistema de coordenadas, e o PyFabric o lê deles. Ao salvar, informe o datum se o PyFabric pedir. O GeoPackage mantém as coordenadas; o GeoJSON só aceita latitudes e longitudes em WGS 84, por isso as outras são convertidas. Só pontos são lidos, não linhas nem polígonos, e a altitude dos pontos não é mantida. No código: `read_stations("beds.gpkg", "planes")` e `write_stations("beds.gpkg", stations)`.

Shapefiles (`.shp`) podem ser abertos, mas não salvos, porque eles cortam os nomes das colunas em 10 letras. Mantenha os arquivos `.dbf` e `.prj` na mesma pasta: eles têm as medidas e o sistema de coordenadas.

## Pastas

| Pasta | Conteúdo |
|---|---|
| `pyfabric/` | Código; a janela fica em `pyfabric/gui/` |
| `examples/` | Notebooks, em inglês e português, e um script para clicar em uma imagem |
| `data/` | Dados sintéticos de exemplo e, em [`data/real/`](data/real/README.pt-BR.md), dados reais publicados, que têm as suas próprias condições de uso |
| `tests/` | Testes |
| `docs/` | Registros do projeto |

## Diferenças em relação ao Fabric8

Os resultados devem ser iguais aos do Fabric8, exceto por arredondamentos e por erros encontrados nele. Os registros estão em `docs/`:

- [Erros encontrados no Fabric8](docs/fabric8_errors.pt-BR.md) e suas soluções
- [Procedimentos alterados](docs/changed_procedures.pt-BR.md)
- [O que foi lido e migrado](docs/coverage.pt-BR.md)
- [Conferência com fontes independentes](docs/validation.pt-BR.md)
- [Testes para o Windows](docs/windows_checks.pt-BR.md)

## Citar, relatar erros e colaborar

Para citar o PyFabric, use o botão *Cite this repository* na página do GitHub e informe a versão que usou. Cite também o Fabric8, de onde vêm os métodos.

Encontrou um erro ou tem uma sugestão? Veja [como colaborar](CONTRIBUTING.pt-BR.md). Não é preciso saber programar.

## Crédito

O Fabric8 foi desenvolvido pelo Prof. Dr. Eckart Wallbrecher e outros. A família abriu o código em 2017, em sua homenagem, sob licença MIT. O PyFabric é um projeto independente e não tem relação com o Microsoft Fabric.

## Licença

[MIT](LICENSE), exceto os dados de `data/real/`, que têm [as suas próprias condições](data/real/README.pt-BR.md).
