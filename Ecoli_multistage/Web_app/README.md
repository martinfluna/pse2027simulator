# Web app unificada (root)

App Tornado para los 4 setups (`MBR`, `MBR2`, `96well`, `FB`) que usa las funciones del root:
- `function_generate_param.generate_params([setup])` → regenera `Simulator_<setup>/SIMULATOR_params.json` (botón explícito).
- `function_create_design_api.get_design_schema(setup)` / `create_design(setup, shared, reactors=None, write=True)` → genera `Simulator_<setup>/Design_strategy.json` desde la parametrización escalar (común o por reactor). La tabla envía `shared` (`values`) y `reactor_values`.
- `Web_app/runner.py` (subproceso por corrida) → ejecuta `Load_design.py` en la carpeta del setup, parchea `SIMULATOR_config.json` (aceleración, `step_minutes`, `experiment_duration`, `parallel_mp_context`) y corre `Run_loop.run_simulator`.

## Levantar
Desde la carpeta root (`Ecoli_multistage/`):
```bash
python3 Web_app/app.py                # http://localhost:5001
python3 Web_app/app.py --port=5050
```
Desde Spyder: F5 en `Web_app/launch_web_app.py` (puerto `PORT = 5001` editable).

Apagar siempre con el botón **Detener app** o `POST /api/shutdown`.

## Uso
1. Elegir setup (`MBR`, `MBR2`, `96well`, `FB`). La tabla **arranca oculta**; al cambiar de setup vuelve a plegarse.
2. Botón único de diseño (conmutado):
   - **«Generar nuevo diseño»** (tabla oculta): solo **despliega** la tabla y carga la config actual (`GET /api/config`); no escribe nada.
   - **«Aplicar cambios»** (tabla visible): guarda `Design_strategy.json` + regenera `SIMULATOR_config.json` (`POST /api/config`) y, si sale bien, **oculta** la tabla.
3. `t_duration` y `Glucose_feed` son **comunes** (barra superior, fuera de la tabla). Cada fila es un reactor y cada columna un parámetro: se completa individualmente; las celdas modificadas se resaltan en amarillo. **Aplicar última celda a todos** propaga el último valor editado a toda su columna y **Restaurar defaults** vuelve a los valores de `get_design_schema`.
4. Todo input es escalar (sin listas ni arrays). Los parámetros de perfil (`Feed_pulse`, y en MBR2 `Feed_dextrine`/`Feed_enzyme`) son magnitudes constantes por reactor; la API arma los perfiles internamente.
5. **Regenerar parámetros** (izquierda): resortea `SIMULATOR_params.json` (`kla`/`k_sensor`; los compartidos no tienen ruido). Es la única acción que toca params.
6. **Regenerar diseño** (izquierda): regenera `Design_strategy.json` con `function_create_design.py` (sin API) y recompone `SIMULATOR_config.json`; **no abre/cierra la tabla** (opción 2). Si la tabla está abierta, recarga sus valores.
7. **Ejecutar simulador** (derecha): corre usando el diseño/config **ya existentes en disco** (`POST /api/run` solo envía `setup/acceleration/step_minutes`); **no pisa** `Design_strategy.json` ni `SIMULATOR_params.json`. Si la tabla está abierta, la UI pide aplicar cambios antes de ejecutar. **Detener ejecución** interrumpe la corrida.
8. En **Resultados**, el selector de reactores es un **desplegable** con checkboxes (multi-selección, «Todos/Ninguno»): las curvas se superponen con color estable por reactor, leyenda y tooltip con ID.

## Endpoints
`GET /api/schema?setup=...` (`order`, `defaults`, `global_params`, `table_params`, `reactors`, `pulse_counts`),
`POST /api/params` (regenera `SIMULATOR_params.json`),
`POST /api/design_legacy` (regenera `Design_strategy.json` con `function_create_design.py` y recompone config),
`GET/POST /api/config` (GET devuelve `values` + `reactor_values`; POST guarda diseño/config desde la tabla),
`POST /api/run` (ejecuta usando diseño/config en disco; solo runtime: `setup`, `acceleration`, `step_minutes`),
`POST /api/stop`, `GET /api/status`, `GET /api/data?setup=...&reactor=...`, `POST /api/shutdown`.

## Limitación conocida
`Load_design.py` de cada simulador tiene `t_duration = 14.0` fijo para las grillas de muestreo; el runner actualiza `experiment_duration` del config con el `t_duration` enviado, pero las grillas internas de muestreo siguen calculadas con 14 h.

Ver también `../ROOT_FUNCTIONS.md` (contrato completo de la API de diseño y del generador de parámetros) y `../ESTADO_SESION.md`.
**Estado: verificada** en los 4 setups (`PYTHONNOUSERSITE=1`, HTTP + corridas reales, payload de tabla con overrides por reactor). Diseño compatible con `function_create_design.py` (mismo esquema `Design_strategy.json`; única diferencia: `IC_Glucose=3.0` en `19419`/`19427`/`19435` de MBR/MBR2).
