[English](coverage.en-US.md)

# O que foi lido e migrado do Fabric8

A [lista completa](coverage.csv), em inglês, tem os 173 arquivos de código do Fabric8 e mostra o que aconteceu com cada rotina. Ela existe para que nada fique para trás sem ser percebido.

- Nos arquivos de cálculo, há uma linha para cada rotina.
- Nas telas, há uma linha para cada rotina com cálculo e uma que resume as outras.
- Bibliotecas, menus e configurações têm uma linha para o arquivo inteiro.

| Situação | Linhas | Significado |
|---|---|---|
| `migrated` | 148 | O cálculo ou desenho está no pyfabric |
| `other method` | 30 | O pyfabric chega ao mesmo resultado de outra forma, como NumPy ou Matplotlib |
| `later` | 62 | Planejado; a coluna `sprint` mostra quando |
| `out of scope` | 57 | Impressão, relatórios em RTF, HPGL e DXF, e formatos de arquivo do Fabric8 |
| `not used` | 67 | O próprio Fabric8 não usa |
| `no calculation` | 168 | Menus, cores, textos, arquivos e bibliotecas |

**Coluna `read` (lido):** `yes` (sim), `partly` (em parte) ou `no` (não). Foi medida comparando o código-fonte com o que foi mostrado durante a migração, e não de memória. Todas as rotinas migradas foram lidas; onde está `partly`, só faltam linhas de cores, botões e imagens.

**Limites**

- As rotinas das telas foram separadas por um programa, que procura funções matemáticas e chamadas às rotinas de cálculo. Um cálculo simples, só com somas e multiplicações, pode estar na linha "other routines", que não foi lida por inteiro.
- Ler uma rotina não garante que todos os seus erros foram encontrados.
