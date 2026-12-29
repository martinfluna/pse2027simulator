"""Run one MBR simulator step (based on ../Node_run_emulator.py)."""

import json
import multiprocessing as mp
import time

import method_simulator


def run_sim():
    with open('SIMULATOR_state.json') as json_file:
        SIMULATOR_state = json.load(json_file)
    with open('SIMULATOR_design.json') as json_file:
        SIMULATOR_design = json.load(json_file)
    with open('SIMULATOR_config.json') as json_file:
        SIMULATOR_config = json.load(json_file)

    time_final_absolute = time.time()

    time_initial_absolute = SIMULATOR_state['time_absolute']
    time_start_absolute = SIMULATOR_design['time_start_absolute']
    time_initial = SIMULATOR_config['acceleration'] * (
        time_initial_absolute - time_start_absolute) / 3600
    time_final = min(SIMULATOR_config['acceleration'] * (
        time_final_absolute - time_start_absolute) / 3600,
        SIMULATOR_config['experiment_duration'])
    # At high acceleration the elapsed wall time can exceed the whole
    # experiment; never integrate backwards.
    time_initial = min(time_initial, time_final)

    # if SIMULATOR_config['acceleration'] == 60:
    #     time_initial = round(time_initial)
    #     time_final = round(time_final)

    SIMULATOR_state['time_absolute'] = time_final_absolute
    SIMULATOR_state['time'] = time_final
    SIMULATOR_state['iter'] = SIMULATOR_state['iter'] + 1
    print('Time final', time_final)

    # READ FEEDING PROFILE from db_simulator (no feed in this simulator)
    if SIMULATOR_config.get('feed_enabled', True):
        SIMULATOR_design = method_simulator.read(
            'db_simulator.json', SIMULATOR_design, SIMULATOR_config)
    # METHOD SIMULATION
    
    # NEW_SIMULATOR_state = method_simulator.simulate(
    #     time_initial, time_final, SIMULATOR_state, SIMULATOR_design, SIMULATOR_config)
    
    mp_context_name = SIMULATOR_config.get('parallel_mp_context')
    mp_context = mp.get_context(mp_context_name) if mp_context_name else None
    NEW_SIMULATOR_state = method_simulator.simulate_parallel(
        time_initial, time_final, SIMULATOR_state, SIMULATOR_design, SIMULATOR_config,
        mp_context=mp_context)
    
    # METHOD OBSERVATION
    NEW_SIMULATOR_state = method_simulator.sample(
        time_initial, time_final, NEW_SIMULATOR_state, SIMULATOR_design, SIMULATOR_config)
    # WRITE
    method_simulator.write(
        'db_simulator.json', time_initial, time_final,
        NEW_SIMULATOR_state, SIMULATOR_design, SIMULATOR_config)

    with open('SIMULATOR_state.json', "w") as outfile:
        json.dump(NEW_SIMULATOR_state, outfile)
