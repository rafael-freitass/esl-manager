# ESL Simulator — contexto e especificação do MVP

> **Atualização de interface solicitada pelo usuário:** o código pode ser definido e trocado na janela, com campo e botão `Aplicar código`, substituindo o status de registro e o botão `Registrar novamente`. `--codigo` é opcional. Sem código não há registro nem aceitação de atualizações. Trocar de código reinicia produto/versão e registra a nova identidade; aplicar o mesmo código repete o registro sem limpar o conteúdo. Esta alteração prevalece sobre as referências anteriores a esses controles neste documento.

> **Instruções para o Codex no repositório `esl-simulator`.** Este projeto será criado **do zero**, de forma independente do `esl-manager`. Este documento define o comportamento desejado, não declara que ele já está implementado. O contrato HTTP foi alinhado ao `context.md` definido para o ESL Manager em 06/11/2026. Se o backend real divergir do contrato, **relate a incompatibilidade em vez de inventar uma API**.

## 1. Objetivo

Criar uma aplicação **Python + Tkinter** que represente uma etiqueta eletrônica de preço (ESL). Uma instância do programa corresponde a **um dispositivo** identificado por código único, por exemplo `ESL001`.

O simulador deve se comportar, do ponto de vista do backend, como um possível **ESP32 conectado à rede local**:

1. Inicia um pequeno servidor HTTP próprio, em uma porta configurada.
2. Informa ao ESL Manager seu código de dispositivo e endereço de retorno.
3. Aguarda o backend enviar `POST /display` com dados de um produto ou comando de limpeza.
4. Atualiza uma janela Tkinter, mantendo o último conteúdo até receber uma nova mensagem.
5. Responde com um **ACK contendo código, versão e `aplicada: true`**, apenas depois que a atualização for aplicada ao estado e à interface.
6. Se uma mensagem antiga chegar fora de ordem, não substitui a versão mais recente.

**Demonstração esperada:** abrir duas ou três instâncias do simulador em janelas separadas, associá-las a produtos no ESL Manager, alterar o preço pelo sistema e ver as janelas mudarem automaticamente, sem consultas contínuas ao backend. Desassociar deve mostrar **"Sem produto associado"**.

O simulador **não** é uma página do frontend React, não acessa o PostgreSQL e não conhece classes ou entidades Java. O único vínculo entre repositórios é o contrato HTTP/JSON.

## 2. Escopo e prioridades

### Obrigatório no MVP

- Python 3, **Tkinter**, `http.server`, `urllib.request`, `threading`, `queue`, `json`, `argparse` e demais recursos da biblioteca padrão. **Sem dependências instaladas via pip**, salvo justificativa técnica incontornável.
- Uma janela e um servidor HTTP por processo, para permitir várias etiquetas simultâneas em portas diferentes.
- Código da etiqueta (`ESL001`), porta e URL do backend configuráveis por argumentos de linha de comando.
- Registro automático ao iniciar, **depois** que o servidor de `/display` estiver ouvindo.
- Rejeitar cadastro inexistente informado pelo backend (`404`): **não criar etiqueta** no ESL Manager.
- Receber `POST /display`, validar JSON, código do dispositivo, versão e produto; aplicar e responder com ACK correto.
- Exibir nome, preço em formato brasileiro `R$ 24,90` e código de barras; para `produto: null`, exibir `Sem produto associado`.
- Mostrar mensagem inicial como **"Aguardando atualização"** antes do primeiro payload; não inventar produto inicial.
- Manter conteúdo em memória enquanto a aplicação estiver aberta; **não fazer GET repetido** para descobrir preço.
- Tolerar indisponibilidade temporária do backend na inicialização com retentativas simples **somente enquanto o registro não tiver ocorrido**.
- Uma forma manual e discreta de **registrar novamente** (botão ou ação equivalente) para demonstrar reconexão, sem precisar refazer o cadastro do ESL Manager.
- Encerrar servidor HTTP e threads de forma limpa ao fechar a janela, sem travar o aplicativo.
- Testes básicos executáveis **sem ambiente gráfico**, além de README com comandos para executar 1–3 instâncias e validar o contrato.

### Fora do MVP — não implementar

