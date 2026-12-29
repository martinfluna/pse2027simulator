"""Create SIMULATOR_config.json for the extended MBR simulator.

Based on Create_design.py. Design variables (ICs, setpoints, pulses, pH profile)
are read from Design_strategy.json with structure
[Nombre_experimento][Tipo_reactor][reactor_id][variable/perfil]. Reactor
parametrization is read from SIMULATOR_params.json.
"""

import json

import numpy as np

# %% Strain parameters (per reactor, from this folder)
with open('SIMULATOR_params.json') as json_file:
    SIMULATOR_params = json.load(json_file)
with open('Design_strategy.json') as json_file:
    Design_strategy = json.load(json_file)

# %% Config Panel
Exp_name = 'Exp1'
brxtor_type = 'MBR2'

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

time_samples_columns = {
    'col1': np.arange(.33, t_duration, 1).tolist() + [t_duration],
    'col2': np.arange(.66, t_duration, 1).tolist() + [t_duration],
    'col3': np.arange(.99, t_duration, 1).tolist() + [t_duration],
}

time_samples_analysis = np.arange(1, t_duration, 1).tolist()

Noise_concentration = 5  # in %
Noise_time = 1  # in %

mbr_list = np.arange(19419, 19443, 1)

# Parametrización completa por reactor, desde SIMULATOR_params.json (índices 0..23)
Params = {i: SIMULATOR_params[str(i)] for i in range(mbr_list.shape[0])}

acceleration = 54000

# %% Load & Fill config file
SIMULATOR_config = {}
Exp_list = [str(il) for il in mbr_list]
SIMULATOR_config['Brxtor_list'] = Exp_list

SIMULATOR_config['Species_list'] = species_list
SIMULATOR_config['Species_sample'] = species_sample
SIMULATOR_config['number_br'] = len(mbr_list)
SIMULATOR_config['Noise_concentration'] = Noise_concentration / 100
SIMULATOR_config['Noise_time'] = Noise_time / 100
SIMULATOR_config['acceleration'] = acceleration
SIMULATOR_config['experiment_duration'] = t_duration
SIMULATOR_config['time_samples_analysis'] = time_samples_analysis

n1 = 0
for i1 in Exp_list:
    SIMULATOR_config[i1] = {}

    SIMULATOR_config[i1]['time_sample'] = {}
    for i2 in SIMULATOR_config['Species_list']:
        if n1 < 8:
            SIMULATOR_config[i1]['time_sample'][i2] = time_samples_columns['col1']
        elif n1 < 16:
            SIMULATOR_config[i1]['time_sample'][i2] = time_samples_columns['col2']
        else:
            SIMULATOR_config[i1]['time_sample'][i2] = time_samples_columns['col3']

    time_sample_dot = np.linspace(0.04, t_duration, int(t_duration) * 25).tolist()
    time_sample_ph = np.linspace(0.04, t_duration, int(t_duration) * 10).tolist()
    SIMULATOR_config[i1]['time_sample']['DOT'] = time_sample_dot
    SIMULATOR_config[i1]['time_sample']['DOT_ss'] = time_sample_dot
    SIMULATOR_config[i1]['time_sample']['pH'] = time_sample_ph
    SIMULATOR_config[i1]['time_sample']['pH_ss'] = time_sample_ph

    SIMULATOR_config[i1]['IC'] = {}
    nn = 0
    for i2 in SIMULATOR_config['Species_list']:
        SIMULATOR_config[i1]['IC'][i2] = species_IC[nn] + 0
        nn = nn + 1

    ##
    SIMULATOR_config[i1]['Params'] = Params[n1]

    SIMULATOR_config[i1]['IC']['Xv'] = Design_strategy[Exp_name][brxtor_type][i1]['IC_Xv']
    SIMULATOR_config[i1]['IC']['Glucose'] = Design_strategy[Exp_name][brxtor_type][i1]['IC_Glucose']
    SIMULATOR_config[i1]['Glucose_feed'] = Design_strategy[Exp_name][brxtor_type][i1]['Glucose_feed']
    SIMULATOR_config[i1]['Dextrine_feed'] = Design_strategy[Exp_name][brxtor_type][i1]['Dextrine_feed']
    SIMULATOR_config[i1]['Enzyme_feed'] = Design_strategy[Exp_name][brxtor_type][i1]['Enzyme_feed']

    SIMULATOR_config[i1]['Induction_time'] = Design_strategy[Exp_name][brxtor_type][i1]['Induction_time']
    SIMULATOR_config[i1]['Inductor_conc'] = Design_strategy[Exp_name][brxtor_type][i1]['Inductor_conc']
    SIMULATOR_config[i1]['pH_setpoint'] = Design_strategy[Exp_name][brxtor_type][i1]['pH_setpoint']
    SIMULATOR_config[i1]['T_setpoint'] = Design_strategy[Exp_name][brxtor_type][i1]['T_setpoint']

    SIMULATOR_config[i1]['Pulse_profile'] = {
        'time_pulse': Design_strategy[Exp_name][brxtor_type][i1]['Pulse_profile']['time_pulse'],
        'Feed_pulse': Design_strategy[Exp_name][brxtor_type][i1]['Pulse_profile']['Feed_pulse'],
        'time_dextrine': Design_strategy[Exp_name][brxtor_type][i1]['Pulse_profile']['time_dextrine'],
        'Feed_dextrine': Design_strategy[Exp_name][brxtor_type][i1]['Pulse_profile']['Feed_dextrine'],
        'time_enzyme': Design_strategy[Exp_name][brxtor_type][i1]['Pulse_profile']['time_enzyme'],
        'Feed_enzyme': Design_strategy[Exp_name][brxtor_type][i1]['Pulse_profile']['Feed_enzyme'],
        'pH_profile': Design_strategy[Exp_name][brxtor_type][i1]['Pulse_profile']['pH_profile'],
    }

    ##
    n1 = n1 + 1


# %% Save design
with open('SIMULATOR_config.json', "w") as outfile:
    json.dump(SIMULATOR_config, outfile)
