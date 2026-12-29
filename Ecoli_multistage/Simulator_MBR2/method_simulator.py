"""Simulator methods for the extended MBR model.

Based on ../method_simulator.py. Adds dextrine/enzyme feeds and measurements;
simulate()/simulate_parallel(), sample() and write() keep the same structure.
"""

from copy import deepcopy
from concurrent.futures import ProcessPoolExecutor
import os
import numpy as np
import json

from function_simulation import function_simulation


# %% Simulator

def simulate(time_initial, time_final, SIMULATOR_state, SIMULATOR_design, SIMULATOR_config):
    NEW_SIMULATOR_state = deepcopy(SIMULATOR_state)

    nn = 0
    for i1 in SIMULATOR_config['Brxtor_list']:
        ts0 = np.array([time_initial, time_final])
        Xo0 = np.array([])
        for i2 in SIMULATOR_config['Species_list']:
            Xo0 = np.append(Xo0, SIMULATOR_state[i1]['Current'][i2])

        u0 = np.array([
            SIMULATOR_design[i1]['Glucose_feed'], nn, SIMULATOR_config['number_br'],
            SIMULATOR_design[i1]['Induction_time'], SIMULATOR_design[i1]['Inductor_conc'],
            SIMULATOR_design[i1]['pH_setpoint'], SIMULATOR_design[i1]['T_setpoint'],
            SIMULATOR_design[i1]['Dextrine_feed'], SIMULATOR_design[i1]['Enzyme_feed'],
        ])

        # Shared strain parameters, no noise added here
        THs = np.array(SIMULATOR_config[i1]['Params'], dtype=float)
        D0 = {
            'time_feed': SIMULATOR_design[i1]['Pulses']['time_pulse'],
            'Feed_profile': SIMULATOR_design[i1]['Pulses']['Feed_pulse'],
            'time_pH_profile': SIMULATOR_design[i1]['Pulses']['time_pH_profile'],
            'time_dextrine': SIMULATOR_design[i1]['Pulses']['time_dextrine'],
            'Feed_dextrine': SIMULATOR_design[i1]['Pulses']['Feed_dextrine'],
            'time_enzyme': SIMULATOR_design[i1]['Pulses']['time_enzyme'],
            'Feed_enzyme': SIMULATOR_design[i1]['Pulses']['Feed_enzyme'],
        }

        t, y = function_simulation(ts0, Xo0, u0, THs, D0)

        nn2 = 0
        for i2 in SIMULATOR_config['Species_list']:
            NEW_SIMULATOR_state[i1]['All'][i2]['time'] = np.append(
                np.array(NEW_SIMULATOR_state[i1]['All'][i2]['time']), t[1:].flatten()).tolist()
            NEW_SIMULATOR_state[i1]['All'][i2]['Value'] = np.append(
                np.array(NEW_SIMULATOR_state[i1]['All'][i2]['Value']), y[1:, nn2].flatten()).tolist()
            NEW_SIMULATOR_state[i1]['Current'][i2] = float(y[-1, nn2])
            nn2 = nn2 + 1

        nn = nn + 1
    return NEW_SIMULATOR_state


# %% Simulator parallel

def _simulate_one_reactor(task):
    """Run function_simulation for a single reactor (process pool worker)."""
    reactor, ts0, Xo0, u0, THs, D0 = task
    t, y = function_simulation(ts0, Xo0, u0, THs, D0)
    return reactor, t, y


