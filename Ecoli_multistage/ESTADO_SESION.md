# ESTADO_SESION.md — cómo retomar el trabajo (23 dic 2026)

Este archivo es para una sesión nueva (incluso **en otra cuenta o máquina**).
Está en la carpeta root (`/home/ml/Dropbox/CONICET/Kiwi/pse_2026a/Ecoli_multistage/`)
y **los cuatro simuladores están al mismo nivel**, dentro de esa carpeta.
No es un repo git: el estado vivo son los propios archivos.

## 0. Arranque rápido en otra cuenta (checklist)

1. **Ubicación**: abrir `/home/ml/Dropbox/CONICET/Kiwi/pse_2026a/Ecoli_multistage/`
   (o la ruta equivalente donde esté sincronizada la carpeta Dropbox). Todo lo
   importante está acá; **no hace falta nada de `pse_2026a/` afuera** de esta carpeta
   (`Data_for_paper/` y `kiwiGym/` se movieron fuera; `emulator3/` se borró).
2. **Leer primero, en este orden**: este `ESTADO_SESION.md` → `ROOT_FUNCTIONS.md`
   (contrato de las 3 funciones root y del flujo) → `Web_app/README.md` (si se va a
   trabajar en la app unificada) → `Simulator_<setup>/MODELO.md` / `README.md`
   (`Simulator_MBR` además tiene `MANUAL.md` y `agent.md`).
3. **Entorno**: `python3` con `numpy`, `scipy`, `matplotlib`, `tornado` (no hay
   `pandas`, `pip`, Flask/FastAPI/Streamlit). Correr siempre con
   `PYTHONNOUSERSITE=1`; sin ventana agregar `DISPLAY=` `MPLBACKEND=Agg`.
4. **State existente**: los 4 `Simulator_*/SIMULATOR_params.json` y
   `Design_strategy.json` ya están generados y alineados al formato común;
   `Simulator_MBR` además tiene `SIMULATOR_config.json`, `SIMULATOR_state.json`,
   `SIMULATOR_design.json` y `db_simulator.json`. Los otros 3 generan esos archivos
   al correr `Load_design.py` / `Run_loop.py`.
5. **Punto de partida más probable**: la **web app root `Web_app/` está sin
   verificar** (ver §8). Levantarla con `PYTHONNOUSERSITE=1 python3 Web_app/app.py`
   (puerto 5001) y probar `GET /api/schema?setup=<setup>`, `POST /api/config`,
   `POST /api/run`, `GET /api/data`, `POST /api/shutdown`. Logs de corrida en
   `Web_app/_last_run.log`, payload en `Web_app/_payload.json`. Apagar toda app
   con `POST /api/shutdown` o botón “Detener app”; confirmar con
   `pgrep -af '[W]eb_app/app.py'`.
6. **No recrear** `tabla_procesos.md` (lo borró el usuario); **no editar**
   `SIMULATOR_strain.json` sin indicación; **no tocar** los paneles de
   `Simulator_MBR/Web_app/`.

### Contrato root en una página (para no perderlo al cambiar de cuenta)

| Archivo root | Función | Input | Output / default |
|---|---|---|---|
| `function_generate_param.py` | `generate_params(setups, strain_file, base_dir)` | lista de setups (`MBR`, `MBR2`, `96well`, `FB`; o str) | `Simulator_<setup>/SIMULATOR_params.json`; compartidos **sin ruido**, `kla` ±8.25%, `k_sensor` ±16.5%; sin args `main()` → `['MBR','96well']` |
| `function_create_design.py` | `create_design(setups, base_dir)` | lista de setups | `Design_strategy.json` desde paneles editables dentro de cada `_design_*`; sin args `main()` → `['MBR','96well']` |
| `function_create_design_api.py` | `create_design(setup, shared=None, reactors=None, base_dir=BASE_DIR, write=True)` | 1 setup + escalares comunes + overrides por reactor (`{id: {param: escalar}}`) | `Design_strategy.json`; perfiles generados adentro por reactor; `get_design_schema(setup)` → `order`/`defaults` |
| `Web_app/app.py` + `runner.py` | app Tornado (4 setups, puerto 5001) | tabla reactor × parámetro (plegada hasta «Generar nuevo diseño»), gráficos multi-reactor | generate_params + API (`shared` + `reactor_values`) + `Load_design.py` + `Run_loop` en subproceso + gráficos superpuestos |

