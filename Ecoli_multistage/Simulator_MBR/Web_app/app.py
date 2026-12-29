"""Web app to generate the MBR config, run the simulator and plot results.

Run from anywhere:
    python3 Web_app/app.py
then open http://localhost:5000

Backend: Tornado (already installed; no extra packages needed).
All simulator JSON files live in the parent Simulator_MBR folder.
"""

import json
import os
import runpy
import sys
import threading
import traceback
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import tornado.ioloop
import tornado.web
from tornado.options import define, options

WEB_DIR = os.path.dirname(os.path.abspath(__file__))
SIM_DIR = os.path.dirname(WEB_DIR)
sys.path.insert(0, SIM_DIR)
os.chdir(SIM_DIR)

import Run_loop  # noqa: E402
import Run_one_shot  # noqa: E402

CONFIG_FILE = 'SIMULATOR_config.json'
STATE_FILE = 'SIMULATOR_state.json'
DB_FILE = 'db_simulator.json'
# Points per series sent to the frontend, sampled on a uniform time grid.
MAX_PLOT_POINTS = 1600
# The app runs jobs in a thread, so avoid fork() from a threaded process.
PARALLEL_MP_CONTEXT = 'forkserver'

define('port', default=5000, help='port to listen on')

_pool = ThreadPoolExecutor(max_workers=1)
_job_lock = threading.Lock()
STOP_EVENT = threading.Event()
JOB = {'status': 'idle', 'message': '', 'acceleration': 54000}


def load_json(filename):
    with open(filename) as json_file:
        return json.load(json_file)


def save_json(filename, data):
    with open(filename, 'w') as outfile:
        json.dump(data, outfile)


def form_config(payload):
    """Generate SIMULATOR_config.json from Create_design.py + form values."""
    runpy.run_path('Create_design.py')
    config = load_json(CONFIG_FILE)

    acceleration = float(payload.get('acceleration', config['acceleration']))
    if acceleration <= 0:
        raise ValueError('acceleration must be positive')
    config['acceleration'] = acceleration

    step_minutes = float(payload.get('step_minutes',
                                     config.get('step_minutes', Run_loop.STEP_MINUTES)))
    if step_minutes <= 0:
        raise ValueError('step_minutes must be positive')
    config['step_minutes'] = step_minutes

    pH_setpoint = None
    if 'pH_setpoint' in payload:
        pH_setpoint = float(payload['pH_setpoint'])
        if not 0 <= pH_setpoint <= 14:
            raise ValueError('pH_setpoint must be between 0 and 14')

    T_setpoint = None
    if 'T_setpoint' in payload:
        T_setpoint = float(payload['T_setpoint'])
        if not 20 <= T_setpoint <= 50:
            raise ValueError('T_setpoint must be between 20 and 50')

    pulse_times = config[config['Brxtor_list'][0]]['Pulse_profile']['time_pulse']
    feed_pulse = None
    if 'Feed_pulse' in payload:
        feed_pulse = [float(v) for v in str(payload['Feed_pulse']).replace(',', ' ').split()]
        if len(feed_pulse) == 1:
            feed_pulse = feed_pulse * len(pulse_times)
        elif len(feed_pulse) != len(pulse_times):
            raise ValueError('Feed_pulse length must be 1 or %d' % len(pulse_times))

    for reactor in config['Brxtor_list']:
        for key in ('Glucose_feed', 'Induction_time', 'Inductor_conc'):
            if key in payload:
                config[reactor][key] = float(payload[key])
        if pH_setpoint is not None:
            config[reactor]['pH_setpoint'] = pH_setpoint
        if T_setpoint is not None:
            config[reactor]['T_setpoint'] = T_setpoint
        if feed_pulse is not None:
            config[reactor]['Pulse_profile']['Feed_pulse'] = list(feed_pulse)

    # Node_run_simulator picks this up to build the ProcessPoolExecutor context.
    config['parallel_mp_context'] = PARALLEL_MP_CONTEXT

    save_json(CONFIG_FILE, config)
    return config


