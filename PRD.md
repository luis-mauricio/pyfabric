# PRD: PyFabric

Documento que norteia a migração do Fabric8 para Python. Escrito em etapas: cada seção entra aqui depois de discutida e aprovada.

## 1. Objetivo

Criar um conjunto de código Python aberto e gratuito, distribuído pelo GitHub, para análise de dados de geologia estrutural, a partir dos métodos do Fabric8, do Prof. Dr. Eckart Wallbrecher.

**Público:** comunidade geológica em geral, incluindo estudantes, professores, pesquisadores e profissionais.

**Forma de uso:** o usuário baixa o projeto do GitHub e o executa com o Python instalado em seu computador. As bibliotecas necessárias são instaladas com `pip install -r requirements.txt`. O PyFabric não será um programa instalável nem será publicado no PyPI.

**Princípios**

1. Resultados corretos têm prioridade sobre reproduzir o Fabric8.
2. Todo método tem referência científica e testes.
3. O cálculo é independente da interface.
4. Os métodos e padrões são os do Fabric8. Antes de cada sprint, o código e a ajuda originais são consultados. Diferenças só entram para corrigir erros ou com aprovação explícita, e ficam registradas neste PRD. Desde a Sprint 11, outros métodos podem entrar ao lado dos atuais, com o Fabric8 como padrão.
5. Com os mesmos dados, os valores do PyFabric coincidem com os do Fabric8, exceto por arredondamento ou por erros do Fabric8 (listados em `docs/fabric8_errors.pt-BR.md`). Testes automáticos verificam isso.
6. O Fabric8 não é verdade absoluta: pode errar na teoria ou na programação. Cada método é conferido também com fontes independentes (publicações e outros programas, como o APSG). Se houver conflito, vale o conhecimento geológico, e a diferença é relatada.

**Método de trabalho em cada sprint**

1. Ler por inteiro as rotinas de cálculo do Fabric8 e os trechos das telas que as chamam.
2. Apresentar um resumo do que ele faz, com arquivo e linha, para aprovação.
3. Programar sem transcrever.
4. Comparar com o algoritmo original nos mesmos dados e explicar as diferenças.

**Registros atualizados em cada sprint** (nos dois idiomas)

- `docs/fabric8_errors`: os erros encontrados e a solução.
- `docs/changed_procedures`: cada procedimento alterado, o que mudou e por quê.
- `docs/windows_checks`: o que vale a pena testar no programa original, com dados e valores esperados.

Depois da Sprint 5, o código das Sprints 1 a 5 foi relido para completar esses registros. A revisão acrescentou os erros 40 e 41. Um teste verifica se todos os erros estão nas três listas.

**Idiomas**

- Código, nomes de funções e arquivos, mensagens de erro e commits: inglês.
- Documentação e notebooks: uma versão em inglês (en-US) e outra em português (pt-BR).
- Este PRD: português.

**Separadores numéricos**

- Decimais: ponto ou vírgula, com o mesmo resultado. Se o arquivo misturar os dois, os valores são lidos e um aviso indica as linhas a conferir.
- CSV com vírgula decimal: as colunas devem ser separadas por `;`. Linhas ambíguas, como `120,5,30,5`, geram erro.
- Milhares: não são aceitos em ângulos, que nunca passam de 400. Para coordenadas (Sprint 8), se houver ponto e vírgula, o último é o decimal; se o número for ambíguo, como `1.234`, o usuário deve informar o separador. O programa não adivinha.

**Fora do escopo inicial:** interface gráfica, que será desenvolvida após a validação dos cálculos (Sprint 10).

## 2. Sprints

| Sprint | Conteúdo | Situação |
|---|---|---|
| **0** | Preparação: estrutura das pastas, GitHub, testes e dados de exemplo | Concluída |
| **1** | Base: leitura de dados, planos e linhas, ângulos, interseções e rotações | Concluída |
| **2** | Estereograma: projeções, polos, círculos máximos e mínimos | Concluída |
| **2B** | Complementos do Fabric8: pitch, gon, platina universal, outras projeções e hemisfério superior | Concluída |
| **2C** | Recursos encontrados na leitura completa das telas: gravação, colunas, pares e círculos mínimos | Concluída |
| **3** | Estatística de orientação, roseta e contornos de densidade | Concluída |
| **4** | Autovalores: Woodcock, Vollmer, R%-G%, significância e Clodat | Concluída |
| **5** | Falhas: estrias, Hoeppener, diedros, fator de forma e Mohr | Concluída |
| **6** | Dobras: Fourier, T'α/α e isógonas | Concluída |
| **7A** | Strain a partir de objetos: Rf/φ, Fry e Panozzo | Concluída |
| **7B** | Strain: Wellman, Flinn/Hsü e cisalhamento simples | Concluída |
| **7C** | Strain: Talbot e Mohr de deformação | Concluída |
| **8A** | Mapa estrutural, com símbolos, estereogramas e imagem de fundo | Concluída |
| **8B** | Imagens: reconstrução de dados, roseta, cliques em mapas e fotos e imagem no fundo do estereograma | Concluída |
| **9** | Validação final, documentação e exemplos | Concluída |
| **10A** | Interface gráfica: dados, estereograma com clique, estatística, contornos e roseta | Concluída |
| **10B** | Interface gráfica: ângulos, interseções, rotações, agrupamentos e diagramas de autovalores | Concluída |
| **10C** | Interface gráfica: falhas e dobras | Concluída |
| **10D** | Interface gráfica: strain, mapa e imagens | Concluída |
| **11** | Sugestões aprovadas após a migração (seção 5) | Em andamento |

Cada sprint inclui os testes dos seus próprios métodos. A Sprint 9 é uma revisão geral, não o primeiro momento de validação.

As tarefas das Sprints 0 e 1 serão detalhadas antes do início do desenvolvimento. As das demais serão preliminares e revistas no início de cada sprint.

## 3. Detalhamento das sprints

### Sprint 0: Preparação

**Decisões**

- Desenvolvimento em Python 3.14; versão mínima aceita: 3.12. Testes automáticos nas duas.
- Uso sempre em um ambiente virtual (`.venv`), que não é enviado ao GitHub.
- Repositório privado no início. Público desde 27/12/2026, por decisão do usuário.
- Dados de exemplo sintéticos, gerados com resultado conhecido.

**Tarefas**

- [x] **0.1** Criar o ambiente virtual `.venv` com o Python 3.14 (já instalado via Homebrew)
- [x] **0.2** Criar a estrutura de pastas
- [x] **0.3** Criar o `requirements.txt` (NumPy, pandas, openpyxl, Matplotlib, Jupyter e pytest) e o `.gitignore`
- [x] **0.4** Criar o README e a licença MIT, com crédito ao Prof. Wallbrecher
- [x] **0.5** Criar o repositório privado no GitHub
- [x] **0.6** Configurar testes automáticos no GitHub, em Python 3.12 e 3.14
- [x] **0.7** Gerar os dados sintéticos de exemplo

**Estrutura de pastas**

