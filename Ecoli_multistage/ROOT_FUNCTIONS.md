# Funciones del root (`function_*.py`)

Utilidades en la carpeta root para generar, de forma unificada, los inputs de los 4 simuladores: `MBR`, `MBR2`, `96well`, `FB`.

Generan estos archivos (los que consume `Load_design.py` en cada simulador):
- `Simulator_<setup>/SIMULATOR_params.json` (parámetros por reactor/pozo)
- `Simulator_<setup>/Design_strategy.json` (diseño/condiciones del experimento)

## Convenciones (importante)

- **Ejecutar los scripts de este root desde la carpeta root** (`Ecoli_multistage/`).
- **Setups válidos:** `MBR`, `MBR2`, `96well`, `FB`.
- **Reactores/pozos por setup:** MBR=24, MBR2=24, 96well=96, FB=6 (IDs `19419...`).
- Los perfiles (`time_*`, `pH_profile`, `Feed_*` como perfil) **no se pasan como input**: se generan internamente a partir de los parámetros.
- Para correr la simulación, `Load_design.py` y `Run_one_shot2.py` se ejecutan **desde la carpeta del simulador** (ver sección 4).

---

## 1) `function_generate_param.py` — generar `SIMULATOR_params.json`

Genera los vectores de parámetros por reactor/pozo y los guarda en la subcarpeta del setup.

- Lee: `SIMULATOR_strain.json` (root).
- Escribe: `Simulator_<setup>/SIMULATOR_params.json`.
- Ruido: los 22 parámetros cinéticos compartidos quedan **sin ruido** (nominales). `kla` ±8.25%, `k_sensor` ±16.5%. En MBR2 la cola `k_s, k_r, Krs` queda fija (sin ruido).
- Tamaño del vector: 24 valores (MBR/96well/FB) o 27 (MBR2). Claves `"0"`..`"n-1"`.

### Uso
```python
from function_generate_param import generate_params

generate_params(['MBR', 'FB'])          # uno o varios setups (lista)
generate_params('MBR2')                 # un solo setup (string)
```

```bash
python3 function_generate_param.py MBR2 96well   # genera los indicados
python3 function_generate_param.py               # sin args: main() -> ['MBR', '96well']
```

Retorna `{setup: params_dict}`.

---

## 2) `function_create_design.py` — generar `Design_strategy.json` (panel editable)

Genera `Design_strategy.json` con valores definidos en el código (un builder por setup: `_design_mbr`, `_design_mbr2`, `_design_96well`, `_design_fb`), al estilo de los `Create_design.py` originales. Útil para edición manual.

- Escribe: `Simulator_<setup>/Design_strategy.json`.
- Para cambiar el diseño: editar el bloque `# %% Config Panel` del builder correspondiente y ejecutar.

### Uso
```python
from function_create_design import create_design

create_design(['MBR'])
create_design(['MBR', 'FB'])
```

```bash
python3 function_create_design.py MBR2   # genera el indicado
python3 function_create_design.py        # sin args: main() -> ['MBR', '96well']
```

Retorna `{setup: design_dict}`.

---

## 3) `function_create_design_api.py` — API para generar `Design_strategy.json` (para agente/optimizador)

Genera `Design_strategy.json` a partir de **parámetros de diseño** pasados como input (sin editar código). Es la función pensada para integrar un optimizador o un agente.

- Escribe (por defecto): `Simulator_<setup>/Design_strategy.json`.
- Esquema de salida: el mismo que consumen los `Load_design.py`.

### Firma

```python
from function_create_design_api import create_design, get_design_schema

schema = get_design_schema(setup)                 # ver contrato (order/defaults)
design = create_design(setup, shared=None, reactors=None, base_dir=BASE_DIR, write=True)
```

- `setup`: `'MBR'`, `'MBR2'`, `'96well'` o `'FB'` (un solo setup por llamada).
- `shared` (dict opcional): parámetros **comunes** a todos los reactores; se mezclan sobre `DEFAULTS[setup]`. `None` = defaults.
- `reactors` (dict opcional): **especificaciones por reactor**, `{reactor_id: {parámetro: escalar}}` (p. ej. `'19419'`). Cada reactor hereda `shared` y solo aplica sus overrides. `None` = todos iguales.
- `write=True`: escribe `Simulator_<setup>/Design_strategy.json`. `write=False`: no escribe (dry-run), solo devuelve el dict.
- Retorna: el `design` (dict).

### Todo input es escalar (sin listas ni arrays)

