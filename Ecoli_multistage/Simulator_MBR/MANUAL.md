# Manual / tutorial del simulador MBR (*E. coli*)

Guía práctica para correr, configurar y entender el simulador de 24 reactores MBR de 10 ml
(ids `19419` … `19442`) contenido en `Simulator_MBR/`.

---

## 1. Antes de empezar

| Regla | Detalle |
|---|---|
| Siempre desde esta carpeta | Todos los JSON se leen/escriben con rutas relativas. `cd .../Simulator_MBR` antes de correr cualquier script. |
| Usar `python3` | `python` no existe. Disponibles: `numpy`, `scipy`, `matplotlib`, `tornado`. **No hay** `pandas`, `pip`, Flask/FastAPI/Streamlit. |
| Entorno NumPy/SciPy | En este sistema conviene correr con `PYTHONNOUSERSITE=1` (el `scipy` del sistema choca con un NumPy 2.x de usuario). Para graficar sin ventana: `DISPLAY= MPLBACKEND=Agg`. |
| No tocar la cepa | `../SIMULATOR_strain.json` solo da los valores nominales; editarlo solo con indicación explícita. Los parámetros usados están en `SIMULATOR_params.json` (local) y se regeneran con `function_generate_param.py`. |
| No tocar el repo padre | `/home/ml/Dropbox/CONICET/Kiwi/pse_2026a/Ecoli_multistage/` es **solo referencia**. |
| Sin dextrina ni enzima | Solo glucosa. `Feed_pulse = 5` es el default. |
| Apagar la web app siempre | Al terminar una prueba, `POST /api/shutdown`, botón "Detener app", `Ctrl+C` o `pkill -f '[l]aunch_web_app.py'`. Verificar con `pgrep -af '[l]aunch_web_app.py'` (debe dar "sin procesos"). Si la levantaste con `python3 Web_app/app.py`, usar `pgrep -af '[W]eb_app/app.py'`. |

Para graficar en ventana hace falta display; en este entorno hay `DISPLAY=:0` y TkAgg funciona.

---

## 2. Quickstart (la corrida más corta)

```bash
cd /home/ml/Dropbox/CONICET/Kiwi/pse_2026a/Ecoli_multistage/Simulator_MBR

PYTHONNOUSERSITE=1 python3 Run_one_shot.py
```

`Run_one_shot.py` regenera el config, inicializa el estado y hace una única integración.
**Nota**: la salida de abajo corresponde a `acceleration=54000` (el valor que genera hoy
`Load_design.py`/`Create_design.py`), así que `python3 Run_one_shot.py` cubre las 14 h en un paso. Si
quisieras usar otro valor, editá `acceleration` en `Load_design.py`/`Create_design.py` (o en el config) y llamá con
`regenerate_config=False`.

Salida esperada con 54000 (los valores pueden variar porque los 22 cinéticos, `kla` y
`k_sensor` tienen ruido persistido en `SIMULATOR_params.json`):

```
Time final 14.0
4.2                      # segundos de run_sim() con simulate_parallel (orientativo)
acceleration: 54000
iter: 1 time: 14.0
Xv final: 2.18...
DOT samples: 350
OD600 samples: 13
Glucose feed points: 54
```

Con la integración paralela el one-shot completo tarda ~segundos de wall. El tiempo de
`run_sim()` se imprime en pantalla. `python3 Run_one_shot2.py` además abre el plot al
final (bloquea hasta cerrar la ventana); para medir sin plot usar
`python3 -c "import Run_one_shot2 as r; r.run_one_shot()"`.

Para ver las curvas:

```bash
python3 Plot_results.py            # todos los reactores
python3 Plot_results.py 19419 19420  # reactores puntuales
```

La ventana bloquea la terminal hasta que la cierres: es comportamiento normal, no un cuelgue.

---

## 3. Archivos y flujo de datos

