"""Generate per-reactor/well parameter sets for the simulator setups.

Combines the four per-simulator generators (MBR, MBR2, 96well, FB). Reads the
shared strain definition from ``SIMULATOR_strain.json`` in this folder and
writes ``SIMULATOR_params.json`` in the corresponding simulator subfolder.

Usage
-----
    generate_params(['MBR', 'FB'])          # from Python
    python3 function_generate_param.py      # runs main() -> ['MBR', 'FB']
    python3 function_generate_param.py MBR2 # generate selected setup(s)
"""

import json
import os
import sys

import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STRAIN_FILE = os.path.join(BASE_DIR, 'SIMULATOR_strain.json')

SETUPS = {
    'MBR': {'folder': 'Simulator_MBR', 'n_reactors': 24, 'section': 'Parameters_mbr'},
    'MBR2': {'folder': 'Simulator_MBR2', 'n_reactors': 24, 'section': 'Parameters_mbr2'},
    '96well': {'folder': 'Simulator_96well', 'n_reactors': 96, 'section': 'Parameters_96wp'},
    'FB': {'folder': 'Simulator_FB', 'n_reactors': 6, 'section': 'Parameters_fb'},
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


def generate_params(setups, strain_file=STRAIN_FILE, base_dir=BASE_DIR):
    """Create and save per-reactor/well parameter JSONs for the given setups.

    Parameters
    ----------
    setups : list[str] | str
        Setup name(s) to generate, e.g. ``['MBR', 'FB']``.
    strain_file : str
        Path to the root strain JSON.
    base_dir : str
        Root folder containing the simulator subfolders.

    Returns
    -------
    dict
        Mapping ``{setup: params_dict}`` for each generated setup.
    """
    if isinstance(setups, str):
        setups = [setups]
    setups = [_normalize_setup(s) for s in setups]

    with open(strain_file) as json_file:
        simulator_strain = json.load(json_file)

    shared = simulator_strain['Parameters_shared']
    results = {}

    for setup in setups:
        cfg = SETUPS[setup]
        section = simulator_strain[cfg['section']]

        params = {}
        for i in range(cfg['n_reactors']):
            # Shared kinetic parameters: no noise (kept as nominal values).
            params_shared = np.array(shared).tolist()
            # Reactor/well-specific parameters: kla with ±8.25%, k_sensor with ±16.5%.
            kla = (section[0] * (1 + 0.33 * (np.random.random(1) - .5) / 2)).tolist()
            k_sensor = (section[1] * (1 + 0.66 * (np.random.random(1) - .5) / 2)).tolist()
            # Extra section values (e.g. MBR2 dextrine/enzyme params) are kept fixed.
            params[str(i)] = params_shared + kla + k_sensor + list(section[2:])

        out_file = os.path.join(base_dir, cfg['folder'], 'SIMULATOR_params.json')
        with open(out_file, 'w') as outfile:
            json.dump(params, outfile)

        results[setup] = params
        print(f"{setup}: wrote {len(params)} parameter vectors ({len(next(iter(params.values())))} values) -> {out_file}")

    return results


def main():
    setups = ['MBR','96well']
    generate_params(setups)


if __name__ == '__main__':
    if len(sys.argv) > 1:
        generate_params(sys.argv[1:])
    else:
        main()