No se aceptan listas, tuplas ni perfiles armados en `shared` ni en `reactors`: cualquier valor no escalar (incluido `IC_Glucose` y los parámetros de perfil) lanza `ValueError`. Los IDs de reactor, los nombres de parámetro y el uso de globales dentro de `reactors` se validan también con `ValueError`.

Ejemplo con especificaciones individuales:
```python
create_design('MBR',
    shared={'t_duration': 14.0, 'Glucose_feed': 200},
    reactors={
        '19419': {'IC_Glucose': 3.0, 'pH_setpoint': 6.8, 'Feed_pulse': 8.0},
        '19420': {'Induction_time': 9.0},
    })
```

### Parámetros por setup (orden canónico)

| Setup (n) | `order` (parámetros de entrada) |
|---|---|
| MBR (24) | `t_duration, IC_Xv, IC_Glucose, Glucose_feed, Induction_time, Inductor_conc, pH_setpoint, T_setpoint, Feed_pulse` |
| MBR2 (24) | `t_duration, IC_Xv, IC_Glucose, Glucose_feed, Dextrine_feed, Enzyme_feed, Induction_time, Inductor_conc, pH_setpoint, T_setpoint, Feed_pulse, Feed_dextrine, Feed_enzyme` |
| 96well (96) | `t_duration, IC_Xv, IC_Glucose, Glucose_feed, Induction_time, Inductor_conc, pH_setpoint, T_setpoint` |
| FB (6) | `t_duration, IC_Xv, IC_Glucose, Glucose_feed, Feed_rate, Feed_start, Feed_end, Induction_time, Inductor_conc, pH_setpoint, T_setpoint` |

Consultar siempre el contrato real (incluye defaults): `get_design_schema('MBR')['order']` / `['defaults']`.

### Reglas de los parámetros

- **Son parámetros, no perfiles.** No se pasan `time_pulse`, `time_dextrine/enzyme`, `pH_profile` ni `Pulse_profile`. La función genera los perfiles internamente a partir de los parámetros escalares, **por reactor**.
- **`t_duration`** (h, escalar global): duración. Define las grillas de tiempo y el `pH_profile`. Default `14.0`. No puede especificarse por reactor.
- **`Glucose_feed`** (escalar global): mismo valor para todos los reactores. No puede especificarse por reactor.
- **`IC_Glucose`** (escalar): condición inicial de glucosa, **no acepta lista**. Default `4.0` en los 4 setups; para valores distintos por reactor usar `reactors`.
- **Resto de escalares de diseño** (`IC_Xv`, `Induction_time`, `Inductor_conc`, `pH_setpoint`, `T_setpoint`, y en MBR2 `Dextrine_feed`/`Enzyme_feed`, en FB `Feed_rate`/`Feed_start`/`Feed_end`): se pueden dar en `shared` o overridear por reactor en `reactors`. Defaults en `get_design_schema`.
- **Parámetros que generan perfil de alimentación** (1 escalar -> 1 perfil):
  - `Feed_pulse` (MBR, MBR2): magnitud de pulsos de glucosa.
  - `Feed_dextrine`, `Feed_enzyme` (MBR2): magnitud de pulsos de dextrina/enzima.
  - 96well y FB no tienen parámetros de pulso (feed vacío/continuo).
  - Cada reactor genera su propio perfil con su escalar constante en toda la grilla.
  - La cantidad de pulsos (`n_pulsos`) depende de `t_duration` y de la grilla fija del setup (MBR/MBR2 glucosa: cada 10 min desde 5h05; MBR2 dextrina: cada 2 h desde 5h10; MBR2 enzima: cada 0.5 h desde 5h30). Con `t_duration=14` son 54 / 5 / 17.

### Ejemplos

```python
from function_create_design_api import create_design, get_design_schema

# 1) Ver contrato
schema = get_design_schema('MBR')
print(schema['order'])
print(schema['defaults'])

# 2) Solo parámetros comunes (todos los reactores iguales)
design = create_design('MBR', shared={'Feed_pulse': 6.0, 'Induction_time': 9})

# 3) Especificaciones individuales por reactor
design = create_design('MBR',
    shared={'t_duration': 14.0, 'Glucose_feed': 200},
    reactors={
        '19419': {'IC_Glucose': 3.0, 'pH_setpoint': 6.8, 'Feed_pulse': 8.0},
        '19420': {'Induction_time': 9.0},
    })

# 4) Dry-run (no escribe archivo), útil para validar o ver n_pulsos
design = create_design('MBR', {'t_duration': 14.0, 'Feed_pulse': 5.0}, write=False)
n_pulsos = len(design['Exp1']['MBR']['19419']['Pulse_profile']['Feed_pulse'])
print(n_pulsos)  # 54 para t_duration=14

# 5) MBR2 (tres parámetros de perfil, con override por reactor)
design = create_design('MBR2',
    shared={'Feed_pulse': 0, 'Feed_dextrine': 40, 'Feed_enzyme': 20},
    reactors={'19419': {'Feed_dextrine': 60}})
```

