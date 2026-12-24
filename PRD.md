# PRD: pyfabric

Documento que norteia a migração do Fabric8 para Python. Escrito em etapas: cada seção entra aqui depois de discutida e aprovada.

## 1. Objetivo

Criar um conjunto de código Python aberto e gratuito, distribuído pelo GitHub, para análise de dados de geologia estrutural, a partir dos métodos do Fabric8, do Prof. Dr. Eckart Wallbrecher.

**Público:** comunidade geológica em geral, incluindo estudantes, professores, pesquisadores e profissionais.

**Forma de uso:** o usuário baixa o projeto do GitHub e o executa com o Python instalado em seu computador. As bibliotecas necessárias são instaladas com `pip install -r requirements.txt`. O pyfabric não será um programa instalável nem será publicado no PyPI.

**Princípios**

1. Resultados corretos têm prioridade sobre reproduzir o Fabric8.
2. Todo método tem referência científica e testes.
3. O cálculo é independente da interface.
4. Os métodos e padrões são os do Fabric8. Antes de cada sprint, o código e a ajuda originais são consultados. Diferenças só entram para corrigir erros ou com aprovação explícita, e ficam registradas neste PRD.

**Idiomas**

- Código, nomes de funções e arquivos, mensagens de erro e commits: inglês.
- Documentação e notebooks: uma versão em inglês (en-US) e outra em português (pt-BR).
- Este PRD: português.

**Fora do escopo inicial:** interface gráfica, que será desenvolvida após a validação dos cálculos (Sprint 10).

## 2. Sprints

| Sprint | Conteúdo | Situação |
|---|---|---|
| **0** | Preparação: estrutura das pastas, GitHub, testes e dados de exemplo | Concluída |
| **1** | Base: leitura de dados, planos e linhas, ângulos, interseções e rotações | Concluída |
| **2** | Estereograma: projeções, polos, círculos máximos e mínimos | Concluída |
| **3** | Estatística de orientação, roseta e contornos de densidade | Preliminar |
| **4** | Autovalores: Woodcock, Vollmer, R%-G%, significância e Clodat | Planejada |
| **5** | Falhas: estrias, Hoeppener, diedros, fator de forma e Mohr | Planejada |
| **6** | Dobras: Fourier, T'α/α e isógonas | Planejada |
| **7** | Strain: Rf/φ, Fry, Panozzo, Wellman, Flinn/Hsü, Talbot e cisalhamento | Planejada |
| **8** | Mapa estrutural e reconstrução de dados a partir de imagem | Planejada |
| **9** | Validação final, documentação e exemplos | Planejada |
| **10** | Interface gráfica | Planejada |

Cada sprint inclui os testes dos seus próprios métodos. A Sprint 9 é uma revisão geral, não o primeiro momento de validação.

As tarefas das Sprints 0 e 1 serão detalhadas antes do início do desenvolvimento. As das demais serão preliminares e revistas no início de cada sprint.

## 3. Detalhamento das sprints

### Sprint 0: Preparação

**Decisões**

- Desenvolvimento em Python 3.14; versão mínima aceita: 3.12. Testes automáticos nas duas.
- Uso sempre em um ambiente virtual (`.venv`), que não é enviado ao GitHub.
- Repositório privado no início.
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

### Sprint 3: Estatística, roseta e contornos (tarefas preliminares)

**Decisões**

- Na orientação média, usar o critério geométrico correto (√2) para inverter vetores, e não o `1.14148` de `Kalkulat.pas:372`, provável erro de digitação do Fabric8.

- Contornos: calota de contagem em múltiplos da distribuição uniforme (padrão do Fabric8) e, como opção, produto escalar com suavização (também do Fabric8).

**Tarefas**

- [ ] **3.1** Calcular orientação média, concentração e cone de confiança
- [ ] **3.2** Calcular autovalores, eixos principais e orientação de guirlandas (eixo de dobra)
- [ ] **3.3** Calcular estatística circular (média e dispersão de direções em 2D)
- [ ] **3.4** Desenhar rosetas para direções (0 a 360°) e para alinhamentos sem sentido
- [ ] **3.5** Desenhar contornos de densidade no estereograma
- [ ] **3.6** Criar um notebook com a análise completa de um conjunto de dados

## 4. Comparação com o Fabric8: Sprints 0 a 2

Revisão feita após a Sprint 2, pela regra 4.

**Confere com o Fabric8**

- Notação sentido de mergulho/mergulho; também direção, mergulho e lado do mergulho (bússola Brunton).
- Ângulos entre planos e entre linhas, interseção de planos e plano por duas linhas.
- Rotação: mesmo sentido (horário, olhando no sentido do caimento). Em 1000 casos, diferença máxima de 0,65° em relação ao algoritmo original, que arredonda para graus inteiros.
- Projeções igual-área e igual-ângulo: mesmas fórmulas.
- Círculos mínimos: mesmo ângulo, medido do eixo à superfície do cone.
- Leitura de Excel e número de medidas no gráfico.

**Acrescentado, não existe no Fabric8**

| Item | Situação |
|---|---|
| Leitura de CSV | Aprovado (tarefa 1.3) |
| Ângulos sem arredondamento | Aprovado (Sprint 1) |
| Lista de erros com o número da linha | Aprovado (tarefa 1.4) |
| Exportação em SVG e PDF | Aprovado (tarefa 2.5) |
| Ângulo entre plano e linha | Aprovado (tarefa 1.5), sem aviso de que era acréscimo |
| Grade desenhada atrás dos dados, ligada por padrão | **A decidir** |

**Existe no Fabric8 e falta no pyfabric**

| Item | Situação |
|---|---|
| Pitch de uma linha em um plano, e linha a partir do pitch | **A decidir** |
| Projeções ortográfica e de Kavraiskii | **A decidir** |
| Hemisfério superior | **A decidir** |
| Rede com o eixo N-S inclinado | **A decidir** |
| Ângulos em 400 gon | **A decidir** |
| Medidas de platina universal | **A decidir** |
| Exportação em DXF e HPGL | **A decidir** |
| Arquivos `.LIN`, `.PLA`, `.SLI` etc. | Fora, aprovado (Sprint 1) |

## 5. Após a migração

- [ ] **Análise final:** ao terminar a migração, analisar o projeto inteiro e sugerir novas funcionalidades e melhorias que não existem no Fabric8.

**Ideias anotadas**

- Contornos de densidade pelo método de Kamb (1959).
