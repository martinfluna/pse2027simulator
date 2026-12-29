# Modelo del simulador MBR2 (E. coli, extendido)

Versión extendida de `../Simulator_MBR`. Conserva toda la dinámica del MBR actual
(integración, pH, sensores, paralelización, aceleración) y agrega las tres especies y la
cinética de dextrina/enzima del antiguo `emulator3`. No incluye la app web.

Documentación complementaria: [README.md](README.md). Modelo original:
[Simulator_MBR/MODELO.md](../Simulator_MBR/MODELO.md).

---

## 1. Variables de estado

`Species_list` tiene 13 entradas. Las 11 primeras se integran con `solve_ivp`; las 2 últimas
son sensores filtrados calculados por recurrencia (no se integran).

| # | Nombre | Símbolo | Significado | Condición inicial | Ecuación |
|---|---|---|---|---|---|
| 0 | `Xv` | $X_v$ | Biomasa (`OD600 = 2.7027·Xv` en la DB) | 0.18 | `dXv` |
| 1 | `Glucose` | $S$ | Glucosa (g/L) | 3 (reactor 0), 4 (resto) | `dS` |
| 2 | `Acetate` | $A$ | Acetato (g/L) | 0 | `dA` |
| 3 | `DOT` | $D$ | Oxígeno disuelto (% saturación, ≤100) | 100 | `dDOT` |
| 4 | `Fluo_GFP` | $P$ | Reportadora GFP (ua) | 0 | `dP` |
| 5 | `Volume` | $V$ | Volumen (L, fijo 0.01 L) | 0.01 | `dV` |
| 6 | `e` | $e$ | Estado de inducción (0→1) | 0 | `de` |
| 7 | `pH` | $-\log_{10}[H^+]$ | pH (internamente se integra $[H^+]$) | 7.5 | `dH_ph` |
| 8 | `Dextrine_S` | $G_s$ | Dextrina fácilmente hidrolizable (g/L) | $15·0.45 = 6.75$ | `dGs` |
| 9 | `Dextrine_R` | $G_r$ | Dextrina resistente (g/L) | $15·0.55 = 8.25$ | `dGr` |
| 10 | `Enzyme` | $E$ | Enzima degradadora de dextrina | 0 | `dE` |
| 11 | `DOT_ss` | $D_s$ | Sensor filtrado de $D$ | 100 | recurrencia (§3.3) |
| 12 | `pH_ss` | $pH_s$ | Sensor filtrado de $pH$ | 7.5 | recurrencia (§3.3) |

Notas:

- En `odeFB` el estado 7 es $[H^+]$, no pH: `function_simulation` convierte
  `Xo1[7] = 10**(-pH)` al entrar y guarda `-log10(y[7,:])` al salir.
- Antes de evaluar la ODE se aplica `X = max(X, 1e-9)` y `D = min(D, 100)`.
- `$V$ queda fijo en 0.01 L` (`rev = 30e-6·0 = 0`): los pulsos modifican concentraciones,
  no volumen (a diferencia de `emulator3`, que sí diluía y sumaba volumen).
- Las trayectorias completas (`All`) tienen 5841 puntos por especie y reactor; `Sample`
  contiene los valores interpolados en las mallas de muestreo.

## 2. Ecuaciones

