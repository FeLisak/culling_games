# Desafio de navegação autônoma

## Onde ficou cada coisa

```text
solucao/
├── navigation_with_map.py  # Parte 1: calcula e executa a menor rota
├── maze_mapping.py         # Parte 2: monta o mapa e repete a rota
└── choose_map.py           # Menu para escolher o mapa da Parte 1
docs/prints/                # Imagens dos testes
src/                        # Pacotes do simulador
```

## Como rodei o projeto

Usei Ubuntu 24.04 com ROS 2 Jazzy. Para quem já tem o Jazzy,
o Pygame é o que abre a janela do labirinto. Os outros pacotes abaixo
servem para rodar o `colcon build` e gerar os serviços que os scripts usam.
Para instalar o Jazzy do zero, siga o [guia do ROS 2](https://docs.ros.org/en/jazzy/Installation/Ubuntu-Install-Debs.html).

```bash
sudo apt update
sudo apt install ros-dev-tools ros-jazzy-rosidl-default-generators python3-pygame
```

Com os pacotes instalados, compilei o projeto assim:

```bash
git clone https://github.com/FeLisak/culling_games.git
cd culling_games
source /opt/ros/jazzy/setup.bash
colcon build
```

Antes de rodar os testes, use `source install/setup.bash` na raiz do
projeto. Se abrir outro terminal, rode o mesmo comando nele.

## Devlog

### Lendo o mapa

Comecei olhando o que vinha do `/get_map`. A resposta traz as dimensões
do mapa e todas as células em uma lista. Para procurar as vizinhas, eu
precisava saber a linha e a coluna. Usei a largura do mapa para fazer
essa conta e guardar a posição do robô, a do alvo e as células livres.

### Encontrando o menor caminho

Usei busca em largura (BFS) porque todos os movimentos custam um passo.
A fila mantém as células na ordem em que foram descobertas. Quando a
busca explora uma célula a certa distância da origem, coloca suas vizinhas
livres e ainda não visitadas no fim da fila, um passo mais longe. Assim,
a busca percorre as distâncias em ordem crescente. Se houvesse um caminho
mais curto até o alvo, ele teria aparecido em uma camada anterior.

Na primeira visita a cada célula, o dicionário guarda a célula anterior
e o movimento usado para chegar nela. Para montar a rota, o script começa
no alvo, anota o movimento e volta para a célula anterior. Repete isso
até chegar à origem. Como os comandos foram anotados do último para o
primeiro, o script inverte a lista antes de executar a rota.

### Fazendo o robô andar

Depois de montar a rota, faltava saber se o simulador ia executar os
mesmos passos. Liguei a lista de movimentos ao `/move_command`, um
comando por vez. Na primeira versão, a espera pelo serviço acontecia
a cada chamada. Passei essa espera para o início e mantive duas
conferências durante o teste: se o simulador aceitou cada comando e
se a última posição era a do alvo.

### Testando com a janela aberta

O primeiro teste foi no `test.csv`. O robô chegou em 25 passos, mas na
tela parecia que ele só ia até o ponto vermelho. O caminho tinha uma
curva só. Para a demonstração, troquei para `10.csv`, que tem corredores
e exige 48 passos com 18 mudanças de direção.

Com meio segundo por passo, o teste ficou demorado. Com 0,2 segundo ainda
ficou lento, e com 0,05 segundo mal dava tempo de acompanhar. Fiquei com
0,125 segundo por passo. Assim deu para ver as curvas e a rota levou
cerca de 6,5 segundos.

As capturas abaixo mostram o início, o robô após 24 movimentos e a chegada
em 48 movimentos. Na última imagem, o robô azul ocupa a célula do alvo.

| Início | Após 24 movimentos | Chegada |
| --- | --- | --- |
| ![Robô azul na origem e alvo vermelho no labirinto](docs/prints/10-inicio.png) | ![Robô azul no corredor após 24 movimentos](docs/prints/10-percurso.png) | ![Robô azul na célula do alvo após 48 movimentos](docs/prints/10-chegada.png) |

### Guardando o resultado

Só ver o robô chegar deixava uma dúvida para a próxima etapa. Como
comparar o caminho depois que o robô montar o próprio mapa? A solução foi
salvar a origem, o alvo e os movimentos em JSON após confirmar a chegada.
No `10.csv`, o arquivo registrou os 48 passos até `(14, 14)`.

Chegar ao alvo no `10.csv` mostrava que a rota funcionava naquele
labirinto. Para conferir o tamanho das rotas nos 11 mapas, usei uma
segunda busca que parte do alvo e conta as camadas até chegar à origem.
A distância bateu em todos os mapas, e a conferência no CSV mostrou
que os passos ficavam nas células transitáveis. Também testei com
um alvo isolado para ver se a busca conseguia indicar que não havia rota.

### Organizando a entrega

Quando abri o projeto inteiro no VS Code, foi difícil achar de cara onde
começava a atividade. Por isso, os scripts e as instruções ficaram em
`solucao/`. A Parte 1 passou a rodar com `python3` depois de carregar o
ambiente do simulador. O novo comando foi testado de novo no `10.csv` e
gerou a mesma rota e o JSON.

### Escolhendo o mapa no terminal

Para trocar de mapa, eu precisava abrir o simulador em um terminal e
rodar a busca em outro. Preferi colocar a escolha num menu. Ele lista os
CSV que o simulador já tem instalados, então dá para testar outro mapa
sem decorar o nome do arquivo.

### Como testar a Parte 1

Depois de compilar o workspace, abra o menu na raiz do repositório:

```bash
source install/setup.bash
python3 solucao/choose_map.py
```

Digite o número do mapa que quer usar. O menu lê os arquivos instalados
com o simulador, abre o mapa escolhido e inicia a navegação. Depois de
ver a chegada, feche a janela para voltar ao terminal. Se já tiver aberto
o simulador manualmente, ainda dá para rodar a busca em outro terminal
com o mesmo ambiente ROS 2:

```bash
python3 solucao/navigation_with_map.py
```

Em `10.csv`, o robô chega à célula `(14, 14)` em **48 movimentos**, com uma
pausa de 0,125 segundo entre os passos. Após confirmar a chegada, o script
grava a origem, o alvo, a quantidade de movimentos e a sequência de comandos
em `rota.json`. As coordenadas seguem a ordem `[linha, coluna]`, começando
em zero. O arquivo pode ser usado na comparação com o mapa da Parte 2.
O terminal mostra o tamanho do mapa, a contagem de células transitáveis
e paredes, e a posição do robô depois de cada movimento.

### Explorando com os sensores

Quando passei para a Parte 2, precisei juntar leituras feitas em lugares
diferentes. Se eu guardasse só “parede à esquerda”, essa informação
perderia o sentido assim que o robô saísse dali. Usei a posição inicial
como `(0, 0)` e fui somando os deslocamentos a cada passo. Assim, consigo
guardar a posição de cada célula observada. Registrei as quatro direções
em que o robô anda e deixei fora do JSON aquilo que ainda não foi visto.

Escolhi busca em profundidade (DFS) porque dá para seguir um corredor
e voltar pelo mesmo caminho quando acabam as opções. A lista de passos
guarda como voltar, e o conjunto de células visitadas evita escolher
uma célula já explorada como próximo avanço. Quando a lista fica vazia
e acabam as opções, o robô está de volta ao início.

Entrar no alvo encerra a rodada. Por isso, deixei o robô registrar o
alvo assim que o sensor o enxergasse e só entrar nele na reprodução.
As áreas que só seriam acessíveis passando pelo alvo podem continuar
desconhecidas, já que a rota que estamos conferindo termina ali.

### Conferindo o mapa construído

Só salvar o mapa deixava uma dúvida. Como mostrar que ele já era
suficiente para repetir o caminho? Primeiro, conferi se todos os passos
de `rota.json` passavam por células observadas e transitáveis. Depois,
usei a mesma BFS da Parte 1 para comparar o número de passos. Essa
comparação também funciona se o mapa tiver dois caminhos mínimos
diferentes. Por fim, mandei o robô executar a sequência que estava salva.

No teste com a janela aberta em `10.csv`, o robô fez **780 movimentos de
exploração**, voltou à origem `(1, 1)` e registrou **828 células** no mapa.
Foram 391 células livres, 436 paredes e um alvo. Das 841 células da grade,
13 ficaram desconhecidas.

![Mapa observado com a rota de 48 passos em azul e as células desconhecidas em amarelo](docs/prints/10-mapa-observado.png)

O total de 828 células dizia quanto o robô tinha visto. Para descobrir
onde estavam as 13 que ficaram de fora, montei a imagem com `mapa.json`
e desenhei por cima os passos de `rota.json`. O amarelo marca as células
desconhecidas. A linha azul mostra a rota, do ponto verde ao vermelho.

No mapa construído, a BFS encontrou a mesma distância da Parte 1.
O robô repetiu os **48 movimentos** e chegou em `(14, 14)`. Usei o CSV
após a execução para conferir o que os sensores tinham registrado.
A lógica de exploração também foi conferida nos 11 mapas com leituras
de sensores simuladas.

### Como testar a Parte 2

Primeiro, rode a Parte 1 no mapa escolhido para gerar `rota.json`. Feche
a janela quando o robô chegar. Depois, abra o mesmo mapa novamente na
posição inicial. Para repetir o teste com `10.csv`, use os comandos
abaixo em dois terminais com o workspace carregado, a partir da raiz:

```bash
ros2 run cg maze --map 10.csv
```

```bash
python3 solucao/maze_mapping.py
```

O script salva `mapa.json` com a origem e as células observadas. Cada
célula tem linha e coluna relativas à origem e um valor `f` (livre),
`b` (parede) ou `t` (alvo). Antes de mover o robô até o alvo, o script
confere cada passo de `rota.json` no mapa construído e usa a BFS para
verificar se o comprimento continua mínimo. Por fim, executa exatamente
os comandos salvos na Parte 1 e confirma a chegada.
O terminal mostra a contagem de células observadas por tipo, o total de
movimentos da exploração e a posição do robô a cada passo da reprodução.
