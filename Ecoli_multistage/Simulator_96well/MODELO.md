# Modelo del simulador de placa de 96 pocillos

Versión batch del `../Simulator_MBR`, con 96 pocillos independientes,
**sin alimentación**, **sin control de pH** y **una sola medición al final**
(14 h). Usa el modelo cinético actualizado (mismo que MBR): parámetros
compartidos de 22 valores desde `../SIMULATOR_strain.json`, `T_setpoint` en
`u0[6]`, y cinética con efectos de pH/temperatura/producto.

Uso: [README.md](README.md).

---

## 1. Diseño experimental

| Ítem | Valor |
|---|---|
| Reactores | 96 pocillos, IDs numéricos `19419 … 19514` |
| Duración | 14 h |
| Volumen | `0.01 L` (se mantuvo el IC original; no es un volumen físico de placa) |
| Glucosa inicial | patrón original `[3,4,4,4,4,4,4,4]` repetido 12 veces |
| Alimentación | **ninguna**: `time_pulse = []`, `Feed_pulse = []` |
| Control de pH | **desactivado**: `pH_control_enabled = False` |
| Muestreo | solo `t = 14 h` para especies biológicas; sensores con las mallas originales (350 DOT, 140 pH) |
| Aceleración | `54000` (un one-shot cubre todo el experimento) |
| Paralelización | `simulate_parallel`, un proceso por pocillo |
| Temperatura | `T_setpoint = 37 °C` (constante, pasado como `u0[6]`) |

Los tiempos de `pH_profile` (`linspace(0.05, 14, 70)`) se conservan **solo como
nodos de integración**. No se aplica reset de `[H+]` (control de pH desactivado);
por eso la `All` sigue teniendo 70 intervalos × 40 subpasos + 1 = **2801 puntos** por especie.

## 2. Variables de estado

`Species_list` es idéntica al MBR original (10 entradas): 8 integradas con
`solve_ivp` y 2 sensores filtrados.

| # | Nombre | Símbolo | IC | Ecuación |
|---|---|---|---|---|
| 0 | `Xv` | $X_v$ | 0.18 | `dXv` |
| 1 | `Glucose` | $S$ | 3 (primer pocillo), 4 (resto) | `dS` |
| 2 | `Acetate` | $A$ | 0 | `dA` |
| 3 | `DOT` | $D$ | 100 | `dDOT` |
| 4 | `Fluo_GFP` | $P$ | 0 | `dP` |
| 5 | `Volume` | $V$ | 0.01 | `dV` (`rev = 0`) |
| 6 | `e` | $e$ | 0 | `de` |
| 7 | `pH` | $-\log_{10}[H^+]$ | 7.5 | `dH_ph` |
| 8 | `DOT_ss` | $D_s$ | 100 | filtro de primer orden |
| 9 | `pH_ss` | $pH_s$ | 7.5 | filtro de primer orden |

En `odeFB` el estado 7 es $[H^+]$; `function_simulation` convierte al entrar
(`10**(-pH)`) y al salir (`-log10`). Antes de integrar se aplica
`X = max(X, 1e-9)` y `D = min(D, 100)`.

## 3. Ecuaciones

Sin pulsos, `t_u` surge solo de los nodos de integración. En cada intervalo:

```text
X = max(X, 1e-9)                       D = min(D, 100)
Dev = rev/V = 0
act = (1 + tanh((e - 0.9)/0.1))/2
s_prod = Inductor_conc si t >= Induction_time, si no 0
T_mbr = u[6] (= T_setpoint)

qs   = qs_max·S/(S+Ks) · (K_iprod/(K_iprod+s_prod))
       · exp(-(-log10([H+]) - PH_opt)^2/200) · exp(-(T_mbr - T_opt)^2/90) · Ksi/(Ksi+A)
qox_max = fracc_q_ox_max·qs_max
qox  = qs·(1/((qs/qox_max)^4 + 1))^(1/4)·DOT_ss/(DOT_ss+Ko)   (n_ox=4)
qof  = qs - qox
qac  = qa_max·A/(A+Ka)·Kai/(Kai+S)·DOT_ss/(DOT_ss+Ko)
qap  = qof·Ya_p
mu   = qox·Ys_ox + qac·Ya_c + Yxs_of·qof

qp_s   = qp_max·s_prod/(s_prod+Ks_prod)
q_prod = mu·((qp_s^n_ox)/(mu^n_ox + qp_s^n_ox))^(1/n_ox)
mu_net = mu - q_prod

dXv/dt   = (mu_net·act)·Xv + Dev·Xv
dS/dt    = -qs·Xv + Dev·S
dA/dt    = qap·Xv - qac·Xv + Dev·A
dD/dt    = kla·(100 - D) - (qox·Yo_ox + qac·Yo_a)·Xv·H
dP/dt    = q_prod·Y_ps·Xv + Dev·P
dV/dt    = 0
de/dt    = (1 - e)/(t_lag + 1e-6)
d[H+]/dt = a_ph·dXv
```

Notas:
- `q_ox` y `qac` usan la señal de sensor `DOT_ss` (suavizada) como en la versión original del 96well (no `DOT` directo).
- No hay dilución por pulsos (`t_u_pulse` vacío) ni reset de pH (`pH_control_enabled=False`).
- `Dev=0` y `dV/dt=0` (volumen constante).

### Sensores

Se calculan por recurrencia en los 40 subpasos de cada intervalo:

```text
D_s[k+1]  = D_s[k]·exp(-Δt·k_sensor) + D[k]·(1 - exp(-Δt·k_sensor))
pH_s[k+1] = pH_s[k]·exp(-Δt·k_sensor) + (-log10([H+][k]))·(1 - exp(-Δt·k_sensor))
```

Al final de cada intervalo se aplica una vez ruido multiplicativo 0.5% a todos
los puntos del intervalo; el último valor se arrastra al siguiente.

## 4. Parámetros

24 valores por pocillo, generados por `function_generate_param.py` desde
`../SIMULATOR_strain.json` y guardados en `SIMULATOR_params.json` (claves
`"0"…"95"`): 22 cinéticos compartidos (`Parameters_shared`) con ruido uniforme
±8.25%, más `kla` (96wp, ±8.25%) y `k_sensor` (96wp, ±16.5%).

Orden (índices 0..23):

| Índice | Nombre | Rol |
|---:|---|---|
| 0 | `qs_max` | tasa específica máxima de consumo de sustrato |
| 1 | `fracc_q_ox_max` | fracción respiratoria máxima (`q_ox_max = fracc*qs_max`) |
| 2 | `qa_max` | tasa máxima de consumo de acetato |
| 3 | `Ksi` | inhibición por sustrato/acetato en `qs` (`Ksi/(Ksi+A)`) |
| 4 | `Ys_ox` | rendimiento biomasa por vía oxidativa |
| 5 | `Ya_p` | rendimiento acetato por overflow |
| 6 | `Ya_c` | rendimiento biomasa sobre acetato |
| 7 | `Kai` | inhibición de consumo de acetato por glucosa |
| 8 | `Yo_ox` | consumo de O2 por oxidación de sustrato |
| 9 | `Yo_a` | consumo de O2 por oxidación de acetato |
| 10 | `Yxs_of` | rendimiento biomasa por overflow |
| 11 | `Y_ps` | rendimiento producto por biomasa |
| 12 | `Ks` | afinidad por sustrato (Monod) |
| 13 | `Ka` | afinidad por acetato |
| 14 | `a_ph` | acidez producida por crecimiento (`dH_ph = a_ph*dXv`) |
| 15 | `qp_max` | tasa máxima de formación de producto |
| 16 | `K_iprod` | inhibición por producto/inductor sobre `qs` |
| 17 | `Ks_prod` | afinidad de saturación de producto (`qp_s`) |
| 18 | `PH_opt` | pH óptimo (efecto gaussiano sobre `qs`) |
| 19 | `T_opt` | temperatura óptima (efecto gaussiano sobre `qs`) |
| 20 | `Ko` | afinidad por oxígeno |
| 21 | `t_lag` | constante de tiempo de activación de inducción |
| 22 | `kla` | transferencia de oxígeno (96wp) |
| 23 | `k_sensor` | constante de filtro de sensores (96wp) |