```
pyfabric/
├── PRD.md, README.md, LICENSE, requirements.txt, .gitignore
├── pyfabric/     código: cálculos e gráficos, em arquivos separados
├── tests/        testes
├── examples/     notebooks de demonstração
└── data/         dados de exemplo
```

**Concluída quando:** alguém com acesso ao repositório baixar o projeto, criar a venv, instalar as bibliotecas e rodar um primeiro teste com sucesso.

### Sprint 1: Base

**Decisões**

- Notação padrão: sentido de mergulho/mergulho (`120/30`). A notação de direção (`N30E/30SE`) é aceita na entrada e convertida.
- Os ângulos não são arredondados durante o cálculo, só na apresentação.
- Os formatos de arquivo antigos do Fabric8 (`.LIN`, `.SLI` etc.) ficam de fora. Podem entrar depois, se houver demanda.

**Tarefas**

- [x] **1.1** Representar planos e linhas, com conversão para vetor e de volta
- [x] **1.2** Aceitar notações diferentes e convertê-las para o padrão
- [x] **1.3** Ler arquivos CSV e Excel
- [x] **1.4** Verificar os dados e indicar a linha de cada erro
- [x] **1.5** Calcular ângulos entre planos, entre linhas e entre plano e linha
- [x] **1.6** Calcular a interseção de dois planos e o plano que contém duas linhas
- [x] **1.7** Rotacionar dados em torno de um eixo
- [x] **1.8** Criar um notebook de exemplo

**Concluída quando:** todos os cálculos passarem em testes com resposta conhecida e o notebook rodar do início ao fim.

**Validação:** resultados comparados com o APSG 2.1.1 em 300 casos aleatórios por operação (ângulos, interseções, plano por duas linhas e rotações). Diferença máxima menor que 10⁻¹¹ grau.

### Sprint 2: Estereograma

**Decisões**

- Padrão: projeção igual-área (Schmidt), hemisfério inferior. A igual-ângulo (Wulff) é opcional.

**Tarefas**

- [x] **2.1** Implementar as projeções igual-área e igual-ângulo
- [x] **2.2** Desenhar a rede: círculo, norte e grade
- [x] **2.3** Plotar polos, linhas e círculos máximos
- [x] **2.4** Desenhar círculos mínimos (cones em torno de um eixo)
- [x] **2.5** Configurar cores, símbolos e legenda, e exportar em PNG, SVG e PDF
- [x] **2.6** Criar um notebook de exemplo

**Concluída quando:** as projeções passarem em testes com resposta conhecida, os gráficos forem exportados nos três formatos e o notebook rodar do início ao fim.

**Validação:** posições conhecidas e fórmulas das duas projeções; a igual-área conserva áreas e a igual-ângulo conserva círculos; pontos dos círculos máximos e mínimos mantêm o ângulo correto com o plano ou o eixo.

### Sprint 2B: Complementos do Fabric8

- [x] **2B.1** Calcular o pitch de uma linha em um plano, e a linha a partir do pitch
- [x] **2B.2** Acrescentar as projeções ortográfica e de Kavraiskii
- [x] **2B.3** Acrescentar o hemisfério superior
- [x] **2B.4** Desenhar a rede com o eixo N-S inclinado
- [x] **2B.5** Aceitar ângulos em 400 gon
- [x] **2B.6** Converter medidas de platina universal (Leitz e Zeiss)
- [x] **2B.7** Desligar a grade por padrão, como no Fabric8
- [x] **2B.8** Calcular o plano de simetria entre dois planos (percebido durante a sprint)
- [x] **2B.9** Escrever medidas como direção/mergulho/lado (percebido durante a sprint)
- [x] **2B.10** Corrigir a leitura de CSV com vírgula decimal e vírgula entre colunas, que era lido com valores errados

**Validação da platina universal:** a forma da conversão de eixos coincide com um exemplo publicado (Langway, 1958). O zero do azimute, o sinal da inclinação e a conversão de polos ainda precisam de uma leitura real para conferir.

### Sprint 2C: Leitura completa das telas

As telas das Sprints 1 e 2 (cálculos, rotação, plotagem, círculos máximos e mínimos, redes e Excel) foram lidas depois da Sprint 2B. Ficaram fora da leitura a aparência, as rotinas repetidas e a impressão. A leitura mostrou o que faltava:

- [x] **2C.1** Salvar medidas e resultados em CSV e Excel (`write_data`)
- [x] **2C.2** Ler linhas em direção, caimento e lado (`030/25S`) e tabelas com o lado em coluna separada
- [x] **2C.3** Escolher as colunas, o cabeçalho e o intervalo de linhas da tabela
- [x] **2C.4** Ler duas medidas por linha da tabela (`read_pairs`)
- [x] **2C.5** Juntar vários arquivos em um só conjunto
- [x] **2C.6** Desenhar vários círculos mínimos de uma vez, com preenchimento, e lê-los de arquivo
- [x] **2C.7** Escrever os graus em volta da rede e destacar o equador

**Decisões**

- Um arquivo existente só é substituído com `overwrite=True`.
- Os valores são salvos com até 6 casas decimais.
- Planilhas sem cabeçalho são aceitas só em Excel. Em CSV, sem os nomes das colunas não é possível perceber uma vírgula decimal ambígua.
- Clique no estereograma: Sprint 10. Imagem no fundo: Sprint 8B.
- Relatório em Word (RTF), impressão e calibração de plotter: fora.

### Sprint 3: Estatística, roseta e contornos

**Decisões**

- **Média:** critério correto de 90° (√2) para inverter vetores, repetido até estabilizar, sem depender da ordem dos dados.
- **Valores sem sentido estatístico:** aparecem como "não definido".
- **Contornos:** contagem por calota (padrão) ou produto escalar, em uma malha fina, em linhas, faixas ou gradiente. Só em igual-área e hemisfério inferior, como no Fabric8.
- **Níveis:** cinco, em escala logarítmica, de 1× até 80% do máximo da contagem nos pontos de 3° do Fabric8, para os dois métodos, ou definidos pelo usuário. Os níveis automáticos são múltiplos da distribuição uniforme. Os definidos pelo usuário, no método da calota, são a porcentagem de medidas dentro da calota, como no Fabric8.
- **Máximo dos contornos:** calculado nos mesmos pontos do Fabric8, para que os valores coincidam (regra 5). A malha fina serve só para o desenho.
- **Roseta:** raio proporcional à contagem. Um intervalo que não divide o círculo exatamente gera erro.
- **Erros do Fabric8:** não são reproduzidos. A lista completa, com as soluções, está em [`docs/fabric8_errors.pt-BR.md`](docs/fabric8_errors.pt-BR.md).

**Tarefas**

- [x] **3.0** Ler as telas e rotinas do Fabric8 e apresentar o resumo
- [x] **3.1** Calcular orientação média, concentração, cone de confiança e abertura esférica
- [x] **3.2** Calcular autovalores, eixos principais, cilindricidade e abertura circular
- [x] **3.3** Calcular estatística circular, com ou sem sentido e com ou sem comprimento
- [x] **3.4** Desenhar rosetas em blocos, estrela e intervalos flutuantes
- [x] **3.5** Desenhar contornos de densidade no estereograma
- [x] **3.6** Criar um notebook com a análise completa de um conjunto de dados
- [x] **3.7** Desenhar a rede de contagem
- [x] **3.8** Ler direções e comprimentos de arquivos (percebido durante a sprint)
- [x] **3.9** Relatar os erros do Fabric8 e as soluções