`ORDER` de la API (parámetros, **no perfiles**; `t_duration` y `Glucose_feed` son únicos):
- MBR: `t_duration, IC_Xv, IC_Glucose, Glucose_feed, Induction_time, Inductor_conc, pH_setpoint, T_setpoint, Feed_pulse`
- MBR2: `t_duration, IC_Xv, IC_Glucose, Glucose_feed, Dextrine_feed, Enzyme_feed, Induction_time, Inductor_conc, pH_setpoint, T_setpoint, Feed_pulse, Feed_dextrine, Feed_enzyme`
- 96well: `t_duration, IC_Xv, IC_Glucose, Glucose_feed, Induction_time, Inductor_conc, pH_setpoint, T_setpoint`
- FB: `t_duration, IC_Xv, IC_Glucose, Glucose_feed, Feed_rate, Feed_start, Feed_end, Induction_time, Inductor_conc, pH_setpoint, T_setpoint`

En la API: **todo input es escalar** (sin listas ni arrays). `Feed_pulse`/
`Feed_dextrine`/`Feed_enzyme` son magnitudes constantes por reactor (cada reactor genera
su propio perfil); `IC_Glucose` es escalar (default `4.0` en los 4 setups, sin lista);
`t_duration` y `Glucose_feed` son globales (no se permiten en `reactors`). `t_duration=14.0`
genera `time_*` y `pH_profile` internamente. Los perfiles crudos (`time_pulse`,
`pH_profile`, `Pulse_profile`, etc.) **no** se pasan como input.

Formato común de diseño/config (los 4): `Design_strategy.json` =
`[Exp1][Tipo_reactor][reactor_id][variables]` (`Tipo_reactor` = `MBR`/`MBR2`/`96well`/`FB`),
`pH_profile` dentro de `Pulse_profile`; `SIMULATOR_config.json` con `Params` por reactor,
sin `Params` global / `time_execution` / `Strain_file`.

## 1. Reglas y preferencias del usuario

- Responder y documentar **en español**.
- Basarse en el código real; no asumir. Si algo no coincide con la documentación,
  prevalece el código (el usuario edita archivos manualmente entre sesiones).
- Usar **`python3`** (`python` no existe). Hay `numpy`, `scipy`, `matplotlib`,
  `tornado`; no hay `pandas`, `pip`, Flask/FastAPI/Streamlit.
- En este entorno hay que correr con **`PYTHONNOUSERSITE=1`**: el `scipy` del
  sistema está compilado contra NumPy 1.x y el usuario tiene NumPy 2.5.
  Para plotear sin ventana agregar **`DISPLAY=` `MPLBACKEND=Agg`**.
- Cada simulador se ejecuta con `cwd` = **su propia carpeta**: todos los JSON se
  leen y escriben con rutas relativas.
- Los parámetros por reactor viven en `SIMULATOR_params.json` dentro de cada
  carpeta y los genera `function_generate_param.py` desde
  `../SIMULATOR_strain.json`. `Create_design.py` lee ese JSON y **no re-sornea
  ruido**; para re-muestrear hay que correr el generador.
- Decisiones vigentes: no propagar cambios a otros simuladores salvo que se pida
  explícitamente; paneles de la web app del MBR sin tocar (se dejaron los 7 actuales).
  La web app del MBR sigue generando config con `Create_design.py` (diseño embebido).
