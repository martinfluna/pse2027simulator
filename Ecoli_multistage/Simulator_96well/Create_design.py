"""Create SIMULATOR_config.json for the 96-well plate simulator.

Based on ../Create_design.py. Same 10 species, parameters and initial conditions
as the original MBR, but with 96 numeric well IDs, no feed pulses, no pH control,
and measurements only at the end of the experiment. The pH-profile times are kept
only as integration nodes so the complete trajectory (All) stays dense.
Cada pozo lee su parametrización completa desde SIMULATOR_params.json (en esta
carpeta), generada por function_generate_param.py desde ../SIMULATOR_strain.json.
"""

import numpy as np
import json

# %% Strain parameters (per well, from this folder)
with open('SIMULATOR_params.json') as json_file:
    SIMULATOR_params = json.load(json_file)

# %% Config Panel
t_duration = 14.0

species_list = ['Xv', 'Glucose', 'Acetate', 'DOT', 'Fluo_GFP', 'Volume', 'e', 'pH'] + ['DOT_ss', 'pH_ss']
species_sample = ['Xv', 'Glucose', 'Acetate', 'Fluo_GFP', 'DOT_ss', 'pH_ss']

# ICs are kept identical to the original MBR (including Volume=0.01 L and the
# 3/4 glucose pattern; change species_IC['Volume'] here if 200 uL is needed).
species_IC = [0.18, 3, 0, 100, 0, 0.01, 0, 7.5] + [100, 7.5]
glucose_IC = [4, 4, 4, 4, 4, 4, 4, 4] * 12  # 96 wells

# No feeding: empty pulse profiles.
time_pulses = np.array([])
Feed_pulse = np.array([])

# Used only as integration nodes (there is no pH control action).
pH_profile_times = np.linspace(0.05, t_duration, int(t_duration) * 5).tolist()

# Only the final time is sampled for the biological species. The sensors keep
# their original MBR sampling grids (DOT/DOT_ss and pH/pH_ss).
time_sample_final = [t_duration]
time_sample_dot = np.linspace(0.04, t_duration, int(t_duration) * 25).tolist()  # 350
time_sample_ph = np.linspace(0.04, t_duration, int(t_duration) * 10).tolist()   # 140

Noise_concentration = 5  # in %
Noise_time = 1  # in %

plate_list = np.arange(19419, 19419 + 96)  # 96 numeric IDs: 19419..19514

Glucose_feed = [0] * len(plate_list)  # unused, no feed
Induction_time = [10] * len(plate_list)
Inductor_conc = [1] * len(plate_list)
pH_setpoint = [7] * len(plate_list)   # unused, no pH control
T_setpoint = [37] * len(plate_list)   # temperature setpoint (constant)

# Parametrización completa por pozo, desde SIMULATOR_params.json (índices 0..95)
Params = {i: SIMULATOR_params[str(i)] for i in range(plate_list.shape[0])}

time_execution = []  # empty for real time
acceleration = 54000

# %% Create & Fill config file
SIMULATOR_config = {}

SIMULATOR_config['Params'] = Params
SIMULATOR_config['Strain_file'] = 'SIMULATOR_params.json'

Exp_list = [str(il) for il in plate_list]
SIMULATOR_config['Species_list'] = species_list
SIMULATOR_config['Species_sample'] = species_sample
SIMULATOR_config['Brxtor_list'] = Exp_list
SIMULATOR_config['number_br'] = len(plate_list)

SIMULATOR_config['feed_enabled'] = False
SIMULATOR_config['pH_control_enabled'] = False
SIMULATOR_config['sample_only_final'] = True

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
    SIMULATOR_config[i1]['Induction_time'] = float(Induction_time[n2])
    SIMULATOR_config[i1]['Inductor_conc'] = float(Inductor_conc[n2])
    SIMULATOR_config[i1]['pH_setpoint'] = float(pH_setpoint[n2])
    SIMULATOR_config[i1]['T_setpoint'] = float(T_setpoint[n2])

    SIMULATOR_config[i1]['Pulse_profile'] = {
        'time_pulse': time_pulses.tolist(),
        'Feed_pulse': Feed_pulse.tolist(),
    }

    # Integration nodes only: no control action is applied at these times.
    SIMULATOR_config[i1]['pH_profile'] = pH_profile_times

    SIMULATOR_config[i1]['time_sample'] = {}
    for i2 in SIMULATOR_config['Species_list']:
        SIMULATOR_config[i1]['time_sample'][i2] = list(time_sample_final)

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
SIMULATOR_config['time_samples_analysis'] = list(time_sample_final)

# %% Save design
with open('SIMULATOR_config.json', "w") as outfile:
    json.dump(SIMULATOR_config, outfile)
