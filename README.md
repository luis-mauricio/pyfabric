# pyfabric

Código Python aberto para análise de dados de geologia estrutural, a partir dos métodos do Fabric8.

> **Em desenvolvimento.** Ainda não há funções de análise prontas para uso. O plano está no [PRD.md](PRD.md).

*Open Python code for structural geology data analysis, based on the methods of Fabric8. Work in progress.*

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

## Pastas

| Pasta | Conteúdo |
|---|---|
| `pyfabric/` | Código |
| `tests/` | Testes |
| `examples/` | Notebooks de demonstração |
| `data/` | Dados sintéticos de exemplo |

## Crédito

O Fabric8 foi desenvolvido pelo Prof. Dr. Eckart Wallbrecher e outros. A família abriu o código em 2017, em sua homenagem, sob licença MIT. O pyfabric é um projeto independente e não tem relação com o Microsoft Fabric.

## Licença

[MIT](LICENSE)