- Código de firmware ESP32, C/C++/MicroPython e drivers de display físico.
- Importação de código do ESL Manager, acesso direto ao PostgreSQL ou integração com ERP externo.
- Flask, FastAPI, Django, Requests, PyQt, Electron, React ou outras dependências para infraestrutura já atendida pela biblioteca padrão.
- MQTT, WebSocket, broker, filas externas, descoberta por broadcast/mDNS, Wi-Fi provisionado, DHCP customizado.
- Múltiplas etiquetas dentro da mesma janela, tela web, painel administrativo ou CRUD local.
- Heartbeat, detecção contínua de online/offline, polling de preços e registro periódico após um registro bem-sucedido.
- Persistência de produtos/versões em disco, cache complexo, histórico de preços, logs extensos.
- Microserviços, arquitetura hexagonal completa, injeção de dependências genérica, padrões artificiais e dezenas de arquivos.

**Prioridade absoluta:** fluxo real `registro → POST /display → atualização visual → ACK`, com código simples e demonstrável. O prazo acadêmico é curto: evitar polimento que impeça concluir o funcionamento.

## 3. Estrutura sugerida — MVC enxuto

```text
esl-simulator/
├── esl_simulator/
│   ├── __init__.py
│   ├── __main__.py         # Entrada: python -m esl_simulator
│   ├── config.py           # argparse e validação de configuração
│   ├── model.py            # Estado da etiqueta, validação e versões
│   ├── view.py             # Interface Tkinter; não faz HTTP
│   ├── controller.py       # Coordena estado, interface e fila da rede
│   ├── http_server.py      # Recebe POST /display em thread(s)
│   └── manager_client.py  # Envia POST de registro ao ESL Manager
├── tests/
│   ├── test_model.py
│   ├── test_http_server.py
│   └── test_manager_client.py
├── context.md
├── README.md
└── .gitignore
```

Essa é **uma sugestão**, não um convite a criar camadas extras. Pode haver pequenos ajustes por simplicidade, desde que os papéis continuem claros:

- **Model:** estado de exibição, dados do produto, última versão aplicada e regras de validação/idempotência. Não importa Tkinter, não abre conexões de rede.
- **View:** cria e atualiza a janela; recebe dados prontos para apresentar. **Nunca** faz chamadas HTTP nem altera diretamente versões.
- **Controller:** conecta Model e View, recebe solicitações vindas do servidor por uma fila e aplica atualizações na thread principal do Tkinter. Coordena o encerramento.
- **`http_server.py`:** camada de entrada, sem regras de negócio ou widgets; faz o parsing e encaminha ao controller, esperando o resultado antes de gerar o ACK.
- **`manager_client.py`:** camada de saída, envia o registro em thread de trabalho com timeout e retentativas controladas, sem congelar a janela.
- **`__main__.py`:** inicialização e ligação das partes. Não concentrar toda a lógica nesse arquivo.

Não criar uma classe abstrata para cada módulo. Uma separação clara entre interface, regras e transporte é suficiente.

## 4. Configuração e execução

Interface de linha de comando esperada (nomes exatos podem ser ajustados de forma consistente nos arquivos):

```bash
python3 -m esl_simulator --codigo ESL001 --porta 9001 --manager-url http://127.0.0.1:8080
python3 -m esl_simulator --codigo ESL002 --porta 9002 --manager-url http://127.0.0.1:8080
python3 -m esl_simulator --codigo ESL003 --porta 9003 --manager-url http://127.0.0.1:8080
```

- `--codigo`: obrigatório. Normalizar como o backend (remover espaços laterais, converter para maiúsculas). Não aceitar vazio.
- `--porta`: obrigatório, de 1 a 65535; cada instância precisa de uma porta livre.
- `--manager-url`: padrão `http://127.0.0.1:8080`, somente a **origem** HTTP do backend, sem `/api/dispositivos/registro` duplicado.
- `--listen-host`: padrão `127.0.0.1`, interface local em que o servidor escuta.
- `--advertise-host`: padrão `127.0.0.1`, IP que o backend deverá acessar; **nunca anunciar `0.0.0.0`**.
- Para outra máquina da LAN, permitir `--listen-host 0.0.0.0 --advertise-host 192.168.x.y` com IP LAN real do computador do simulador, e apontar `--manager-url` para o IP LAN do backend.
- Rejeitar combinação incoerente de endereço anunciado/escuta; explicar erros de configuração, porta ocupada e ausência de ambiente gráfico.

