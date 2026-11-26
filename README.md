# Desafio de navegação autônoma

## Estrutura do projeto

```text
.
├── solucao/
│   ├── choose_map.py
│   └── navigation_with_map.py
├── docs/
│   └── prints/
├── src/
│   ├── cg/
│   ├── cg_interfaces/
│   └── cg_teleop/
└── lobotomy_kaisen/
```

- [`solucao/choose_map.py`](solucao/choose_map.py) lista os mapas no terminal
  e abre o escolhido para testar a navegação.
- [`solucao/navigation_with_map.py`](solucao/navigation_with_map.py) lê o mapa,
  encontra a menor rota com BFS e envia os movimentos ao simulador.
- `src/` reúne o simulador (`cg`), as mensagens e os serviços ROS 2
  (`cg_interfaces`) e o controle manual (`cg_teleop`).
- `lobotomy_kaisen/` guarda as imagens usadas pelo simulador.
- `docs/prints/` reúne as capturas do teste da Parte 1.

[Como testar a Parte 1](#como-testar-a-parte-1)

## Diário de desenvolvimento

### Lendo o mapa

A primeira coisa foi entender o que o simulador devolve. O `/get_map`
entrega uma lista com todas as células. Com a largura do mapa, o script
descobre a linha e a coluna de cada item. Daí saem a posição do robô,
a posição do alvo e as células por onde ele pode passar.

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

Com a rota pronta, o script usa `/move_command` para enviar um passo por
vez. A primeira versão esperava pelo serviço a cada chamada. Ficou mais
simples esperar pelos serviços no começo, conferir se cada comando foi
aceito e comparar a posição final com a do alvo.

### Deixando o código mais fácil de ler

Cada função tem um comentário curto em português explicando seu papel.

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

### Como testar a Parte 1

Com o ROS 2 carregado, rode `colcon build` na raiz do repositório para
compilar o workspace pela primeira vez. Depois, a cada novo terminal,
carregue o workspace e abra o menu:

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

A busca em largura (BFS) usa uma fila para explorar as células por distância
crescente e guarda o movimento usado na primeira visita a cada célula. Como
cada movimento ortogonal custa um passo, a primeira rota encontrada até o
alvo tem comprimento mínimo. Para uma grade de `L` linhas e `C` colunas, tempo
e memória são `O(L × C)` no pior caso.

### Guardando o resultado

Só ver o robô chegar deixava uma dúvida para a próxima etapa. Como
comparar o caminho depois que o robô montar o próprio mapa? A solução foi
salvar a origem, o alvo e os movimentos em JSON após confirmar a chegada.
No `10.csv`, o arquivo registrou os 48 passos até `(14, 14)`.

Também foi feita uma conferência nos 11 mapas. Uma segunda busca partiu
do alvo e contou quantas camadas precisava percorrer até a origem. Essa
distância bateu com o tamanho da rota em todos eles. Cada passo também
foi conferido no CSV. Num caso separado, com o alvo isolado, a busca
informou que não havia caminho.

### Organizando a entrega

Quando abri o projeto inteiro no VS Code, foi difícil achar de cara onde
começava a atividade. Por isso, os scripts e as instruções ficaram em
`solucao/`. A Parte 1 passou a rodar com `python3` depois de carregar o
ambiente do simulador. O novo comando foi testado de novo no `10.csv` e
gerou a mesma rota e o JSON.

### Escolhendo o mapa no terminal

Até aqui, o teste usava dois terminais e o nome do mapa ia no comando do
simulador. O menu passou a mostrar os CSV disponíveis e a abrir o mapa
escolhido antes de iniciar a mesma busca. Assim dá para repetir o teste
com outro labirinto a partir de um comando.
