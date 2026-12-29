"""One-shot test of the fed-batch simulator using Load_design (Design_strategy.json)."""

import json
import runpy
import time

import Node_run_simulator
import Node_start_simulator


def run_one_shot(regenerate=True, stop_event=None):
    """Regenerate config (optional), initialise, wait, then run one step."""
    if stop_event is not None and stop_event.is_set():
        return
    if regenerate:
        runpy.run_path('Load_design.py')
    Node_start_simulator.start_sim()
    if stop_event is None:
        time.sleep(1.0)
    else:
        stop_event.wait(1.0)
        if stop_event.is_set():
            return
    t1 = time.time()
    Node_run_simulator.run_sim()
    t2 = time.time()

    with open('SIMULATOR_config.json') as json_file:
        config = json.load(json_file)
    with open('SIMULATOR_state.json') as json_file:
        state = json.load(json_file)
    with open('db_simulator.json') as json_file:
        db = json.load(json_file)

    brxtor = config['Brxtor_list'][0]
    print('run_sim():', round(t2 - t1, 2), 's')
    print('acceleration:', config['acceleration'])
    print('iter:', state['iter'], 'time:', state['time'])
    print('reactors:', len(config['Brxtor_list']),
          'species:', len(config['Species_list']))
    print('Xv final:', state[brxtor]['Current']['Xv'])
    print('Volume final:', state[brxtor]['Current']['Volume'])
    print('real DOT / pH:', state[brxtor]['Current']['DOT'],
          '/', state[brxtor]['Current']['pH'])
    meas = db[brxtor]['measurements_aggregated']
    print('Cumulated_feed_volume_glucose points:',
          len(meas['Cumulated_feed_volume_glucose']['measurement_time']))


if __name__ == '__main__':
    run_one_shot()
    from Plot_results import main as plot_main
    plot_main()
