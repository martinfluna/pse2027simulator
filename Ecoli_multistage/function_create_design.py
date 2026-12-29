"""Generate Design_strategy.json files for the simulator setups.

Combines the four per-simulator design scripts (MBR, MBR2, 96well, FB). Each
setup has an editable config panel inside its builder function (same style as
the original Create_design.py files). The generated Design_strategy.json is
written to the corresponding simulator subfolder and can be consumed by
Load_design.py.

Usage
-----
    create_design(['MBR', 'FB'])            # from Python
    python3 function_create_design.py       # runs main() -> ['MBR']
    python3 function_create_design.py MBR2  # generate selected setup(s)
"""

import json
import os
import sys

import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

SETUPS = {
    'MBR': {'folder': 'Simulator_MBR', 'exp_name': 'Exp1', 'brxtor_type': 'MBR'},
    'MBR2': {'folder': 'Simulator_MBR2', 'exp_name': 'Exp1', 'brxtor_type': 'MBR2'},
    '96well': {'folder': 'Simulator_96well', 'exp_name': 'Exp1', 'brxtor_type': '96well'},
    'FB': {'folder': 'Simulator_FB', 'exp_name': 'Exp1', 'brxtor_type': 'FB'},
}

ALIASES = {
    'mbr': 'MBR',
    'mbr2': 'MBR2',
    '96well': '96well',
    '96wp': '96well',
    'fb': 'FB',
    'simulator_mbr': 'MBR',
    'simulator_mbr2': 'MBR2',
    'simulator_96well': '96well',
    'simulator_fb': 'FB',
}


def _normalize_setup(name):
    key = str(name).strip().lower()
    if key not in ALIASES:
        valid = ', '.join(SETUPS.keys())
        raise ValueError(f"Unknown setup '{name}'. Valid setups: {valid}")
    return ALIASES[key]


def _design_mbr():
    """Build Design_strategy.json content for the MBR setup."""
    # %% Config Panel
    exp_name = 'Exp1'
    brxtor_type = 'MBR'
    t_duration = 14.0

    mbr_list = np.arange(19419, 19443, 1)
    glucose_IC = [3, 4, 4, 4, 4, 4, 4, 4] * 3

    time_pulses = np.arange(5 + 5 / 60, t_duration, 10 / 60)
    feed_pulse = (5 + np.zeros(len(time_pulses.tolist()))).tolist()
    pH_profile = np.linspace(0.05, t_duration, int(t_duration) * 5).tolist()

    Glucose_feed = [200] * len(mbr_list)
    Induction_time = [10] * len(mbr_list)
    Inductor_conc = [1] * len(mbr_list)
    pH_setpoint = [7] * len(mbr_list)
    T_setpoint = [37] * len(mbr_list)

    # %% Build design
    design = {exp_name: {brxtor_type: {}}}
    for n1, i1 in enumerate([str(il) for il in mbr_list]):
        design[exp_name][brxtor_type][i1] = {
            'IC_Xv': 0.18,
            'IC_Glucose': float(glucose_IC[n1]),
            'Glucose_feed': float(Glucose_feed[n1]),
            'Induction_time': float(Induction_time[n1]),
            'Inductor_conc': float(Inductor_conc[n1]),
            'pH_setpoint': float(pH_setpoint[n1]),
            'T_setpoint': float(T_setpoint[n1]),
            'Pulse_profile': {
                'time_pulse': time_pulses.tolist(),
                'Feed_pulse': list(feed_pulse),
                'pH_profile': list(pH_profile),
            },
        }
    return design


def _design_mbr2():
    """Build Design_strategy.json content for the extended MBR (MBR2) setup."""
    # %% Config Panel
    exp_name = 'Exp1'
    brxtor_type = 'MBR2'
    t_duration = 14.0

    mbr_list = np.arange(19419, 19443, 1)
    glucose_IC = [3, 4, 4, 4, 4, 4, 4, 4] * 3

    time_pulses = np.arange(5 + 5 / 60, t_duration, 10 / 60)       # glucosa
    time_dextrine = np.arange(5 + 10 / 60, t_duration, 2)          # dextrina
    time_enzyme = np.arange(5 + 30 / 60, t_duration, 0.5)          # enzima

    feed_pulse = (0 + np.zeros(len(time_pulses.tolist()))).tolist()
    feed_dextrine = (50 + np.zeros(len(time_dextrine.tolist()))).tolist()
    feed_enzyme = (25 + np.zeros(len(time_enzyme.tolist()))).tolist()
    pH_profile = np.linspace(0.05, t_duration, int(t_duration) * 5).tolist()

    Glucose_feed = [200] * len(mbr_list)
    Dextrine_feed = [100] * len(mbr_list)
    Enzyme_feed = [3000] * len(mbr_list)
    Induction_time = [10] * len(mbr_list)
    Inductor_conc = [1] * len(mbr_list)
    pH_setpoint = [7] * len(mbr_list)
    T_setpoint = [37] * len(mbr_list)

    # %% Build design
    design = {exp_name: {brxtor_type: {}}}
    for n1, i1 in enumerate([str(il) for il in mbr_list]):
        design[exp_name][brxtor_type][i1] = {
            'IC_Xv': 0.18,
            'IC_Glucose': float(glucose_IC[n1]),
            'Glucose_feed': float(Glucose_feed[n1]),
            'Dextrine_feed': float(Dextrine_feed[n1]),
            'Enzyme_feed': float(Enzyme_feed[n1]),
            'Induction_time': float(Induction_time[n1]),
            'Inductor_conc': float(Inductor_conc[n1]),
            'pH_setpoint': float(pH_setpoint[n1]),
            'T_setpoint': float(T_setpoint[n1]),
            'Pulse_profile': {
                'time_pulse': time_pulses.tolist(),
                'Feed_pulse': list(feed_pulse),
                'time_dextrine': time_dextrine.tolist(),
                'Feed_dextrine': list(feed_dextrine),
                'time_enzyme': time_enzyme.tolist(),
                'Feed_enzyme': list(feed_enzyme),
                'pH_profile': list(pH_profile),
            },
        }
    return design