```text
X = max(X, 1e-9)                       D = min(D, 100)
Dev = rev / V                          rev = 30e-6 * 0 = 0   →   dV/dt = 0
act = (1 + tanh((e - 0.9) / 0.1)) / 2

s_prod  = Inductor_conc (u[4]) si t >= Induction_time, 0 en caso contrario
qs      = qs_max*S/(S+Ks) * (K_iprod/(K_iprod+s_prod))
          * exp(-(-log10([H+]) - PH_opt)^2 / 200)
          * exp(-(T_mbr - T_opt)^2 / 90)
          * Ksi/(Ksi + A)
qox_max = fracc_q_ox_max * qs_max
qox     = qs * (1 / ((qs/qox_max)^n_ox + 1))^(1/n_ox) * D / (D + Ko)
qof     = qs - qox
qac     = qa_max * A/(A + Ka) * Kai/(Kai + S) * D / (D + Ko)
qap     = qof * Ya_p
mu      = qox*Ys_ox + qac*Ya_c + Yxs_of*qof

qp_s    = qp_max * s_prod / (s_prod + Ks_prod)
q_prod  = mu * (qp_s^n_ox / (mu^n_ox + qp_s^n_ox))^(1/n_ox)   (tasa específica)
mu_net  = mu - q_prod

r_s     = k_s * E * Gs / (Gs + Gr + Krs)
r_r     = k_r * E * Gr / (Gs + Gr + Krs)

dXv/dt   = (mu_net*act)*Xv + Dev*Xv
dS/dt    = -qs*Xv + Y_g*(r_s + r_r) + Dev*S
dA/dt    = qap*Xv - qac*Xv + Dev*A
dD/dt    = kla*(DO_star - D) - (qox*Yo_ox + qac*Yo_a)*Xv*H
dP/dt    = q_prod*Y_ps*Xv + Dev*P
dV/dt    = -rev
de/dt    = (1 - e)/(t_lag + 1e-6)
d[H+]/dt = a_ph * dXv
dGs/dt   = -r_s + Dev*Gs
dGr/dt   = -r_r + Dev*Gr
dE/dt    = Dev*E
```

La cinética de crecimiento/producción replica la del MBR actualizado: `qs` incluye
inhibición por producto (`K_iprod`), penalización por pH (`PH_opt`) y temperatura
(`T_opt`, `T_mbr = u[6] = T_setpoint`) e inhibición por acetato (`Ksi`). La producción
de GFP es desacoplada del crecimiento vía `q_prod` y `mu_net = mu - q_prod`.
La hidrólisis de dextrina libera glucosa que se suma a `dS` con rendimiento
$Y_g = 1.11$. `Inductor_conc` (guardado en config) actúa como `s_prod` luego de
`Induction_time` (antes es 0).

### Constantes hardcodeadas en `function_simulation.py`

| Constante | Valor | Donde |
|---|---|---|
| `n_ox` | 4 | Conmutación respiración/fermentación y exponente de `q_prod` |
| `DO_star` | 100 | Oxígeno de saturación |
| `H` | 13000 | Consumo de O₂ en `dDOT` |
| `rev` | 0 | Retirada de volumen |
| `Y_g` | 1.11 | Glucosa liberada por dextrina |
| `act` | tanh centrado en 0.9, ancho 0.1 | Activación por `e` |
| Banda de pH | 0.99 | Umbral relativo del setpoint |
| Ruido sensores / reset pH | 0.5% | Gaussiano multiplicativo |
| Clamp estados / O₂ | 1e-9 / 100 | Estabilidad numérica |
| Puntos por intervalo | 41 | `t_eval` de `solve_ivp` |

## 3. Eventos, sensores y ruido

### 3.1 Pulsos

La malla de eventos reúne 4 perfiles; tiempos únicos: **147** (incluye `t = 0` y
`t = 14 h`) → 146 intervalos → **5841** puntos (41 por intervalo, extremos
compartidos). En cada evento, con $\Delta V = $ `Feed`$\,\times10^{-6}/V$:

```text
Glucosa  (54 pulsos, 5.0833…13.9167 h, cada 10 min, 5 µl, 200 g/L):
    Xv ← Xv/(1+ΔV),  S ← S + ΔV·Glucose_feed,  A ← A/(1+ΔV),  e ← e/(1+ΔV)

Dextrina (5 pulsos, 5.1667…13.1667 h, cada 2 h, 50 µl, 100 g/L):
    Gs ← Gs + ΔV·Dextrine_feed·0.46
    Gr ← Gr + ΔV·Dextrine_feed·0.54

Enzima (17 pulsos, 5.5…13.5 h, cada 0.5 h, 25 µl, 3000 g/L):
    E ← E + ΔV·Enzyme_feed·0.7

pH (70 controles, 0.05…14 h):
    si pH_ss < 0.99·pH_setpoint:  [H+] ← 10^(-pH_setpoint)·(1 + N(0,1)·0.005)
```

`DOT`, `Fluo_GFP`, `Volume` y los sensores no se diluyen; $V$ no cambia.

### 3.2 Sensores filtrados