**Importante:** `127.0.0.1` só funciona quando o backend e o simulador compartilham o mesmo ambiente de rede. Dentro de um container, `127.0.0.1` aponta para o próprio container, não para o host. Para demonstração em LAN usar IP privado alcançável.

Na maioria das distribuições Linux, o Tkinter pode depender do pacote do sistema `python3-tk`; documentar isso como observação de instalação, não adicionar ao `requirements.txt`.

## 5. Contrato HTTP — não alterar unilateralmente

### 5.1 Registro: simulador → ESL Manager

O simulador inicia seu servidor HTTP **antes** de se registrar. Em seguida, envia:

```http
POST http://127.0.0.1:8080/api/dispositivos/registro
Content-Type: application/json
```

```json
{
  "codigoDispositivo": "ESL001",
  "host": "127.0.0.1",
  "porta": 9001
}
```

- Código precisa ter sido **cadastrado previamente pelo operador** no ESL Manager.
- Um `2xx` indica registro aceito; o backend pode enviar um `POST /display` logo em seguida, inclusive antes de o registro HTTP terminar.
- `404`: exibir que a etiqueta não existe no ESL Manager. **Não criar cadastro**, não inventar outro código e não entrar em loop rápido de requisições. Permitir tentar novamente manualmente após o cadastro.
- Erro de rede, timeout ou erro temporário do backend: informar o problema e tentar novamente em intervalos modestos (por exemplo, a cada 3–5 segundos), até registrar, fechar o aplicativo ou o usuário acionar novo registro.
- Depois de um registro com sucesso, **não** continuar fazendo POST periódico. Um botão `Registrar novamente` permite ressincronizar sob demanda.
- Não assumir que registro bem-sucedido significa atualização de preço recebida; a atualização só vem pelo endpoint `/display`.
- Registro deve rodar fora da thread do Tkinter; resposta HTTP pode não ser imediata.

### 5.2 Atualização: ESL Manager → simulador

O simulador expõe:

```http
POST http://127.0.0.1:9001/display
Content-Type: application/json
```

Produto associado:

```json
{
  "codigoDispositivo": "ESL001",
  "versao": 3,
  "produto": {
    "codigoBarras": "7891234567890",
    "nome": "Arroz Branco 5kg",
    "preco": 24.90
  }
}
```

Sem produto (desassociação):

```json
{
  "codigoDispositivo": "ESL001",
  "versao": 4,
  "produto": null
}
```

Validação mínima:

- JSON objeto válido e `Content-Type: application/json`.
- `codigoDispositivo` igual ao código configurado nesta instância.
- `versao` inteiro não negativo (`bool` não conta como inteiro).
- `produto` é `null` ou objeto com `codigoBarras` e `nome` como strings não vazias e `preco` como número JSON finito e não negativo (`bool` não é preço).
- Aceitar casas decimais; formatar o preço **na janela**, nunca exigir `"R$ 24,90"` no JSON.
- Erros de payload: responder com erro 400 (ou 415 para tipo de conteúdo inadequado), sem alterar a tela.
- Código de outro dispositivo: rejeitar sem modificar a tela (por exemplo 409); documentar o status adotado.
- Versão menor que a última aplicada: rejeitar com 409, preservando o último conteúdo.
- Mesma versão e **mesmo conteúdo**: responder ACK positivo novamente (idempotência); mesma versão com conteúdo divergente: rejeitar com 409.
- Versão maior: substituir o conteúdo, inclusive para `produto: null`.
- Não voltar automaticamente ao estado inicial por perda de conexão. Enquanto aberta, a janela conserva o último preço recebido.

### 5.3 ACK: simulador → ESL Manager

Somente após validar e aplicar a atualização **no Model e na View**, responder:

```http
HTTP/1.1 200 OK
Content-Type: application/json
```

```json
{
  "codigoDispositivo": "ESL001",
  "versao": 3,
  "aplicada": true
}
```

O ACK deve repetir **exatamente** a versão da mensagem aceita. Não enviar `aplicada: true` apenas porque o servidor HTTP leu o JSON: o controller precisa ter aplicado e atualizado a interface. Se a janela estiver fechada, travada ou a aplicação falhar ao aplicar dentro de um timeout, responder erro e **não confirmar** falsamente. A resposta de erro pode conter JSON simples e legível; não inventar um protocolo de erro complexo.

