# Modelo — `Simulator_FB`

Simulador fed-batch con **6 reactores de 1 L** y alimentación continua de glucosa. Usa el mismo esqueleto de estados, control de pH, sensores, muestreo y paralelización que `Simulator_MBR`, pero con la cinética compartida actualizada a 22 parámetros y sin eventos discretos de alimentación.

## Cambios respecto del MBR original

- 6 reactores: IDs `19419…19424` (en vez de 24).
- Volumen inicial: `1.0 L` (en vez de `0.01 L`).
- Alimentación: `F = 0.10/9 L/h` de glucosa a `200 g/L`, activa entre `t = 5 h` y `t = 14 h`.
- No hay eventos discretos de feed: el volumen final es `1 + F·(14-5) = 1.10 L` y el feed acumulado es `0.10 L`.
- Se mantienen `Glucose_feed = 200 g/L`, `Induction_time = 10 h`, `pH_setpoint = 7`, `T_setpoint = 37` y `acceleration = 54000`. No hay `time_execution`: el paso de tiempo se calcula en tiempo real, como en `Simulator_MBR`.
- El control de pH se mantiene igual: 70 nodos (`linspace(0.05, 14, 70)`), banda de 1%.
- `t_u` sale solo de los 70 nodos de pH, por lo que `All` tiene `2801` puntos por reactor y especie.

## Estados

Iguales al MBR (10 entradas en `state[reactor]['All']`):

`Xv`, `Glucose`, `Acetate`, `DOT`, `Fluo_GFP`, `Volume`, `e`, `pH`, `DOT_ss`, `pH_ss`.

Los 8 primeros se integran; `DOT_ss` y `pH_ss` son sensores filtrados con `k_sensor`.

## Parámetros

`SIMULATOR_params.json` contiene **24 valores por reactor** (claves `"0"…"5"`), generados por `function_generate_param.py` desde `../SIMULATOR_strain.json`. Los primeros 22 son los parámetros compartidos de la cepa, con ruido uniforme ±8.25% persistido; los dos finales son propios de FB: `kla = 850` (±8.25%) y `k_sensor = 90` (±16.5%). `Load_design.py` (y `Create_design.py`) solo copian esos vectores al config generado, por reactor; para re-sortear se corre el generador.

Orden del vector `TH` (índices 0…23):

| Índice | Parámetro | Índice | Parámetro |
|---|---|---|---|
| 0 | `qs_max` | 12 | `Ks` |
| 1 | `fracc_q_ox_max` | 13 | `Ka` |
| 2 | `qa_max` | 14 | `a_ph` |
| 3 | `Ksi` | 15 | `qp_max` |
| 4 | `Ys_ox` | 16 | `K_iprod` |
| 5 | `Ya_p` | 17 | `Ks_prod` |
| 6 | `Ya_c` | 18 | `PH_opt` |
| 7 | `Kai` | 19 | `T_opt` |
| 8 | `Yo_ox` | 20 | `Ko` |
| 9 | `Yo_a` | 21 | `t_lag` |
| 10 | `Yxs_of` | 22 | `kla` (FB) |
| 11 | `Y_ps` | 23 | `k_sensor` (FB) |

## Alimentación continua y vector de control

El vector de control pasado a `function_simulation()` tiene 10 posiciones:

`u = [Glucose_feed, reactor_index, number_br, Induction_time, Inductor_conc, pH_setpoint, T_setpoint, Feed_rate, Feed_start, Feed_end]`.

En cada paso de integración:

```
F   = Feed_rate si Feed_start <= t <= Feed_end, 0 en caso contrario
Dev = F / V
```

`Dev` es la dilución causada por el aumento de volumen. Se aplica a todas las especies con los signos propios de FB.

## Cinética

Con `T_mbr = u[6]` y `act = (1 + tanh((e - 0.9) / 0.1)) / 2`:

```
s_prod = u[4] si t >= u[3], 0 en caso contrario
qs     = qs_max·S/(S+Ks) · K_iprod/(K_iprod+s_prod)
         · exp(-(-log10([H+]) - PH_opt)²/200)
         · exp(-(T_mbr - T_opt)²/90) · Ksi/(Ksi+A)
q_ox_max = fracc_q_ox_max·qs_max
q_ox   = qs·(1/((qs/q_ox_max)^n_ox + 1))^(1/n_ox) · DOT_ss/(DOT_ss+Ko)
q_of   = qs - q_ox
qac    = qa_max·A/(A+Ka) · Kai/(Kai+S) · DOT_ss/(DOT_ss+Ko)
qap    = q_of·Ya_p
mu     = q_ox·Ys_ox + qac·Ya_c + Yxs_of·q_of
qp_s   = qp_max·s_prod/(s_prod+Ks_prod)
q_prod = mu·(qp_s^n_ox/(mu^n_ox + qp_s^n_ox))^(1/n_ox)
mu_net = mu - q_prod
```

En FB, `q_ox` y `qac` usan `DOT_ss` (el estado filtrado, que en la ODE es el valor actual de `DOT`), no una concentración de oxígeno en stead-state recalculada. Se conserva `n_ox = 4`, `DO_star = 100` y `H = 13000`.

Las ecuaciones de estado son:

```
dXv/dt   = mu_net·act·Xv - Dev·Xv
dS/dt    = -qs·Xv + Dev·(Glucose_feed - S)
dA/dt    = qap·Xv - qac·Xv - Dev·A
dDOT/dt  = kla·(100 - DOT) - (q_ox·Yo_ox + qac·Yo_a)·Xv·H - Dev·DOT
dP/dt    = q_prod·Y_ps·Xv - Dev·P
dV/dt    = F
de/dt    = (1 - e)/(t_lag + 1e-6) - Dev·e
d[H+]/dt = a_ph·mu_net·act·Xv - Dev·[H+]
```

La ecuación de pH usa explícitamente `a_ph·mu_net·act·Xv`, no `a_ph·dXv`: así se evita contar dos veces el efecto de la dilución (`-Dev·[H+]` ya aparece como término separado). El clamp `X >= 1e-9` y `DOT <= 100` se mantiene, y `a_ph` se lee del vector de parámetros (índice 14) en vez de ser una constante del código.

El `pH` se reporta como `-log10([H+])`. Los sensores `DOT_ss` y `pH_ss` se actualizan con el mismo filtro exponencial de primer orden y ruido 0.5% dentro de `function_simulation.py`.

## Medición del feed acumulado

`Cumulated_feed_volume_glucose` se escribe en `db_simulator.json` directamente como

```
F·clip(t - Feed_start, 0, Feed_end - Feed_start)
```

evaluado en `time_samples_analysis`, en vez de acumular pulsos. No hay setpoints de feed en la base de datos; `read()` no hace nada cuando `continuous_feed = True`.

## Salidas y muestreo

- `All`: 2801 puntos por especie y reactor.
- `Sample`: mallas originales (≈15 puntos para especies biológicas, 350 para `DOT`/`DOT_ss`, 140 para `pH`/`pH_ss`), con 5% de ruido salvo en `DOT`, `pH` y sensores.
- DB: `DOT` = `DOT_ss`, `pH` = `pH_ss`.
- `Plot_results.py`: grilla 2×3 original con `xlim(0, 14)` y una línea vertical en `t = 5 h` marcando el inicio de alimentación.
