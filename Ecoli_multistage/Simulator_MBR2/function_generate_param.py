"""Generate per-reactor parameter sets for the extended MBR simulator.

Reads the shared strain definition from the parent folder
(``../SIMULATOR_strain.json``) and writes ``SIMULATOR_params.json`` in this
folder: one complete 27-value parameter vector (22 shared kinetic parameters
+ ``kla`` + ``k_sensor`` + ``k_s`` + ``k_r`` + ``Krs``) per reactor, keyed by
reactor index ``"0".."23"``.

The same noise formula used previously in ``Create_design.py`` is applied here
and persisted, so ``Create_design`` no longer resamples parameters. The three
dextrine/enzyme parameters keep their nominal values (no noise).
"""

import json

import numpy as np

N_REACTORS = 24
STRAIN_FILE = '../SIMULATOR_strain.json'
PARAMS_FILE = 'SIMULATOR_params.json'
PARAM_SECTION = 'Parameters_mbr2'


def generate_params(n_reactors=N_REACTORS, strain_file=STRAIN_FILE,
                    out_file=PARAMS_FILE):
    """Create and save the per-reactor MBR2 parameter JSON.

    Parameters
    ----------
    n_reactors : int
        Number of reactors (indices ``0`` .. ``n_reactors - 1``).
    strain_file : str
        Path to the root strain JSON, relative to this folder.
    out_file : str
        Destination path for the generated parameter JSON.

    Returns
    -------
    dict
        Mapping ``{"0": [...27 values...], ...}`` that was written to disk.
    """
    with open(strain_file) as json_file:
        SIMULATOR_strain = json.load(json_file)

    shared = SIMULATOR_strain['Parameters_shared']
    mbr = SIMULATOR_strain[PARAM_SECTION]

    params = {}
    for i in range(n_reactors):
        params_shared = np.array(shared) * (1 + 0.33 * (np.random.random(len(shared)) - .5) / 2)
        kla = mbr[0] * (1 + 0.33 * (np.random.random(1) - .5) / 2)
        k_sensor = mbr[1] * (1 + 0.66 * (np.random.random(1) - .5) / 2)
        params[str(i)] = (params_shared.tolist() + kla.tolist() + k_sensor.tolist()
                          + [mbr[2], mbr[3], mbr[4]])

    with open(out_file, 'w') as outfile:
        json.dump(params, outfile)

    return params


if __name__ == '__main__':
    generate_params()