def run_job(payload):
    global JOB
    try:
        config = form_config(payload)
        acceleration = config['acceleration']
        with _job_lock:
            JOB.update(status='running', acceleration=acceleration,
                       message='Simulando...')
        Run_loop.run_simulator(regenerate_config=False, stop_event=STOP_EVENT,
                               step_minutes=config['step_minutes'])
        if STOP_EVENT.is_set():
            state = load_json(STATE_FILE)
            with _job_lock:
                JOB.update(status='stopped', acceleration=acceleration,
                           message='Ejecución detenida en t=%.2f h, iter=%d'
                                   % (state['time'], state['iter']))
        else:
            state = load_json(STATE_FILE)
            with _job_lock:
                JOB.update(status='done',
                           message='time=%.2f h, iter=%d' % (state['time'], state['iter']))
    except Exception:
        with _job_lock:
            JOB.update(status='error', message=traceback.format_exc())


class BaseHandler(tornado.web.RequestHandler):
    def set_default_headers(self):
        self.set_header('Content-Type', 'application/json; charset=utf-8')


class IndexHandler(tornado.web.RequestHandler):
    def get(self):
        with open(os.path.join(WEB_DIR, 'static', 'index.html')) as html_file:
            self.write(html_file.read())


class ConfigHandler(BaseHandler):
    def get(self):
        config = load_json(CONFIG_FILE)
        reactor = config['Brxtor_list'][0]
        self.write({
            'acceleration': config['acceleration'],
            'step_minutes': config.get('step_minutes', Run_loop.STEP_MINUTES),
            'experiment_duration': config['experiment_duration'],
            'Glucose_feed': config[reactor]['Glucose_feed'],
            'Induction_time': config[reactor]['Induction_time'],
            'Inductor_conc': config[reactor]['Inductor_conc'],
            'pH_setpoint': config[reactor]['pH_setpoint'],
            'T_setpoint': config[reactor]['T_setpoint'],
            'Feed_pulse': config[reactor]['Pulse_profile']['Feed_pulse'],
            'time_pulse': config[reactor]['Pulse_profile']['time_pulse'],
            'reactors': config['Brxtor_list'],
        })

    def post(self):
        payload = json.loads(self.request.body.decode('utf-8'))
        try:
            config = form_config(payload)
            self.write({'ok': True, 'acceleration': config['acceleration'],
                        'step_minutes': config['step_minutes']})
        except Exception as exc:
            self.set_status(400)
            self.write({'ok': False, 'error': str(exc)})


class RunHandler(BaseHandler):
    def post(self):
        with _job_lock:
            if JOB['status'] == 'running':
                self.set_status(409)
                self.write({'ok': False, 'error': 'simulacion ya en curso'})
                return
            STOP_EVENT.clear()
            JOB.update(status='running', message='Iniciando...')
        payload = json.loads(self.request.body.decode('utf-8')) if self.request.body else {}
        _pool.submit(run_job, payload)
        self.write({'ok': True})


class StopHandler(BaseHandler):
    def post(self):
        with _job_lock:
            if JOB['status'] != 'running':
                self.set_status(409)
                self.write({'ok': False, 'error': 'no hay simulacion en curso'})
                return
            STOP_EVENT.set()
            JOB.update(message='Deteniendo...')
        self.write({'ok': True})


class StatusHandler(BaseHandler):
    def get(self):
        with _job_lock:
            self.write(dict(JOB))


def time_grid_indices(time, max_points=MAX_PLOT_POINTS):
    """Indices closest to a uniform grid in simulated time.

    The stored series is not uniform in time: the batch has far fewer points
    than the fed-batch phase, so sampling by index starves the batch. If the
    time array is not strictly increasing, fall back to index sampling.
    """
    array = np.asarray(time, dtype=float)
    n = len(array)
    if n <= max_points:
        return np.arange(n)
    if n < 2 or np.any(np.diff(array) <= 0):
        return np.unique(np.linspace(0, n - 1, max_points).astype(int))
    grid = np.linspace(array[0], array[-1], max_points)
    after = np.clip(np.searchsorted(array, grid), 1, n - 1)
    before = after - 1
    take_after = np.abs(array[after] - grid) <= np.abs(array[before] - grid)
    return np.where(take_after, after, before)


