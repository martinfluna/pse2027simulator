"""Child process shared by all 4 setups.

Run from the root Web_app:
    python3 Web_app/runner.py <setup> <payload.json> [--no-run]

Steps (always executed with cwd = Simulator_<setup>):
    1. Load_design.py       -> SIMULATOR_config.json (from Design_strategy.json + SIMULATOR_params.json)
    2. patch config         -> acceleration, step_minutes, experiment_duration, parallel_mp_context
    3. Run_loop.run_simulator(...) unless --no-run
"""

import json
import os
import runpy
import sys

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    setup = sys.argv[1]
    payload_file = sys.argv[2]
    no_run = '--no-run' in sys.argv

    with open(payload_file) as f:
        payload = json.load(f)

    sim_dir = os.path.join(ROOT_DIR, 'Simulator_' + setup)
    os.chdir(sim_dir)
    sys.path.insert(0, sim_dir)

    # 1) Load_design.py builds SIMULATOR_config.json in this folder
    runpy.run_path('Load_design.py')

    # 2) Patch runtime values (Load_design.py has acceleration=54000 and t_duration=14 hardcoded)
    with open('SIMULATOR_config.json') as f:
        config = json.load(f)
    config['acceleration'] = float(payload.get('acceleration', config['acceleration']))
    config['step_minutes'] = float(payload.get('step_minutes', 1.0))
    config['experiment_duration'] = float(payload.get('t_duration', config['experiment_duration']))
    config['parallel_mp_context'] = 'forkserver'
    with open('SIMULATOR_config.json', 'w') as f:
        json.dump(config, f)

    if no_run:
        print('Config generada para %s (sin ejecutar simulador)' % setup, flush=True)
        return

    # 3) Run the simulator using the same loop as the per-setup web app
    import Run_loop
    Run_loop.run_simulator(regenerate_config=False,
                           step_minutes=config['step_minutes'])
    print('Simulacion finalizada para %s' % setup, flush=True)


if __name__ == '__main__':
    main()
