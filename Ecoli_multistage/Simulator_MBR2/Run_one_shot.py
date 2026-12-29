"""One-shot test of the extended MBR simulator with acceleration=54000."""

import json
import runpy
import time

import Node_start_simulator
import Node_run_simulator


def run_one_shot(regenerate=True, stop_event=None):
    """Regenerate config (optional), initialise, wait, then run one step."""
    if stop_event is not None and stop_event.is_set():
        return
    if regenerate:
        runpy.run_path('Create_design.py')
    Node_start_simulator.start_sim()
    if stop_event is None:
        time.sleep(1.0)
    else:
        for _ in range(20):
            if stop_event.is_set():
                break
            time.sleep(0.05)
    t1 = time.time()
    Node_run_simulator.run_sim()
    t2 = time.time()
    print('run_sim():', round(t2 - t1, 2), 's')
    with open('SIMULATOR_state.json') as json_file:
        state = json.load(json_file)
    with open('db_simulator.json') as json_file:
        db = json.load(json_file)

    brxtor = '19419'
    config = json.load(open('SIMULATOR_config.json'))
    print('acceleration:', config['acceleration'])
    print('iter:', state['iter'], 'time:', state['time'])
    print('species:', len(config['Species_list']),
          'points/species:', len(state[brxtor]['All']['Xv']['time']))
    print('Xv final:', state[brxtor]['Current']['Xv'])
    print('Dextrine_S final:', state[brxtor]['Current']['Dextrine_S'])
    print('Dextrine_R final:', state[brxtor]['Current']['Dextrine_R'])
    print('Enzyme final:', state[brxtor]['Current']['Enzyme'])
    meas = db[brxtor]['measurements_aggregated']
    for key in ('DOT', 'OD600', 'Cumulated_feed_volume_glucose',
                'Cumulated_feed_volume_dextrine', 'Cumulated_feed_volume_enzyme'):
        print(key, 'samples:', len(meas[key]['measurement_time']))


if __name__ == '__main__':
    run_one_shot()
    from Plot_results import main as plot_main
    plot_main()