def step_hold_on_grid(source_time, source_values, grid):
    """Evaluate a cumulative (staircase) series on ``grid``, holding values.

    Returns 0 before the first measurement and the last value after the last
    one, so the feed starts at zero and keeps its steps at pulse times.
    """
    t = np.asarray(source_time, dtype=float)
    v = np.asarray(source_values, dtype=float)
    result = np.zeros_like(grid, dtype=float)
    if len(t) == 0:
        return result
    order = np.argsort(t)
    t, v = t[order], v[order]
    pos = np.searchsorted(t, grid, side='right') - 1
    has_value = pos >= 0
    result[has_value] = v[np.clip(pos[has_value], 0, len(v) - 1)]
    return result


class ShutdownHandler(BaseHandler):
    def post(self):
        self.write({'ok': True, 'message': 'deteniendo la app'})
        self.finish()
        tornado.ioloop.IOLoop.current().add_callback(
            tornado.ioloop.IOLoop.current().stop)


class DataHandler(BaseHandler):
    def get(self):
        config = load_json(CONFIG_FILE)
        state = load_json(STATE_FILE)
        db = load_json(DB_FILE)
        reactor = self.get_argument('reactor', config['Brxtor_list'][0])
        if reactor not in config['Brxtor_list']:
            self.set_status(400)
            self.write({'error': 'unknown reactor'})
            return

        species = ['Xv', 'Glucose', 'Acetate', 'DOT', 'Fluo_GFP', 'pH']
        # The plots show the filtered sensor signals under the usual names.
        source_names = {'DOT': 'DOT_ss', 'pH': 'pH_ss'}
        all_data = state[reactor]['All']
        source_time = np.asarray(all_data['Xv']['time'], dtype=float)
        indices = time_grid_indices(source_time)
        grid = source_time[indices]
        result = {
            'reactor': reactor,
            'reactors': config['Brxtor_list'],
            'time': grid.tolist(),
            'species': species,
            'series': {name: np.asarray(
                all_data[source_names.get(name, name)]['Value'], dtype=float
            )[indices].tolist() for name in species},
            'current': {name: float(state[reactor]['Current'][source_names.get(name, name)])
                        for name in species + ['Volume', 'e']},
        }
        feed = db[reactor]['measurements_aggregated']['Cumulated_feed_volume_glucose']
        feed_time = np.asarray(list(feed['measurement_time'].values()), dtype=float) / 3600
        feed_values = np.asarray(list(feed['Cumulated_feed_volume_glucose'].values()),
                                 dtype=float)
        result['feed_time'] = grid.tolist()
        result['feed'] = step_hold_on_grid(feed_time, feed_values, grid).tolist()
        self.write(result)


def make_app():
    return tornado.web.Application([
        (r'/', IndexHandler),
        (r'/api/config', ConfigHandler),
        (r'/api/run', RunHandler),
        (r'/api/stop', StopHandler),
        (r'/api/status', StatusHandler),
        (r'/api/data', DataHandler),
        (r'/api/shutdown', ShutdownHandler),
        (r'/static/(.*)', tornado.web.StaticFileHandler,
         {'path': os.path.join(WEB_DIR, 'static')}),
    ], debug=True)


if __name__ == '__main__':
    tornado.options.parse_command_line()
    app = make_app()
    app.listen(options.port)
    print('Web app en http://localhost:%d' % options.port, flush=True)
    try:
        tornado.ioloop.IOLoop.current().start()
    finally:
        _pool.shutdown(wait=False, cancel_futures=True)
        # Ensure the process exits even if a simulation thread is still alive.
        os._exit(0)
