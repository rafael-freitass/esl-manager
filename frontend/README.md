# Frontend

O frontend é a interface web do ESL Manager. Por ele, é possível cadastrar e
editar produtos e etiquetas, associar produtos e acompanhar as atualizações
enviadas aos dispositivos.

[Visão geral do projeto](../README.md) · [Backend](../backend/README.md) · [Simulador](../esl-simulator/README.md)

## O que é necessário

- Node.js 24 ou compatível com as versões fixadas no `package-lock.json`.
- O [backend](../backend/README.md) em execução para carregar e salvar dados.

## Instalar e iniciar

Execute na pasta `frontend/`:

```bash
npm ci
cp .env.example .env
npm run dev
```

Abra o endereço exibido no terminal, normalmente `http://localhost:5173`. No
Windows, copie `.env.example` para `.env` pelo Explorador de Arquivos ou pelo
terminal.

Durante o desenvolvimento, o Vite encaminha as chamadas `/api` para o backend
em `http://localhost:8080`. Se o backend estiver em outra porta, ajuste
`VITE_BACKEND_URL` no arquivo `.env` e reinicie o Vite. Não é necessário
configurar o endereço padrão.

## Telas

| Endereço | O que permite fazer |
| --- | --- |
| `/` | Ver o resumo de etiquetas e acessar as áreas de gestão. |
| `/produtos` | Cadastrar, buscar, editar nome e preço e excluir produtos. |
| `/etiquetas` | Cadastrar, buscar e editar etiquetas, associar ou desassociar produtos. |

O código de barras do produto não pode ser alterado depois do cadastro. Os
preços são exibidos em reais. A tela de etiquetas mostra separadamente se a
etiqueta está disponível ou associada e se o conteúdo está pendente, sendo
enviado, atualizado ou com falha.

O estado **Atualizada** significa que o dispositivo confirmou a versão atual;
não é uma verificação contínua de conexão. O registro do endereço do dispositivo
é feito pelo próprio dispositivo ou simulador, não por uma tela do frontend.

## Teste manual

Com o backend e o banco em execução:

1. Abra `/produtos` e cadastre um produto.
2. Abra `/etiquetas` e cadastre uma etiqueta, por exemplo com o código `ESL001`.
3. Inicie o [simulador](../esl-simulator/README.md) com o código `ESL001`.
4. Associe o produto à etiqueta. Confira se o produto aparece na janela do
   simulador e se o estado da etiqueta muda para **Atualizada**.
5. Altere o preço do produto e confira a atualização no simulador.
6. Desassocie o produto e confira se a janela mostra **Sem produto associado**.

Se não houver dispositivo ou simulador registrado, é possível testar o cadastro
e as associações, mas o estado de sincronização não chegará a **Atualizada**.

## Comandos úteis

Execute na pasta `frontend/`:

| Comando | Uso |
| --- | --- |
| `npm run build` | Verificar TypeScript e gerar a aplicação em `dist/`. |
| `npm run lint` | Executar o ESLint. |
| `npm run format:check` | Conferir a formatação. |
| `npm test` | Executar os testes configurados. Não há testes automatizados na árvore atual. |

Para compilar e conferir localmente o resultado, use `npm run build` e depois
`npm run preview`. A publicação em servidor exige encaminhar `/api` ao backend e
configurar o fallback das rotas do frontend para `index.html`.

## Se algo não funcionar

- **A página abre, mas as listas não carregam:** confira se o backend está
  rodando na porta `8080` e se o `.env` aponta para ele.
- **A interface mostra listas vazias:** não há dados de exemplo; cadastre
  produtos e etiquetas.
- **O endereço da API foi alterado:** atualize `VITE_BACKEND_URL` e reinicie o
  Vite.
- **O estado não muda para Atualizada:** confira se o dispositivo ou simulador
  está aberto e registrado. Consulte o [guia do backend](../backend/README.md)
  para entender a confirmação de atualização.
