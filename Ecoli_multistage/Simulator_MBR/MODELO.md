# Modelo del simulador MBR (E. coli)

Documentación del modelo implementado en `function_simulation.py`, con los parámetros de
`SIMULATOR_params.json` (generado por `function_generate_param.py` desde
`../SIMULATOR_strain.json`) / `SIMULATOR_config.json` y las actuaciones definidas en
`Design_strategy.json` + `Load_design.py` (`Create_design.py` es la versión anterior embebida).
Es complementaria de [MANUAL.md](MANUAL.md) (uso y API) y [README.md](README.md) (flujo de archivos).

El simulador corre **24 reactores independientes** (19419…19442), 14 h, en modo fed-batch de
10 ml. Todos parten de la misma cepa, pero cada reactor tiene su **propia parametrización
completa** (24 valores, con ruido) guardada en `SIMULATOR_params.json`, y su propio diseño.
La integración es paralela (un proceso por reactor).

---

## 1. Variables de estado

`Species_list` (`SIMULATOR_config.json`) define el orden del vector de estado. Los 8 primeros
estados se integran con `solve_ivp`; los 2 últimos son señales de sensor calculadas por
recurrencia dentro del bucle de eventos (no se integran con la ODE).

| # | Nombre | Símbolo | Significado | Condición inicial | Ecuación |
|---|---|---|---|---|---|
| 0 | `Xv` | $X_v$ | Biomasa (la DB la reporta como `OD600 = 2.7027·Xv`) | 0.18 | `dXv` |
| 1 | `Glucose` | $S$ | Glucosa (g/L) | 3 (reactor 0), 4 (resto) | `dS` |
| 2 | `Acetate` | $A$ | Acetato (g/L) | 0 | `dA` |
| 3 | `DOT` | $D$ | Oxígeno disuelto (% saturación, limitado a ≤100) | 100 | `dDOT` |
| 4 | `Fluo_GFP` | $P$ | Reportera GFP (unidades arbitrarias) | 0 | `dP` |
| 5 | `Volume` | $V$ | Volumen (L; 0.01 L = 10 ml) | 0.01 | `dV` |
| 6 | `e` | $e$ | Estado de inducción (0→1) | 0 | `de` |
| 7 | `pH` | $pH = -\log_{10}[H^+]$ | pH (internamente se integra $[H^+]=10^{-pH}$) | 7.5 | `dH_ph` |
| 8 | `DOT_ss` | $D_s$ | Sensor filtrado de $D$ | 100 | recurrencia (§3) |
| 9 | `pH_ss` | $pH_s$ | Sensor filtrado de $pH$ | 7.5 | recurrencia (§3) |

Notas:

- En `odeFB` el estado 7 es **$[H^+]$**, no pH; `function_simulation` convierte
  `Xo1[7] = 10**(-pH)` al entrar y guarda `-log10(y[7,:])` al salir.
- Antes de evaluar la ODE se aplica `X = max(X, 1e-9)` a todos los estados y
  `D = min(D, 100)`. Por el clamp en $X_v$, el pH efectivo máximo es 9.
- Los valores `All` (trayectoria completa, 4961 puntos por estado) y `Current` quedan en
  `SIMULATOR_state.json`. `Sample` contiene los valores interpolados en las mallas de muestreo.

## 2. Ecuaciones

Parámetros simbólicos: ver §4. Constantes hardcodeadas: §5.

```
X = max(X, 1e-9)                       D = min(D, 100)
Dev = rev / V                          rev = 30e-6 * 0 = 0   →   dV/dt = 0
act = (1 + tanh((e - 0.9) / 0.1)) / 2

s_prod  = Inductor_conc si t >= Induction_time, si no 0
qs      = qs_max * S/(S+Ks) * K_iprod/(K_iprod+s_prod)
          * exp(-(-log10(H_ph) - PH_opt)^2/200)
          * exp(-(T_mbr - T_opt)^2/90) * Ksi/(Ksi + A)

qox_max = fracc_q_ox_max * qs_max
qox     = qs * (1 / ((qs/qox_max)^n_ox + 1))^(1/n_ox) * D/(D + Ko)
qof     = qs - qox

qac     = qa_max * A/(A + Ka) * Kai/(Kai + S) * D/(D + Ko)
qap     = qof * Ya_p
mu      = qox*Ys_ox + qac*Ya_c + Yxs_of*qof

qp_s    = qp_max * s_prod/(s_prod + Ks_prod)
q_prod  = mu * (qp_s^n_ox / (mu^n_ox + qp_s^n_ox))^(1/n_ox)
mu_net  = mu - q_prod

dXv/dt  = (mu_net*act)*Xv + Dev*Xv
dS/dt   = -qs*Xv + Dev*S
dA/dt   = qap*Xv - qac*Xv + Dev*A
dD/dt   = kla*(DO_star - D) - (qox*Yo_ox + qac*Yo_a)*Xv*H
dP/dt   = (q_prod*act)*Y_ps*Xv + Dev*P
dV/dt   = -rev
de/dt   = (1 - e) / (t_lag + 1e-6)
d[H+]/dt = a_ph * (mu_net*act)*Xv
```