Igual que en el MBR actual: entre eventos se integra con BDF (`rtol=1e-4`,
`atol=1e-3`) sobre `np.linspace(t_i, t_{i+1}, 41)` y los sensores se actualizan en
40 subpasos:

```text
D_s[k+1]  = D_s[k]·exp(-Δt·k_sensor) + D[k]·(1 - exp(-Δt·k_sensor))
pH_s[k+1] = pH_s[k]·exp(-Δt·k_sensor) + (-log10([H+][k]))·(1 - exp(-Δt·k_sensor))
```

$k_{sensor} = TH[15]$ (≈90 h⁻¹, varía por reactor; $\tau\approx 40$ s). Al final de
cada intervalo se aplica **una vez** ruido multiplicativo 0.5% a todos los puntos del
intervalo; el último valor (ya ruidoso) se arrastra al intervalo siguiente.

### 3.3 Muestreo y base de datos

- `sample()` interpola en `time_sample`: 350 puntos para `DOT`/`DOT_ss`, 140 para
  `pH`/`pH_ss`, ≈15 para el resto (incluidas `Dextrine_S`, `Dextrine_R`, `Enzyme`).
- No se agrega ruido a `DOT`, `pH`, `DOT_ss` ni `pH_ss`; al resto se aplica
  `Noise_concentration = 5%`.
- `write()` guarda en `db_simulator.json`: `Xv → OD600`, `DOT_ss → DOT`, `pH_ss → pH`,
  glucosa, acetato, GFP, dextrina S/R, enzima y los tres acumulados de feed.
  `Volume` y `e` no se escriben.

## 4. Parámetros

### 4.1 Cepa (valores nominales, `../SIMULATOR_strain.json`)

`../SIMULATOR_strain.json` (carpeta superior) aporta solo los nominales:
`Parameters_shared` (22, índices 0..21) y el bloque `Parameters_mbr2`
(`[kla, k_sensor, k_s, k_r, Krs]`).
`function_generate_param.py` genera `SIMULATOR_params.json` (claves `"0"…"23"`) con
ruido uniforme ±8.25% en los 22 compartidos y en `kla`, y ±16.5% en `k_sensor`; `k_s`,
`k_r` y `Krs` se copian sin ruido. `Load_design.py` (y `Create_design.py`) solo leen ese JSON. La tabla muestra
los nominales:

| `TH[i]` | Símbolo | Valor | Nota |
|---|---|---|---|
| 0 | `qs_max` | 1.53370907 | |
| 1 | `fracc_q_ox_max` | 1.1531936 | |
| 2 | `qa_max` | 0.5134961 | |
| 3 | `Ksi` | 9.55123641 | inhibición por acetato en `qs` |
| 4 | `Ys_ox` | 0.30995828 | |
| 5 | `Ya_p` | 0.91681355 | |
| 6 | `Ya_c` | 0.17856193 | |
| 7 | `Kai` | 0.74061849 | |
| 8 | `Yo_ox` | 1.90618927 | |
| 9 | `Yo_a` | 3.03274798 | |
| 10 | `Yxs_of` | 0.12855057 | |
| 11 | `Y_ps` | 1.0 | rendimiento producto/biomasa |
| 12 | `Ks` | 0.09873602 | |
| 13 | `Ka` | 0.47245318 | |
| 14 | `a_ph` | 1e-7 | acidificación por crecimiento |
| 15 | `qp_max` | 0.225 | |
| 16 | `K_iprod` | 2.16014204 | inhibición por producto en `qs` |
| 17 | `Ks_prod` | 0.74639905 | |
| 18 | `PH_opt` | 7.09262171 | óptimo de pH en `qs` |
| 19 | `T_opt` | 36.7933 | óptimo de temperatura en `qs` |
| 20 | `Ko` | 0.1 | saturación de O₂ |
| 21 | `t_lag` | 0.1 | |

### 4.2 Específicos del reactor (`Params`: 27 valores = 22 compartidos + 5 MBR2)

`Parameters_mbr2 = [kla, k_sensor, k_s, k_r, Krs]` se lee de `../SIMULATOR_strain.json`.
El generador persiste el vector completo por reactor:

| `TH[i]` | Símbolo | Valor nominal | Ruido por reactor |
|---|---|---|---|
| 22 | `kla` | 850 h⁻¹ | ±8.25% uniforme |
| 23 | `k_sensor` | 90 h⁻¹ | ±16.5% uniforme |
| 24 | `k_s` | 0.5 | sin ruido (fijo) |
| 25 | `k_r` | 0.002 | sin ruido (fijo) |
| 26 | `Krs` | 0.001 | sin ruido (fijo) |

`k_s` y `k_r` son las tasas de hidrólisis de dextrina fácil/resistente; `Krs` es la
constante de saturación del denominador. Se agregan al final del vector (definidos en
`../SIMULATOR_strain.json`, bloque `Parameters_mbr2`).

## 5. Variables manipuladas

`u0 = [Glucose_feed, reactor_index, number_br, Induction_time, Inductor_conc,
pH_setpoint, T_setpoint, Dextrine_feed, Enzyme_feed]` (9 posiciones).

`D0` incluye siete claves: `time_feed`, `Feed_profile`, `time_pH_profile`,
`time_dextrine`, `Feed_dextrine`, `time_enzyme`, `Feed_enzyme`.

| Variable | Valor por defecto | Rol |
|---|---|---|
| `Glucose_feed` | 200 g/L | Concentración del pulso de glucosa |
| `Feed_pulse` | 5 µl × 54 | Volumen de cada pulso de glucosa |
| `Dextrine_feed` | 100 g/L | Concentración del pulso de dextrina |
| `Feed_dextrine` | 50 µl × 5 | Volumen de cada pulso de dextrina |
| `Enzyme_feed` | 3000 g/L | Concentración del pulso de enzima |
| `Feed_enzyme` | 25 µl × 17 | Volumen de cada pulso de enzima |
| `time_pulse` / `time_dextrine` / `time_enzyme` | ver §3.1 | Tiempos de alimentación |
| `Induction_time` | 10 h | Inicio de `q_prod` (`s_prod`) |
| `Inductor_conc` | 1 | Nivel de inducción (`s_prod` tras `Induction_time`) |
| `pH_setpoint` | 7.0 | Setpoint del control de pH |
| `T_setpoint` | 37 °C | Temperatura del reactor (`T_mbr` en `qs`) |
| `time_pH_profile` | 0.05…14 h (70 tiempos) | Instante de control de pH |

`u0[1]` y `u0[2]` se pasan por compatibilidad (los parámetros llegan en `THs`).
Ajustes de ejecución: `acceleration = 54000`, `experiment_duration = 14 h`,
`Noise_concentration = 5%`, `Noise_time = 1%` (no hay `time_execution`; el paso de
tiempo se calcula en tiempo real, igual que en `Simulator_MBR`).

## 6. Archivos

| Archivo | Contenido |
|---|---|
| `function_generate_param.py` | Genera `SIMULATOR_params.json` desde `../SIMULATOR_strain.json` |
| `SIMULATOR_params.json` | 24 vectores de 27 parámetros, claves `"0"…"23"` |
| `Design_strategy.json` | Diseño por experimento/reactor/tipo (`Exp1.MBR2`), con `pH_profile` dentro de `Pulse_profile` |
| `Load_design.py` | Genera `SIMULATOR_config.json` desde `Design_strategy.json` + `SIMULATOR_params.json` (13 especies, 3 feeds, `Params` por reactor) |
| `Create_design.py` | Versión anterior: genera el diseño embebido (13 especies, 3 feeds) |
| `function_simulation.py` | ODE extendida, eventos y sensores (cinética MBR + dextrina/enzima) |
| `method_simulator.py` | `simulate`/`simulate_parallel`, `sample`, `write`, `read` |
| `Node_start_simulator.py` / `Node_run_simulator.py` | Inicio y paso de simulación |
| `Run_one_shot2.py` / `Run_one_shot.py` / `Run_loop.py` | Ejecución (`Run_one_shot2` usa `Load_design.py`; one-shot con accel 54000) |
| `Plot_results.py` | Gráficos de especies y feeds acumulados |
| `SIMULATOR_config.json`, `SIMULATOR_state.json`, `SIMULATOR_design.json`, `db_simulator.json` | Salidas generadas |