**Validação:** resultados comparados com os algoritmos originais transcritos (`tests/test_statistics_against_fabric8.py`). Fora dos erros relatados, coincidem na estatística e na roseta em blocos. Na contagem, a diferença é menor que 0,1% dos pontos. O produto escalar foi igualado depois, por decisão do usuário: mesma densidade média (pixels do desenho), mesmo máximo e mesmos níveis manuais (soma direta).

**Revisão de valores (regra 5):** todos os cálculos das Sprints 1 a 3 têm teste de comparação com o algoritmo original, incluindo gon e platina universal. A revisão encontrou o erro nº 21 do relatório.

**Fontes independentes (regra 6):** a comparação com outros programas e publicações está em [`docs/validation.pt-BR.md`](docs/validation.pt-BR.md).

### Sprint 4: Autovalores, significância e agrupamentos

**Decisões**

- **Diagramas:** Woodcock, Vollmer, R%-G% e significância, a partir das medidas ou de valores digitados.
- **Limites de significância:** calculados por simulação (`tests/significance_limits.py`), porque as curvas do Fabric8 estão na posição errada. O teste exige no mínimo 5 medidas.
- **Agrupamentos:** critérios do código do Clodat, com no mínimo 5 medidas e círculos de cone + abertura. O manual descreve critérios diferentes.
- **Distâncias entre medidas:** sem arredondar. O Fabric8 arredonda para três casas, o que muda alguns grupos (erro 27 do relatório).
- **Separação entre grupos:** é uma regra prática do Fabric8, não um teste estatístico formal. A documentação avisa.
- **Arquivos `.WOO` e `.RGD`:** fora, como os outros formatos antigos.

**Tarefas**

- [x] **4.0** Ler as telas e rotinas do Fabric8, comparar com outras fontes e apresentar o resumo
- [x] **4.1** Calcular os índices de Woodcock e de Vollmer
- [x] **4.2** Desenhar os diagramas de Woodcock, Vollmer e R%-G%
- [x] **4.3** Fazer o teste de significância e o seu diagrama
- [x] **4.4** Separar agrupamentos e desenhá-los no estereograma
- [x] **4.5** Acrescentar dados sintéticos com três famílias de juntas
- [x] **4.6** Criar um notebook de exemplo
- [x] **4.7** Relatar os erros do Fabric8 e as soluções (nº 22 a 28)

**Validação:** o Clodat foi transcrito em Python para os testes. Sem os erros relatados, ele e o PyFabric dão os mesmos grupos e reuniões em 400 conjuntos simulados (1.177 grupos), com diferenças só de arredondamento. Os índices coincidem com o APSG.

### Sprint 5: Falhas

**Decisões**

- **Sentido do movimento:** o sinal segue o Fabric8 (caimento negativo é falha normal). Também é aceita uma coluna `sense`, com `normal` ou `reverse`.
- **σ1 e σ3:** o Fabric8 pede que sejam marcados com o mouse. O PyFabric calcula o centro das áreas de maior e menor compressão, e o usuário pode informar outros eixos. É um acréscimo, aprovado.
- **Fator de forma:** os três métodos do Fabric8 (iteração, autovalores e direto), corrigidos.
- **Troca dos autovalores:** decidida pela direção dos eixos, porque a regra do Fabric8 falha em 15% dos conjuntos simulados (erro 32 do relatório).
- **Contornos dos diedros:** porcentagem real das falhas. A opção do Fabric8 com cossenos ao quadrado também existe (`smooth=True`).
- **Mohr de deformação:** está na mesma tela do Fabric8, mas fica para a Sprint 7.
- **Remover medidas com o mouse no Hoeppener:** Sprint 10. Por enquanto, o desvio de cada falha permite escolhê-las no código.

**Tarefas**

- [x] **5.0** Ler as telas e rotinas do Fabric8, comparar com outras fontes e apresentar o resumo
- [x] **5.1** Ler, corrigir e gravar falhas com estrias e sentido
- [x] **5.2** Desenhar estrias e o diagrama de Hoeppener, com as linhas teóricas
- [x] **5.3** Calcular e desenhar os diedros
- [x] **5.4** Calcular estrias teóricas e tensões nos planos
- [x] **5.5** Calcular o fator de forma pelos três métodos
- [x] **5.6** Desenhar o diagrama de Mohr em 2D e 3D
- [x] **5.7** Acrescentar falhas sintéticas e um notebook de exemplo
- [x] **5.8** Relatar os erros do Fabric8 e as soluções (nº 29 a 40)

**Validação:** as rotinas originais foram transcritas em Python para os testes. A correção da estria, os diedros e a estria teórica coincidem com o PyFabric, exceto por arredondamento e pelos erros relatados. Os diedros são idênticos aos do APSG, e os três métodos recuperam o R de falhas simuladas.

### Sprint 6: Dobras

**Decisões**

- **Espessura t'α:** o Fabric8 mede o comprimento da isógona nas imagens. O PyFabric usa a distância perpendicular à camada (erro 45 do relatório).
- **Isógonas:** no Fabric8, são desenhadas à mão. O PyFabric as calcula a partir de pontos dos dois limites da camada. É um acréscimo, aprovado.
- **Vergência:** positiva para a direita, como no rótulo do Fabric8; o cálculo dele usa o contrário (erro 47).
- **Cliques em imagens:** Sprint 8, com as outras ferramentas de imagem.

**Tarefas**