def simulate_parallel(time_initial, time_final, SIMULATOR_state, SIMULATOR_design,
                      SIMULATOR_config, max_workers=None, mp_context=None):
    """Same as simulate(), but integrate the reactors in separate processes."""
    NEW_SIMULATOR_state = deepcopy(SIMULATOR_state)

    tasks = []
    nn = 0
    for i1 in SIMULATOR_config['Brxtor_list']:
        ts0 = np.array([time_initial, time_final])
        Xo0 = np.array([])
        for i2 in SIMULATOR_config['Species_list']:
            Xo0 = np.append(Xo0, SIMULATOR_state[i1]['Current'][i2])

        u0 = np.array([
            SIMULATOR_design[i1]['Glucose_feed'], nn, SIMULATOR_config['number_br'],
            SIMULATOR_design[i1]['Induction_time'], SIMULATOR_design[i1]['Inductor_conc'],
            SIMULATOR_design[i1]['pH_setpoint'], SIMULATOR_design[i1]['T_setpoint'],
            SIMULATOR_design[i1]['Dextrine_feed'], SIMULATOR_design[i1]['Enzyme_feed'],
        ])

        THs = np.array(SIMULATOR_config[i1]['Params'], dtype=float)
        D0 = {
            'time_feed': SIMULATOR_design[i1]['Pulses']['time_pulse'],
            'Feed_profile': SIMULATOR_design[i1]['Pulses']['Feed_pulse'],
            'time_pH_profile': SIMULATOR_design[i1]['Pulses']['time_pH_profile'],
            'time_dextrine': SIMULATOR_design[i1]['Pulses']['time_dextrine'],
            'Feed_dextrine': SIMULATOR_design[i1]['Pulses']['Feed_dextrine'],
            'time_enzyme': SIMULATOR_design[i1]['Pulses']['time_enzyme'],
            'Feed_enzyme': SIMULATOR_design[i1]['Pulses']['Feed_enzyme'],
        }

        tasks.append((i1, ts0, Xo0, u0, THs, D0))
        nn = nn + 1

    workers = max_workers or min(len(tasks), os.cpu_count() or 1)
    results = {}
    with ProcessPoolExecutor(max_workers=workers, mp_context=mp_context) as pool:
        for reactor, t, y in pool.map(_simulate_one_reactor, tasks):
            results[reactor] = (t, y)

    nn = 0
    for i1 in SIMULATOR_config['Brxtor_list']:
        t, y = results[i1]
        nn2 = 0
        for i2 in SIMULATOR_config['Species_list']:
            NEW_SIMULATOR_state[i1]['All'][i2]['time'] = np.append(
                np.array(NEW_SIMULATOR_state[i1]['All'][i2]['time']), t[1:].flatten()).tolist()
            NEW_SIMULATOR_state[i1]['All'][i2]['Value'] = np.append(
                np.array(NEW_SIMULATOR_state[i1]['All'][i2]['Value']), y[1:, nn2].flatten()).tolist()
            NEW_SIMULATOR_state[i1]['Current'][i2] = float(y[-1, nn2])
            nn2 = nn2 + 1

        nn = nn + 1
    return NEW_SIMULATOR_state


# %% Sampler

def sample(time_initial, time_final, SIMULATOR_state, SIMULATOR_design, SIMULATOR_config):
    NEW_SIMULATOR_state = deepcopy(SIMULATOR_state)

    for i1 in SIMULATOR_config['Brxtor_list']:
        for i2 in SIMULATOR_config['Species_list']:
            ts_sample_all = np.array(SIMULATOR_design[i1]['time_sample'][i2])

            ts_sample = ts_sample_all[(ts_sample_all > time_initial) & (ts_sample_all <= time_final)]

            tX_state = SIMULATOR_state[i1]['All'][i2]['time']
            X_state = SIMULATOR_state[i1]['All'][i2]['Value']
            X_interp = np.interp(ts_sample, tX_state, X_state)

            # DOT and pH (real and filtered) are recorded without noise.
            if i2 not in ('DOT', 'pH', 'DOT_ss', 'pH_ss'):
                X_interp = X_interp * (1 + np.random.normal(0, 1, size=len(X_interp))
                                       * SIMULATOR_config['Noise_concentration'])

            NEW_SIMULATOR_state[i1]['Sample'][i2]['time'] = np.append(
                np.array(NEW_SIMULATOR_state[i1]['Sample'][i2]['time']), ts_sample).tolist()
            NEW_SIMULATOR_state[i1]['Sample'][i2]['Value'] = np.append(
                np.array(NEW_SIMULATOR_state[i1]['Sample'][i2]['Value']), X_interp).tolist()

    return NEW_SIMULATOR_state


# %% Write

