"""Plot MBR simulator results from db_simulator.json and SIMULATOR_state.json.

Usage:
    python3 Plot_results.py              # all reactors, in a window
    python3 Plot_results.py 19419 19420  # only selected reactors
"""

import json
import os
import sys

# Force an interactive backend even if the environment sets MPLBACKEND=Agg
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
    """Return (time [h], value) from a measurements_aggregated key."""
    meas = db[reactor]['measurements_aggregated'][key]
    t = np.array(list(meas['measurement_time'].values()), dtype=float) / 3600
    y = np.array(list(meas[key].values()), dtype=float)
    return t, y


def state_series(state, reactor, species):
    """Return (time [h], value) from the complete simulated trajectory."""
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
            ax.plot(t, y, '-', linewidth=1, alpha=0.7, label='sim' if reactor == reactors[0] else None)
            ts, ys = db_series(db, reactor, db_key)
            if species == 'Xv':
                ys = ys / OD600_FACTOR
            ax.plot(ts, ys, '.', markersize=3, alpha=0.6,
                    label='db' if reactor == reactors[0] else None)
        ax.set_ylabel(species + (' (OD600/2.7027)' if species == 'Xv' else ''))
        ax.set_xlim(0, config['experiment_duration'])

    # Cumulated feed volumes from the db (setpoints written by the simulator)
    ax = axes[5]
    feed_keys = {
        'Cumulated_feed_volume_glucose': 'glucose',
    }
    for key, label in feed_keys.items():
        ts, ys = db_series(db, reactors[0], key)
        ax.plot(ts, ys, '-', label=label)
    ax.axvline(config[reactors[0]]['Induction_time'], color='k', linestyle='--',
               label='induction')
    ax.set_ylabel('cumulated feed [L]')
    ax.set_xlabel('time [h]')
    ax.set_xlim(0, config['experiment_duration'])
    ax.axvline(config[reactors[0]]['Feed_start'], color='gray', linestyle=':',
               label='feed start')
    ax.legend(fontsize=8)

    axes[0].legend(fontsize=8)
    axes[0].set_title('MBR simulator — %d reactors' % len(reactors))
    fig.tight_layout()
    print('reactors:', len(reactors), 'simulated time:', state['time'], 'h, iter:', state['iter'])
    plt.show()


if __name__ == '__main__':
    main()