O simulador não chama a antiga rota de confirmação de versão do backend. O **backend** considera o ACK HTTP acima para atualizar seu próprio controle de versões.

## 6. Threads e Tkinter — requisito fundamental

`Tkinter` deve ser acessado **somente na thread principal**.

Estratégia recomendada:

1. Iniciar a janela na thread principal, e um `ThreadingHTTPServer` em thread de trabalho.
2. Ao receber `POST /display`, o handler valida o básico e coloca um pedido de aplicação em `queue.Queue` com mecanismo de conclusão (`threading.Event`, `Future` simples ou equivalente).
3. O controller usa `root.after(...)` para consumir a fila periodicamente **dentro da thread do Tkinter**; aplica Model e View nessa ordem.
4. O controller devolve o resultado ao handler por meio do mecanismo de conclusão. Só então o HTTP responde `200` + ACK.
5. Estabelecer timeout para que um handler não fique esperando indefinidamente. Se expirou ou a janela fechou, retornar erro sem declarar sucesso.
6. Não chamar `root.update()`, não criar uma segunda instância principal de `Tk()` e não alterar `Label`/variáveis Tk diretamente em threads HTTP ou de registro.

As requisições HTTP podem chegar em paralelo. Serializar a aplicação na thread do Tkinter e usar a regra de versões para impedir que uma mensagem antiga sobrescreva uma mais nova. Não usar `sleep` na thread principal.

## 7. Interface visual

Uma janela pequena, estática e legível, com aparência de **etiqueta eletrônica**, sem reproduzir o site do ESL Manager:

- Código da etiqueta (`ESL001`) em canto discreto.
- Nome do produto em destaque.
- Preço grande, formato `R$ 24,90`.
- Código de barras em texto pequeno (não precisa gerar imagem de código de barras).
- Antes da primeira atualização: `Aguardando atualização`.
- Depois de receber `produto: null`: `Sem produto associado`, sem mostrar preço ou código de barras antigos.
- Indicador pequeno de **status do registro** (ex.: `Registrada`, `Não cadastrada`, `Tentando registrar`). Isso **não** é indicador preciso de online/offline nem substitui o status `PENDENTE`/`ATUALIZADA` do ESL Manager.
- Botão discreto `Registrar novamente` para ressincronização manual.

Evitar painel de logs dentro da janela, gráficos, configurações extensas, animações, múltiplos temas e dependências externas. `ttk` é aceitável. Pode usar uma fonte comum do sistema, sem baixar fontes.

## 8. Reconexão e limites explícitos

- Antes do primeiro registro bem-sucedido, falhas transitórias podem provocar **retentativa de registro**, sem fazer GET de produto.
- Após registro bem-sucedido, o simulador aguarda `POST /display` do backend; **não** consulta o catálogo, não usa heartbeat e não faz registro periódico.
- Se o simulador fechar e abrir, ele faz novo registro e recebe o **estado atual**, não um histórico de alterações.
- Se a conexão cair **com a janela aberta e já registrada**, o simulador pode preservar o último preço. Sem heartbeat/detecção de rede, **não há como garantir a percepção automática de que a rede voltou**. Para forçar a ressincronização nesse cenário, usar `Registrar novamente` ou reiniciar o simulador. Explicar essa limitação no README; não prometer reconexão automática que o código não implementa.
- Após reinício do processo, a tela começa em `Aguardando atualização` (não persistimos estado em disco), até chegar o primeiro POST.
- O simulador não determina nem exibe `PENDENTE`/`ATUALIZADA`: esses são estados do backend baseados nas confirmações.

## 9. Testes e qualidade

Usar preferencialmente `unittest`, sem `pytest` obrigatório. Os testes automatizados precisam rodar em ambiente headless, sem criar janela Tk:

