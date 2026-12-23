[English](README.md)

# pyfabric

Código Python aberto para análise de dados de geologia estrutural, a partir dos métodos do Fabric8.

> **Em desenvolvimento.** Já disponível: leitura de dados, ângulos, interseções e rotações. Estereogramas e estatística vêm a seguir. Veja o [plano](PRD.md).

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

Para um guia passo a passo, execute `jupyter lab` e abra `examples/01_planes_and_lines.pt-BR.ipynb`.

## Pastas

| Pasta | Conteúdo |
|---|---|
| `pyfabric/` | Código |
| `tests/` | Testes |
| `examples/` | Notebooks, em inglês e português |
| `data/` | Dados sintéticos de exemplo |

## Crédito

O Fabric8 foi desenvolvido pelo Prof. Dr. Eckart Wallbrecher e outros. A família abriu o código em 2017, em sua homenagem, sob licença MIT. O pyfabric é um projeto independente e não tem relação com o Microsoft Fabric.

## Licença

[MIT](LICENSE)