- **Estilo preferido**: código plano y fácil de leer para el usuario; priorizar legibilidad
  antes que guardrails/validaciones extensas, helpers con `_` o aliases. Mantener la forma
  de los `Create_design.py` originales (bloque `# %% Config Panel` dentro de cada builder).
- Cuando pide algo nuevo, suele pedir **planear primero** y confirmar decisiones; al
  implementar, no agregar verificaciones si dice “no verificar”.
- En el root hay 3 funciones unificadas (`function_generate_param.py`,
  `function_create_design.py`, `function_create_design_api.py`) y una web app unificada
  (`Web_app/`) que aplica a los 4 setups; ver `ROOT_FUNCTIONS.md` y `Web_app/README.md`.

## 2. Estructura actual

```
pse_2026a/
├── Data_for_paper/          ← movido por el usuario fuera de Ecoli_multistage
├── kiwiGym/                 ← movido por el usuario fuera de Ecoli_multistage
└── Ecoli_multistage/        ← este archivo está acá
    ├── SIMULATOR_strain.json ← valores nominales; no editar sin indicación
    ├── function_generate_param.py       ← genera SIMULATOR_params.json (4 setups; shared sin ruido)
    ├── function_create_design.py        ← genera Design_strategy.json (paneles editables)
    ├── function_create_design_api.py    ← API de parametrización (dict o lista; 1 setup)
    ├── ROOT_FUNCTIONS.md                ← guía de las 3 funciones + flujo
    ├── Web_app/                         ← app Tornado unificada (4 setups, puerto 5001)
    │   ├── app.py, runner.py, launch_web_app.py, static/index.html, README.md
    ├── Simulator_MBR/       ← original; conserva Web_app/, agent.md, MANUAL.md,
    │   │                      MODELO.md y README.md
    │   └── Web_app/
    ├── Simulator_MBR2/
    ├── Simulator_96well/
    └── Simulator_FB/
```

`emulator3/` **ya no existe** (lo borró el usuario); `Simulator_MBR2` tiene la
cinética de dextrina/enzima copiada en su propio `function_simulation.py`.
Los tres variants solo tienen `MODELO.md` + `README.md` (no `MANUAL.md` ni
`agent.md`). `function_create_param.py` sigue en las 4 carpetas, pero ya no lo
usa `Create_design.py`.

## 3. Modelo y parámetros vigentes (los cuatro simuladores)

`../SIMULATOR_strain.json` fue actualizado: `Parameters_shared` tiene **22
valores** en este orden (`TH[0..21]`):

```
qs_max, fracc_q_ox_max, qa_max, Ksi, Ys_ox, Ya_p, Ya_c, Kai, Yo_ox, Yo_a,
Yxs_of, Y_ps, Ks, Ka, a_ph, qp_max, K_iprod, Ks_prod, PH_opt, T_opt, Ko, t_lag
```

Bloques propios: `Parameters_mbr=[850, 90]` (`kla`, `k_sensor`);
`Parameters_mbr2=[850, 90, 0.5, 0.002, 0.001]` (`kla`, `k_sensor`, `k_s`, `k_r`,
`Krs`); `Parameters_96wp=[850, 90]`; `Parameters_fb=[850, 90]`.

Ruido aplicado por `function_generate_param.py`: compartidos ±8.25%,
`kla` ±8.25%, `k_sensor` ±16.5%; en MBR2 `k_s=0.5`, `k_r=0.002`, `Krs=0.001`
quedan fijos. Longitud de cada vector: **MBR 24, MBR2 27, 96well 24, FB 24**.
El mapeo común es:

