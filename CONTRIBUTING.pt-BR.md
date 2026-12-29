[English](CONTRIBUTING.md)

# Como colaborar

Você pode escrever em português ou em inglês. Não é preciso saber programar para relatar um erro ou dar uma sugestão.

## Relatar um erro

Abra uma [issue](https://github.com/luis-mauricio/pyfabric/issues/new) e escreva:

1. O que você fez, passo a passo, ou o código que executou.
2. O que esperava e o que apareceu. Se um valor está errado, diga de onde vem o certo: uma conta à mão, outro programa ou uma publicação.
3. A versão do PyFabric, que aparece no título da janela, e o seu sistema (Windows, Mac ou Linux).

Um arquivo pequeno de dados que mostre o problema ajuda muito. As issues são públicas: não envie dados nem coordenadas confidenciais.

Você tem o Fabric8 funcionando no Windows? A [lista de testes](docs/windows_checks.pt-BR.md) mostra o que ainda precisa ser comparado.

## Sugerir um método

Informe a publicação que o descreve e, se possível, um exemplo com resultado conhecido. Métodos que não existem no Fabric8 entram ao lado dos atuais, sem substituí-los.

## Mudar o código

1. Abra uma issue antes, para combinar a mudança.
2. Instale o projeto como no [README](README.pt-BR.md).
3. Escreva o código, os nomes e as mensagens de erro em inglês. Mude a documentação nos dois idiomas.
4. Acrescente um teste com um valor que não venha do próprio código, como uma solução exata ou um exemplo publicado.
5. Execute `python -m pytest`. Todos os testes devem passar.
6. Abra um pull request que explique o que mudou e por quê.

As colaborações são publicadas sob a [Licença MIT](LICENSE) do projeto.