| Archivo | Qué hace |
|---|---|
| `function_generate_param.py` | Genera `SIMULATOR_params.json` desde `../SIMULATOR_strain.json`. Aplica ruido ±8.25% a los 22 cinéticos, ±8.25% a `kla` y ±16.5% a `k_sensor`; ejecutarlo solo al querer re-sortear. |
| `SIMULATOR_params.json` | 24 vectores de 24 parámetros, claves `"0"`…`"23"`. Es la fuente de `config['Params']`; no editar a mano. |
| `Load_design.py` | Genera `SIMULATOR_config.json` leyendo `Design_strategy.json` + `SIMULATOR_params.json` (esquema `[Exp][Tipo_reactor][reactor_id]`, `pH_profile` dentro de `Pulse_profile`, `Params` por reactor). Escribe `acceleration` (hoy 54000), 24 reactores, IC (incluye `pH=7.5`), feeds, pulsos, `pH_setpoint=7`, `T_setpoint=37` y tiempos de muestreo. |
| `Create_design.py` | Versión anterior con diseño embebido (la web app usa este flujo). Genera el mismo formato de config. |
| `SIMULATOR_config.json` | **Entrada de diseño**. Es la única fuente de verdad de la aceleración y de los setpoints. La app agrega `parallel_mp_context='forkserver'`; si la clave no existe, el CLI usa `fork`. |
| `function_create_param.py` | Quedó en la carpeta pero `Load_design.py`/`Create_design.py` ya no lo importan. |
| `Node_start_simulator.py` | `start_sim()` crea `SIMULATOR_state.json`, `SIMULATOR_design.json` y `db_simulator.json` desde el config. |
| `Node_run_simulator.py` | `run_sim()` avanza **un paso**: lee state/design/config/db, integra, muestrea y vuelve a escribir. Llama a `simulate_parallel(...)` con `mp_context` según `config['parallel_mp_context']`. |
| `method_simulator.py` | `simulate()` (serial), `simulate_parallel()` (un proceso por reactor, ver §3.1), `sample()`, `read()` y `write()` (base de datos JSON). |
| `function_simulation.py` | Modelo ODE (BDF, 8 estados). `H=13000`, `DO_star=100`, `n_ox=4`, `rev=0` hardcodeados; sin corrección de IC. Cinética con `mu_net/q_prod`, factores de inductor/pH/temperatura/acetato. El estado 8 es `[H+]=10**(-pH)` y el control de pH actúa en los tiempos de `pH_profile`. |
| `Run_one_shot.py` | Pipeline de prueba con accel=54000: regenera config → `start_sim()` → `sleep(1)` → `run_sim()` + diagnostics. |
| `Run_loop.py` | `run_simulator(regenerate_config=False)`: con 54000 delega en `Run_one_shot`; con otra accel repite `run_sim()` hasta `experiment_duration`. |
| `Plot_results.py` | Gráficos en ventana desde `db_simulator.json` + `SIMULATOR_state.json`. No guarda imágenes. |
| `Web_app/app.py`, `Web_app/static/index.html` | Servidor Tornado + frontend (form con `pH_setpoint` y `T_setpoint`, gráficos en canvas incluido `pH`, botones de detener ejecución/apagar). |
| `launch_web_app.py` | Launcher para Spyder (F5): levantar con `python3 launch_web_app.py`, puerto 5000 editable en la variable `PORT`. No llama a `parse_command_line()` ni a `os._exit(0)`, así que no mata el kernel. |
| `README.md`, `agent.md`, `MANUAL.md` | Resumen, notas de implementación y este tutorial. |

Flujo:

```
function_generate_param.py → SIMULATOR_params.json   (solo al re-sortear)
Load_design.py (Design_strategy.json) / Create_design.py → SIMULATOR_config.json
        → Node_start_simulator.py → state / design / db
        → (Run_one_shot2/Run_one_shot | Run_loop) → Node_run_simulator.py → method_simulator.py → function_simulation.py
        → Plot_results.py  o  Web_app (/api/data)
```

