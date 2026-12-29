"""Plot 96-well plate results from db_simulator.json and SIMULATOR_state.json.

Usage:
    python3 Plot_results.py                 # all wells, in a window
    python3 Plot_results.py 19419 19420     # only selected wells

The continuous lines are the simulated trajectories (All). The dots are the
terminal measurements in db_simulator.json; DOT and pH there are the filtered
sensors (DOT_ss / pH_ss), not the real states.
"""

import json
import os
import sys

os.environ.pop('MPLBACKEND', None)

import matplotlib
for backend in ('TkAgg', 'QtAgg', 'Qt5Agg', 'GTK3Agg'):
    try:
        matplotlib.use(backend, force=True)
        import matplotlib.pyplot as plt
        plt.figure()
        plt.close()
        break
    except Exception:
        continue
else:
    print('No hay backend interactivo disponible (se usara Agg: no se podra mostrar la ventana)')
    matplotlib.use('Agg', force=True)
    import matplotlib.pyplot as plt

import numpy as np


OD600_FACTOR = 2.7027
SPECIES = ['Xv', 'Glucose', 'Acetate', 'DOT', 'pH']


def load_json(filename):
    with open(filename) as json_file:
        return json.load(json_file)


def db_series(db, reactor, key):
    meas = db[reactor]['measurements_aggregated'][key]
    t = np.array(list(meas['measurement_time'].values()), dtype=float) / 3600
    y = np.array(list(meas[key].values()), dtype=float)
    return t, y


def state_series(state, reactor, species):
    series = state[reactor]['All'][species]
    return np.array(series['time'], dtype=float), np.array(series['Value'], dtype=float)


def main():
    state = load_json('SIMULATOR_state.json')
    db = load_json('db_simulator.json')
    config = load_json('SIMULATOR_config.json')

    reactors = sys.argv[1:] if len(sys.argv) > 1 else config['Brxtor_list']

    fig, axes = plt.subplots(2, 3, figsize=(16, 9), sharex=False)
    axes = axes.flatten()

    for idx, species in enumerate(SPECIES):
        ax = axes[idx]
        db_key = 'OD600' if species == 'Xv' else species
        for reactor in reactors:
            t, y = state_series(state, reactor, species)
            ax.plot(t, y, '-', linewidth=1, alpha=0.7,
                    label='sim' if reactor == reactors[0] else None)
            ts, ys = db_series(db, reactor, db_key)
            if species == 'Xv':
                ys = ys / OD600_FACTOR
            ax.plot(ts, ys, '.', markersize=8, alpha=0.8,
                    label='db' if reactor == reactors[0] else None)
        ax.set_ylabel(species + (' (OD600/2.7027)' if species == 'Xv' else ' (sensor)' if species in ('DOT', 'pH') else ''))

    # Time axes must end at t_final (the wells panel has its own x scale).
    t_final = config['experiment_duration']
    for ax in axes[:len(SPECIES)]:
        ax.set_xlim(0, t_final)
        ax.set_xticks(np.arange(0, t_final + 1, 2))

    # Final GFP across wells (replaces the old cumulated-feed panel).
    ax = axes[5]
    wells = np.arange(len(reactors))
    finals = []
    for reactor in reactors:
        ts, ys = db_series(db, reactor, 'Fluo_GFP')
        finals.append(ys[-1])
    ax.scatter(wells, finals, s=18)
    ax.set_ylabel('Fluo_GFP final')
    ax.set_xlabel('well index')
    ax.set_xlim(-0.5, len(reactors) - 0.5)
    ax.set_title('final GFP per well')

    axes[0].legend(fontsize=8)
    axes[0].set_title('96-well plate — batch, sample final (%d wells)' % len(reactors))
    fig.tight_layout()
    s0 = state[reactors[0]]['Sample']
    print('wells:', len(reactors), 'species:', len(config['Species_list']),
          'simulated time:', state['time'], 'h, iter:', state['iter'],
          'samples Xv/DOT_ss/pH_ss:', len(s0['Xv']['time']), '/',
          len(s0['DOT_ss']['time']), '/', len(s0['pH_ss']['time']))
    plt.show()


if __name__ == '__main__':
    main()