### CLI (solo defaults)
```bash
python3 function_create_design_api.py MBR   # genera MBR con defaults
python3 function_create_design_api.py       # sin args: MBR con defaults
```
Para pasar parámetros (comunes o por reactor) usar la API desde Python.

### Receta rápida para un agente

1. Elegir `setup`.
2. Obtener `schema = get_design_schema(setup)` para conocer `order` y `defaults`.
3. Construir `shared` (parámetros comunes) y, si hace falta, `reactors` (overrides escalares por ID de reactor).
4. Llamar `create_design(setup, shared, reactors, write=True)` (o `write=False` para validar).
5. Ejecutar `Load_design.py` y luego el simulador desde la carpeta del setup (sección 4).

---

## 4) Flujo completo (de parámetros a simulación)

Ejemplo para MBR:

```bash
# desde la carpeta root (Ecoli_multistage/)
python3 function_generate_param.py MBR
python3 -c "from function_create_design_api import create_design; create_design('MBR', shared={'Feed_pulse': 5.0})"

# desde la carpeta del simulador
cd Simulator_MBR
PYTHONNOUSERSITE=1 python3 Load_design.py
PYTHONNOUSERSITE=1 MPLBACKEND=Agg DISPLAY= python3 Run_one_shot2.py
```

Notas:
- `generate_params` es opcional si ya existe `SIMULATOR_params.json` para el setup.
- El paso de diseño puede hacerse con `function_create_design.py` (panel editable) o con `function_create_design_api.py` (parametrización). Ambos producen el mismo `Design_strategy.json`.
- El API de diseño genera un setup por llamada (a diferencia de `generate_params`/`function_create_design.py`, que aceptan lista de setups).

---

## 5) `Web_app/` — app unificada para los 4 setups

Carpeta en el root que usa estas dos funciones (`generate_params` + API de diseño) y permite elegir setup, editar parámetros, correr la simulación y ver gráficos en el navegador.

```bash
# desde el root
python3 Web_app/app.py                # http://localhost:5001
python3 Web_app/app.py --port=5050
# desde Spyder: F5 en Web_app/launch_web_app.py (PORT = 5001)
```
Apagar con el botón **Detener app** o `POST /api/shutdown`.

- La sección Setup **arranca plegada**; hay un **botón único conmutado**:
  - **«Generar nuevo diseño»** (tabla oculta): solo despliega la tabla y carga la config actual (`GET /api/config`), sin escribir.
  - **«Aplicar cambios»** (tabla visible): guarda diseño/config (`POST /api/config`, `create_design` por API) y oculta la tabla.
- `t_duration` y `Glucose_feed` van como comunes (`shared`) y cada celda por reactor se envía en `reactor_values`. El esquema viene de `get_design_schema(setup)`/`GET /api/schema`.
- **Regenerar diseño** (legacy, `POST /api/design_legacy`): regenera `Design_strategy.json` con `function_create_design.py` y recompone config; no abre/cierra la tabla.
- **Regenerar parámetros** llama a `generate_params([setup])` (única acción que pisa `SIMULATOR_params.json`).
- **Ejecutar simulador** (`POST /api/run`, solo runtime: `setup/acceleration/step_minutes`) corre usando el diseño/config **en disco** y **no pisa** `Design_strategy.json` ni `SIMULATOR_params.json`. `Web_app/runner.py` ejecuta `Load_design.py` → parchea runtime en config → `Run_loop.run_simulator`.
- **Resultados**: selector desplegable multi-reactor (checkboxes), curvas superpuestas con color estable por reactor, leyenda y tooltip.
- Endpoints: `/api/schema`, `/api/params`, `/api/design_legacy`, `/api/config`, `/api/run`, `/api/stop`, `/api/status`, `/api/data`, `/api/shutdown`.
- Detalle: `Load_design.py` mantiene sus grillas de muestreo calculadas con `t_duration=14` fijo, aunque `experiment_duration` se actualiza con el valor del form.
- Ver `Web_app/README.md` para más detalle.
