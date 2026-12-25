# FINAL ZONE • CS entre amigos

## Publicar pelo GitHub e Render

1. Extraia o ZIP. Crie um repositório no [GitHub](https://github.com/new). Pode ser privado.
2. No repositório, escolha **Add file → Upload files** ou **uploading an existing file**. Selecione os seis arquivos extraídos e confirme em **Commit changes**. Deixe render.yaml, server.py, requirements.txt, FINAL_ZONE_CS.html, README.md e test_cs.py juntos na raiz.
3. No [Render](https://dashboard.render.com/), escolha **New → Blueprint** e conecte a conta GitHub. Selecione o repositório e a branch onde salvou os arquivos. Use render.yaml, confira o plano e confirme a implantação. Se o nome já estiver ocupado, altere o campo name no YAML para um nome único.
4. Ao aparecer **Live**, abra o endereço HTTPS do serviço. O mesmo link abre o jogo e conecta ao servidor. Para conferir a conexão HTTP, acrescente /fz ao endereço. A resposta deve conter "fz" com valor 1.
5. Abra a seleção de modos, entre em **Sala personalizada**, escolha 2x2, 3x3 ou 4x4 e toque em **Criar sala**. Use **Convidar** ou envie o endereço e o código de cinco caracteres. Todos precisam usar o mesmo servidor. Os jogadores podem trocar de time. O dono pode iniciar quando os dois times estiverem completos.

## Configuração manual opcional

Se preferir **New → Web Service**, conecte o mesmo repositório, deixe Root Directory vazio e use Python 3. O comando de build é `pip install -r requirements.txt` e o de início é `python server.py`. Use /fz para Health Check Path. Escolha uma única instância. A porta vem de PORT. A conexão WebSocket usa /ws. Não precisa de banco de dados, chave de API nem GitHub Pages.

## Regras

- O servidor incluído atende somente às salas CS no Complexo Murado. Os modos locais continuam no HTML. Os demais modos de sala dependem do servidor original.
- A primeira equipe a ganhar 4 rodadas vence. Há 15 segundos para comprar e 100 para lutar. No tempo limite, vence o time com mais sobreviventes, depois maior soma de vida. Empate total não dá ponto.
- Todos voltam com pistola a cada rodada. O saldo acumula até 6.000 moedas. A primeira rodada dá 1.100 e as seguintes dão 2.200, com 300 por eliminação. A loja oferece armas, coletes e capacetes. Sem poderes, jetpack, explosivos ou fogo amigo.
- Uma desconexão durante o combate elimina o jogador naquela rodada. Se a conexão voltar na mesma aba, ele pode retornar na rodada seguinte enquanto a partida estiver ativa. O carregamento inicial espera até dois minutos pelos participantes.
- As salas ficam na memória. Reiniciar ou atualizar o serviço encerra as partidas. O plano gratuito pode demorar para acordar. O servidor usa dados do navegador para posição e acertos. Use em grupos de confiança, sem garantia contra trapaças.

## Testar no computador

Com Python 3.12, na pasta do projeto, execute `python -m pip install -r requirements.txt` e depois `python test_cs.py`. O teste simula jogadores, acelera os tempos e confere as três modalidades. Para jogar, rode `python server.py` e abra http://localhost:8080.

[Guia de Blueprints](https://render.com/docs/infrastructure-as-code) · [WebSockets](https://render.com/docs/websocket) · [Hospedagem gratuita](https://render.com/docs/free)
