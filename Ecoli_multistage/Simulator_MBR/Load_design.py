"""Create SIMULATOR_config.json for the MBR simulator.

Based on ../Create_design.py and ../DTWIN_design.json.
Cada reactor lee su parametrización completa (cinética + MBR) desde
SIMULATOR_params.json (en esta carpeta), generada por function_generate_param.py
a partir de ../SIMULATOR_strain.json. No se agrega rudo en tiempo de diseño.
"""

import numpy as np
import json
# %% Strain parameters (per reactor, from this folder)
with open('SIMULATOR_params.json') as json_file:
    SIMULATOR_params = json.load(json_file)
with open('Design_strategy.json') as json_file:
    Design_strategy = json.load(json_file)
# %% Config Panel
Exp_name='Exp1'
brxtor_type='MBR'


t_duration = 14.0

species_list = ['Xv', 'Glucose', 'Acetate', 'DOT', 'Fluo_GFP', 'Volume', 'e', 'pH']+['DOT_ss','pH_ss']
species_sample = ['Xv', 'Glucose', 'Acetate', 'Fluo_GFP','DOT_ss','pH_ss']

species_IC = [0.18, 3, 0, 100, 0, 0.01, 0, 7.5] +[100,7.5]
# glucose_IC = [3, 4, 4, 4, 4, 4, 4, 4] * 3

# time_pulses = np.arange(5 + 5 / 60, t_duration, 10 / 60)

time_samples_columns = {
    'col1': np.arange(.33, t_duration, 1).tolist() + [t_duration],
    'col2': np.arange(.66, t_duration, 1).tolist() + [t_duration],
    'col3': np.arange(.99, t_duration, 1).tolist() + [t_duration],
}

time_samples_analysis = np.arange(1, t_duration, 1).tolist()

Noise_concentration = 5  # in %
Noise_time = 1  # in %

mbr_list = np.arange(19419, 19443, 1)

# Glucose_feed = [200] * len(mbr_list)  # in g/l

# Induction_time = [10] * len(mbr_list)  # hours
# Inductor_conc = [1] * len(mbr_list)    # 0 to 1 for now
# pH_setpoint = [7] * len(mbr_list)  # pH
# T_setpoint = [37] * len(mbr_list)

# Parametrización completa por reactor, desde SIMULATOR_params.json (índices 0..23)
Params = {i: SIMULATOR_params[str(i)] for i in range(mbr_list.shape[0])}

acceleration = 54000  # =1 real time; allowed: [2, 4, 60, 54000]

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
    SIMULATOR_config[i1]={}
    # SIMULATOR_config[i1]['Strain_file'] = 'SIMULATOR_params.json'
    
    

    SIMULATOR_config[i1]['time_sample'] = {}
    for i2 in SIMULATOR_config['Species_list']:
        if n1 < 8:
            SIMULATOR_config[i1]['time_sample'][i2] = time_samples_columns['col1']
        elif n1 < 16:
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

    SIMULATOR_config[i1]['Induction_time'] = Design_strategy[Exp_name][brxtor_type][i1]['Induction_time']
    SIMULATOR_config[i1]['Inductor_conc'] = Design_strategy[Exp_name][brxtor_type][i1]['Inductor_conc']
    SIMULATOR_config[i1]['pH_setpoint'] =  Design_strategy[Exp_name][brxtor_type][i1]['pH_setpoint']
    SIMULATOR_config[i1]['T_setpoint'] = Design_strategy[Exp_name][brxtor_type][i1]['T_setpoint']

    SIMULATOR_config[i1]['Pulse_profile'] = {
        'time_pulse': Design_strategy[Exp_name][brxtor_type][i1]['Pulse_profile']['time_pulse'],
        'Feed_pulse': Design_strategy[Exp_name][brxtor_type][i1]['Pulse_profile']['Feed_pulse'],
        'pH_profile': Design_strategy[Exp_name][brxtor_type][i1]['Pulse_profile']['pH_profile']
    }
    

    ##
    n1 = n1+1
    
    


# %% Save design
with open('SIMULATOR_config.json', "w") as outfile:
    json.dump(SIMULATOR_config, outfile)
