import os
import subprocess
import sys
from pathlib import Path

def choose_map(maps):
    # Mostra os mapas instalados e repete a pergunta até receber uma opção válida.
    for number, map_file in enumerate(maps, start=1):
        print(f'{number}. {map_file.name}')

    while True:
        answer = input('Escolha o número do mapa: ')
        try:
            number = int(answer)
        except ValueError:
            number = 0

        if 1 <= number <= len(maps):
            return maps[number - 1]

        print('Digite um número da lista.')


def main():
    # Abre o mapa escolhido e deixa a janela disponível após a chegada.
    try:
        from ament_index_python.packages import (
            get_package_prefix,
            get_package_share_directory,
        )

        package_dir = get_package_share_directory('cg')
        maps_dir = Path(package_dir) / 'maps'
        maps = sorted(maps_dir.glob('*.csv'), key=lambda path: path.name.zfill(12))
        if not maps:
            print('Nenhum mapa encontrado no pacote cg.')
            return 1

        map_file = choose_map(maps)
        print(f'Abrindo {map_file.name}...', flush=True)

        namespace = f'/maze_{os.getpid()}'
        ros_args = ['--ros-args', '-r', f'__ns:={namespace}']
        package_prefix = Path(get_package_prefix('cg'))
        maze = package_prefix / 'lib' / 'cg' / 'maze'
        maze_command = [str(maze), '--map', map_file.name]
        script = Path(__file__).with_name('navigation_with_map.py')
        navigation_command = [sys.executable, str(script)]

        simulator = subprocess.Popen(maze_command + ros_args)
        try:
            navigation = subprocess.run(navigation_command + ros_args)
            if navigation.returncode != 0:
                return 1

            print('Feche a janela do simulador para sair.', flush=True)
            return simulator.wait()
        finally:
            if simulator.poll() is None:
                simulator.terminate()
                simulator.wait()
    except (EOFError, KeyboardInterrupt):
        print('\nTeste encerrado.')
        return 130
    except (ImportError, LookupError, OSError) as error:
        print(f'Não foi possível abrir o simulador: {error}')
        print('Na raiz do repositório, rode source install/setup.bash.')
        print('Se install/ ainda não existir, rode colcon build primeiro.')
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
