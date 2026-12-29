"""Generate per-reactor parameter sets for the fed-batch (FB) simulator.

Reads the shared strain definition from the parent folder
(``../SIMULATOR_strain.json``) and writes ``SIMULATOR_params.json`` in this
folder: one complete 24-value parameter vector (22 shared kinetic parameters
+ ``kla`` + ``k_sensor``) per reactor, keyed by reactor index ``"0".."5"``.

The same noise formula used previously in ``Create_design.py`` is applied here
and persisted, so ``Create_design`` no longer resamples parameters.
"""

import json

import numpy as np

N_REACTORS = 6
STRAIN_FILE = '../SIMULATOR_strain.json'
PARAMS_FILE = 'SIMULATOR_params.json'
PARAM_SECTION = 'Parameters_fb'


def generate_params(n_reactors=N_REACTORS, strain_file=STRAIN_FILE,
                    out_file=PARAMS_FILE):
    """Create and save the per-reactor FB parameter JSON.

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
        Mapping ``{"0": [...24 values...], ...}`` that was written to disk.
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
        params[str(i)] = params_shared.tolist() + kla.tolist() + k_sensor.tolist()

    with open(out_file, 'w') as outfile:
        json.dump(params, outfile)

    return params


if __name__ == '__main__':
    generate_params()