| Parámetro | Índice | Parámetro | Índice |
|---|---:|---|---:|
| `qs_max` | 0 | `Y_ps` | 11 |
| `fracc_q_ox_max` | 1 | `Ks` | 12 |
| `qa_max` | 2 | `Ka` | 13 |
| `Ksi` | 3 | `a_ph` | 14 |
| `Ys_ox` | 4 | `qp_max` | 15 |
| `Ya_p` | 5 | `K_iprod` | 16 |
| `Ya_c` | 6 | `Ks_prod` | 17 |
| `Kai` | 7 | `PH_opt` | 18 |
| `Yo_ox` | 8 | `T_opt` | 19 |
| `Yo_a` | 9 | `Ko` | 20 |
| `Yxs_of` | 10 | `t_lag` | 21 |
| `kla` | 22 | `k_sensor` | 23 |

En MBR2 además: `k_s=TH[24]`, `k_r=TH[25]`, `Krs=TH[26]`.

Cinética nueva (idéntica en los cuatro, con las salvedades de cada uno):

```
act     = (1 + tanh((e - 0.9)/0.1))/2
s_prod  = Inductor_conc si t >= Induction_time, si no 0
qs      = qs_max*S/(S+Ks) * K_iprod/(K_iprod+s_prod)
          * exp(-(-log10(H_ph)-PH_opt)^2/200)
          * exp(-(T_mbr-T_opt)^2/90) * Ksi/(Ksi+A)
q_ox    = qs*(1/((qs/q_ox_max)^n_ox+1))^(1/n_ox)*DOT/(DOT+Ko)   # 96well/FB usan DOT_ss
q_of    = qs - q_ox
qac     = qa_max*A/(A+Ka)*Kai/(Kai+S)*DOT/(DOT+Ko)              # 96well/FB usan DOT_ss
mu      = q_ox*Ys_ox + qac*Ya_c + Yxs_of*q_of
qp_s    = qp_max*s_prod/(s_prod+Ks_prod)
q_prod  = mu*(qp_s^n_ox/(mu^n_ox+qp_s^n_ox))^(1/n_ox)
mu_net  = mu - q_prod
dXv     = mu_net*act*Xv  (± Dev*Xv según el simulador)
dP      = q_prod*Y_ps*Xv (± Dev*P según el simulador)
```

`T_setpoint` se pasa como **`u0[6]` en los cuatro** (default 37):
- MBR / 96well: `u0` de 7 posiciones.
- MBR2: `u0` de 9; dextrina y enzima se corrieron a `u0[7]`/`u0[8]`.
- FB: `u0` de 10; `Feed_rate`/`Feed_start`/`Feed_end` se corrieron a `u[7..9]`.

`dH_ph = a_ph*dXv` en MBR, MBR2 y 96well. En **FB**, por decisión explícita:
`dH_ph = a_ph * mu_net * act * Xv - Dev*H_ph` (evita doble conteo de dilución).

## 4. Tabla comparativa

| | `Simulator_MBR` | `Simulator_MBR2` | `Simulator_96well` | `Simulator_FB` |
|---|---|---|---|---|
| Reactores | 24 (`19419…19442`) | 24 (`19419…19442`) | 96 (`19419…19514`) | 6 (`19419…19424`) |
| Especies | 10 | 13 | 10 | 10 |
| Parámetros | 24 | 27 | 24 | 24 |
| `u0` | 7 | 9 | 7 | 10 |
| Volumen | 0.01 L fijo | 0.01 L fijo | 0.01 L fijo | 1.0 L, creciente |
| Feed | 54 pulsos glucosa | + 5 dextrina + 17 enzima | sin feed | continuo 5–14 h |
| pH | controlado | controlado | sin control | controlado |
| `T_setpoint` | 37 (`u0[6]`) | 37 (`u0[6]`) | 37 (`u0[6]`) | 37 (`u0[6]`) |
| Muestreo | original | original | solo al final (14 h) | original |
| `All` | 4961 puntos | 5841 puntos | 2801 puntos | 2801 puntos |
| Web app | sí (propia, legacy) | no | no | no |
| Web app root (`Web_app/`) | sí | sí | sí | sí |
| Diseño/config | `Design_strategy.json` + `Load_design.py` (+ `Create_design.py` legacy/web) | `Design_strategy.json` + `Load_design.py` (+ `Create_design.py` legacy) | `Design_strategy.json` + `Load_design.py` (+ `Create_design.py` legacy) | `Design_strategy.json` + `Load_design.py` (+ `Create_design.py` legacy) |
| One-shot | `Run_one_shot2.py` (Load_design) / `Run_one_shot.py` (legacy) | `Run_one_shot2.py` / `Run_one_shot.py` | `Run_one_shot2.py` / `Run_one_shot.py` | `Run_one_shot2.py` / `Run_one_shot.py` |
| `.md` actualizados | sí (22 dic 2026) | sí | sí | sí |

