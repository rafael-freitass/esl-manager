# Simulador de etiqueta eletrônica

O simulador representa uma etiqueta eletrônica em uma janela de desktop. Ele
recebe do backend o produto que deve exibir e responde quando aplica uma
atualização. Isso permite demonstrar o fluxo do ESL Manager sem uma etiqueta
física.

[Visão geral do projeto](../README.md) · [Backend](../backend/README.md) · [Frontend](../frontend/README.md)

## O que é necessário

- Python 3.10 ou superior.
- Tkinter e um ambiente gráfico para abrir a janela. Em algumas distribuições
  Linux, Tkinter precisa ser instalado pelo sistema, geralmente pelo pacote
  `python3-tk`.
- O backend do ESL Manager em execução na mesma máquina para o teste local.

O simulador usa apenas a biblioteca padrão do Python; não é necessário instalar
pacotes com `pip`.

## Teste local completo

Primeiro, inicie o PostgreSQL e o backend conforme o
[guia do backend](../backend/README.md). Inicie também o
[frontend](../frontend/README.md). Depois:

1. No frontend, cadastre um produto.
2. Cadastre uma etiqueta com o código de dispositivo `ESL001`.
3. Em um terminal, entre na pasta `esl-simulator/` e inicie:

   ```bash
   python3 -m esl_simulator --codigo ESL001 --porta 9001
   ```

4. Aguarde a mensagem **Registrada** na janela. O simulador informa ao backend
   que está disponível em `127.0.0.1:9001`.
5. No frontend, associe o produto à etiqueta. A janela do simulador deve mostrar
   nome, preço e código de barras; o estado da etiqueta deve chegar a
   **Atualizada**.
6. Altere o preço e confira a atualização. Depois desassocie o produto e
   confira a mensagem **Sem produto associado**.

Backend e simulador usam `127.0.0.1` por padrão, então este comando é para quando
os dois executam na mesma máquina. Para trocar o código da etiqueta, informe o
novo código no campo da janela e clique em **Aplicar código**. O código precisa
estar cadastrado no frontend. Aplicar novamente o mesmo código solicita novo
registro sem apagar o conteúdo atual.

## Executar mais de uma etiqueta

Cada processo do simulador representa uma etiqueta e precisa de uma porta
diferente. Cadastre os códigos `ESL002` e `ESL003` no frontend e execute cada
instância em seu próprio terminal, ainda na pasta `esl-simulator/`:

```bash
python3 -m esl_simulator --codigo ESL002 --porta 9002
python3 -m esl_simulator --codigo ESL003 --porta 9003
```

As janelas e seus conteúdos são independentes. Fechar uma janela encerra aquela
instância.

## Usar em computadores diferentes

O host informado ao backend precisa ser alcançável **pelo computador onde o
backend está rodando**. Para uma rede local, use o IP privado do computador do
simulador e permita conexões na porta escolhida pelo firewall. Exemplo:

```bash
python3 -m esl_simulator --codigo ESL001 --porta 9001 \
  --listen-host 0.0.0.0 \
  --advertise-host 192.168.1.10 \
  --manager-url http://192.168.1.20:8080
```

Troque `192.168.1.10` pelo IP do computador que executa o simulador e
`192.168.1.20` pelo IP do backend. `0.0.0.0` faz o simulador escutar pelas
interfaces de rede disponíveis; esse endereço não é o endereço anunciado ao
backend. O backend aceita endereços locais, como loopback e IPs privados, e não
aceita IP público ou nome DNS arbitrário.

## O que o simulador faz

- Inicia um servidor HTTP em `POST /display`.
- Registra o código, host e porta no endpoint
  `POST /api/dispositivos/registro` do backend.
- Atualiza a janela somente quando recebe uma versão válida e mais recente.
- Responde ao backend com o código, a versão e `"aplicada": true` depois de
  aplicar a atualização.
- Mantém o conteúdo em memória enquanto a janela está aberta; não consulta o
  banco nem busca preços periodicamente.

Se o backend estiver temporariamente indisponível, o simulador tenta registrar
novamente. Se o backend responder `404`, o código ainda não foi cadastrado: crie
a etiqueta no frontend e clique em **Aplicar código** para tentar de novo.

Para uma requisição de atualização, o backend envia um JSON deste formato:

```json
{
  "codigoDispositivo": "ESL001",
  "versao": 1,
  "produto": {
    "codigoBarras": "7891234567890",
    "nome": "Arroz Branco 5 kg",
    "preco": 24.9
  }
}
```

Para limpar a etiqueta, `produto` é `null`. O preço é enviado como número; o
simulador o exibe em reais, por exemplo `R$ 24,90`.

## Opções de inicialização

| Opção | Padrão | Significado |
| --- | --- | --- |
| `--codigo` | Sem código | Código inicial. Também pode ser informado na janela. |
| `--porta` | Obrigatória | Porta HTTP usada pelo simulador. |
| `--manager-url` | `http://127.0.0.1:8080` | Endereço do backend, sem caminho da API. |
| `--listen-host` | `127.0.0.1` | Interface de rede onde o simulador recebe conexões. |
| `--advertise-host` | `127.0.0.1` | Endereço que o simulador informa ao backend. |

## Problemas comuns

- **A janela diz que a etiqueta não está cadastrada:** cadastre o código no
  frontend e clique em **Aplicar código** novamente.
- **A etiqueta fica aguardando registro:** confira se o backend está rodando e
  se `--manager-url` aponta para ele.
- **O registro funciona, mas o produto não aparece:** confira se o código da
  etiqueta no frontend é igual ao código da janela e se o backend consegue
  acessar o host e a porta anunciados.
- **A porta não inicia:** escolha outra porta livre e use-a também no comando de
  inicialização.
- **Não há janela:** execute em um computador com ambiente gráfico e confirme
  que Tkinter está instalado para essa versão do Python.

## Organização do código

- `model.py`: valida código, conteúdo e versões recebidas.
- `view.py`: desenha e atualiza a janela.
- `controller.py`: aplica as atualizações na thread da interface.
- `http_server.py`: recebe as requisições do backend.
- `manager_client.py`: registra o simulador no backend.
- `config.py` e `__main__.py`: leem as opções e iniciam/encerram a aplicação.

O projeto foi desenvolvido com auxílio do ChatGPT. As decisões e a revisão final
do código são de responsabilidade do autor.
