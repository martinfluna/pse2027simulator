"""API to generate Design_strategy.json from scalar design parametrization.

All inputs are scalars: no lists, no arrays, no prebuilt profiles.
    - shared:  parameters common to every reactor of one setup.
    - reactors: per-reactor overrides keyed by reactor id ("19419", ...).

Time grids and feed/pH profiles are built internally from those scalars,
separately for each reactor.

Example:
    create_design('MBR',
        shared={'t_duration': 14.0, 'Glucose_feed': 200},
        reactors={
            '19419': {'IC_Glucose': 3.0, 'pH_setpoint': 6.8, 'Feed_pulse': 8.0},
            '19420': {'Induction_time': 9.0},
        })
"""

import json
import os
import sys

import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

SETUPS = {
    'MBR': {'folder': 'Simulator_MBR', 'exp_name': 'Exp1', 'brxtor_type': 'MBR', 'n': 24},
    'MBR2': {'folder': 'Simulator_MBR2', 'exp_name': 'Exp1', 'brxtor_type': 'MBR2', 'n': 24},
    '96well': {'folder': 'Simulator_96well', 'exp_name': 'Exp1', 'brxtor_type': '96well', 'n': 96},
    'FB': {'folder': 'Simulator_FB', 'exp_name': 'Exp1', 'brxtor_type': 'FB', 'n': 6},
}

# Parameter names (canonical order); t_duration and Glucose_feed are global.
ORDER = {
    'MBR': ['t_duration', 'IC_Xv', 'IC_Glucose', 'Glucose_feed', 'Induction_time', 'Inductor_conc', 'pH_setpoint', 'T_setpoint', 'Feed_pulse'],
    'MBR2': ['t_duration', 'IC_Xv', 'IC_Glucose', 'Glucose_feed', 'Dextrine_feed', 'Enzyme_feed', 'Induction_time', 'Inductor_conc', 'pH_setpoint', 'T_setpoint', 'Feed_pulse', 'Feed_dextrine', 'Feed_enzyme'],
    '96well': ['t_duration', 'IC_Xv', 'IC_Glucose', 'Glucose_feed', 'Induction_time', 'Inductor_conc', 'pH_setpoint', 'T_setpoint'],
    'FB': ['t_duration', 'IC_Xv', 'IC_Glucose', 'Glucose_feed', 'Feed_rate', 'Feed_start', 'Feed_end', 'Induction_time', 'Inductor_conc', 'pH_setpoint', 'T_setpoint'],
}

DEFAULTS = {
    'MBR': {
        't_duration': 14.0, 'IC_Xv': 0.18, 'IC_Glucose': 4.0, 'Glucose_feed': 200.0,
        'Induction_time': 10.0, 'Inductor_conc': 1.0, 'pH_setpoint': 7.0,
        'T_setpoint': 37.0, 'Feed_pulse': 5.0,
    },
    'MBR2': {
        't_duration': 14.0, 'IC_Xv': 0.18, 'IC_Glucose': 4.0, 'Glucose_feed': 200.0,
        'Dextrine_feed': 100.0, 'Enzyme_feed': 3000.0, 'Induction_time': 10.0,
        'Inductor_conc': 1.0, 'pH_setpoint': 7.0, 'T_setpoint': 37.0,
        'Feed_pulse': 0.0, 'Feed_dextrine': 50.0, 'Feed_enzyme': 25.0,
    },
    '96well': {
        't_duration': 14.0, 'IC_Xv': 0.18, 'IC_Glucose': 4.0, 'Glucose_feed': 0.0,
        'Induction_time': 10.0, 'Inductor_conc': 1.0, 'pH_setpoint': 7.0,
        'T_setpoint': 37.0,
    },
    'FB': {
        't_duration': 14.0, 'IC_Xv': 0.18, 'IC_Glucose': 4.0, 'Glucose_feed': 200.0,
        'Feed_rate': 0.10 / 9.0, 'Feed_start': 5.0, 'Feed_end': 14.0,
        'Induction_time': 10.0, 'Inductor_conc': 1.0, 'pH_setpoint': 7.0,
        'T_setpoint': 37.0,
    },
}

GLOBAL_PARAMS = ('t_duration', 'Glucose_feed')


def get_design_schema(setup):
    """Return parameter names/order/defaults for one setup."""
    if setup not in SETUPS:
        raise ValueError('Unknown setup %r. Valid: %s' % (setup, ', '.join(SETUPS)))
    return {'setup': setup, 'order': ORDER[setup], 'defaults': DEFAULTS[setup]}


