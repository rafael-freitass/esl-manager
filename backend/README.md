# Backend

O backend é a API do ESL Manager. Ele guarda produtos e etiquetas no PostgreSQL,
aplica as regras de associação e envia atualizações para dispositivos pela rede.

[Visão geral do projeto](../README.md) · [Frontend](../frontend/README.md) · [Simulador](../esl-simulator/README.md)

## O que é necessário

- JDK 25.
- PostgreSQL em execução.
- O Maven não precisa ser instalado: o projeto inclui o Maven Wrapper.

## Preparar e iniciar

Os exemplos abaixo usam Bash. Crie o banco uma vez, com um usuário que tenha
permissão para criar bancos:

```bash
psql -h localhost -U postgres -c 'CREATE DATABASE esl_manager;'
```

Na pasta `backend/`, informe as credenciais do PostgreSQL e inicie a API:

```bash
export DB_USERNAME=postgres
read -rsp 'Senha do PostgreSQL: ' DB_PASSWORD
export DB_PASSWORD
bash mvnw spring-boot:run
```

A API inicia em `http://localhost:8080`. Para conferir se está respondendo,
abra outro terminal e execute:

```bash
curl http://localhost:8080/api/produtos
```

Um banco recém-criado retorna `[]`, pois o sistema não inclui produtos de
exemplo. O Hibernate cria e atualiza as tabelas automaticamente.

No Windows, defina `DB_USERNAME` e `DB_PASSWORD` nas variáveis de ambiente e
execute `mvnw.cmd spring-boot:run` dentro de `backend/`.

## Testar com o frontend e o simulador

Com o backend em execução:

1. Inicie o [frontend](../frontend/README.md) e abra a aplicação no navegador.
2. Cadastre um produto e uma etiqueta na interface. Use, por exemplo, o código
   `ESL001` para a etiqueta.
3. Inicie o [simulador](../esl-simulator/README.md) com o mesmo código.
4. Associe o produto à etiqueta. A janela do simulador deve mostrar o produto e
   a interface deve indicar que a atualização foi confirmada.
5. Altere o preço do produto e confira a atualização na janela. Depois
   desassocie o produto e confira a mensagem **Sem produto associado**.

O teste local usa `127.0.0.1`, pois backend e simulador estão na mesma máquina.
Para testar em máquinas diferentes, consulte a configuração de rede no README
do simulador.

## Como funciona a sincronização

O dispositivo registra o código da etiqueta, o endereço IP e a porta onde
recebe atualizações. Quando o conteúdo muda, o backend envia um `POST /display`
com o código, a versão e os dados do produto. Para limpar a tela, envia
`"produto": null`.

O backend só considera uma versão atualizada quando recebe HTTP `200` e um ACK
JSON com o mesmo código e versão e `"aplicada": true`. Os estados mostrados na
interface são:

| Estado | Significado |
| --- | --- |
| `PENDENTE` | A versão ainda não foi confirmada; pode estar aguardando registro. |
| `ENVIANDO` | O backend está enviando a versão ao dispositivo. |
| `ATUALIZADA` | O dispositivo confirmou a versão atual. |
| `ERRO` | O envio não foi confirmado. Registre novamente o dispositivo para tentar de novo. |

O backend não verifica continuamente se o dispositivo está conectado. Os envios
são assíncronos, feitos depois que a alteração foi salva no banco.

## Endpoints principais

Todos os endpoints usam a base `http://localhost:8080` e os corpos são JSON.

| Uso | Método e caminho |
| --- | --- |
| Listar produtos | `GET /api/produtos` |
| Cadastrar produto | `POST /api/produtos` |
| Alterar nome e preço | `PATCH /api/produtos/{codigoBarras}` |
| Excluir produto | `DELETE /api/produtos/{codigoBarras}` |
| Listar etiquetas | `GET /api/etiquetas` |
| Cadastrar etiqueta | `POST /api/etiquetas` |
| Associar produto | `PUT /api/etiquetas/{id}/produto` |
| Desassociar produto | `DELETE /api/etiquetas/{id}/produto` |
| Registrar endereço do dispositivo | `POST /api/dispositivos/registro` |

Produtos associados não podem ser excluídos. Uma etiqueta já usada só pode ser
excluída depois de desassociar o produto e receber a confirmação da limpeza.
Erros de validação retornam `400`, cadastros inexistentes `404` e operações
bloqueadas pela regra de negócio `409`.

## Configurações

| Variável | Padrão | Uso |
| --- | --- | --- |
| `DB_USERNAME` | `postgres` | Usuário do banco. |
| `DB_PASSWORD` | Sem padrão | Senha do banco; obrigatória. |
| `SPRING_DATASOURCE_URL` | `jdbc:postgresql://localhost:5432/esl_manager` | Endereço JDBC do banco. |
| `SERVER_PORT` | `8080` | Porta da API. |
| `ESL_HTTP_TIMEOUT` | `7s` | Limite de tempo para comunicação com o dispositivo. |

## Limites conhecidos

O backend foi preparado para uma única instância e mantém a fila de envios em
memória. Não há autenticação, migrações versionadas do banco nem retentativas
automáticas periódicas. Os comandos de compilação e testes estão disponíveis
abaixo; atualmente não há testes automatizados implementados.

```bash
bash mvnw clean package
bash mvnw test
```