def _design_96well():
    """Build Design_strategy.json content for the 96-well plate setup."""
    # %% Config Panel
    exp_name = 'Exp1'
    brxtor_type = '96well'
    t_duration = 14.0

    plate_list = np.arange(19419, 19419 + 96)  # 96 numeric IDs: 19419..19514
    glucose_IC = [4, 4, 4, 4, 4, 4, 4, 4] * 12  # 96 wells

    time_pulses = np.array([])  # No feeding
    feed_pulse = np.array([])   # No feeding
    pH_profile = np.linspace(0.05, t_duration, int(t_duration) * 5).tolist()

    Glucose_feed = [0] * len(plate_list)  # unused, no feed
    Induction_time = [10] * len(plate_list)
    Inductor_conc = [1] * len(plate_list)
    pH_setpoint = [7] * len(plate_list)   # unused, no pH control
    T_setpoint = [37] * len(plate_list)

    # %% Build design
    design = {exp_name: {brxtor_type: {}}}
    for n1, i1 in enumerate([str(il) for il in plate_list]):
        design[exp_name][brxtor_type][i1] = {
            'IC_Xv': 0.18,
            'IC_Glucose': float(glucose_IC[n1]),
            'Glucose_feed': float(Glucose_feed[n1]),
            'Induction_time': float(Induction_time[n1]),
            'Inductor_conc': float(Inductor_conc[n1]),
            'pH_setpoint': float(pH_setpoint[n1]),
            'T_setpoint': float(T_setpoint[n1]),
            'Pulse_profile': {
                'time_pulse': time_pulses.tolist(),
                'Feed_pulse': feed_pulse.tolist(),
                'pH_profile': list(pH_profile),
            },
        }
    return design


def _design_fb():
    """Build Design_strategy.json content for the fed-batch (FB) setup."""
    # %% Config Panel
    exp_name = 'Exp1'
    brxtor_type = 'FB'
    t_duration = 14.0

    reactor_list = np.arange(19419, 19419 + 6)
    glucose_IC = [4, 4, 4, 4, 4, 4]

    time_pulses = np.array([])  # Continuous feed (no discrete pulses)
    feed_pulse = np.array([])
    pH_profile = np.linspace(0.05, t_duration, int(t_duration) * 5).tolist()

    Glucose_feed = [200] * len(reactor_list)       # g/L in the feed
    Feed_rate = [0.10 / 9.0] * len(reactor_list)   # L/h
    Feed_start = [5.0] * len(reactor_list)          # h
    Feed_end = [t_duration] * len(reactor_list)     # h
    Induction_time = [10] * len(reactor_list)
    Inductor_conc = [1] * len(reactor_list)
    pH_setpoint = [7] * len(reactor_list)
    T_setpoint = [37] * len(reactor_list)

    # %% Build design
    design = {exp_name: {brxtor_type: {}}}
    for n1, i1 in enumerate([str(il) for il in reactor_list]):
        design[exp_name][brxtor_type][i1] = {
            'IC_Xv': 0.18,
            'IC_Glucose': float(glucose_IC[n1]),
            'Glucose_feed': float(Glucose_feed[n1]),
            'Feed_rate': float(Feed_rate[n1]),
            'Feed_start': float(Feed_start[n1]),
            'Feed_end': float(Feed_end[n1]),
            'Induction_time': float(Induction_time[n1]),
            'Inductor_conc': float(Inductor_conc[n1]),
            'pH_setpoint': float(pH_setpoint[n1]),
            'T_setpoint': float(T_setpoint[n1]),
            'Pulse_profile': {
                'time_pulse': time_pulses.tolist(),
                'Feed_pulse': feed_pulse.tolist(),
                'pH_profile': list(pH_profile),
            },
        }
    return design


BUILDERS = {
    'MBR': _design_mbr,
    'MBR2': _design_mbr2,
    '96well': _design_96well,
    'FB': _design_fb,
}


def create_design(setups, base_dir=BASE_DIR):
    """Create and save Design_strategy.json for the given setups.

    Parameters
    ----------
    setups : list[str] | str
        Setup name(s) to generate, e.g. ``['MBR', 'FB']``.
    base_dir : str
        Root folder containing the simulator subfolders.

    Returns
    -------
    dict
        Mapping ``{setup: design_dict}`` for each generated setup.
    """
    if isinstance(setups, str):
        setups = [setups]
    setups = [_normalize_setup(s) for s in setups]

    results = {}
    for setup in setups:
        cfg = SETUPS[setup]
        design = BUILDERS[setup]()

        out_file = os.path.join(base_dir, cfg['folder'], 'Design_strategy.json')
        with open(out_file, 'w') as outfile:
            json.dump(design, outfile, indent=2)

        n_reactors = len(design[cfg['exp_name']][cfg['brxtor_type']])
        results[setup] = design
        print(f"{setup}: wrote {n_reactors} reactors -> {out_file}")

    return results


def main():
    setups = ['MBR','96well']
    create_design(setups)


if __name__ == '__main__':
    if len(sys.argv) > 1:
        create_design(sys.argv[1:])
    else:
        main()
