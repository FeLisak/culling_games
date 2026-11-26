import json
from collections import deque
from pathlib import Path
from time import sleep


DIRECTIONS = {
    'up': (-1, 0),
    'down': (1, 0),
    'left': (0, -1),
    'right': (0, 1),
}


def shortest_route(walkable, start, target):
    # Explora as células por distância e guarda o caminho de volta até a origem.
    queue = deque([start])
    previous = {start: None}

    while queue:
        current = queue.popleft()
        if current == target:
            break

        row, column = current

        for direction, offset in DIRECTIONS.items():
            row_offset, column_offset = offset
            next_row = row + row_offset
            next_column = column + column_offset
            neighbor = (next_row, next_column)

            if neighbor not in walkable:
                continue

            if neighbor in previous:
                continue

            previous[neighbor] = (current, direction)
            queue.append(neighbor)

    if target not in previous:
        return None

    route = []
    current = target
    while current != start:
        parent, direction = previous[current]
        route.append(direction)
        current = parent

    route.reverse()
    return route


def main():
    # Lê o mapa do simulador, calcula a rota e confirma a chegada do robô.
    import rclpy
    from cg_interfaces.srv import GetMap, MoveCmd

    rclpy.init()
    node = rclpy.create_node('navigation_with_map')
    logger = node.get_logger()

    def call(client, request):
        # Envia o pedido e espera até cinco segundos pela resposta do serviço.
        future = client.call_async(request)
        rclpy.spin_until_future_complete(
            node,
            future,
            timeout_sec=5.0,
        )
        if not future.done():
            raise RuntimeError(f'Sem resposta de {client.srv_name}')
        return future.result()

    try:
        delay_parameter = node.declare_parameter('step_delay', 0.125)
        delay = delay_parameter.value

        file_parameter = node.declare_parameter('route_file', 'rota.json')
        route_file = file_parameter.value

        map_service = node.create_client(GetMap, 'get_map')
        move_service = node.create_client(MoveCmd, 'move_command')

        for service in (map_service, move_service):
            if not service.wait_for_service(timeout_sec=5.0):
                raise RuntimeError(f'Serviço indisponível: {service.srv_name}')

        map_request = GetMap.Request()
        response = call(map_service, map_request)
        rows, cols = response.occupancy_grid_shape
        cells = response.occupancy_grid_flattened

        expected_size = rows * cols
        cell_count = len(cells)
        if expected_size == 0 or cell_count != expected_size:
            raise ValueError('Dimensões do mapa inválidas')

        robot_count = cells.count('r')
        target_count = cells.count('t')
        if robot_count != 1 or target_count != 1:
            raise ValueError(
                'O mapa deve conter um robô e um alvo. Reinicie o labirinto.'
            )

        robot_index = cells.index('r')
        target_index = cells.index('t')
        start = divmod(robot_index, cols)
        target = divmod(target_index, cols)
        walkable = set()
        for index, cell in enumerate(cells):
            if cell != 'b':
                position = divmod(index, cols)
                walkable.add(position)

        route = shortest_route(walkable, start, target)
        if route is None:
            raise RuntimeError('Alvo inalcançável a partir da posição atual')

        move_count = len(route)
        moves_text = ' '.join(route)
        wall_count = cell_count - len(walkable)
        logger.info(
            f'Mapa: {rows} linhas x {cols} colunas, '
            f'{len(walkable)} células transitáveis e {wall_count} paredes.'
        )
        logger.info(f'Origem: {start}. Alvo: {target}.')
        logger.info(f'Rota mínima ({move_count} movimentos): {moves_text}')

        position = start
        for step, direction in enumerate(route, start=1):
            if delay > 0:
                sleep(delay)

            request = MoveCmd.Request(direction=direction)
            result = call(move_service, request)
            if not result.success:
                raise RuntimeError(f'Movimento {direction} falhou')

            position = tuple(result.robot_pos)
            logger.info(f'Passo {step}/{move_count}: {direction} -> {position}')

        if position != target:
            raise RuntimeError(
                f'O robô terminou em {position}, mas o alvo está em {target}'
            )

        logger.info(f'Alvo alcançado em {target}')

        if route_file:
            route_data = {
                'start': start,
                'target': target,
                'move_count': move_count,
                'moves': route,
            }
            route_json = json.dumps(route_data, indent=2)
            output_path = Path(route_file)
            output_path.write_text(route_json + '\n', encoding='utf-8')
            logger.info(f'Rota salva em {route_file}')

        return 0
    except (OSError, RuntimeError, ValueError) as error:
        logger.error(str(error))
        return 1
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    raise SystemExit(main())
