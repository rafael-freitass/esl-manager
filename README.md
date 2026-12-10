# ESL Manager

O ESL Manager é um sistema para cadastrar produtos e etiquetas eletrônicas de prateleira (ESL), associá-los e atualizar o conteúdo exibido nas etiquetas pela rede local. O projeto reúne uma interface web, uma API e um simulador de dispositivo.

## Componentes

- **Frontend:** interface para consultar e manter produtos e etiquetas,   gerenciar associações e acompanhar o estado das atualizações.
- **Backend:** API que aplica as regras do sistema, persiste os dados e envia o   conteúdo às etiquetas cadastradas.
- **Simulador:** aplicação de desktop que representa uma etiqueta. Recebe o   conteúdo enviado pelo backend e mostra o produto em sua janela.

Cada componente tem seu próprio guia com requisitos, configuração e instruções para executar:

- [Backend](backend/README.md)
- [Frontend](frontend/README.md)
- [Simulador](esl-simulator/README.md)

## Como funciona

O frontend conversa com o backend pela API. O backend armazena produtos e etiquetas no PostgreSQL; cada etiqueta pode estar associada a um produto, e um mesmo produto pode ser exibido em várias etiquetas.

Quando um produto é associado, desassociado ou tem nome ou preço alterado, o backend solicita uma atualização para cada etiqueta afetada. O dispositivo recebe o conteúdo por HTTP e confirma a versão aplicada. O sistema só indica a atualização como concluída depois de receber uma confirmação válida. O simulador implementa esse fluxo para permitir testar a integração sem uma etiqueta física.

```mermaid
flowchart LR
    UI[Frontend] -->|API HTTP| API[Backend]
    API --> DB[(PostgreSQL)]
    API -->|Conteúdo da etiqueta| DEV[Dispositivo ou simulador]
    DEV -->|Confirmação da versão| API
```

## Fluxo de uso

1. Cadastre um produto e uma etiqueta no sistema.
2. Inicie o dispositivo ou simulador e registre o código da etiqueta no backend.
3. Associe o produto à etiqueta pela interface.
4. Acompanhe o estado da sincronização e aguarde a confirmação do dispositivo.
5. Altere o produto ou desassocie-o para enviar um novo conteúdo à etiqueta.

Produtos associados não podem ser excluídos. Para excluir uma etiqueta que já foi usada, é necessário desassociar o produto e aguardar a confirmação de que o display foi limpo.

## Observações

O sistema não inclui carga inicial de produtos. Sem um dispositivo registrado e acessível, as atualizações ficam pendentes ou apresentam falha de comunicação. O estado **Atualizada** representa a confirmação do conteúdo enviado; não é uma verificação contínua de conectividade.

Para preparar o ambiente e executar cada parte, consulte os guias específicos acima.