### 3.1. Ejecución paralela y `mp_context`

`method_simulator.simulate_parallel()` hace lo mismo que `simulate()`, pero integra cada reactor
en un proceso distinto con `ProcessPoolExecutor` (helper `_simulate_one_reactor()` a nivel de
módulo). `sample()` y `write()` siguen en el proceso padre: el ruido y la DB no cambian.

- Por defecto usa `min(24, os.cpu_count())` workers (16 en esta máquina). Medido con IC frescas:
  `simulate()` serial 13.3 s, paralelo 2.05 s (**6.5×**), trayectorias idénticas bit a bit.
- `Node_run_simulator.py` lee `SIMULATOR_config.json['parallel_mp_context']` y lo pasa como
  `mp_context`. Si la clave no existe, queda `None` → **`fork`** (CLI, rápido).
- La web app escribe `parallel_mp_context='forkserver'` en el config (`Web_app/app.py`,
  `PARALLEL_MP_CONTEXT`): el job corre en un hilo del `ThreadPoolExecutor` y hacer `fork()` desde
  un proceso con hilos es riesgoso en Python 3.12. `forkserver` evita heredar locks.
- Para forzar otro contexto desde el CLI:
  `python3 -c "import multiprocessing as mp, json; c=json.load(open('SIMULATOR_config.json')); c['parallel_mp_context']='spawn'; json.dump(c, open('SIMULATOR_config.json','w'))"`.
  Ojo: regenerar el config (`Load_design.py`/`Create_design.py`) sobreescribe el archivo (y la clave `parallel_mp_context` si no la vuelve a escribir).
- Con `forkserver` el `run_sim()` de la app tarda ~4.6 s (vs ~4.2 s con `fork`).

---

## 4. Entender `SIMULATOR_config.json`

Claves principales:

- `Params`: diccionario `"0"` … `"23"`. Cada valor tiene **24 parámetros**, copiados de
  `SIMULATOR_params.json`: `[0..21]` son los 22 cinéticos compartidos con ruido ±8.25% por
  reactor; `[22]=kla≈850` (±8.25%) y `[23]=k_sensor≈90` (±16.5%). Para cambiar estos valores
  o su ruido, editar `function_generate_param.py` y correrlo; `Load_design.py`/`Create_design.py` no re-sornea.
- `Brxtor_list`: los 24 ids (`"19419"` … `"19442"`).
- `Species_list`: `Xv`, `Glucose`, `Acetate`, `DOT`, `Fluo_GFP`, `Volume`, `e`, `pH`, `DOT_ss`, `pH_ss` (10 especies; los sensores al final).
- `<reactor>.IC`: condiciones iniciales por especie; `pH=7.5` (el estado interno se guarda como pH, no como `[H+]`), `DOT_ss=100`, `pH_ss=7.5`.
- `<reactor>.Glucose_feed`, `Induction_time`, `Inductor_conc`, `pH_setpoint`, `T_setpoint`: setpoints del diseño (`pH_setpoint=7.0`, `T_setpoint=37` por defecto).
- `<reactor>.pH_profile`: 70 tiempos de control de pH (`linspace(0.05, 14, 70)`); se combinan con los 54 pulsos de glucosa para armar la malla de integración (124 intervalos → 4961 puntos por reactor).
- `<reactor>.time_sample['pH']`: 140 tiempos de muestreo (`linspace(0.04, 14, 140)`). `DOT`/`pH`/`DOT_ss`/`pH_ss` **no llevan ruido**; el resto de las especies usa 5%.
- **Control de pH**: si en un tiempo de `pH_profile` el pH filtrado (`pH_ss`) cae por debajo de `0.99 * pH_setpoint` (6.93 con el default), se fuerza `pH = pH_setpoint` (con ruido 0.5% sobre `[H+]`). Es un piso con banda del 1%, no un control continuo. La acidificación es `dH_ph = a_ph * mu_net * act * Xv` (con `a_ph` de `Params`) y el clamp `X >= 1e-9` en `odeFB` limita el pH efectivo a ≤ 9.
- `<reactor>.Pulse_profile`: `time_pulse` (54 tiempos, desde 5+5/60 h cada 10 min) y `Feed_pulse`
  (54 valores; el default 5 da un acumulado `5, 10, …, 270`).
