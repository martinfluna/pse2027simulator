"""Initialise state, design and db for the extended MBR simulator.

Based on ../Node_start_simulator.py; adds dextrine/enzyme species and feeds.
The db structure is built here (no external template needed).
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
        pulses = SIMULATOR_config[i1]['Pulse_profile']
        SIMULATOR_design[i1]['Pulses'] = {
            'time_pulse': pulses['time_pulse'],
            'Feed_pulse': pulses['Feed_pulse'],
            'time_dextrine': pulses['time_dextrine'],
            'Feed_dextrine': pulses['Feed_dextrine'],
            'time_enzyme': pulses['time_enzyme'],
            'Feed_enzyme': pulses['Feed_enzyme'],
            'time_pH_profile': pulses['pH_profile'],
        }
        SIMULATOR_design[i1]['time_sample'] = {}
        for i2 in SIMULATOR_config['Species_list']:
            SIMULATOR_design[i1]['time_sample'][i2] = SIMULATOR_config[i1]['time_sample'][i2]

        SIMULATOR_design[i1]['Glucose_feed'] = SIMULATOR_config[i1]['Glucose_feed']
        SIMULATOR_design[i1]['Dextrine_feed'] = SIMULATOR_config[i1]['Dextrine_feed']
        SIMULATOR_design[i1]['Enzyme_feed'] = SIMULATOR_config[i1]['Enzyme_feed']
        SIMULATOR_design[i1]['Induction_time'] = SIMULATOR_config[i1]['Induction_time']
        SIMULATOR_design[i1]['Inductor_conc'] = SIMULATOR_config[i1]['Inductor_conc']
        SIMULATOR_design[i1]['pH_setpoint'] = SIMULATOR_config[i1]['pH_setpoint']
        SIMULATOR_design[i1]['T_setpoint'] = SIMULATOR_config[i1]['T_setpoint']

        # db_simulator: setpoints (profiles) + empty measurements
        SIMULATOR_db[i1] = {'setpoints': {}, 'measurements_aggregated': {}}
        profile_keys = {
            'Feed_glc_cum_setpoints': ('time_pulse', 'Feed_pulse'),
            'Feed_dextrine_cum_setpoints': ('time_dextrine', 'Feed_dextrine'),
            'Feed_enzyme_cum_setpoints': ('time_enzyme', 'Feed_enzyme'),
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
            'Cumulated_feed_volume_dextrine',
            'Cumulated_feed_volume_enzyme',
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
