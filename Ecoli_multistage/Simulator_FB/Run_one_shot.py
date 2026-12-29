"""One-shot test of the MBR simulator with acceleration=54000."""

import json
import runpy
import time

import Node_start_simulator
import Node_run_simulator


def run_one_shot(regenerate=True, stop_event=None):
    # Regenerate the config by default so the test uses the current design.
    # The web app generates SIMULATOR_config.json itself and passes False.
    if stop_event is not None and stop_event.is_set():
        return
    if regenerate:
        runpy.run_path('Create_design.py')
    Node_start_simulator.start_sim()
    # 1 s real time = 15 h simulated at acceleration=54000. Check the stop
    # flag while waiting so a request can shorten the simulated interval.
    if stop_event is None:
        time.sleep(1.0)
    else:
        for _ in range(20):
            if stop_event.is_set():
                break
            time.sleep(0.05)
    t1=time.time()
    Node_run_simulator.run_sim()
    t2=time.time()
    print(t2-t1)
    with open('SIMULATOR_state.json') as json_file:
        state = json.load(json_file)
    with open('db_simulator.json') as json_file:
        db = json.load(json_file)

    brxtor = '19419'
    print('acceleration:', json.load(open('SIMULATOR_config.json'))['acceleration'])
    print('iter:', state['iter'], 'time:', state['time'])
    print('Xv final:', state[brxtor]['Current']['Xv'])
    print('DOT samples:', len(db[brxtor]['measurements_aggregated']['DOT']['measurement_time']))
    print('OD600 samples:', len(db[brxtor]['measurements_aggregated']['OD600']['measurement_time']))
    feed_db = db[brxtor]['measurements_aggregated']['Cumulated_feed_volume_glucose']
    print('Glucose feed points:', len(feed_db['measurement_time']))
    print('Volume final:', state[brxtor]['All']['Volume']['Value'][-1])
    print('Cumulated feed final:', list(feed_db['Cumulated_feed_volume_glucose'].values())[-1])


if __name__ == '__main__':
    run_one_shot()
    from Plot_results import main as plot_main
    plot_main()