- `<reactor>.time_sample`: tiempos de muestreo por especie (columnas `col1/col2/col3` según el
  reactor; `DOT` tiene 25 muestras por hora, `pH` 10). `DOT_ss` comparte la lista de `DOT` y
  `pH_ss` la de `pH`.
- `acceleration`, `step_minutes` (1 por default; minutos simulados entre pasos del bucle lento),
  `experiment_duration` (14 h),
  `Noise_concentration`, `Noise_time`, `time_samples_analysis`.

No hay `pandas`: para editar el config con Python usá `json`:

```python
import json
p = 'SIMULATOR_config.json'
c = json.load(open(p))
c['acceleration'] = 60
for r in c['Brxtor_list']:
    c[r]['Glucose_feed'] = 210.0
    c[r]['Induction_time'] = 9.0
    c[r]['pH_setpoint'] = 7.2
json.dump(c, open(p, 'w'))
```

Cualquier cambio a mano se **pierde** si después corre `Load_design.py`/`Create_design.py`, `Run_one_shot2.py`/`Run_one_shot.py` (que regeneran por defecto) o el botón "Generar config" de la web app. En ese caso volvé a aplicarlo.
Los parámetros son la excepción: se cambian en `function_generate_param.py` (y se regeneran
con `python3 function_generate_param.py`), no a mano en `SIMULATOR_config.json`.

---

## 5. Aceleración: los dos modos

El tiempo simulado se calcula como `acceleration * (tiempo_real_transcurrido) / 3600`.

### 54000 (modo one-shot, valor original)

1 s real ≈ 15 h simuladas. Como el experimento dura 14 h, `Run_one_shot2.py`/`Run_one_shot.py` lo cubren en un paso.
Es el flujo probado y usado por la web app.

### Otra aceleración (p. ej. 60)

1 s real = 1 min simulado → 14 h tardarían ~14 min reales. En este modo `Run_loop.run_simulator()`
llama a `start_sim()` y repite `run_sim()` hasta `state['time'] >= experiment_duration`.

Puntos importantes:

- `run_simulator()` **no acepta aceleración como argumento**: la lee del config (luego de regenerar
  si `regenerate_config=True`). Esto evita que el valor elegido diverja del que usa `run_sim()`.
- El bloque que redondeaba los tiempos a horas enteras con accel=60 está **comentado** en
  `Node_run_simulator.py` (ver §8). No lo reactives sin antes agregar una guardia.
- `Run_loop.py` define `STEP_MINUTES = 1.0` y duerme `step_minutes * 60 / acceleration` segundos
  entre pasos. Con el default, cada paso avanza 1 minuto simulado: 14 h → 840 pasos (a 60×, 1 s
  reales por paso). Podés cambiarlo desde la web app (`step_minutes`) o con el parámetro
  `run_simulator(..., step_minutes=...)`. El sueño se fragmenta para que "Detener ejecución"
  responda rápido. **No se descuenta el tiempo de I/O**: se acepta la pequeña deriva que agrega,
  porque el modo lento se usa con accelerations del orden de 60 (el único valor alto, 54000,
  va por `Run_one_shot`).
- Si se re-activara el redondeo a horas enteras, pasos de 1 min colapsarían a 0 y reaparecería el
  error de `solve_ivp`. Mantenerlo commented.
- Sin este control (antes se dormía 0.05 s), cada paso avanzaba ~0.00083 h → ~16800 pasos en 14 h
  y un `SIMULATOR_state.json` que crecía mucho.

