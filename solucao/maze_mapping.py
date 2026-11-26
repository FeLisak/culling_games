from collections import Counter
import json
from pathlib import Path
from time import monotonic, sleep

from navigation_with_map import DIRECTIONS, shortest_route


OPPOSITE = {'up': 'down', 'down': 'up', 'left': 'right', 'right': 'left'}


def neighbor(position, direction):
    # Calcula a posição de uma célula vizinha em relação à origem da exploração.
    row, column = position
    row_offset, column_offset = DIRECTIONS[direction]
    return row + row_offset, column + column_offset


def explore(read_sensors, move):
    # Explora por profundidade e desfaz os passos ao chegar a um beco sem saída.
    position = (0, 0)
    cells = {position: 'f'}
    visited = {position}
    history = []

    while True:
        sensors = read_sensors()
        for direction in DIRECTIONS:
            cell = neighbor(position, direction)
            cells[cell] = getattr(sensors, direction)

        for direction in DIRECTIONS:
            cell = neighbor(position, direction)
            if cells[cell] == 'f' and cell not in visited:
                move(direction)
                position = cell
                visited.add(cell)
                history.append(direction)
                break
        else:
            if not history:
                return cells

            direction = OPPOSITE[history.pop()]
            move(direction)
            position = neighbor(position, direction)


def check_route(cells, reference):
    # Confere os passos salvos e calcula a menor rota usando só as células observadas.
    start_row, start_column = reference['start']
    target_row, target_column = reference['target']
    target = (target_row - start_row, target_column - start_column)
    if cells.get(target) != 't':
        raise ValueError('O alvo da rota de referência não foi encontrado. Confira o mapa.')

    walkable = set()
    for cell, value in cells.items():
        if value in ('f', 't'):
            walkable.add(cell)

    position = (0, 0)
    for direction in reference['moves']:
        position = neighbor(position, direction)
        if position not in walkable:
            raise ValueError(f'A rota de referência passa por uma célula inválida: {position}')

    shortest = shortest_route(walkable, (0, 0), target)
    if shortest is None or position != target or len(reference['moves']) != len(shortest):
        raise ValueError('A rota de referência não corresponde à menor rota no mapa observado.')


def main():
    # Liga a exploração aos sensores do ROS 2 e reproduz a rota depois da conferência.
    import rclpy
    from cg_interfaces.msg import RobotSensors
    from cg_interfaces.srv import MoveCmd
    from rclpy.qos import QoSProfile, ReliabilityPolicy

    rclpy.init()
    node = rclpy.create_node('maze_mapping')
    logger = node.get_logger()
    readings = []

    def record_sensors(message):
        # Guarda cada leitura recebida enquanto o nó processa as mensagens.
        readings.append(message)

    def read_sensors():
        # Descarta a primeira leitura, que pode ter ficado na fila antes do movimento.
        readings.clear()
        deadline = monotonic() + 5
        while len(readings) < 2:
            remaining = deadline - monotonic()
            if remaining <= 0:
                raise RuntimeError('Sem leitura dos sensores.')
            rclpy.spin_once(node, timeout_sec=remaining)
        return readings[-1]

    def move(direction):
        # Envia um passo ao simulador e confere a posição devolvida pelo serviço.
        nonlocal position, movement_count
        request = MoveCmd.Request(direction=direction)
        future = move_service.call_async(request)
        rclpy.spin_until_future_complete(node, future, timeout_sec=5)
        if not future.done():
            raise RuntimeError('Sem resposta do serviço de movimento.')

        response = future.result()
        expected = neighbor(position, direction)
        if not response.success or tuple(response.robot_pos) != expected:
            raise RuntimeError('Movimento inesperado. Confira o mapa e a posição inicial.')
        position = expected
        movement_count += 1

    try:
        reference = json.loads(Path('rota.json').read_text(encoding='utf-8'))
        position = tuple(reference['start'])
        movement_count = 0
        move_service = node.create_client(MoveCmd, 'move_command')
        if not move_service.wait_for_service(timeout_sec=5):
            raise RuntimeError('Abra o simulador no mesmo mapa usado na Parte 1.')

        qos = QoSProfile(depth=1, reliability=ReliabilityPolicy.BEST_EFFORT)
        node.create_subscription(
            RobotSensors,
            '/culling_games/robot_sensors',
            record_sensors,
            qos,
        )

        logger.info('Explorando o labirinto com os sensores.')
        cells = explore(read_sensors, move)
        cell_counts = Counter(cells.values())
        logger.info(
            f'Mapa observado: {len(cells)} células '
            f'({cell_counts["f"]} livres, {cell_counts["b"]} paredes '
            f'e {cell_counts["t"]} alvo).'
        )
        logger.info(f'Exploração: {movement_count} movimentos. Retorno à origem: {position}.')
        map_data = {
            'origin': reference['start'],
            'cells': [
                [row, column, value]
                for (row, column), value in sorted(cells.items())
            ],
        }
        Path('mapa.json').write_text(
            json.dumps(map_data, indent=2) + '\n',
            encoding='utf-8',
        )

        check_route(cells, reference)
        moves = reference['moves']
        route_length = len(moves)
        logger.info(f'Mapa salvo em mapa.json. Repetindo a rota de {route_length} passos.')
        for step, direction in enumerate(moves, start=1):
            sleep(0.125)
            move(direction)
            logger.info(f'Passo {step}/{route_length}: {direction} -> {position}')

        logger.info(f'Rota da Parte 1 reproduzida. Alvo alcançado em {position}.')
        return 0
    except (OSError, KeyError, RuntimeError, ValueError) as error:
        logger.error(str(error))
        return 1
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    raise SystemExit(main())