Constantes hardcodeadas: `n_ox = 4`, `DO_star = 100`, `H = 13000`,
`rev = 0`, activación `tanh` centrada en 0.9, ruido de sensor 0.5%.

## 5. Variables manipuladas y observación

En este diseño no hay actuaciones sobre el medio. Los campos de `u0` son
`[Glucose_feed, reactor_index, number_br, Induction_time, Inductor_conc,
pH_setpoint, T_setpoint]` (7 posiciones). `Glucose_feed` y `pH_setpoint`
quedan sin uso (no hay feed ni control de pH). `T_setpoint = 37` alimenta el
término de temperatura de `qs`. `Induction_time = 10 h` e `Inductor_conc = 1`
controlan la activación de producción de GFP.

Flags del config:

```python
feed_enabled = False
pH_control_enabled = False
sample_only_final = True
```

`D0` entrega `time_feed = []`, `Feed_profile = []`, `time_pH_profile` (nodos) y
`pH_control_enabled = False`.

### Muestreo y medición

- Especies biológicas (`Xv`, `Glucose`, `Acetate`, `Fluo_GFP`, `Volume`, `e`):
  `time_sample = [14 h]` → **1 punto** en `SIMULATOR_state.json['Sample']`.
- Sensores: se mantienen las mallas del MBR original:
  `DOT`/`DOT_ss` se muestrean en `linspace(0.04, 14, 350)` y `pH`/`pH_ss` en
  `linspace(0.04, 14, 140)` → **350 y 140 puntos** en `Sample`.
- `sample()` aplica 5% de ruido a `Xv`, `Glucose`, `Acetate` y `Fluo_GFP`;
  **no** aplica ruido de muestreo a `DOT`, `pH`, `DOT_ss` ni `pH_ss`. El único
  ruido de los sensores es el 0.5% aplicado dentro de `function_simulation.py`
  al filtro de primer orden.
- `write()` guarda en `db_simulator.json`:
  - `OD600`, glucosa, acetato y GFP: **1 valor** en `50400 s` (`OD600 = Xv·2.7027`).
  - `DOT`: **350 valores** desde `DOT_ss`; `pH`: **140 valores** desde `pH_ss`.
  **DOT y pH son los sensores filtrados**, no los estados reales; estos últimos
  quedan en `All`/`Current` y también se muestrean con sus propias mallas.
- No se escribe `Cumulated_feed_volume_glucose` ni hay setpoints de feed.
- `read()` se salta porque no hay setpoints que recuperar.

## 6. Archivos

| Archivo | Rol |
|---|---|
| `function_generate_param.py` | Genera `SIMULATOR_params.json` (96 pocillos, 24 valores) |
| `SIMULATOR_params.json` | Vectores de parámetros por pocillo, claves `"0"…"95"` (24 valores) |
| `Design_strategy.json` | Diseño por experimento/reactor/tipo (`Exp1.96well`), con `pH_profile` dentro de `Pulse_profile` |
| `Load_design.py` | Genera `SIMULATOR_config.json` desde `Design_strategy.json` + `SIMULATOR_params.json` (`Params` por reactor) |
| `Create_design.py` | Versión anterior: genera el config embebido leyendo `SIMULATOR_params.json` |
| `function_simulation.py` | ODE original, eventos de feed desactivados y control pH opcional |
| `method_simulator.py` | Integración paralela, sample final, write sin feed, read con guard |
| `Node_start_simulator.py` / `Node_run_simulator.py` | Inicio y paso |
| `Run_one_shot2.py` / `Run_one_shot.py` / `Run_loop.py` | Ejecución (`Run_one_shot2` usa `Load_design.py`) |
| `Plot_results.py` | Curvas de `All` + punto final de DB; panel de `Fluo_GFP` final por pocillo |
| `SIMULATOR_config.json`, `SIMULATOR_state.json`, `SIMULATOR_design.json`, `db_simulator.json` | Salidas |