## 5. Detalles que suelen confundir

- **MBR**: `Plot_results.py` tiene `SPECIES = [..., 'Fluo_GFP']` y el último
  subplot muestra `Fluo_GFP` (antes era volumen de feed acumulado). La web app
  **no** fue tocada: mantiene 7 paneles, incluido el de feed acumulado. La web app
  genera el config vía `Create_design.py`; el flujo alternativo por diseño externo es
  `Design_strategy.json` + `Load_design.py` + `Run_one_shot2.py` (alineado en los 4 simuladores).
- **Web app del MBR**: `T_setpoint` es editable desde
  `Web_app/static/index.html` e `Web_app/app.py`; `form_config()` valida
  20–50 °C (HTTP 400 fuera de rango), lo escribe en los 24 reactores y
  `GET /api/config` lo devuelve. Si no viene en el payload, conserva el 37 de
  `Create_design.py`. Levantar con
  `PYTHONNOUSERSITE=1 python3 Web_app/app.py` y apagar con
  `POST /api/shutdown`; confirmar con `pgrep -af '[W]eb_app/app.py'`.
- **Web app root (`Web_app/`)**: puerto 5001 (no choca con la del MBR en 5000). No hace
  `chdir` en el servidor: lanza `Web_app/runner.py` como subproceso con `cwd=Simulator_<setup>`,
  ahí corre `Load_design.py`, parchea `SIMULATOR_config.json` (`acceleration`, `step_minutes`,
  `experiment_duration`, `parallel_mp_context='forkserver'`) y llama `Run_loop.run_simulator`
  (hereda el entorno del padre: levantar la app con `PYTHONNOUSERSITE=1` propaga esa variable);
  “Detener ejecución” mata el grupo de procesos. Los parámetros se regeneran solo con el botón
  explícito. `t_duration` es editable pero `Load_design.py` mantiene sus grillas de muestreo
  calculadas con 14 h. **Sin verificar** a pedido del usuario (§8).
- **MBR2**: `u0` de 9 posiciones; `Y_g=1.11`, fracciones `0.46/0.54/0.7`;
  `time_enzyme = np.arange(5 + 30/60, 14, 0.5)` → 17 pulsos de 5.5 a 13.5 h.
- **96well**: `feed_enabled=False`, `pH_control_enabled=False`,
  `sample_only_final=True`. Los 70 tiempos de `pH_profile` son solo nodos de
  integración. `DOT`/`pH` en la DB son `DOT_ss`/`pH_ss`. Mallas:
  `DOT/DOT_ss = linspace(0.04,14,350)`, `pH/pH_ss = linspace(0.04,14,140)`.
  `Plot_results.py` muestra `Fluo_GFP` final vs índice de pocillo en el último
  panel (`xlim(-0.5,95.5)`).
- **FB**: feed continuo `Feed_rate=0.10/9 L/h` (0.10 L en 9 h, volumen final
  1.10 L). `Dev = F/V`, `dV/dt = F`. No hay setpoints de feed en la DB:
  `read()` retorna directo si `continuous_feed=True`, y `write()` calcula el
  acumulado como `F·clip(t - Feed_start, 0, Feed_end - Feed_start)` (14 muestras).
