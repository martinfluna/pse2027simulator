"""Run the MBR simulator in a loop when acceleration is not 54000.

For acceleration=54000 a single Run_one_shot step covers the whole
experiment, so Run_one_shot is reused. For any other acceleration the
simulation advances step by step through Node_run_simulator.run_sim().
The acceleration is always read from SIMULATOR_config.json.
"""

import json
import time

import Node_run_simulator
import Node_start_simulator
import Run_one_shot

# Simulated minutes between two run_sim() calls in the slow loop.
STEP_MINUTES = 1.0


def _sleep_step(seconds, stop_event):
    """Sleep in short chunks so the stop flag is checked often."""
    if stop_event is None:
        time.sleep(seconds)
        return
    deadline = time.time() + seconds
    while True:
        remaining = deadline - time.time()
        if remaining <= 0 or stop_event.is_set():
            return
        time.sleep(min(0.05, remaining))


def run_simulator(regenerate_config=False, stop_event=None,
                  step_minutes=STEP_MINUTES):
    """Run the simulator using the acceleration stored in the config.

    Parameters
    ----------
    regenerate_config : bool
        If True, run Create_design.py first (default Run_one_shot behaviour).
        The web app generates the config itself, so it passes False.
    stop_event : threading.Event or None
        If provided, the loop stops cooperatively when the event is set.
    step_minutes : float
        Simulated minutes between steps. Real sleep = step_minutes * 60 /
        acceleration, so each step advances that much simulated time.
    """
    if stop_event is not None and stop_event.is_set():
        return

    step_minutes = float(step_minutes)
    if step_minutes <= 0:
        raise ValueError('step_minutes must be positive')

    if regenerate_config:
        import runpy
        runpy.run_path('Create_design.py')

    with open('SIMULATOR_config.json') as json_file:
        config = json.load(json_file)
    acceleration = float(config['acceleration'])
    if acceleration <= 0:
        raise ValueError('acceleration must be positive')
    experiment_duration = config['experiment_duration']

    if acceleration == 54000:
        Run_one_shot.run_one_shot(regenerate=False, stop_event=stop_event)
        return

    sleep_seconds = step_minutes * 60.0 / acceleration
    Node_start_simulator.start_sim()
    while True:
        if stop_event is not None and stop_event.is_set():
            return
        with open('SIMULATOR_state.json') as json_file:
            state = json.load(json_file)
        if state['time'] >= experiment_duration:
            break
        _sleep_step(sleep_seconds, stop_event)
        if stop_event is not None and stop_event.is_set():
            return
        Node_run_simulator.run_sim()
        if stop_event is not None and stop_event.is_set():
            return


if __name__ == '__main__':
    run_simulator(regenerate_config=False)
