# SAVEgitHUB

Arruma casa do seu GitHub. Todo dia confere todos os seus repositórios e abre um relatório aqui, que chega por e-mail. [English](README.md)

![Exemplo de relatório com dados inventados](docs/report.svg)

## O que confere

- automação quebrada
- repositório público sem licença, e repositório sem descrição
- projeto parado ou quase vazio, avisos e pedidos abertos
- medalhas: o que você fez no dia e quanto falta para o próximo nível
- inventário de cada projeto: linguagem, automações, versão, site e conversas

Ele **só lê**. Não apaga, não funde e não muda a visibilidade. A única coisa que escreve é o próprio relatório.

## Instalar

1. Aperte **Use this template > Create a new repository** e escolha **Private**.
2. Na sua cópia, abra o `config.json` e troque para `"idioma": "pt"` e `"fuso": -3`.
3. Abra **Actions > Tidy up > Run workflow**.

O relatório aparece em **Issues** e depois sai todo dia às 11:00 UTC.

## Ver os privados (opcional)

1. [Crie a chave](https://github.com/settings/personal-access-tokens/new?name=SAVEgitHUB&actions=read&contents=read&issues=read&pull_requests=read). Em **Repository access** escolha **All repositories**, deixe as quatro permissões só leitura e aperte **Generate token**.
2. Na sua cópia: **Settings > Secrets and variables > Actions > New repository secret**, nome `SAVE_TOKEN`.

Cada pessoa usa a própria chave. Com a chave, a cópia precisa continuar **privada**, porque o relatório cita os nomes dos seus repositórios. Quando a chave vence, o relatório para até você criar outra.

## Créditos

Ideia de André Gazire ([@gazzire](https://github.com/gazzire)). Se ajudar, deixe uma estrela. Licença MIT.