- Para cambiar el **diseño**: editar `Design_strategy.json` y regenerar con
  `Load_design.py` (o usar `Run_one_shot2.py`, que lo hace por defecto). `Create_design.py`
  / `Run_one_shot.py` quedan como flujo legacy (diseño embebido; la web app del MBR usa
  `Create_design.py`).
- Para cambiar **parámetros o ruido** en un setup puntual, editar su
  `Simulator_*/function_generate_param.py` y correrlo; para generar desde el root
  (los 22 compartidos sin ruido; `kla` ±8.25%, `k_sensor` ±16.5%), usar el root
  `function_generate_param.py` (ver `ROOT_FUNCTIONS.md`). No tocar a mano `SIMULATOR_params.json`.
- Para desactivar feeds conviene poner el **volumen** (`Feed_*`) en 0, no la
  concentración: el pulso diluye aunque la concentración sea 0.

## 6. Regeneración y verificación

Para cada carpeta (reemplazar `<dir>` por el nombre del simulador), flujo recomendado:

```bash
cd /home/ml/Dropbox/CONICET/Kiwi/pse_2026a/Ecoli_multistage/<dir>
PYTHONNOUSERSITE=1 python3 function_generate_param.py   # opcional: re-sortea SIMULATOR_params.json
PYTHONNOUSERSITE=1 python3 Load_design.py               # regenera SIMULATOR_config.json desde Design_strategy.json
PYTHONNOUSERSITE=1 DISPLAY= MPLBACKEND=Agg python3 Run_one_shot2.py
```

Flujo **desde el root** (equivalente, sin entrar a cada carpeta):

```bash
cd /home/ml/Dropbox/CONICET/Kiwi/pse_2026a/Ecoli_multistage
PYTHONNOUSERSITE=1 python3 function_generate_param.py MBR          # shared sin ruido; default ['MBR','96well']
PYTHONNOUSERSITE=1 python3 -c "from function_create_design_api import create_design; create_design('MBR', shared={'Feed_pulse': 5.0})"
cd Simulator_MBR
PYTHONNOUSERSITE=1 python3 Load_design.py
PYTHONNOUSERSITE=1 DISPLAY= MPLBACKEND=Agg python3 Run_one_shot2.py
```

O directamente la web app unificada (puerto 5001):
```bash
cd /home/ml/Dropbox/CONICET/Kiwi/pse_2026a/Ecoli_multistage
PYTHONNOUSERSITE=1 python3 Web_app/app.py        # http://localhost:5001; apagar: POST /api/shutdown
```

Flujo legacy (diseño embebido / web app MBR): `Create_design.py` + `Run_one_shot.py`.

Última corrida completa (21 dic 2026), con `iter=1`, `t=14` y **ningún NaN** en
los cuatro:

| Simulador | Reactores | Especies × puntos | Resultados destacados (reactor/pozo 0 = `19419`) |
|---|---:|---:|---|
| `Simulator_MBR` | 24 | 10 × 4961 | `Xv≈2.1813`, `Fluo_GFP≈0.2915`, `Glucose≈0.0636`, `pH≈6.9435`; DB 13 OD600, 350 DOT, 140 pH, 54 feed |
| `Simulator_MBR2` | 24 | 13 × 5841 | `Xv≈3.3994`, `Fluo_GFP≈0.3201`, `Glucose≈0.0105`, `pH≈7.0022`; 54 glucosa + 5 dextrina + 17 enzima |
| `Simulator_96well` | 96 | 10 × 2801 | `Xv≈1.2042`, `Fluo_GFP≈0.0005`, 1 muestra biológica, 350 DOT / 140 pH, sin feed |
| `Simulator_FB` | 6 | 10 × 2801 | `Xv≈5.8332`, `Fluo_GFP≈0.7323`, `Volume≈1.099997 L`, feed 0.10 L (14 muestras) |

