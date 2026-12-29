"""Create SIMULATOR_config.json for the 6-reactor fed-batch simulator.

Based on ../Create_design.py. Same 10 species, parameters, pH control, sensors,
sampling grids and parallel execution. Glucose is fed continuously from 5 h to
14 h at F = 1/14 L/h instead of the original discrete pulses. Initial volume is
1 L; the volume grows during the feed window.
Cada reactor lee su parametrización completa desde SIMULATOR_params.json (en
esta carpeta), generada por function_generate_param.py desde
../SIMULATOR_strain.json.
"""

import numpy as np
import json

# %% Strain parameters (per reactor, from this folder)
with open('SIMULATOR_params.json') as json_file:
    SIMULATOR_params = json.load(json_file)

# %% Config Panel
t_duration = 14.0

species_list = ['Xv', 'Glucose', 'Acetate', 'DOT', 'Fluo_GFP', 'Volume', 'e', 'pH'] + ['DOT_ss', 'pH_ss']
species_sample = ['Xv', 'Glucose', 'Acetate', 'Fluo_GFP', 'Volume', 'e',
                  'DOT_ss', 'pH_ss']

species_IC = [0.18, 3, 0, 100, 0, 1.0, 0, 7.5] + [100, 7.5]
glucose_IC = [4, 4, 4, 4, 4, 4]

# Continuous feed (no discrete pulses).
time_pulses = np.array([])
Feed_pulse = np.array([])

time_samples_columns = {
    'col1': np.arange(.33, t_duration, 1).tolist() + [t_duration],
    'col2': np.arange(.66, t_duration, 1).tolist() + [t_duration],
    'col3': np.arange(.99, t_duration, 1).tolist() + [t_duration],
}

time_samples_analysis = np.arange(1, t_duration, 1).tolist()

Noise_concentration = 5  # in %
Noise_time = 1  # in %

reactor_list = np.arange(19419, 19419 + 6)

Glucose_feed = [200] * len(reactor_list)       # g/L in the feed
Feed_rate = [0.10 / 9.0] * len(reactor_list)   # L/h
Feed_start = [5.0] * len(reactor_list)         # h
Feed_end = [t_duration] * len(reactor_list)    # h

Induction_time = [10] * len(reactor_list)
Inductor_conc = [1] * len(reactor_list)
pH_setpoint = [7] * len(reactor_list)
T_setpoint = [37] * len(reactor_list)

# Parametrización completa por reactor, desde SIMULATOR_params.json (índices 0..5)
Params = {i: SIMULATOR_params[str(i)] for i in range(reactor_list.shape[0])}

time_execution = []  # empty for real time
acceleration = 54000

# %% Create & Fill config file
SIMULATOR_config = {}

SIMULATOR_config['Params'] = Params
SIMULATOR_config['Strain_file'] = 'SIMULATOR_params.json'

Exp_list = [str(il) for il in reactor_list]
SIMULATOR_config['Species_list'] = species_list
SIMULATOR_config['Species_sample'] = species_sample
SIMULATOR_config['Brxtor_list'] = Exp_list
SIMULATOR_config['number_br'] = len(reactor_list)
SIMULATOR_config['continuous_feed'] = True
SIMULATOR_config['feed_enabled'] = True

n1 = 0
for i1 in Exp_list:
    SIMULATOR_config[i1] = {}
    SIMULATOR_config[i1]['IC'] = {}
    nn = 0
    for i2 in SIMULATOR_config['Species_list']:
        SIMULATOR_config[i1]['IC'][i2] = species_IC[nn] + 0
        nn = nn + 1
    SIMULATOR_config[i1]['IC']['Glucose'] = glucose_IC[n1] + 0
    n1 = n1 + 1

n2 = 0
for i1 in Exp_list:
    SIMULATOR_config[i1]['Glucose_feed'] = float(Glucose_feed[n2])
    SIMULATOR_config[i1]['Feed_rate'] = float(Feed_rate[n2])
    SIMULATOR_config[i1]['Feed_start'] = float(Feed_start[n2])
    SIMULATOR_config[i1]['Feed_end'] = float(Feed_end[n2])
    SIMULATOR_config[i1]['Induction_time'] = float(Induction_time[n2])
    SIMULATOR_config[i1]['Inductor_conc'] = float(Inductor_conc[n2])
    SIMULATOR_config[i1]['pH_setpoint'] = float(pH_setpoint[n2])
    SIMULATOR_config[i1]['T_setpoint'] = float(T_setpoint[n2])

    SIMULATOR_config[i1]['Pulse_profile'] = {
        'time_pulse': time_pulses.tolist(),
        'Feed_pulse': Feed_pulse.tolist(),
    }

    SIMULATOR_config[i1]['pH_profile'] = np.linspace(
        0.05, t_duration, int(t_duration) * 5).tolist()

    SIMULATOR_config[i1]['time_sample'] = {}
    for i2 in SIMULATOR_config['Species_list']:
        if n2 < 8:
            SIMULATOR_config[i1]['time_sample'][i2] = time_samples_columns['col1']
        elif n2 < 16:
            SIMULATOR_config[i1]['time_sample'][i2] = time_samples_columns['col2']
        else:
            SIMULATOR_config[i1]['time_sample'][i2] = time_samples_columns['col3']

    time_sample_dot = np.linspace(
        0.04, t_duration, int(t_duration) * 25).tolist()
    time_sample_ph = np.linspace(
        0.04, t_duration, int(t_duration) * 10).tolist()
    SIMULATOR_config[i1]['time_sample']['DOT'] = time_sample_dot
    SIMULATOR_config[i1]['time_sample']['DOT_ss'] = time_sample_dot
    SIMULATOR_config[i1]['time_sample']['pH'] = time_sample_ph
    SIMULATOR_config[i1]['time_sample']['pH_ss'] = time_sample_ph

    n2 = n2 + 1

SIMULATOR_config['time_execution'] = time_execution
SIMULATOR_config['Noise_concentration'] = Noise_concentration / 100
SIMULATOR_config['Noise_time'] = Noise_time / 100
SIMULATOR_config['acceleration'] = acceleration
SIMULATOR_config['experiment_duration'] = t_duration
SIMULATOR_config['time_samples_analysis'] = time_samples_analysis

# %% Save design
with open('SIMULATOR_config.json', "w") as outfile:
    json.dump(SIMULATOR_config, outfile)
