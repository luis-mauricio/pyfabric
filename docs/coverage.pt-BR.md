[English](coverage.en-US.md)

# O que foi lido e migrado do Fabric8

A [lista completa](coverage.csv), em inglês, tem os 175 arquivos de código do Fabric8 e mostra o que aconteceu com cada rotina. Ela existe para que nada fique para trás sem ser percebido.

- Nos arquivos de cálculo, há uma linha para cada rotina.
- Nas telas, há uma linha para cada rotina com cálculo e uma que resume as outras.
- Bibliotecas, menus e configurações têm uma linha para o arquivo inteiro.

| Situação | Linhas | Significado |
|---|---|---|
| `migrated` | 178 | O cálculo ou desenho está no pyfabric |
| `other method` | 55 | O pyfabric chega ao mesmo resultado de outra forma, como NumPy ou Matplotlib |
| `later` | 16 | Planejado; a coluna `sprint` mostra quando |
| `out of scope` | 57 | Impressão, relatórios em RTF, HPGL e DXF, e formatos de arquivo do Fabric8 |
| `not used` | 66 | O próprio Fabric8 não usa |
| `no calculation` | 171 | Menus, cores, textos, arquivos e bibliotecas |

**Coluna `read` (lido):** `yes` (sim), `partly` (em parte) ou `no` (não). Foi medida comparando o código-fonte com o que foi mostrado durante a migração, e não de memória. Todas as rotinas migradas foram lidas por inteiro.

**Limites**

- As rotinas das telas foram separadas por um programa, que procura funções matemáticas e chamadas às rotinas de cálculo. Um cálculo simples, só com somas e multiplicações, pode estar na linha "other routines", que não foi lida por inteiro. Na Sprint 9, uma segunda busca procurou contas simples nessas linhas, e as encontradas foram lidas. Duas delas alteram dados (erros 88 e 89).
- Ler uma rotina não garante que todos os seus erros foram encontrados.
