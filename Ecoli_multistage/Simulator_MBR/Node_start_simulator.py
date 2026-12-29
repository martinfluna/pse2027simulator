"""Initialise the MBR simulator (based on ../Node_start_emulator.py).

Creates SIMULATOR_state.json, SIMULATOR_design.json and db_simulator.json
from SIMULATOR_config.json. The old db_emulator_template_new.json template is
not needed: the db structure is built here.
"""

import numpy as np
import json
import time


def start_sim():
    with open('SIMULATOR_config.json') as json_file:
        SIMULATOR_config = json.load(json_file)

    brxtor_list = SIMULATOR_config['Brxtor_list']
    species_list = SIMULATOR_config['Species_list']

    SIMULATOR_state = {'time_absolute': time.time(), 'time': 0, 'iter': 0}
    SIMULATOR_design = {'time_start_absolute': SIMULATOR_state['time_absolute']}
    SIMULATOR_db = {}

    for i1 in brxtor_list:
        # State
        SIMULATOR_state[i1] = {'All': {}, 'Sample': {}, 'Current': {}}
        for i2 in species_list:
            SIMULATOR_state[i1]['All'][i2] = {
                'time': [0], 'Value': [SIMULATOR_config[i1]['IC'][i2]]}
            SIMULATOR_state[i1]['Sample'][i2] = {'time': [], 'Value': []}
            SIMULATOR_state[i1]['Current'][i2] = SIMULATOR_config[i1]['IC'][i2]

        # Design
        SIMULATOR_design[i1] = {}
        SIMULATOR_design[i1]['Pulses'] = {
            'time_pulse': SIMULATOR_config[i1]['Pulse_profile']['time_pulse'],
            'Feed_pulse': SIMULATOR_config[i1]['Pulse_profile']['Feed_pulse'],
            'time_sample': SIMULATOR_config[i1]['time_sample']['Xv'],
            'time_pH_profile': SIMULATOR_config[i1]['Pulse_profile']['pH_profile'],
        }
        SIMULATOR_design[i1]['time_sample'] = {}
        for i2 in SIMULATOR_config['Species_list']:
            SIMULATOR_design[i1]['time_sample'][i2] = SIMULATOR_config[i1]['time_sample'][i2]

        SIMULATOR_design[i1]['Glucose_feed'] = SIMULATOR_config[i1]['Glucose_feed']
        SIMULATOR_design[i1]['Induction_time'] = SIMULATOR_config[i1]['Induction_time']
        SIMULATOR_design[i1]['Inductor_conc'] = SIMULATOR_config[i1]['Inductor_conc']
        SIMULATOR_design[i1]['pH_setpoint'] = SIMULATOR_config[i1]['pH_setpoint']
        SIMULATOR_design[i1]['T_setpoint'] = SIMULATOR_config[i1]['T_setpoint']

        # db_simulator: setpoints (profiles) + empty measurements
        SIMULATOR_db[i1] = {'setpoints': {}, 'measurements_aggregated': {}}
        profile_keys = {
            'Feed_glc_cum_setpoints': ('time_pulse', 'Feed_pulse'),
        }
        for key, (time_key, feed_key) in profile_keys.items():
            tsf = SIMULATOR_design[i1]['Pulses'][time_key]
            F = np.cumsum(SIMULATOR_design[i1]['Pulses'][feed_key])
            SIMULATOR_db[i1]['setpoints'][key] = {
                'setpoint_time': {str(i5): tsf[i5] * 3600 for i5 in range(len(tsf))},
                key: {str(i5): F[i5] for i5 in range(len(F))},
            }

        measurement_keys = ['OD600', 'DOT', 'pH'] + [
            s for s in species_list
            if s not in ('Xv', 'DOT', 'pH', 'DOT_ss', 'pH_ss')
        ] + [
            'Cumulated_feed_volume_glucose',
        ]
        for key in measurement_keys:
            SIMULATOR_db[i1]['measurements_aggregated'][key] = {
                'measurement_time': {}, key: {},
            }

    with open('SIMULATOR_state.json', "w") as outfile:
        json.dump(SIMULATOR_state, outfile)
    with open('SIMULATOR_design.json', "w") as outfile:
        json.dump(SIMULATOR_design, outfile)
    with open('db_simulator.json', "w") as outfile:
        json.dump(SIMULATOR_db, outfile)