`T_setpoint=37` quedó persistido en `SIMULATOR_config.json` y
`SIMULATOR_design.json` de los cuatro. La verificación central de los tres
variants (params, `T_setpoint`, longitudes, NaN, índices de `u0` y fórmula de
`dH_ph` en FB) dio OK en los tres.

Para plotear sin abrir ventana:

```python
import matplotlib; matplotlib.use('Agg')
import Plot_results
Plot_results.plt.show = lambda *a, **k: None
Plot_results.main()
```

## 7. Cambios acumulados (sesiones recientes)

1. El usuario movió los tres variants y sacó `emulator3/`; yo solo lo verifiqué.
2. Corregí referencias de documentación rotas por el move (`../MODELO.md`,
   `../emulator3`, `Start.py` inexistente).
3. Parametrización propia por reactor en los 4 simuladores: nueva
   `function_generate_param.py` + `SIMULATOR_params.json` local;
   `Create_design.py` lee ese JSON y no re-sornea.
4. `Simulator_96well/Plot_results.py`: panel final con `Fluo_GFP` vs pocillo.
5. **21 dic**: el usuario cambió `SIMULATOR_strain.json` a 22 parámetros
   compartidos y reescribió la cinética del MBR (`mu_net`, `q_prod` con
   `qp_s`, factores de inducción/pH/temperatura/acetato, `Y_ps` desde `TH`).
   Agregó `T_setpoint` a config/design/`u0[6]` y regeneró salidas del MBR.
6. `Simulator_MBR/Plot_results.py`: último panel pasó de feed acumulado a
   `Fluo_GFP`.
7. Web app del MBR: `T_setpoint` editable con validación 20–50 °C en
   `app.py` e `index.html`; verificado por HTTP (GET 37, POST 42, fuera de
   rango → 400, apagado limpio).
8. Propagación de todo lo anterior a `MBR2`, `96well` y `FB`: docstrings,
   `Create_design.py`, `Node_start_simulator.py`, `method_simulator.py`,
   `function_simulation.py`, `MODELO.md`, `README.md` y regeneración de los
   cinco JSON. FB conserva `dH_ph = a_ph*mu_net*act*Xv - Dev*H_ph`.
9. Este `ESTADO_SESION.md` se actualizó al estado final del 21 dic.
10. **22 dic 2026 (esta sesión)**: unificación de diseño/config en los 4 simuladores.
    - `Simulator_MBR`: `Design_strategy.json` (`Exp1.MBR`, 24 reactores) + `Load_design.py` +
      `Run_one_shot2.py`; pipeline ya usaba `pH_profile` dentro de `Pulse_profile` y `Params`
      por reactor. Docs MBR actualizadas.
    - `Simulator_96well`: `Design_strategy.json` (`Exp1.96well`) + `Load_design.py` +
      `Run_one_shot2.py`; pipeline alineada al formato nuevo (sin `time_execution`, `Params` por
      reactor, `pH_profile` en `Pulse_profile`).
    - `Simulator_MBR2`: `Design_strategy.json` (`Exp1.MBR2`) + `Load_design.py` (27 params,
      dextrina/enzima) + adaptación de `Node_start_simulator.py`/`Node_run_simulator.py`/
      `method_simulator.py` + `Run_one_shot2.py`. Smoke run OK (14 h, 24 reactores).
    - `Simulator_FB`: `Design_strategy.json` (`Exp1.FB`) + `Load_design.py` (24 params,
      feed continuo, `Volume=1.0`) + adaptación de pipeline + `Run_one_shot2.py`. Smoke run OK
      (14 h, 6 reactores, volumen final ~1.10 L).
    - Formato común de config: `Params` por reactor, `pH_profile` dentro de `Pulse_profile`,
      sin `Params` global / `time_execution` / `Strain_file`. (No se recreó `tabla_procesos.md`.)