def create_design(setup, shared=None, reactors=None, base_dir=BASE_DIR, write=True):
    """Create Design_strategy.json for one setup from scalar parametrization.

    shared:  dict of common parameters (over DEFAULTS[setup]).
    reactors: dict {reactor_id: {parameter: scalar}} of per-reactor overrides.
    All values must be scalars; time grids and profiles are built internally.
    """
    if setup not in SETUPS:
        raise ValueError('Unknown setup %r. Valid: %s' % (setup, ', '.join(SETUPS)))
    cfg = SETUPS[setup]
    valid_params = set(ORDER[setup])
    reactor_ids = [str(il) for il in range(19419, 19419 + cfg['n'])]

    if shared is None:
        shared = {}
    if not isinstance(shared, dict):
        raise ValueError('shared must be a dict')
    for key, value in shared.items():
        if key not in valid_params:
            raise ValueError('Unknown parameter %r for %s' % (key, setup))
        if isinstance(value, (list, tuple, dict, set)) or value is None:
            raise ValueError('%s must be a scalar (no lists/arrays)' % key)

    params = DEFAULTS[setup].copy()
    params.update(shared)

    if reactors is None:
        reactors = {}
    if not isinstance(reactors, dict):
        raise ValueError('reactors must be a dict keyed by reactor id')
    for rid, overrides in reactors.items():
        if rid not in reactor_ids:
            raise ValueError('Unknown reactor %r for %s' % (rid, setup))
        if not isinstance(overrides, dict):
            raise ValueError('Overrides for reactor %s must be a dict' % rid)
        for key, value in overrides.items():
            if key not in valid_params:
                raise ValueError('Unknown parameter %r for %s' % (key, setup))
            if key in GLOBAL_PARAMS:
                raise ValueError('%s is global and cannot be set per reactor' % key)
            if isinstance(value, (list, tuple, dict, set)) or value is None:
                raise ValueError('%s in reactor %s must be a scalar' % (key, rid))

    t_duration = float(params['t_duration'])
    pH_profile = np.linspace(0.05, t_duration, int(t_duration) * 5).tolist()
    time_pulses = (np.arange(5 + 5 / 60, t_duration, 10 / 60).tolist()
                   if setup in ('MBR', 'MBR2') else [])
    time_dextrine = (np.arange(5 + 10 / 60, t_duration, 2).tolist()
                     if setup == 'MBR2' else [])
    time_enzyme = (np.arange(5 + 30 / 60, t_duration, 0.5).tolist()
                   if setup == 'MBR2' else [])

    design = {cfg['exp_name']: {cfg['brxtor_type']: {}}}
    for rid in reactor_ids:
        p = params.copy()
        p.update(reactors.get(rid, {}))

        entry = {
            'IC_Xv': float(p['IC_Xv']),
            'IC_Glucose': float(p['IC_Glucose']),
            'Glucose_feed': float(p['Glucose_feed']),
            'Induction_time': float(p['Induction_time']),
            'Inductor_conc': float(p['Inductor_conc']),
            'pH_setpoint': float(p['pH_setpoint']),
            'T_setpoint': float(p['T_setpoint']),
        }
        if setup == 'MBR2':
            entry['Dextrine_feed'] = float(p['Dextrine_feed'])
            entry['Enzyme_feed'] = float(p['Enzyme_feed'])
        if setup == 'FB':
            entry['Feed_rate'] = float(p['Feed_rate'])
            entry['Feed_start'] = float(p['Feed_start'])
            entry['Feed_end'] = float(p['Feed_end'])

        profile = {
            'time_pulse': time_pulses,
            'Feed_pulse': [float(p['Feed_pulse'])] * len(time_pulses)
                          if setup in ('MBR', 'MBR2') else [],
        }
        if setup == 'MBR2':
            profile['time_dextrine'] = time_dextrine
            profile['Feed_dextrine'] = [float(p['Feed_dextrine'])] * len(time_dextrine)
            profile['time_enzyme'] = time_enzyme
            profile['Feed_enzyme'] = [float(p['Feed_enzyme'])] * len(time_enzyme)
        profile['pH_profile'] = pH_profile
        entry['Pulse_profile'] = profile

        design[cfg['exp_name']][cfg['brxtor_type']][rid] = entry

    if write:
        out_file = os.path.join(base_dir, cfg['folder'], 'Design_strategy.json')
        with open(out_file, 'w') as outfile:
            json.dump(design, outfile, indent=2)
        print(f"{setup}: wrote {len(reactor_ids)} reactors -> {out_file}")
    return design


if __name__ == '__main__':
    create_design(sys.argv[1] if len(sys.argv) > 1 else 'MBR')
