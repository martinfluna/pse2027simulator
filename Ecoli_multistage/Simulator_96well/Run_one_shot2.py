"""One-shot test of the 96-well plate simulator using Load_design (Design_strategy.json)."""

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
        runpy.run_path('Load_design.py')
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

    with open('SIMULATOR_config.json') as json_file:
        config = json.load(json_file)
    with open('SIMULATOR_state.json') as json_file:
        state = json.load(json_file)
    with open('db_simulator.json') as json_file:
        db = json.load(json_file)

    well = config['Brxtor_list'][0]
    print('acceleration:', config['acceleration'])
    print('iter:', state['iter'], 'time:', state['time'])
    print('wells:', len(config['Brxtor_list']),
          'species:', len(config['Species_list']),
          'All points/species:', len(state[well]['All']['Xv']['time']))
    print('Sample Xv/Glucosa/Acetato/GFP:', len(state[well]['Sample']['Xv']['time']))
    print('Sample DOT / DOT_ss:', len(state[well]['Sample']['DOT']['time']), '/',
          len(state[well]['Sample']['DOT_ss']['time']))
    print('Sample pH / pH_ss:', len(state[well]['Sample']['pH']['time']), '/',
          len(state[well]['Sample']['pH_ss']['time']))
    print('Xv final:', state[well]['Current']['Xv'])
    print('Glucose final:', state[well]['Current']['Glucose'])
    print('real DOT / pH:', state[well]['Current']['DOT'], '/', state[well]['Current']['pH'])

    meas = db[well]['measurements_aggregated']
    print('DB DOT / pH (sensores):',
          list(meas['DOT']['DOT'].values())[-1], '/',
          list(meas['pH']['pH'].values())[-1])
    for key in ('OD600', 'DOT', 'pH', 'Glucose', 'Acetate', 'Fluo_GFP'):
        print(key, 'samples:', len(meas[key]['measurement_time']),
              'time [s]:', list(meas[key]['measurement_time'].values())[-1])
    print('cumulated feed key present:', 'Cumulated_feed_volume_glucose' in meas)


if __name__ == '__main__':
    run_one_shot()
    from Plot_results import main as plot_main
    plot_main()