- Estado inicial sem preço e sem versão aplicada.
- Mensagem válida com produto aplica nome, preço, código e versão.
- Mensagem com `produto: null` limpa exibição.
- Mesmo payload e mesma versão: ACK idempotente.
- Versão antiga e mesma versão com conteúdo diferente: rejeição sem alteração do estado.
- JSON malformado, código errado, preço inválido, versão inválida: erro sem alteração.
- Endpoint `/display` retorna o ACK esperado depois de uma aplicação bem-sucedida; rejeita versões obsoletas/erros corretamente usando dispatcher falso ou equivalente.
- Registro envia campos corretos, aceita sucesso, trata `404`, timeout e erros temporários sem travar o app (servidor HTTP local falso nos testes).
- Testes não devem abrir Internet, não precisar de PostgreSQL, Java nem ESL Manager real.

Comandos de validação sugeridos:

```bash
python3 -m unittest discover -s tests -v
python3 -m compileall -q esl_simulator
python3 -m tkinter  # verificação manual opcional, com ambiente gráfico
```

Realizar teste manual end-to-end quando o ESL Manager estiver disponível, mas **não afirmar integração validada** se apenas os testes isolados passaram.

## 10. README e demonstração

Documentar de forma curta:

1. Finalidade e arquitetura MVC simplificada.
2. Pré-requisitos (Python 3 e Tkinter disponível no SO).
3. Comandos para 1, 2 e 3 instâncias, sem arquivos `.env` obrigatórios.
4. Diferença entre `--listen-host` e `--advertise-host`; exemplo de rede local.
5. Necessidade de cadastrar previamente `ESL001` no ESL Manager.
6. Contrato de registro e de `POST /display` com ACK.
7. Exemplo de `curl` para testar a janela mesmo sem backend, com a observação de que o registro falhará se o manager estiver desligado.
8. Como demonstrar mudança de preço, desassociação, indisponibilidade e novo registro.
9. Limitações: rede local confiável, sem autenticação, heartbeat, preço persistido ou dispositivo físico.

**Segurança para o MVP:** não expor o endpoint HTTP do simulador na Internet. Quando `--listen-host 0.0.0.0` estiver ativo, aceitar apenas uso em LAN confiável. Sem autenticação, qualquer agente com acesso à porta pode tentar enviar dados; o código do dispositivo e o versionamento **não são** mecanismos de autenticação.

## 11. Critérios de aceite

- [ ] Instalo/executo com Python + Tkinter, sem dependências pip.
- [ ] `python3 -m esl_simulator --codigo ESL001 --porta 9001` abre janela e servidor HTTP.
- [ ] `ESL001` se registra automaticamente em `/api/dispositivos/registro` informando código, host e porta.
- [ ] Código desconhecido (`404`) é exibido como erro, sem cadastro automático.
- [ ] `POST /display` válido atualiza a janela e gera ACK `{codigoDispositivo, versao, aplicada: true}`.
- [ ] Preço aparece em reais, código de barras aparece e `produto: null` limpa os campos.
- [ ] Payload inválido, código divergente ou versão antiga não alteram a janela.
- [ ] Reenvio idêntico da mesma versão é seguro.
- [ ] Nenhum componente Tkinter é acessado de thread HTTP.
- [ ] É possível rodar `ESL001`, `ESL002` e `ESL003` em processos/portas separados.
- [ ] Alterar preço no ESL Manager provoca mudança visual sem GET/polling pelo simulador.
- [ ] Fechar/reabrir ou registrar novamente recupera o conteúdo atual; indisponibilidade temporária no registro é tratada.
- [ ] Testes headless, README e encerramento limpo funcionam.

## 12. Regras de trabalho para o Codex

- Trabalhe **somente** neste repositório `esl-simulator`. Não altere ESL Manager, Java, React ou PostgreSQL.
- Leia este arquivo integralmente antes de programar. Se houver arquivos existentes, inspecione `git status` antes de mudar qualquer coisa.
- Implemente **um prompt de cada vez** conforme `prompts.md`; não antecipe funcionalidades das próximas etapas.
- Escreva código legível, Python idiomático e com poucas dependências entre módulos. Preserve identação e nomes claros.
- Prefira solução simples, testável e funcional a arquiteturas grandiosas. Não crie exemplos fictícios de comunicação como se fossem o sistema final.
- Execute os testes compatíveis com cada etapa; informe **comandos realmente executados**, resultados e bloqueios.
- Não declare que o backend real foi integrado se não tiver testado com ele.
- **Não faça commits** sem solicitação explícita. Ao encerrar cada prompt, resuma arquivos alterados e pare.