Ejemplo rápido y acotado:

```python
import json
p = 'SIMULATOR_config.json'
c = json.load(open(p))
c['acceleration'] = 60
c['experiment_duration'] = 4.0
json.dump(c, open(p, 'w'))
```

```bash
python3 -c "import Run_loop; Run_loop.run_simulator(regenerate_config=False)"
python3 Run_one_shot2.py   # restaura config/state/db a los defaults (vía Load_design.py)
```

---

## 6. Web app (tutorial paso a paso)

```bash
python3 Web_app/app.py            # http://localhost:5000
python3 Web_app/app.py --port=5050
```

Desde **Spyder** conviene usar el launcher (F5 en `launch_web_app.py`): no parsea los argumentos
del kernel ni llama a `os._exit(0)`, así que "Detener app" solo devuelve el prompt. El puerto se
cambia en `PORT = 5000` dentro de `launch_web_app.py`.

La app fija `parallel_mp_context='forkserver'` en el config antes de correr, porque el job se
ejecuta en un hilo del `ThreadPoolExecutor` (ver §3.1). El IOLoop de Tornado sigue respondiendo
`/api/status`, `/api/stop` y `/api/data` mientras integra.

1. Al cargar, el form se llena con el config actual y se muestran los gráficos existentes.
2. Ajustá `acceleration` (**54000** si querés el one-shot de 14 h, que es lo que trae hoy el config generado), `step_minutes` (default 1, solo modo bucle), `Glucose_feed`, `Induction_time`,
   `Inductor_conc`, `pH_setpoint` (default 7, aceptado entre 0 y 14) y `Feed_pulse`.
   - `Feed_pulse` acepta **un valor** (se difunde a los 54 pulsos) o **54 valores** separados por
     espacios/comas. Cualquier otra longitud responde HTTP 400.
3. Clic en **Generar config**: corre `Create_design.py` y aplica los campos del form a los 24
   reactores. El strain **no** se modifica.
4. Clic en **Ejecutar simulador**: corre en un thread; el estado se consulta cada 1 s y al terminar
   se refrescan los gráficos. Los valores del form sobreviven al run.
5. Clic en **Detener ejecución** (solo habilitado mientras corre): frena el job sin apagar el
   servidor. El estado pasa a `stopped` con el tiempo simulado alcanzado y se refrescan los
   gráficos con lo que se alcanzó a calcular.
6. Clic en **Detener app** (o `Ctrl+C` / `pkill -f '[l]aunch_web_app.py'`). Verificar con
   `pgrep -af '[l]aunch_web_app.py'` (o `'[W]eb_app/app.py'` si la levantaste con `app.py`).

### Granularidad de los gráficos

Dos niveles de granularidad:

- **Integración**: `function_simulation.py:71` genera `40 + 1 = 41` puntos por intervalo (antes
  eran `350 + 1 = 351`). Solo cambia `t_eval`, no la precisión de `solve_ivp`. La malla junta los
  54 pulsos de glucosa con los 70 tiempos de control de pH → 124 intervalos, por lo que se guardan
  **4961 puntos** por reactor (41 antes del primer control de pH, 0 → 0.05 h, y luego ~0.2 h entre
  controles). Si cambiás ese número, regenerá el estado con `python3 Run_one_shot.py` para que los
  JSON reflejen la nueva resolución.
- **Ploteo**: `Web_app/app.py` usa `MAX_PLOT_POINTS = 1600` y remuestrea en **tiempo uniforme**
  (grilla de 0.525 min) en vez de por índice. `time_grid_indices()` toma el vecino más cercano y
  aplica la misma máscara a `time` y a las 6 especies graficadas (`Xv`, `Glucose`, `Acetate`,
  `DOT`, `Fluo_GFP`, `pH`); `step_hold_on_grid()` proyecta el feed a la
  misma grilla con escalones (0 antes del primer pulso, último valor sostenido al final). En el
  batch hay 581 casilleros de grilla pero solo 41 valores distintos: la resolución la pone la
  integración. No hay zoom ni selector de rango.