La salida `pH` se obtiene como $-\log_{10}[H^+]$. La respiración y el overflow compiten
mediante el factor `tanh` sobre `qox`; la producción de GFP depende de `q_prod` (saturación
tipo Monod sobre el inductor y competencia con `mu`) y está modulada por `act`.

## 3. Eventos, sensores y ruido

### 3.1 Pulsos de alimentación

54 pulsos en `time_pulse` (desde 5.0833 h, cada 10 min, hasta 13.9167 h). En cada pulso se
aplica instantáneamente, con $\Delta V =$ `Feed_pulse`$\,\times 10^{-6}$ L (µl → L):

```
Xv  ← Xv / (1 + ΔV/V)
S   ← S + ΔV * Glucose_feed / V
A   ← A / (1 + ΔV/V)
P   ← P / (1 + ΔV/V)          (GFP se diluye con el pulso)
e   ← e / (1 + ΔV/V)
```

No se diluyen `DOT`, `[H+]` ni `Volume`; $V$ se mantiene en 0.01 L (`rev=0`).

### 3.2 Control de pH

70 tiempos de control (`linspace(0.05, 14, 70)`). Si el sensor filtrado está por debajo de la
banda del 1%:

```
si pH_ss < 0.99 * pH_setpoint:
    [H+] ← 10^(-pH_setpoint) * (1 + N(0,1)*0.005)
```

Es un **piso con banda**, no un setpoint exacto. El salto se aplica sobre $[H^+]$ (por eso el
0.5% es relativo a $[H^+]$, ≈0.002 unidades de pH) y la decisión usa el sensor **filtrado**.

### 3.3 Sensores filtrados

Entre eventos se integra con `solve_ivp` (BDF, `rtol=1e-4`, `atol=1e-3`) sobre
`np.linspace(t_i, t_{i+1}, 41)`. Los sensores se calculan por recursión en esos 40 subpasos:

```
D_s[k+1]  = D_s[k]*exp(-Δt*k_sensor) + D[k]*(1 - exp(-Δt*k_sensor))
pH_s[k+1] = pH_s[k]*exp(-Δt*k_sensor) + (-log10([H+][k]))*(1 - exp(-Δt*k_sensor))
```

`k_sensor = TH[23]` (≈90 h⁻¹, varía por reactor) → $\tau = 1/k_{sensor}\approx 40$ s.
Es un filtro de primer orden, **no ruido**: produce retraso y suavizado frente al `DOT`/`pH`
reales.

Al final de cada intervalo se aplica **una sola vez** a todos los puntos del intervalo un
ruido multiplicativo gaussiano del **0.5%** (`* (1 + N(0,1)*0.005)`) a `DOT_ss` y `pH_ss`.
El último valor (ya ruidoso) se arrastra como condición inicial del intervalo siguiente.

### 3.4 Muestreo y base de datos

- `sample()` interpola la trayectoria en `time_sample`: 350 puntos para `DOT`/`DOT_ss`,
  140 para `pH`/`pH_ss` y 14–15 para el resto (según columna de muestreo).
- `sample()` **no agrega ruido** a `DOT`, `pH`, `DOT_ss` ni `pH_ss`; a las demás especies les
  aplica `Noise_concentration = 5%`.
- `write()` guarda en `db_simulator.json`: `Xv → OD600` (×2.7027), `DOT_ss → DOT`,
  `pH_ss → pH`. Los reales `DOT`/`pH` quedan solo en el state. `Volume` y `e` no se escriben
  en la DB (sus listas quedan vacías).
- La resolución total es 124 intervalos × 40 + 1 = **4961 puntos** por reactor (125 tiempos
  de malla = 54 pulsos + 70 controles de pH + `t=0`).

## 4. Parámetros

### 4.1 Parámetros de cepa (valores nominales, `../SIMULATOR_strain.json`)

`Parameters_shared` da los 22 valores nominales. Cada reactor usa una realización con
ruido uniforme **±8.25%** por parámetro (`1 + 0.33·(rand-0.5)/2`), generada una sola vez
y guardada en `SIMULATOR_params.json`. Por eso los 22 primeros valores **ya no son
idénticos** entre reactores; la tabla muestra los nominales:

| `TH[i]` | Símbolo | Valor nominal | Uso |
|---|---|---:|---|
| 0 | `qs_max` | 1.53370907 | Tasa máxima de consumo de glucosa |
| 1 | `fracc_q_ox_max` | 1.1531936 | Fracción respiratoria máxima (`qox_max`) |
| 2 | `qa_max` | 0.5134961 | Tasa máxima de consumo de acetato |
| 3 | `Ksi` | 9.55123641 | Inhibición por acetato sobre `qs` (`Ksi/(Ksi+A)`) |
| 4 | `Ys_ox` | 0.30995828 | Rendimiento glucosa→biomasa (respiración) |
| 5 | `Ya_p` | 0.91681355 | Rendimiento glucosa→acetato (overflow) |
| 6 | `Ya_c` | 0.17856193 | Rendimiento acetato→biomasa |
| 7 | `Kai` | 0.74061849 | Inhibición por glucosa de `qac` |
| 8 | `Yo_ox` | 1.90618927 | Rendimiento de O₂ (respiración) |
| 9 | `Yo_a` | 3.03274798 | Rendimiento de O₂ (consumo de acetato) |
| 10 | `Yxs_of` | 0.12855057 | Rendimiento biomasa en overflow |
| 11 | `Y_ps` | 1.0 | Factor de rendimiento/escala de producto (GFP) |
| 12 | `Ks` | 0.09873602 | Constante de saturación de glucosa |
| 13 | `Ka` | 0.47245318 | Constante de saturación de acetato |
| 14 | `a_ph` | 1e-7 | Acidificación por crecimiento |
| 15 | `qp_max` | 0.05 | Tasa específica máxima de producto |
| 16 | `K_iprod` | 1.0 | Inhibición por inductor sobre `qs` |
| 17 | `Ks_prod` | 0.4 | Saturación de inductor para `qp_s` |
| 18 | `PH_opt` | 7.0 | pH óptimo (penalización gaussiana en `qs`) |
| 19 | `T_opt` | 35.0 | Temperatura óptima (penalización gaussiana en `qs`) |
| 20 | `Ko` | 0.1 | Saturación de O₂ |
| 21 | `t_lag` | 0.1 | Constante de tiempo de inducción (`de/dt`) |

### 4.2 Parámetros específicos MBR (por reactor, `SIMULATOR_config['Params']`)

`function_generate_param.py` completa el vector de 24 valores con dos parámetros más;
`Load_design.py`/`Create_design.py` copian el vector desde `SIMULATOR_params.json` como `Params`
por reactor en el config:

| `TH[i]` | Símbolo | Valor nominal | Ruido aplicado | Rol |
|---|---|---:|---:|---|
| 22 | `kla` | 850 h⁻¹ | ±8.25% uniforme | Reaireación en `dDOT` |
| 23 | `k_sensor` | 90 h⁻¹ | ±16.5% uniforme | Constante del filtro de sensores (§3.3) |

### 4.3 Constantes hardcodeadas en `function_simulation.py`

| Constante | Valor | Dónde |
|---|---:|---|
| `n_ox` | 4 | Exponente de conmutación respiración/overflow |
| `DO_star` | 100 | Oxígeno de saturación |
| `H` | 13000 | Factor de consumo de O₂ en `dDOT` |
| `rev` | 0 (`30e-6 * 0`) | Retirada de volumen (`Dev=0`, `dV/dt=0`) |
| `act` | `(1 + tanh((e - 0.9)/0.1))/2` | Activación por estado de inducción |
| Banda de control pH | 0.99 | Umbral relativo del setpoint |
| Ruido sensores / reset pH | 0.5% | Multiplicativo gaussiano |
| Clamp estados / O₂ | 1e-9 / 100 | Estabilidad numérica |
| Puntos por intervalo | 41 | `t_eval` de `solve_ivp` |

## 5. Variables manipuladas

Se leen de `SIMULATOR_config.json` (o del form de la web app) y se pasan a
`function_simulation` en el vector `u0` y en el diccionario `D0`:

| Variable | `u0` / `D0` | Default | Rol |
|---|---|---:|---|
| `Glucose_feed` | `u0[0]` | 200 g/L | Concentración de glucosa en el pulso |
| `Feed_pulse` | `D0['Feed_profile']` | 5 (µl) | Volumen de cada pulso (54 pulsos) |
| `time_pulse` | `D0['time_feed']` | 5.0833…13.9167 h | Tiempos de alimentación |
| `Induction_time` | `u0[3]` | 10 h | Inicio de producción (activa `s_prod`) |
| `Inductor_conc` | `u0[4]` | 1 | Concentración de inductor (`s_prod`) |
| `pH_setpoint` | `u0[5]` | 7.0 | Setpoint del control de pH |
| `T_setpoint` | `u0[6]` | 37.0 °C | Temperatura usada en la penalización de `qs` |
| `time_pH_profile` | `D0['time_pH_profile']` | 0.05…14 h (70 tiempos) | Instantes de control de pH |

`u0[1]` (índice de reactor) y `u0[2]` (número de reactores) se pasan por compatibilidad pero
no se usan en `odeFB`: los parámetros se entregan directamente en `THs`.

Ajustes de ejecución (no del modelo): `acceleration` (54000), `step_minutes` (1),
`experiment_duration` (14 h), `parallel_mp_context` (`fork` en CLI, `forkserver` en la web app).
El paso de tiempo se calcula en tiempo real (no hay `time_execution` en el config generado por
`Load_design.py`/`Create_design.py` actual).