11. **23 dic 2026 (esta sesión)**: funciones unificadas en el root y web app unificada.
    - `function_generate_param.py`: `generate_params(setups)` (lista de setups); lee
      `SIMULATOR_strain.json` del root y escribe `SIMULATOR_params.json` en cada subcarpeta.
      Los 22 compartidos **sin ruido**; `kla` ±8.25%, `k_sensor` ±16.5%; cola fija de MBR2.
      Sin args: `main()` → `['MBR', '96well']`.
    - `function_create_design.py`: `create_design(setups)` con paneles editables por setup
      (idénticos a los `Create_design.py`). Sin args: `main()` → `['MBR', '96well']`.
    - `function_create_design_api.py`: API reescrita de parametrización escalar, 1 setup por
      llamada: `shared` (comunes) + `reactors` (`{reactor_id: {param: escalar}}`); todo escalar
      (sin listas, `IC_Glucose` no acepta lista); construye los perfiles internamente por
      reactor desde `t_duration` y las magnitudes (`Feed_pulse`, `Feed_dextrine`, `Feed_enzyme`);
      `t_duration` y `Glucose_feed` globales. Sin `main()`: corre en `if __name__ == '__main__'`.
      `get_design_schema(setup)` expone `order/defaults`.
    - `ROOT_FUNCTIONS.md`: guía detallada de las 3 funciones para humano/agente.
    - `Web_app/` (root): app Tornado para los 4 setups (puerto 5001). La tabla reactor ×
      parámetro **arranca plegada**; botón único conmutado: **«Generar nuevo diseño»** (solo
      despliega y carga config, sin escribir) ↔ **«Aplicar cambios»** (guarda diseño/config con
      `POST /api/config` y oculta la tabla). Construida desde `get_design_schema`/`/api/schema`
      (`t_duration` y `Glucose_feed` comunes; `reactor_values` por reactor).
      **«Regenerar diseño»** (`POST /api/design_legacy`) regenera con `function_create_design.py`
      en disco y no abre/cierra la tabla. **«Regenerar parámetros»** es la única acción que pisa
      `SIMULATOR_params.json`. **«Ejecutar simulador»** (`POST /api/run`, solo runtime) usa el
      diseño/config **en disco** y **no pisa** `Design_strategy.json` ni params; la UI bloquea
      ejecutar si la tabla está abierta sin aplicar. `runner.py`: `Load_design` + parche runtime
      + `Run_loop`. Resultados con selector desplegable multi-reactor (checkboxes), curvas
      superpuestas, leyenda y tooltip. **Verificada** en los 4 setups (HTTP + corridas reales;
      hash de diseño sin cambios tras `/api/run`). `start_runner` fija `PYTHONNOUSERSITE=1`.

## 8. Estado abierto / pendientes

- **UI por reactor en `Web_app/` (hecha)**: tabla reactor × parámetro con toggle
  Generar/Aplicar (aplicar guarda y oculta), regeneración legacy en disco sin tocar tabla,
  y ejecución sin pisar diseño/params. Gráficos multi-reactor superpuestos. Verificada.
  Posibles mejoras futuras: edición de perfiles por pulso (hoy solo escalar por reactor).
- La web app propia del MBR (`Simulator_MBR/Web_app/app.py`) sigue usando `Create_design.py`
  y no fue tocada; la app unificada del root es la que usa el esquema `Design_strategy.json`.
- `Create_design.py`/`Run_one_shot.py` se mantienen como flujo legacy en los 4 simuladores;
  conviene no borrarlos sin revisar dependencias externas.
- En el MBR, algunos docstrings de código (`function_generate_param.py`, `odeFB`) pueden seguir
  con texto histórico; la referencia funcional es el código + `MODELO.md`.
- El strain root es compartido: los generadores de los cuatro simuladores ya están alineados con
  los 22 parámetros. Cualquier script externo que use `Parameters_shared` esperando 14 valores
  debería revisarse antes de correrse.
- No recrear `tabla_procesos.md` (fue borrada por el usuario).