La cancelación es **cooperativa** (`STOP_EVENT`): se chequea entre pasos del bucle lento y durante
la espera del one-shot. Con `acceleration=54000`, el `solve_ivp` que integra las 14 h no se puede
interrumpir, así que el freno se nota cuando ese paso termina (~1 s). Si necesitás un corte
inmediato e incondicional, usá **Detener app** (mata el proceso).

### Endpoints

| Método y ruta | Uso |
|---|---|
| `GET /` | HTML del frontend. |
| `GET /api/config` | Config actual resumida (acceleration, step_minutes, duration, feeds, inducción, `pH_setpoint`, pulsos, reactores). |
| `POST /api/config` | Genera el config con los valores del form (valida `acceleration > 0`, `step_minutes > 0` y `pH_setpoint` entre 0 y 14). |
| `POST /api/run` | Lanza el job (`run_job`), que llama a `run_simulator(regenerate_config=False, stop_event=STOP_EVENT)`. El config generado incluye `parallel_mp_context='forkserver'`. |
| `POST /api/stop` | Setea `STOP_EVENT` si hay un job `running`; si no, responde 409. |
| `GET /api/status` | `{status: idle\|running\|done\|stopped\|error, message, acceleration}`. |
| `GET /api/data?reactor=19419` | `time` (h, grilla uniforme de 1600 puntos), `series` (Xv/Glucose/Acetate/DOT/Fluo_GFP/pH), `feed_time`/`feed` (misma grilla, step-hold), `current` (incluye `pH`), `reactors`. **`DOT` y `pH` se leen de `DOT_ss`/`pH_ss`** del state (`DataHandler.get`, `source_names`); el frontend sigue pidiendo los nombres de siempre y `index.html` no se tocó. |
| `POST /api/shutdown` | Devuelve `{'ok': true}` y termina el proceso. |

Ejemplo sin navegador:

```bash
curl -s http://localhost:5000/api/status
curl -s -X POST -H 'Content-Type: application/json' \
  -d '{"acceleration":60,"step_minutes":1,"Glucose_feed":210,"Induction_time":9,"Inductor_conc":0.8,"pH_setpoint":7.2,"Feed_pulse":6}' \
  http://localhost:5000/api/run
curl -s 'http://localhost:5000/api/data?reactor=19419'
curl -s -X POST http://localhost:5000/api/stop      # solo si status == running
curl -s -X POST http://localhost:5000/api/shutdown
```

---

## 7. Resultados

- `SIMULATOR_state.json`: `time`, `iter` y por reactor `All` (serie completa, 10 especies), `Sample`
  (muestras con ruido) y `Current` (último valor). Tiene `DOT_ss`/`pH_ss` además de los reales
  `DOT`/`pH`. Es lo que usa `/api/data` y `Plot_results.py`.
- `SIMULATOR_design.json`: pulso de alimentación, tiempos de muestreo y setpoints por reactor.
- `db_simulator.json`: setpoints acumulados y mediciones agregadas. Las claves exactas son
  `OD600`, `DOT`, `pH`, `Glucose`, `Acetate`, `Fluo_GFP`, `Volume`, `e`,
  `Cumulated_feed_volume_glucose`. Mapeo en `method_simulator.write()`: `Xv → OD600` (×2.7027),
  `DOT_ss → DOT`, `pH_ss → pH`; los `DOT`/`pH` reales **no** se escriben en la DB (quedan solo en
  el state). Ningún `DOT` ni `pH` lleva ruido (`sample()` los excluye del ruido genérico del 5%).