- [x] **6.0** Ler as telas e rotinas do Fabric8, comparar com outras fontes e apresentar o resumo
- [x] **6.1** Listar todas as rotinas do Fabric8 e a situação de cada uma ([`docs/coverage.pt-BR.md`](docs/coverage.pt-BR.md))
- [x] **6.2** Calcular os coeficientes de Fourier e desenhar o diagrama de Hudleston
- [x] **6.3** Desenhar o gráfico de espessura relativa (T'α/α)
- [x] **6.4** Calcular isógonas e espessuras a partir do perfil da camada
- [x] **6.5** Acrescentar dados sintéticos e um notebook de exemplo
- [x] **6.6** Relatar os erros do Fabric8 e as soluções (nº 42 a 48)

**Lista de cobertura:** ao preparar a lista, foram lidas as rotinas das Sprints 1 a 5 que ainda não tinham sido lidas por inteiro. Isso revelou os erros 42 a 44, que não afetam o PyFabric.

**Validação:** os coeficientes coincidem com os da rotina original, transcrita em Python, e com a solução exata. As espessuras foram conferidas em dobras ideais, paralela e similar.

### Sprint 7A: Strain a partir de objetos

**Decisões**

- **Fry:** a elipse calculada do Fabric8 não foi incluída, porque mede o formato da imagem, e não a deformação (erro 53). O usuário informa a razão, o ângulo e o tamanho da elipse.
- **Ângulos:** nos três métodos, a partir da horizontal, no sentido anti-horário, de −90° a 90°.
- **Cliques em imagens:** Sprint 8. Por enquanto, os dados vêm de tabelas.

**Tarefas**

- [x] **7A.0** Ler as telas, as rotinas e os manuais do Fabric8, comparar com outras fontes e apresentar o resumo
- [x] **7A.1** Rf/φ: médias, teste de simetria, razão de deformação pelo menor χ² e gráficos
- [x] **7A.2** Diagrama de Fry, normal e normalizado, com a elipse informada pelo usuário
- [x] **7A.3** Método de projeção de Panozzo, com centros e raios dos contornos
- [x] **7A.4** Leitura de tabelas, dados sintéticos e notebook de exemplo
- [x] **7A.5** Relatar os erros do Fabric8 e as soluções (nº 49 a 58)

**Validação:** as três análises recuperam deformações conhecidas em dados simulados. O método de projeção coincide com a rotina original, transcrita em Python. No Rf/φ, a tabela de limites de simetria foi conferida por simulação.

**Conferido em Lisle (1985):** a tabela de limites de simetria é igual. O teste do Fabric8 difere do livro em dois pontos, corrigidos no PyFabric (erros 90 e 91).

### Sprint 7B: Wellman, Flinn/Hsü e caixa de cisalhamento

**Decisões**

- **Wellman:** o usuário informa as direções das duas linhas de cada fóssil, e o PyFabric calcula os pontos. A elipse é informada pelo usuário, como no Fry.
- **Hsü:** os pontos seguem a grade do Fabric8, com espaçamento uniforme de ν.
- **Caixa de cisalhamento:** aplicada a pontos e a imagens, sem mudar a área.
- **Cliques em imagens:** Sprint 8.

**Tarefas**

- [x] **7B.0** Ler as telas, as rotinas e os manuais do Fabric8, comparar com outras fontes e apresentar o resumo
- [x] **7B.1** Diagrama de Wellman
- [x] **7B.2** Diagramas de Flinn (linear e logarítmico) e de Hsü
- [x] **7B.3** Cisalhamento simples, uniforme ou crescente, e achatamento
- [x] **7B.4** Leitura de tabelas, dados sintéticos e notebook de exemplo
- [x] **7B.5** Relatar os erros do Fabric8 e as soluções (nº 59 a 66)

**Validação:** os pontos de Wellman ficam na elipse de deformação conhecida. Os alongamentos coincidem com os de uma imagem do manual do Fabric8. Os erros 59 e 60 aparecem em imagens do programa original, nos manuais.

**Imagens dos manuais:** depois da Sprint 7B, foram examinadas as imagens dos manuais `.doc` da pasta principal. As 276 imagens próprias dos manuais da pasta `Kopie`, de uma versão mais antiga, só foram examinadas antes da Sprint 8A.

- **Erros confirmados até a Sprint 7B:** 13, 17, 19, 22, 27, 35, 42, 45 e 57, além do 59 e do 60.
- **Erro 51:** só existe na versão mais nova do código. A tela do manual e uma cópia antiga do código estão certas.
- **Regra 5:** os valores do PyFabric coincidem com os das telas na estatística, na rotação, nas interseções, em Fourier, em Mohr e em Rf/φ (`tests/test_manual_pictures.py`).
- **Próximas sprints:** consultar as imagens dos manuais já na leitura.

### Sprint 7C: Talbot e Mohr de deformação

**Decisões**

- **Talbot:** o usuário informa qual grupo de veios está no meio e as pontas do cone, como linhas ou ângulos. O volume é considerado constante, como no Fabric8.
- **Avisos que o Fabric8 não tem:** número de veios do lado errado do cone e ângulos impossíveis com volume constante.
- **Cliques na rede:** Sprint 8.

**Tarefas**

- [x] **7C.0** Ler as telas, as rotinas, a ajuda e os manuais do Fabric8, comparar com outras fontes e apresentar o resumo
- [x] **7C.1** Talbot: eixos X, Y e Z, cone e razões, com o resultado no diagrama de Flinn
- [x] **7C.2** Diagrama de Mohr para deformação
- [x] **7C.3** Leitura de tabelas, dados sintéticos e notebook de exemplo
- [x] **7C.4** Relatar os erros do Fabric8 e as soluções (nº 67 a 74)

**Validação:** o método de Talbot recupera deformações conhecidas e coincide com a tela de uma versão mais antiga do Fabric8. A versão atual dá razões erradas (erros 67 e 68). Os erros 67, 70 e 71 aparecem em imagens do programa original.

**Conferido em Talbot (1970):** as fórmulas dão as mesmas razões. O artigo usa principalmente polos de veios; o Fabric8 e o PyFabric usam linhas, e a documentação avisa.

### Sprint 8A: Mapa estrutural

**Decisões**

- **Proporção:** com latitude e longitude, o mapa é corrigido pelo cosseno da latitude média. As coordenadas não mudam.
- **Seta da lineação:** o início fica na estação. A opção `station="tip"` põe a ponta na estação, como no Fabric8. O padrão americano (FGDC, seção 9), lido em 29/12/2026, também põe o início na estação.
- **Coordenadas:** graus decimais, graus e minutos, graus, minutos e segundos, ou metros (UTM, Gauss-Krüger e outros). O Fabric8 não converte entre sistemas; no PyFabric, a conversão entrou na etapa 11F. Um número ambíguo, como `345.120` em metros, exige a opção `decimal`.
- **Letra O:** não é aceita em longitudes, porque significa oeste em português e leste em alemão.
- **Cliques na imagem de um mapa:** Sprint 8B, com os outros cliques.

**Tarefas**

- [x] **8A.0** Ler as telas, as rotinas e os manuais do Fabric8, comparar com outras fontes e apresentar o resumo
- [x] **8A.1** Leitura de coordenadas
- [x] **8A.2** Mapa com planos, linhas, números, estereogramas e imagem de fundo
- [x] **8A.3** Dados sintéticos e notebook de exemplo
- [x] **8A.4** Relatar os erros do Fabric8 e as soluções (nº 75 a 87)
- [x] **8A.5** Comparar o PyFabric com as telas dos manuais da pasta `Kopie`

**Arquivo esquecido:** `Unit81.Pas`, que desenha o mapa, não estava na lista de cobertura, porque a busca ignorou a extensão com maiúscula. Foi lido e incluído. A comparação da lista com a pasta, sem distinguir maiúsculas, mostrou só mais um, `TARGA.PAS`, uma biblioteca para abrir imagens.

**Validação:** os símbolos têm a mesma forma dos do Fabric8, e duas estações alinhadas em 045 no terreno aparecem em 045 no mapa. Os valores das telas da pasta `Kopie` coincidem com os do PyFabric na estatística, na rotação, nas interseções e nas estrias teóricas.

### Sprint 8B: Imagens

**Decisões**

- **Cálculo separado dos cliques:** as funções recebem pontos em pixels. Por isso, funcionam em notebooks e com pontos medidos em outro programa.
- **Janela de cliques:** uma só para todos os métodos, com a Matplotlib. Funciona em scripts, mas não em notebooks. Há um exemplo em `examples/click_on_a_picture.py`.
- **Elipse nos diagramas de Fry e de Wellman:** definida com cliques nas pontas dos eixos. Arrastar os eixos, como no Fabric8, fica para a interface gráfica (Sprint 10).

**Tarefas**

- [x] **8B.0** Ler as telas, as rotinas e os manuais do Fabric8 e apresentar o resumo
- [x] **8B.1** Reconstrução de linhas e planos a partir da imagem de um estereograma
- [x] **8B.2** Roseta, mapa e fotos, com imagens inclinadas ou espelhadas
- [x] **8B.3** Janela de cliques
- [x] **8B.4** Imagem no fundo do estereograma
- [x] **8B.5** Imagem sintética, script e notebook de exemplo
- [x] **8B.6** Corrigir os erros 57, 81, 82, 83, 86 e 87

**Validação:** 52 medidas mostradas em 5 telas dos manuais do Fabric8 coincidem com as do PyFabric, com diferenças de até 1,0° (graus inteiros da lista e precisão da medida na imagem).

**Pendente:** testar a janela de cliques em Windows e Linux.

### Sprint 9: Validação final, documentação e exemplos

**Decisões**

- **Máximo de densidade:** quando vários pontos têm o mesmo máximo, a posição é o centro da maior área formada por eles. O Fabric8 informa o último ponto. O valor do máximo não muda.
- **Versões mínimas das bibliotecas:** NumPy 2.3.5, pandas 2.2.3 e Matplotlib 3.9.2. Com versões mais antigas do NumPy, os diedros mostravam um aviso falso no Mac.

**Tarefas**

- [x] **9.1** Conferir a instalação do zero, os links, a igualdade entre os idiomas e o comportamento com dados problemáticos
- [x] **9.2** Procurar contas simples nas rotinas do Fabric8 marcadas como "sem cálculo" (erros 88 e 89)
- [x] **9.3** Corrigir a posição do máximo de densidade
- [x] **9.4** Testar também com as versões mínimas das bibliotecas, no GitHub
- [x] **9.5** Completar os notebooks 1, 2, 3 e 5

**Pendente**

- Confirmar os erros no Fabric8 original, no Windows.
- ~~Conferir o método de agrupamentos (Clodat) em Wallbrecher (1978)~~: feito em 29/12/2026, na etapa 11C.

**Fontes conferidas:** Lisle (1985) e Talbot (1970) foram lidos. O livro de Wallbrecher (1986) não está disponível; as fórmulas de R% e da abertura esférica foram conferidas em Wang et al. (2002). A abertura circular continua só com a ajuda do Fabric8.

**Decisão:** não é necessário testar com dados reais. O formato dos dados é simples, e os dados sintéticos têm resultado conhecido.

### Sprint 10: Interface gráfica

**Como é no Fabric8:** um menu com 32 opções em 7 grupos. Cada opção abre as suas próprias telas: tipo de dado, arquivo ou digitação e, por fim, o gráfico.

**Decisões**

- **Uma só janela:** dados à esquerda, gráfico no centro, opções e resultados à direita.
- **Ferramenta:** PySide6 (licença LGPL), em um arquivo separado, `requirements-gui.txt`. Quem usa só o código ou os notebooks não precisa instalar.
- **Cálculos:** a janela só chama as funções já testadas. Os desenhos e os dados ficam em arquivos que não dependem dela.
- **Idioma:** inglês. Todos os textos passam por `gui/texts.py`, para uma tradução futura.
- **Dados:** toda correção pode ser desfeita. O arquivo original não é substituído sem aviso.
- **Falhas retiradas com o mouse (10C):** ficam desmarcadas, sem ser apagadas.
- **Elipses de strain (10D):** em Fry e Wellman, o usuário arrasta as pontas dos eixos ou digita R, φ e o tamanho. A elipse começa como um círculo, que não é um resultado. Os cruzamentos de Wellman são calculados.
- **Mapa (10D):** cortar o mapa só esconde as estações de fora, sem apagar. Os diagramas no mapa são desenhados a partir dos dados.
- **Cliques em imagens (10D):** antes de cada entrega, simular erros de 1 a 3 pixels e medir o efeito no resultado.
- **Ponteiro e lupa (10D):** nas janelas de cliques em imagens, ponteiro em cruz, lupa de 4 vezes e marcas vazadas. Arrastar um ponto já clicado fica como possibilidade.
- **De fora:** a elipse de Fry calculada pelo Fabric8 (erro 53: ela mede a forma da foto).
- **De fora:** escrever textos no gráfico. A figura pode ser salva em SVG e editada em outro programa.
- **Avaliação:** ao fim de cada etapa, o usuário testa a janela antes da próxima.

**Tarefas**

- [x] **10A.0** Ler as telas do Fabric8 e apresentar a proposta
- [x] **10A.1** Abrir CSV e Excel, com escolha das colunas
- [x] **10A.2** Tabela com correção, inclusão, remoção e desfazer
- [x] **10A.3** Estereograma com clique, contornos e estatística
- [x] **10A.4** Roseta e estatística circular
- [x] **10A.5** Salvar dados e figuras
- [x] **10B.1** Menu *Calculate*: ângulos, interseções, plano por duas linhas, plano de simetria e pitch, com valores digitados, ponto clicado ou conjuntos de dados
- [x] **10B.2** Rotação de um conjunto; os dados originais são mantidos
- [x] **10B.3** Agrupamentos no estereograma; cada grupo pode virar um conjunto de dados
- [x] **10B.4** Aba *Fabric shape*: Woodcock, Vollmer, R%-G% e significância
- [x] **10C.0** Ler as telas de falhas e dobras do Fabric8 e apresentar a proposta
- [x] **10C.1** Falhas. Aba *Faults*: estrias, Hoeppener, diedros, R e Mohr; σ1 e σ3 pelos diedros, digitados ou clicados; R por três métodos ou digitado; falhas desmarcadas por clique, sem apagar; desvio de cada falha; salvar as marcadas e as desmarcadas. Menu *Calculate*: estria teórica e tensão em um plano
- [x] **10C.2** Dobras. Aba *Folds*: Fourier, isógonas e espessura, com pontos digitados, de arquivo ou clicados em uma foto
- [x] **10D.0** Ler as telas de strain, mapa e imagens do Fabric8 e apresentar a proposta
- [x] **10D.1** Strain em 2D. Aba *Strain*: Rf/φ, Fry normal e normalizado, projeção e Wellman, com dados de arquivo, digitados ou clicados em uma foto; elipse arrastável.
- [x] **10D.2** Strain em 3D e simulação: Flinn, Hsü, Mohr de strain, Talbot com o cone marcado no estereograma e caixa de cisalhamento.
- [x] **10D.3** Aba *Map*: planos, linhas ou números das estações, imagem de fundo, estereogramas e rosetas no mapa, estações clicadas em um mapa.
- [x] **10D.4** Outras imagens: roseta de lineamentos clicados em imagem de satélite e leitura de um estereograma publicado

**Pendente:** testar a janela em Windows e Linux com o mouse de verdade.

## 4. Comparação com o Fabric8: Sprints 0 a 2

Revisão feita após a Sprint 2, pela regra 4.

**Confere com o Fabric8**

- Notação sentido de mergulho/mergulho; também direção, mergulho e lado do mergulho (bússola Brunton).
- Ângulos entre planos e entre linhas, interseção de planos e plano por duas linhas.
- Rotação: mesmo sentido (horário, olhando no sentido do caimento).
- Projeções igual-área e igual-ângulo: mesmas fórmulas.
- Círculos mínimos: mesmo ângulo, medido do eixo à superfície do cone.
- Plano de simetria e conversão entre azimute e direção (Sprint 2B).
- Leitura de Excel e número de medidas no gráfico.

**Comparação numérica com os algoritmos originais** (`tests/test_against_fabric8.py`)

As rotinas de `Kalkulat.pas` e `Unit4.pas` foram transcritas em Python só para os testes. O programa original não foi executado.

| Cálculo | Diferença máxima | Causa |
|---|---|---|
| Interseção, plano e normal por duas linhas | 0,7° | O Fabric8 arredonda para graus inteiros |
| Ângulos e pitch | 1° | Arredondamento |
| Rotação e linha a partir do pitch | 0,7°; até 2,6° em linhas com caimento acima de 87° | O Fabric8 trata essas linhas como verticais (erro 41) |
| Plano de simetria | **90° em parte dos casos** | Constante `1.14148` no lugar de √2 |

| Projeções, círculos máximos e mínimos e rede inclinada | Nenhuma (arredondamento numérico) | |
| Direção e lado N/S para sentido de mergulho ou caimento | Nenhuma na digitação e no Excel | O Fabric8 erra ao converter arquivos (abaixo) |

**Erros do Fabric8 que o PyFabric não reproduz** (lista completa em [`docs/fabric8_errors.pt-BR.md`](docs/fabric8_errors.pt-BR.md))

- Ao abrir arquivos, mergulho 90 vira 89, 0 vira 1 e sentido 0 vira 1, sem aviso (`Dateien.pas:239`). Em arquivos de pares, a primeira medida acima de 87 vira 85 (`Dateien.pas:138`).
- Ao converter um arquivo com direção acima de 180, o plano mergulha para o lado oposto (`Unit5.pas:664`).
- Um plano que mergulha exatamente para leste, convertido para direção e de volta, passa a mergulhar para oeste (`Unit5.pas:638`).
- Um clique na borda da projeção igual-área mostra caimento 90, e não 0 (`Unit12.pas:3039`).

**Correção do plano de simetria:** no Fabric8, quando os polos (para baixo) formam de 90° a 110,4°, o resultado bissecta o ângulo obtuso, e não o agudo. Exemplo: para `090/50` e `270/50`, a rotina dá um plano horizontal; o PyFabric dá um vertical. Com √2, os dois coincidem.

**Acrescentado, não existe no Fabric8**

| Item | Situação |
|---|---|
| Leitura de CSV | Aprovado (tarefa 1.3) |
| Ângulos com decimais e sem arredondamento (o Fabric8 só aceita ângulos inteiros) | Aprovado (Sprint 1) |
| Lista de erros com o número da linha | Aprovado (tarefa 1.4) |
| Exportação em SVG e PDF | Aprovado (tarefa 2.5) |
| Ângulo entre plano e linha | Aprovado (tarefa 1.5), sem aviso de que era acréscimo |
| Grade desenhada atrás dos dados, ligada por padrão | Desligada na Sprint 2B; continua como opção |

**Existe no Fabric8 e falta no PyFabric**

| Item | Situação |
|---|---|
| Pitch de uma linha em um plano, e linha a partir do pitch | Incluído na Sprint 2B |
| Projeções ortográfica e de Kavraiskii | Incluído na Sprint 2B |
| Hemisfério superior | Incluído na Sprint 2B |
| Rede com o eixo N-S inclinado | Incluído na Sprint 2B |
| Ângulos em 400 gon | Incluído na Sprint 2B |
| Medidas de platina universal | Incluído na Sprint 2B |
| Gravação de dados e resultados | Incluído na Sprint 2C |
| Escolha de colunas e linhas, pares e vários arquivos | Incluído na Sprint 2C |
| Vários círculos mínimos com preenchimento, graus em volta da rede e equador | Incluído na Sprint 2C |
| Clique no estereograma | Incluído na Sprint 10A |
| Imagem no fundo do estereograma | Incluído na Sprint 8B |
| Relatório em RTF, impressão e calibração de plotter | Fora, aprovado |
| Exportação em DXF e HPGL | Fora, aprovado |
| Arquivos `.LIN`, `.PLA`, `.SLI` etc. | Fora, aprovado (Sprint 1) |

## 5. Após a migração

- [x] **Análise final:** ao terminar a migração, analisar o projeto inteiro e sugerir novas funcionalidades e melhorias que não existem no Fabric8. O usuário aprovou as 24 sugestões abaixo.

- [ ] **Comparação com o programa original:** executar o `Fabric8.exe` (Windows, ou Wine no Mac) com os arquivos de exemplo e comparar os resultados. Seguir a lista de [`docs/windows_checks.pt-BR.md`](docs/windows_checks.pt-BR.md). Será feito no final do projeto, por decisão do usuário.

### Sprint 11: Sugestões aprovadas

**Decisões**

- **Métodos que não são do Fabric8** podem entrar, ao lado dos atuais e sem substituí-los. O padrão continua a ser o do Fabric8.
- **Fontes:** antes de programar um método novo, a publicação é lida, e o usuário recebe uma proposta.
- **Versões:** a 0.9 sai no fim da 11A. A 1.0 espera a comparação com o Fabric8 no Windows.
- **DOI no Zenodo:** não será criado.
- **Nome:** o programa se chama PyFabric nos textos, na janela e na citação. No código, no ambiente do conda e no endereço do GitHub, continua `pyfabric`.
- **De fora:** estabilidade de taludes, leitura automática de fotos por inteligência artificial, formatos antigos, DXF, HPGL e impressão.
- **Rotina que gira a imagem de uma rede vazia** (`Unit37.pas:2152`): de fora. Ela não usa dados, e os dados podem ser girados com `rotate`.

| Etapa | Sugestões | Situação |
|---|---|---|
| **11A** | 1. Corrigir textos desatualizados; 2. Testes automáticos em Windows e macOS; 3. Versão, citação e orientações para colaborar | Concluída |
| **11B** | 5. Salvar e reabrir o trabalho; 6. Manter as outras colunas e filtrar por elas; 7. Declinação magnética | Concluída |
| **11C** | 8. Inversão de tensões e eixos P e T; 9. Margens de erro; 10. Rf/φ pelo método das matrizes | Concluída |
| **11D** | 4. Exemplos com dados reais publicados | Concluída |
| **11E** | 11. Símbolos de camadas horizontais, verticais e invertidas | Concluída |
| **11F** | 12. Troca de dados com SIG | Concluída |
| **11G** | 25. Dobras com várias camadas (sugestão de um usuário) | A fazer |
| **Depois, prioridade B** | 13. Elipses de Fry e Wellman ajustadas pelo programa; 14. Contornos de Kamb; 15. Levar para a janela o que só existe no código (círculos mínimos, platina universal, imagem no fundo do estereograma, grade inclinada e notação dos resultados, como N30E/30SE), e incluir a declinação magnética no notebook 1; 16. Relatório com todos os resultados; 17. Janela em português; 18. Dobras cônicas | A fazer |
| **Depois, prioridade C** | 19. Estatística própria para eixos; 20. Tendência ao deslizamento de falhas; 21. Programa que abre sem instalar o Python; 22. Testemunhos de sondagem orientados; 23. Elipsoide 3D a partir de várias seções; 24. Menos memória com muitos dados | A fazer |

#### Etapa 11B: Salvar, colunas e declinação

**Decisões**

- **Declinação:** digitada pelo usuário, com E ou W; E soma e W subtrai. O valor é o total de cada conjunto de dados, então aplicar de novo o mesmo valor não muda nada. O arquivo salvo leva a coluna `declination_applied`, para não corrigir duas vezes. Vale para planos, linhas, direções, falhas e veios.
- **Outras colunas:** aparecem na tabela, podem ser corrigidas e são salvas. Filtro por valores de uma coluna, e separação em um conjunto para cada valor. Vale para planos, linhas, direções, falhas, veios e elipses. O arquivo salvo leva sempre todas as linhas, também as que o filtro deixou de fora.
- **Projeto:** um arquivo `.pyfabric` com dados, correções, colunas, filtros, declinação, aparência, opções de todas as abas, ajustes feitos à mão e o mapa com a imagem. Não guarda o histórico do desfazer, o zoom, as fotos das janelas de cliques nem os valores digitados no menu *Calculate*. O menu *File* terá também os 10 últimos arquivos.
- **De fora:** calcular a declinação pelo lugar e pela data, e filtros por intervalo de valores.

**Tarefas**

- [x] **11B.1** Declinação magnética
- [x] **11B.2** Outras colunas e filtro
- [x] **11B.3** Projeto e arquivos recentes
- [x] **11B.4** Configurações (*File > Settings*): modo claro, modo escuro ou o do sistema, que é o padrão. Pedido do usuário em 29/12/2026

#### Etapa 11C: Inversão de tensões, margens de erro e matrizes

**Decisões**

- **Rf/φ pelas matrizes:** média das matrizes de forma das elipses (Shimamoto e Ikeda, 1976), ao lado do menor χ², que continua a ser o padrão.
- **Inversão de tensões:** σ1 e σ3 pela inversão linear de Michael (1984), e R pela iteração que já existe, com esses eixos. Nas simulações, essa combinação errou menos que a inversão sozinha ou os diedros. Exige pelo menos 5 falhas. O padrão continua a ser o dos diedros.
- **R nas falhas de Angelier (1990):** pela iteração do Fabric8, que foi mantida, R dá 0,15 em AVB e 0,13 em TYM. O 0,30 de AVB citado na proposta usava outro critério de ajuste.
- **Eixos P e T:** chamados *shortening* e *extension*, com P e T entre parênteses, como recomendam Marrett e Allmendinger (1990). Cada um a 45° do plano da falha; o resultado médio é a soma dos tensores, com o mesmo peso para todas as falhas. Mostram deformação, não tensão.
- **Margens de erro:** 95%, por sorteio das medidas com repetição, 2.000 vezes (Michael, 1987). Desligadas por padrão. Os mesmos dados dão sempre a mesma margem. Com menos de 15 medidas, um aviso.
- **Margem do eixo de dobra:** só para guirlandas (cilindricidade de 50% ou mais), com pelo menos 5 medidas.
- **Clodat:** o artigo de 1978 confirma o método. O Fabric8 também rejeita grupos com cone maior que a abertura, regra que não foi encontrada no artigo; com 99% de confiança, isso exige na prática 8 medidas por grupo. A regra do Fabric8 foi mantida.
- **Sem margem de erro:** diedros retos e Rf/φ pelo menor χ², que não foram testados. O R só pela inversão não será usado: nas simulações, a margem continha o valor verdadeiro em 59% a 84% dos casos.

**Tarefas**

- [x] **11C.1** Rf/φ pelas matrizes, com margens de erro
- [x] **11C.2** Inversão de tensões, eixos P e T e margens de σ1, σ3 e R
- [x] **11C.3** Margem de erro do eixo de dobra
- [x] **11C.4** Teste do Clodat com a tabela 2 de Wallbrecher (1978)

#### Etapa 11D: Exemplos com dados reais

**Decisões**

- **Dados sintéticos:** continuam. Os reais ficam em `data/real`, com a fonte, as condições de uso e o que foi mudado. A licença MIT não se aplica a eles.
- **Dobra:** 719 camadas perto do Weissenstein, no Jura suíço, do GeoCover (© swisstopo). Os termos do swisstopo permitem processar e distribuir, com a citação da fonte. Não foi encontrado um eixo publicado; a comparação é com a direção dos empurrões do mesmo mapa.
- **Falhas:** 23 falhas com estrias do Rifte Albertino, em Uganda (Kolawole e outros, 2025, Zenodo 15079001, CC BY 4.0). Comparar com Kwagalakwe e outros (2025), que inverteram parte delas com o Win-Tensor. O artigo usou 11 falhas e não as lista: foram identificadas pela figura 1e. σ1 fica a 5° do publicado, σ3 a 3°, e R é 0,44 (publicado: 0,48 ± 0,13).
- **Strain:** sem exemplo real. Não foram encontrados dados abertos de Rf/φ.
- **Tabelas de Angelier (1990) e de Wallbrecher (1978):** ficam só nos testes, com a citação. Não foi encontrada uma licença de reuso nos dois artigos.

**Tarefas**

- [x] **11D.1** Dobra do Weissenstein: dados, fonte e notebook 12
- [x] **11D.2** Falhas do Rifte Albertino: dados, fonte e notebook 13

#### Etapa 11E: Símbolos do mapa

**Decisões**

- **Fonte:** padrão americano FGDC-STD-013-2006, seções 6 (acamamento), 8 (foliação) e 9 (lineação).
- **Símbolo inicial:** o do padrão americano. O símbolo único do Fabric8 continua em uma opção. Nenhum valor calculado muda.
- **Horizontal e vertical:** quando o ângulo se arredonda para 0 ou 90. Sem o número.
- **Camadas invertidas:** na janela, por uma coluna dos dados e um valor dela. O programa os escolhe se o valor for `overturned`, `inverted`, `invertida`, `invertido` ou `überkippt`. No código, `overturned` em `planes`. Uma camada horizontal ou vertical mantém o seu próprio símbolo.
- **Acamamento ou foliação:** escolhido em cada conjunto de dados e guardado no projeto. O inicial é acamamento. A foliação não tem camadas invertidas.
- **De fora:** camadas invertidas em mais de 180°, a bolinha de topo conhecido, clivagem, bandamento ígneo e os outros tipos do padrão.

**Tarefas**

- [x] **11E.1** Símbolos horizontais, verticais e invertidos, no código e na janela
- [x] **11E.2** Escolher acamamento (traço) ou foliação (triângulo) para cada conjunto de dados

#### Etapa 11F: Troca de dados com SIG

**Decisões**

- **Biblioteca nova:** pyproj (mínimo 3.7.0), que usa o mesmo motor de cálculo do QGIS, o PROJ. Quem já instalou o PyFabric precisa rodar de novo o comando de instalação.
- **Conversão:** o datum de origem é sempre informado pelo usuário, porque os arquivos não o trazem. O resultado é um conjunto novo, com a precisão. Os azimutes não mudam.
- **Sem conversão confiável:** o programa recusa e não tenta adivinhar. Exemplo: Córrego Alegre 1961 sem a grade do IBGE.
- **SAD 69:** parâmetros do IBGE (R.PR 01/2005), conferidos na revista Ponto de Referência, do IBGE. A resolução em si não abriu. Os de Córrego Alegre 1970-72 são os do registro EPSG e não foram conferidos em um documento do IBGE.
- **GeoJSON e GeoPackage:** abrir e salvar. **Shapefile:** só abrir, porque ele corta os nomes das colunas em 10 letras. Só pontos.
- **Bibliotecas:** GeoPackage com o que o Python já tem, e shapefile com a pyshp. A pyogrio (GDAL) só para conferir os arquivos durante o desenvolvimento.
- **GeoJSON:** é sempre salvo em WGS 84, como manda a norma (RFC 7946), com conversão se for preciso. **GeoPackage:** mantém o sistema. Se o datum não for conhecido, a janela pergunta.
- **Recusas:** não substituir um GeoPackage que tenha outras camadas ou que esteja aberto em outro programa; não ler nem salvar sistemas sem código EPSG. A altitude dos pontos não é lida.
- **Nomes:** os códigos EPSG dos fusos UTM conhecidos aparecem com o nome, como `SIRGAS 2000 / UTM 23S` para `EPSG:31983`.
- **Shapefile:** precisa do `.dbf`. Sem o `.prj`, é lido como latitude e longitude se as coordenadas couberem em 90° e 180°; senão, o sistema é informado pelo usuário. Os nomes cortados, como `dip_direct`, são reconhecidos. `declination_applied` cortado não é reconhecido.
- **Norte no mapa:** a seta mostrará o norte verdadeiro. Em UTM, ele difere do norte do mapa, e *Results* informará a diferença. Os símbolos não são girados.
- **Escala e seta:** no canto com menos estações, e acompanham o zoom. Ligadas por padrão na janela. Sem fuso UTM ou código EPSG, a seta aponta para o topo com o nome `Grid N`.
- **De fora:** salvar shapefile, linhas e polígonos, e símbolos prontos para o QGIS.

**Tarefas**

- [x] **11F.1** Converter coordenadas, no código e na janela
- [x] **11F.2** Abrir e salvar GeoJSON e GeoPackage
- [x] **11F.3** Abrir shapefile
- [x] **11F.4** Escala e norte no mapa

#### Etapa 11G: Dobras com várias camadas

Sugestão de um usuário que testou as isógonas. O objetivo é repetir comparações como a de Nabavi e Fossen (2021, *Earth-Science Reviews* 222, 103812): várias camadas de uma dobra, desenhadas sobre uma foto, com as isógonas e as espessuras de cada uma.

**Situação atual**

- Isógonas e espessuras são calculadas para uma camada de cada vez, com uma só charneira.
- Cada camada clicada tem a sua própria origem, e a posição entre as camadas se perde. As coordenadas estão em pixels.
- Cada limite é salvo em um arquivo, sem o nome do horizonte.

**Decisões**

- **Horizontes:** clicados em sequência, com a mesma origem. A base de uma camada é o topo da seguinte.
- **Espessura relativa (t'α):** dividida pela espessura na charneira da própria camada. Por isso, vale 1 em α = 0.
- **Classes de Ramsay:** tolerância de 0,03 na espessura relativa, ajustável. Ramsay (1967) não dá um valor. Abaixo de 20° de mergulho, os pontos ficam sem classe, porque as classes 1B e 2 diferem menos que o dobro da tolerância.
- **Suavização:** se o traço tiver mais de uma charneira, o programa usará a menor suavização que deixa uma só, e *Results* informará o valor. Feito junto com a 11G.1, porque os traços reais de exemplo precisavam dela: vai até 1% do tamanho da dobra, uma escolha prática.
- **Comparação:** a figura 14 de Nabavi e Fossen (2021) tem a espessura relativa de 8 camadas da mesma dobra dos arquivos de exemplo. Em um teste com o programa atual, uma camada de cada vez, a diferença mediana no flanco direito foi de 0,04.
- **Aviso de forma:** a classificação de Ramsay não abrange dobras em chevron, kink e caixa, que têm flancos retos e charneiras agudas (Nabavi e Fossen, 2021, p. 22). *Results* avisará. Os limites do aviso serão uma escolha prática, porque o artigo não dá valores.
- **Depois da 11G.5:** roseta de isógonas (Srivastava e Shah, 2008) e índice de achatamento (Lisle, 1997), citados por Nabavi e Fossen (2021). Os artigos originais precisam ser lidos antes, e cada método terá a sua proposta.
- **De fora, por enquanto:** elipses de strain a partir das camadas e extremos de d²I/dα². Os métodos precisam ser lidos antes.

**Tarefas**

- [x] **11G.0** Ler as fontes e apresentar a proposta detalhada: Ramsay (1967, p. 359-371) e, no artigo completo de Nabavi e Fossen (2021), a parte de geometria e classificação das camadas dobradas (p. 17-24)
- [x] **11G.1** Abrir todos os horizontes de uma vez, de um arquivo com nome, X e Y ou de vários arquivos, e salvar em um só. Aceita também `.dat` e a coluna Z no lugar de Y. Exemplo com as classes 1B, 1C, 2 e 3 em `data/horizons.csv`: t'α conferido com a resposta exata, diferença de até 0,002
- [x] **11G.2** Isógonas de todas as camadas no mesmo desenho, gráficos de espessura dos dois flancos e comparação com o artigo e com outro programa. Diferença mediana de t'α: 0,04 (flanco direito) e 0,06 (esquerdo) em relação ao artigo, e 0,004 em relação ao outro programa
- [ ] **11G.3** Classe de Ramsay de cada ponto, com cores, e resumo por camada e flanco
- [ ] **11G.4** Clicar vários horizontes na mesma foto, com escala
- [ ] **11G.5** Dobras em sequência, separadas pelos pontos de inflexão

A sugestão 21 muda a forma de uso descrita no objetivo. O texto do objetivo será revisto quando ela for programada.
