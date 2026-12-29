"""Create SIMULATOR_config.json for the extended MBR simulator.

Based on ../Create_design.py. Adds the dextrine/enzyme species and feeds from
../emulator3/Create_design.py, keeping the current MBR dynamics, pH control,
sensors, parallel execution and acceleration. Cada reactor lee su
parametrización completa desde SIMULATOR_params.json (en esta carpeta),
generada por function_generate_param.py a partir de ../SIMULATOR_strain.json.
"""

import numpy as np
import json

# %% Strain parameters (per reactor, from this folder)
with open('SIMULATOR_params.json') as json_file:
    SIMULATOR_params = json.load(json_file)

# %% Config Panel
t_duration = 14.0

# First 8 species are integrated by the MBR model, then the 3 dextrine/enzyme
# states, and finally the two filtered sensors (last two positions).
species_list = [
    'Xv', 'Glucose', 'Acetate', 'DOT', 'Fluo_GFP', 'Volume', 'e', 'pH',
    'Dextrine_S', 'Dextrine_R', 'Enzyme', 'DOT_ss', 'pH_ss',
]
species_sample = [
    'Xv', 'Glucose', 'Acetate', 'Fluo_GFP', 'DOT_ss', 'pH_ss',
    'Dextrine_S', 'Dextrine_R', 'Enzyme',
]
species_IC = [
    0.18, 3, 0, 100, 0, 0.01, 0, 7.5,
    15 * 0.45, 15 * 0.55, 0,
    100, 7.5,
]
glucose_IC = [3, 4, 4, 4, 4, 4, 4, 4] * 3

time_pulses = np.arange(5 + 5 / 60, t_duration, 10 / 60)       # glucosa
time_dextrine = np.arange(5 + 10 / 60, t_duration, 2)          # dextrina
time_enzyme = np.arange(5 + 30 / 60, t_duration, 0.5)          # enzima

time_samples_columns = {
    'col1': np.arange(.33, t_duration, 1).tolist() + [t_duration],
    'col2': np.arange(.66, t_duration, 1).tolist() + [t_duration],
    'col3': np.arange(.99, t_duration, 1).tolist() + [t_duration],
}

time_samples_analysis = np.arange(1, t_duration, 1).tolist()

Noise_concentration = 5  # in %
Noise_time = 1  # in %

mbr_list = np.arange(19419, 19443, 1)

Glucose_feed = [200] * len(mbr_list)   # g/l
Dextrine_feed = [100] * len(mbr_list)  # g/l
Enzyme_feed = [3000] * len(mbr_list)   # g/l

Induction_time = [10] * len(mbr_list)  # hours
Inductor_conc = [1] * len(mbr_list)    # 0 to 1 for now
pH_setpoint = [7] * len(mbr_list)      # pH
T_setpoint = [37] * len(mbr_list)     # C


# Parametrización completa por reactor, desde SIMULATOR_params.json (índices 0..23)
Params = {i: SIMULATOR_params[str(i)] for i in range(mbr_list.shape[0])}

time_execution = []  # empty for real time
acceleration = 54000
# %% Create & Fill config file
SIMULATOR_config = {}

SIMULATOR_config['Params'] = Params
SIMULATOR_config['Strain_file'] = 'SIMULATOR_params.json'

Exp_list = [str(il) for il in mbr_list]
SIMULATOR_config['Species_list'] = species_list
SIMULATOR_config['Species_sample'] = species_sample
SIMULATOR_config['Brxtor_list'] = Exp_list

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
    SIMULATOR_config[i1]['Dextrine_feed'] = float(Dextrine_feed[n2])
    SIMULATOR_config[i1]['Enzyme_feed'] = float(Enzyme_feed[n2])

    SIMULATOR_config[i1]['Induction_time'] = float(Induction_time[n2])
    SIMULATOR_config[i1]['Inductor_conc'] = float(Inductor_conc[n2])
    SIMULATOR_config[i1]['pH_setpoint'] = float(pH_setpoint[n2])
    SIMULATOR_config[i1]['T_setpoint'] = float(T_setpoint[n2])

    SIMULATOR_config[i1]['Pulse_profile'] = {
        'time_pulse': time_pulses.tolist(),
        'Feed_pulse': (0 + np.zeros(len(time_pulses.tolist()))).tolist(),
        'time_dextrine': time_dextrine.tolist(),
        'Feed_dextrine': (50 + np.zeros(len(time_dextrine.tolist()))).tolist(),
        'time_enzyme': time_enzyme.tolist(),
        'Feed_enzyme': (25 + np.zeros(len(time_enzyme.tolist()))).tolist(),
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

    time_sample_dot = np.linspace(0.04, t_duration, int(t_duration) * 25).tolist()
    time_sample_ph = np.linspace(0.04, t_duration, int(t_duration) * 10).tolist()
    SIMULATOR_config[i1]['time_sample']['DOT'] = time_sample_dot
    SIMULATOR_config[i1]['time_sample']['DOT_ss'] = time_sample_dot
    SIMULATOR_config[i1]['time_sample']['pH'] = time_sample_ph
    SIMULATOR_config[i1]['time_sample']['pH_ss'] = time_sample_ph
    n2 = n2 + 1

SIMULATOR_config['number_br'] = len(mbr_list)
SIMULATOR_config['time_execution'] = time_execution
SIMULATOR_config['Noise_concentration'] = Noise_concentration / 100
SIMULATOR_config['Noise_time'] = Noise_time / 100
SIMULATOR_config['acceleration'] = acceleration
SIMULATOR_config['experiment_duration'] = t_duration
SIMULATOR_config['time_samples_analysis'] = time_samples_analysis

# %% Save design
with open('SIMULATOR_config.json', "w") as outfile:
    json.dump(SIMULATOR_config, outfile)