Sanity check con accel=54000 y 14 h: 24 reactores, ~350 muestras de DOT (idénticas a `DOT_ss`),
13 de OD600, 140 de pH (idénticas a `pH_ss`), 54 puntos de feed, **4961 puntos** por serie,
`Xv final ≈ 2.4` y pH entre ~6.9 y 7.5 con el strain actual (`t_lag=0.1`, inducción a las 10 h
activa). `run_sim()` tarda ~4.2 s con `fork` / ~4.6 s con `forkserver`.

---

## 8. Resolución de problemas

| Síntoma | Causa / solución |
|---|---|
| `TypeError: '<' not supported between instances of 'list' and 'int'` en `function_simulation.py:212` | Aparecía con accel=60 porque el redondeo a horas dejaba `time_initial == time_final`; `solve_ivp` devuelve `sol.y=[]`. El usuario **comentó** ese redondeo en `Node_run_simulator.py`. No reactivarlo sin agregar `if time_final <= time_initial: return`. |
| La simulación "no avanza" o termina con `time≈0` | Config desactualizado o aceleración distinta de la esperada. Regenerá con `python3 Load_design.py` (o `Create_design.py` / el form) y verificá `config['acceleration']`. |
| Alimentación rota / feed vacío | Config viejo con `Feed_pulse=0`. Regenerar config (`Run_one_shot2.py`/`Run_one_shot.py` lo hacen por defecto; la app lo hace en `form_config` vía `Create_design.py`). |
| `Feed_pulse` devuelve 400 | La longitud debe ser 1 o exactamente 54. |
| `step_minutes` devuelve 400 | Debe ser > 0 (lo mismo que `acceleration`). |
| Cambié el strain y no cambia nada | Corré `python3 function_generate_param.py` para actualizar `SIMULATOR_params.json` y después regenerá el config (`Load_design.py`/`Run_one_shot2.py`, o `Create_design.py`/`Run_one_shot.py`/`POST /api/config`). |
| La web app no muere | `POST /api/shutdown`, botón "Detener app", `Ctrl+C` o `pkill -f '[l]aunch_web_app.py'`; confirmar con `pgrep -af '[l]aunch_web_app.py'` (o `'[W]eb_app/app.py'` si la levantaste con `app.py`). |
| Warning de `fork()` en un proceso con hilos / riesgo de deadlock | La app ya usa `forkserver` (`parallel_mp_context` en el config). Si lo cambias a mano, no uses `fork` desde el job de Tornado. |
| `Plot_results.py` no abre | Necesita display; en este entorno `DISPLAY=:0` y TkAgg funcionan. El bloqueo esperando el cierre es normal. |
| El pH no llega al `pH_setpoint` | El control es un piso con banda del 1% (actúa cuando `pH < 0.99*pH_setpoint`), no un control continuo. Además el clamp `X >= 1e-9` limita el pH efectivo a ≤ 9, aunque el form acepte hasta 14. |
| `ModuleNotFoundError: pandas` | No está instalado y no hay pip. Usá `json` + `numpy` como en los ejemplos. |

---

## 9. Checklist antes de terminar

- [ ] Corrés siempre desde `Simulator_MBR/` con `python3`.
- [ ] No modificaste `../SIMULATOR_strain.json` ni archivos del repo padre; los parámetros
      los cambiaste (si hace falta) con `function_generate_param.py`.
- [ ] Si editaste el config a mano, sabés que se regenera al correr `Load_design.py`/`Run_one_shot2.py` o `Create_design.py`/`Run_one_shot.py`/form.
- [ ] Si abriste la web app, la apagaste y `pgrep -af '[l]aunch_web_app.py'` no devuelve procesos.
- [ ] Si probaste otra accel, regeneraste el config para dejar el estado esperado (hoy `acceleration=54000`).
- [ ] Si cambiás `pH_setpoint` desde el form o a mano, recordá que el rango del form es 0–14 pero el modelo limita el pH efectivo a ≤ 9 y el control actúa solo cuando cae por debajo del 99% del setpoint.
