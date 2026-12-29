# Simulador de placa de 96 pocillos

Versión **batch** del simulador MBR: 96 pocillos (`19419…19514`), **sin alimentación**,
**sin control de pH** y con **una sola medición al final** de las 14 h.
Usa el modelo cinético actualizado (22 parámetros compartidos + 2 de placa = 24 por pocillo,
`T_setpoint` en `u0[6]`). Los DOT/pH medidos son los sensores filtrados (`DOT_ss`/`pH_ss`).
El modelo completo está en [MODELO.md](MODELO.md).

## Uso

Desde esta carpeta (nota: usar `PYTHONNOUSERSITE=1` si el entorno de usuario trae numpy incompatible con scipy del sistema):

```bash
PYTHONNOUSERSITE=1 python3 function_generate_param.py  # (opcional) re-sortea SIMULATOR_params.json
PYTHONNOUSERSITE=1 python3 Load_design.py              # genera SIMULATOR_config.json desde Design_strategy.json + SIMULATOR_params.json
PYTHONNOUSERSITE=1 DISPLAY= MPLBACKEND=Agg python3 Run_one_shot2.py  # inicializa, corre 14 h y actualiza JSON
PYTHONNOUSERSITE=1 python3 Plot_results.py             # solo graficos (19419 19420 para elegir pocillos)
```

`Design_strategy.json` sigue el esquema `[Nombre_experimento][Tipo_reactor][reactor_id][variable/perfil]`
(`Exp1.96well`), con `pH_profile` dentro de `Pulse_profile` y `Params` por reactor en el config
generado (mismo formato que `Simulator_MBR`). `Create_design.py` y `Run_one_shot.py` quedan como
versión anterior (diseño embebido).

Con `acceleration = 54000`, `Run_one_shot2.py` cubre todo el experimento en un paso. `Run_loop.py`
queda para accelerations distintas.

## Cambios clave (diseño 96-well)

- 96 IDs numéricos (`19419…19514`) en vez de 24 IDs de MBR.
- `time_pulse`/`Feed_pulse` vacíos y sin `Cumulated_feed_volume_glucose` en la DB.
- `pH_control_enabled = False`: los tiempos de `pH_profile` solo son nodos de integración.
- `time_sample` = `[14.0]` para especies biológicas (1 muestra final); `DOT`/`DOT_ss` y `pH`/`pH_ss` conservan mallas de 350 y 140 puntos.
- `All` conserva 2801 puntos por especie y pocillo.
- Parámetros por pocillo en `SIMULATOR_params.json`: 96 vectores de **24 valores** (22 compartidos + `kla` + `k_sensor`), claves `"0"…"95"`, generados desde `../SIMULATOR_strain.json` con ruido ±8.25% en cinéticos/kla y ±16.5% en `k_sensor`.
- `u0` incluye `T_setpoint` (índice 6, por defecto 37 °C) usado en la cinética.
- `Plot_results.py` muestra las 5 curvas de tiempo y, en el último panel, **`Fluo_GFP` final vs índice de pocillo**.

## Archivos generados

- `Design_strategy.json`: diseño por experimento/reactor/tipo (`Exp1.96well`).
- `SIMULATOR_config.json`: diseño de los 96 pocillos y flags (`Params` por reactor, `pH_profile` en `Pulse_profile`).
- `SIMULATOR_state.json`: trayectorias `All`, muestra final `Sample` y estado actual.
- `SIMULATOR_design.json`: perfiles (feed vacío) y mallas.
- `db_simulator.json`: una medición por clave en `50400 s`, sin setpoints de feed.
