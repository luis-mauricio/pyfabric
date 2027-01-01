[English](CHANGELOG.md)

# Mudanças

## Próxima versão

- O nome agora é escrito PyFabric. No código, continua `pyfabric`.
- Declinação magnética: correção de planos, linhas, direções, falhas e veios, ao abrir um arquivo ou em *Calculate > Magnetic declination*. No código, `correct_declination`.
- Janela: as outras colunas de um arquivo, como o afloramento e a litologia, são mostradas, podem ser corrigidas e são salvas. Os dados podem ser filtrados por elas ou separados em um conjunto para cada valor.
- Janela: um arquivo de projeto, `.pyfabric`, guarda todo o trabalho: dados, correções, filtros, opções de todas as abas, ajustes feitos à mão e o mapa. *File > Open recent* tem os últimos 10 arquivos.
- Janela: *File > Settings* tem um modo claro e um modo escuro. Por padrão, a janela acompanha o sistema.
- Correção na janela: uma parte da legenda podia ficar fora da figura, por exemplo com a janela maximizada.
- Strain a partir de elipses pela média das suas matrizes de forma (Shimamoto e Ikeda, 1976), ao lado do método Rf/φ do Fabric8, com margens de erro (95%) opcionais. Na janela, *Strain ratio from*, na aba *Strain*. No código, `matrix_strain`.
- Falhas: σ1 e σ3 por inversão linear (Michael, 1984), ao lado dos diedros retos do Fabric8, com margens de erro (95%) opcionais para σ1, σ3 e R. Na janela, *From the inversion*, na aba *Faults*. No código, `stress_inversion`.
- Falhas: diagrama dos eixos de encurtamento (P) e extensão (T), com os eixos médios (Marrett e Allmendinger, 1990). No código, `kinematic_axes`.
- Estereograma: margem de erro (95%) do eixo 1 de uma guirlanda, como o eixo de dobra. Na janela, *Error margin of axis 1*, abaixo de *Mean, axes and cones*. No código, `girdle_axis`.
- Exemplo com dados reais: 719 camadas de uma dobra no Jura suíço, em `data/real`, e o notebook 12.
- Exemplo com falhas reais: 23 falhas do Rifte Albertino, em Uganda, e o notebook 13, comparado com uma inversão de tensões publicada.
- Mapa: símbolos do padrão americano (FGDC) para camadas horizontais, verticais e invertidas, e para linhas horizontais e verticais. Na janela, *Symbols* e *Overturned beds*, na aba *Map*. O símbolo único do Fabric8 continua disponível. Cada conjunto de dados pode ser acamamento ou foliação, em *Selected planes* ou com `kind="foliation"`.
- Correção: as latitudes de um mapa largo ficavam umas sobre as outras.
- Conversão de coordenadas entre latitude e longitude, UTM e outros sistemas, com a precisão. Na janela, *Calculate > Convert coordinates*. No código, `convert_coordinates`. **Ela precisa de uma biblioteca nova, a pyproj:** rode de novo o comando de instalação.
- Arquivos GeoJSON e GeoPackage, de programas de SIG como o QGIS, podem ser abertos e salvos, com o seu sistema de coordenadas. Só pontos. No código, `read_stations` e `write_stations`.
- Shapefiles de pontos podem ser abertos, mas não salvos. No código, `read_stations`. **Eles precisam de uma biblioteca nova, a pyshp:** rode de novo o comando de instalação.
- Mapa: barra de escala e seta do norte verdadeiro, que acompanham o zoom. Em UTM, *Results* informa o ângulo entre o norte verdadeiro e o topo do mapa. Na janela, *Scale bar* e *North arrow*, na aba *Map*. No código, `scale_and_north` e `north_angle`.
- Corrigido: todas as abas, e as janelas de fotos, mantêm o zoom quando uma opção muda. O botão *Home* mostra de novo o gráfico inteiro. Cada diagrama tem o seu zoom.
- Corrigido: os símbolos da legenda do mapa ficam ao lado do texto.
- Corrigido: coordenadas muito próximas de 0°, como 0,000004°, eram recusadas.
- O método dos agrupamentos (Clodat) foi conferido com o exemplo publicado por Wallbrecher (1978).
- Janela: *File > Exit* fecha o programa, também no Mac.
- Janela: ao salvar, é sugerida a pasta do último arquivo salvo, mesmo depois de fechar o programa.
- Janela: *File > Open* começa na pasta do último arquivo. Se a janela do sistema para escolher arquivos parar de responder, o que aconteceu em um Mac, *File > Settings > Window for files* tem outra, *Of PyFabric*.
- Janela: as mensagens do rodapé estão em negrito e ficam por 20 segundos, alinhadas com os dados.
- Dobras com várias camadas: todos os limites de uma seção podem ser abertos de uma vez, de um arquivo com o nome de cada limite ou de vários arquivos. Na lista *Layer*, cada limite forma uma camada com o seguinte. *File > Save checked boundaries in one file* junta todos. No código, `read_boundaries` e `write_boundaries`.
- Dobras com várias camadas: as isógonas de todas as camadas de uma seção em um só desenho, e a espessura relativa delas com um gráfico para cada flanco. Na janela, *All the layers*, na lista *Layer*: é a opção escolhida ao abrir uma seção. No código, `DipIsogons.plot` tem novas opções: `color`, `label`, `dips` e `upright`.
- Isógonas: se pequenos erros dos pontos criarem mais de uma charneira, os limites são suavizados pelo mínimo que deixa uma só, até 1% do tamanho da dobra, e *Results* informa o valor. Na janela, *Error of the points* em *Automatic*. No código, `dip_isogons` com `tolerance=None`.
- Arquivos de pontos terminados em `.dat` podem ser abertos, e uma seção pode ter `x` e `z` em vez de `x` e `y`.
- Janela: pergunta antes de substituir um arquivo que também tem outros dados abertos.

## 0.9.0 (2026-12-29)

Primeira versão numerada. Tem os métodos do Fabric8 previstos no plano, no código e em uma janela:

- Orientações, estereogramas, rosetas, estatística, contornos de densidade e agrupamentos
- Falhas, dobras e strain
- Mapas estruturais e medidas clicadas em imagens
- Notebooks e documentação em inglês e português

**Limites conhecidos**

- Os resultados ainda não foram comparados com o programa original em execução no Windows. A [lista de testes](docs/windows_checks.pt-BR.md) está pronta.
- A janela só foi usada com um mouse de verdade em um Mac. No Windows e no Linux, ela só passou por testes automáticos.
- O método dos agrupamentos (Clodat) ainda não tem uma fonte independente para conferir.