def write(filename, time_initial, time_final, SIMULATOR_state, SIMULATOR_design, SIMULATOR_config):
    with open(filename) as json_file:
        File_dict = json.load(json_file)

    time_samples_analysis = SIMULATOR_config['time_samples_analysis']
    for i1 in SIMULATOR_config['Brxtor_list']:

        for i2 in SIMULATOR_config['Species_sample']:
            ts_new = np.array(SIMULATOR_state[i1]['Sample'][i2]['time'])
            Xsf_new = np.array(SIMULATOR_state[i1]['Sample'][i2]['Value'])

            if i2 == 'Xv':
                Xsf_new = Xsf_new * 2.7027
                key = 'OD600'
            elif i2 == 'DOT_ss':
                key = 'DOT'
            elif i2 == 'pH_ss':
                key = 'pH'
            else:
                key = i2

            if key in ('DOT', 'pH'):
                tsf = (np.array(list(File_dict[i1]['measurements_aggregated'][key]['measurement_time'].values()))).tolist()
                Xsf = list(File_dict[i1]['measurements_aggregated'][key][key].values())
                Xsf_new = Xsf_new[(ts_new > time_initial) & (ts_new <= time_final)]
                ts_new = ts_new[(ts_new > time_initial) & (ts_new <= time_final)]
                tsf = tsf + (ts_new * 3600).tolist()
                Xsf = Xsf + Xsf_new.tolist()
            else:
                time_samples_iter = np.array(time_samples_analysis)
                time_samples_iter = time_samples_iter[time_samples_iter <= (time_final - 1)]
                if len(time_samples_iter) > 0:
                    time_analysis = time_samples_iter[-1]
                    Xsf_new = Xsf_new[ts_new <= time_analysis]
                    ts_new = ts_new[ts_new <= time_analysis]
                    tsf = (ts_new * 3600).tolist()
                    Xsf = Xsf_new.tolist()
                else:
                    tsf, Xsf = [], []

                try:
                    File_dict[i1]['measurements_aggregated'][key]['measurement_time']
                except KeyError:
                    File_dict[i1]['measurements_aggregated'][key] = {
                        'measurement_time': {}, key: {}}

            File_dict[i1]['measurements_aggregated'][key]['measurement_time'] = {}
            File_dict[i1]['measurements_aggregated'][key][key] = {}
            for i3 in range(0, len(tsf)):
                File_dict[i1]['measurements_aggregated'][key]['measurement_time'][str(i3)] = tsf[i3]
                File_dict[i1]['measurements_aggregated'][key][key][str(i3)] = Xsf[i3]

        # Cumulated feed volumes for all three feeds
        feed_names = {
            'Cumulated_feed_volume_glucose': ('time_pulse', 'Feed_pulse'),
            'Cumulated_feed_volume_dextrine': ('time_dextrine', 'Feed_dextrine'),
            'Cumulated_feed_volume_enzyme': ('time_enzyme', 'Feed_enzyme'),
        }
        for key, (time_key, feed_key) in feed_names.items():
            ts_pulse = (np.array(list(File_dict[i1]['measurements_aggregated'][key]['measurement_time'].values()))).tolist()
            F_pulse = list(File_dict[i1]['measurements_aggregated'][key][key].values())

            ts_new_pulse = np.array(SIMULATOR_design[i1]['Pulses'][time_key])
            F_new_pulse = np.array(SIMULATOR_design[i1]['Pulses'][feed_key])

            F_new_pulse = F_new_pulse[(ts_new_pulse > time_initial) & (ts_new_pulse <= time_final)]
            ts_new_pulse = ts_new_pulse[(ts_new_pulse > time_initial) & (ts_new_pulse <= time_final)].copy()

            ts_pulse = ts_pulse + (ts_new_pulse * 3600).tolist()
            last_pulse = F_pulse[-1] if len(F_pulse) > 0 else 0
            F_pulse_all = F_pulse + (np.cumsum(F_new_pulse) + last_pulse).tolist()

            File_dict[i1]['measurements_aggregated'][key]['measurement_time'] = {}
            File_dict[i1]['measurements_aggregated'][key][key] = {}
            for i3 in range(0, len(ts_pulse)):
                File_dict[i1]['measurements_aggregated'][key]['measurement_time'][str(i3)] = ts_pulse[i3]
                File_dict[i1]['measurements_aggregated'][key][key][str(i3)] = F_pulse_all[i3]

    with open(filename, "w") as outfile:
        json.dump(File_dict, outfile)

    return File_dict


# %% Read

def read(filename, SIMULATOR_design, SIMULATOR_config):
    NEW_SIMULATOR_design = deepcopy(SIMULATOR_design)

    with open(filename) as json_file:
        File_dict = json.load(json_file)

    feed_names = {
        'Feed_glc_cum_setpoints': ('time_pulse', 'Feed_pulse'),
        'Feed_dextrine_cum_setpoints': ('time_dextrine', 'Feed_dextrine'),
        'Feed_enzyme_cum_setpoints': ('time_enzyme', 'Feed_enzyme'),
    }
    for i1 in SIMULATOR_config['Brxtor_list']:
        for setpoint_key, (time_key, feed_key) in feed_names.items():
            f0 = np.array(list(File_dict[i1]['setpoints'][setpoint_key][setpoint_key].values()))
            tf = np.array(list(File_dict[i1]['setpoints'][setpoint_key]['setpoint_time'].values())) / 3600
            f = np.hstack([f0[0], np.diff(f0)])
            NEW_SIMULATOR_design[i1]['Pulses'][time_key] = tf.tolist()
            NEW_SIMULATOR_design[i1]['Pulses'][feed_key] = f.tolist()

    return NEW_SIMULATOR_design
