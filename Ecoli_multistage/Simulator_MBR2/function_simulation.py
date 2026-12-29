"""MBR model with dextrine/enzyme states (based on ../function_simulation.py).

11 integrated states: Xv, Glucose, Acetate, DOT, Fluo_GFP, Volume, e, [H+],
Dextrine_S, Dextrine_R, Enzyme. The last two entries of Xo0 are the filtered
DOT/pH sensors, computed by recurrence below.

u0 = [Glucose_feed, reactor_index, number_of_reactors, Induction_time,
      Inductor_conc, pH_setpoint, T_setpoint, Dextrine_feed, Enzyme_feed]
TH (27 values): 22 shared kinetic parameters + kla + k_sensor + k_s + k_r + Krs.
"""

import numpy as np
from scipy.integrate import solve_ivp


def function_simulation(ts0, Xo0, u0, THs, D0={}):
    TH1 = THs
    k_sensor = TH1[23]

    ts_start = ts0[0]
    ts_end = ts0[-1]

    time_feed_all = np.array(D0['time_feed'])
    t_u_pulse = np.round(time_feed_all[(time_feed_all >= ts_start) & (time_feed_all <= ts_end)], decimals=6)
    Feed_profile_all = np.array(D0['Feed_profile'])
    uu_pulse = Feed_profile_all[(time_feed_all >= ts_start) & (time_feed_all <= ts_end)]

    time_dextrine_all = np.array(D0['time_dextrine'])
    t_u_dextrine = np.round(time_dextrine_all[(time_dextrine_all >= ts_start) & (time_dextrine_all <= ts_end)], decimals=6)
    Feed_dextrine_all = np.array(D0['Feed_dextrine'])
    uu_dextrine = Feed_dextrine_all[(time_dextrine_all >= ts_start) & (time_dextrine_all <= ts_end)]

    time_enzyme_all = np.array(D0['time_enzyme'])
    t_u_enzyme = np.round(time_enzyme_all[(time_enzyme_all >= ts_start) & (time_enzyme_all <= ts_end)], decimals=6)
    Feed_enzyme_all = np.array(D0['Feed_enzyme'])
    uu_enzyme = Feed_enzyme_all[(time_enzyme_all >= ts_start) & (time_enzyme_all <= ts_end)]

    time_pH_all = np.array(D0['time_pH_profile'])
    t_u_pH = np.round(time_pH_all[(time_pH_all >= ts_start) & (time_pH_all <= ts_end)], decimals=6)

    time_u_concat = np.array(t_u_pulse.tolist() + t_u_pH.tolist()
                             + t_u_dextrine.tolist() + t_u_enzyme.tolist())
    t_u = np.unique(time_u_concat)
    t_u = np.sort(t_u)

    if len(t_u) == 0:
        t_u = np.array([ts_start, ts_end])

    else:
        if ts_start < t_u[0]:
            t_u = np.append(ts_start, t_u)
        if ts_end > t_u[-1]:
            t_u = np.append(t_u, ts_end)

    Xo1 = Xo0[0:-2].copy()          # 11 integrated states
    Xo1[7] = 10 ** (-Xo1[7])        # pH -> [H+]
    Xo2 = Xo0[-2:].copy()           # filtered sensors: DOT_ss, pH_ss

    tt = np.array(ts_start)
    yy = np.array([Xo1])
    yy = yy.transpose()
    yy2_dot = np.array([Xo2[-2]]).transpose()
    yy2_ph = np.array([Xo2[-1]]).transpose()

    ni = 0

    # Step through each event interval, apply pulses, then integrate.
    for i in t_u[:-1]:
        ts1 = np.linspace(t_u[ni], t_u[ni + 1], 40 + 1)

        if i in t_u_pulse:
            index_u_pulse = int(np.where(t_u_pulse == t_u[ni])[0][0])
            dV = uu_pulse[index_u_pulse] * 1e-6 / Xo1[5]
            Xo1[0] = Xo1[0] / (1 + dV)
            Xo1[1] = Xo1[1] + uu_pulse[index_u_pulse] * 1e-6 * u0[0] / Xo1[5]
            Xo1[2] = Xo1[2] / (1 + dV)
            Xo1[4] = Xo1[4] / (1 + dV)

        if i in t_u_dextrine:
            index_u_dextrine = int(np.where(t_u_dextrine == t_u[ni])[0][0])
            dV = uu_dextrine[index_u_dextrine] * 1e-6 / Xo1[5]
            Xo1[8] = Xo1[8] + dV * u0[7] * 0.46
            Xo1[9] = Xo1[9] + dV * u0[7] * 0.54

        if i in t_u_enzyme:
            index_u_enzyme = int(np.where(t_u_enzyme == t_u[ni])[0][0])
            dV = uu_enzyme[index_u_enzyme] * 1e-6 / Xo1[5]
            Xo1[10] = Xo1[10] + dV * u0[8] * 0.7

        if i in t_u_pH:
            if Xo2[-1] < (u0[5] * 0.99):
                Xo1[7] = 10 ** (-u0[5]) * (1 + np.random.normal(0, 1, size=1) * 0.005)

        t, y = intM(ts1, Xo1, u0, TH1)
        Xo1 = y[:, -1].copy()

        tt = np.append(tt, t[1:])
        yy = np.append(yy, y[:, 1:], axis=1)
        ni = ni + 1

        y2_dot = np.zeros((1, len(t)))
        y2_ph = np.zeros((1, len(t)))
        delta_t = np.diff(t)

        y2_dot[0, 0] = Xo2[0] + 0
        y2_ph[0, 0] = Xo2[1] + 0
        for n1, i1 in enumerate(delta_t):
            y2_dot[0, n1 + 1] = (y2_dot[0, n1] * np.exp(-i1 * k_sensor)
                                 + y[3, n1] * (1 - np.exp(-i1 * k_sensor)))
            y2_ph[0, n1 + 1] = (y2_ph[0, n1] * np.exp(-i1 * k_sensor)
                                + (-np.log10(y[7, n1])) * (1 - np.exp(-i1 * k_sensor)))
        # One multiplicative draw per point, applied once per interval.
        y2_dot[0, 1:] = y2_dot[0, 1:] * (1 + np.random.normal(0, 1, size=len(y2_dot[0, 1:])) * 0.005)
        y2_ph[0, 1:] = y2_ph[0, 1:] * (1 + np.random.normal(0, 1, size=len(y2_ph[0, 1:])) * 0.005)

        Xo2 = [y2_dot[0, -1], y2_ph[0, -1]]

        yy2_dot = np.append(yy2_dot, y2_dot[:, 1:])
        yy2_ph = np.append(yy2_ph, y2_ph[:, 1:])

    yy[7, :] = -np.log10(yy[7, :])

    yy = np.vstack([yy, yy2_dot, yy2_ph])

    return tt, yy.transpose()


# %%
def odeFB(t, Xo, THo, u):
    """Right-hand side of the 11-state MBR + dextrine/enzyme model."""
    X = Xo.copy()
    TH = THo.copy()
    X = np.maximum(X, 1e-9)

    Xv = X[0]
    S = X[1]
    A = X[2]
    DOT = X[3]
    P = X[4]
    V = X[5]
    e = X[6]
    H_ph = X[7]
    Gs = X[8]
    Gr = X[9]
    E = X[10]

    DOT = np.minimum(DOT, 100)

    qs_max = TH[0]
    fracc_q_ox_max = TH[1]
    qa_max = TH[2]
    Ksi = TH[3]
    Ys_ox = TH[4]
    Ya_p = TH[5]
    Ya_c = TH[6]
    Kai = TH[7]
    Yo_ox = TH[8]
    Yo_a = TH[9]
    Yxs_of = TH[10]
    Y_ps = TH[11]

    Ks = TH[12]
    Ka = TH[13]
    n_ox = 4

    a_ph = TH[14]
    qp_max = TH[15]
    K_iprod = TH[16]
    Ks_prod = TH[17]
    PH_opt = TH[18]
    T_opt = TH[19]
    Ko = TH[20]
    t_lag = TH[21]

    kla = TH[22]
    # k_sensor = TH[23]  # used by the sensor filter in function_simulation()
    k_s = TH[24]
    k_r = TH[25]
    Krs = TH[26]

    DO_star = 100
    H = 13000
    rev = 30 * 1e-6 * 0
    Y_g = 1.11

    T_mbr = u[6]
    Dev = rev / V

    act = (1 + np.tanh((e - 0.9) / 0.1)) / 2

    s_prod = u[4] if t >= u[3] else 0

    qs = (qs_max * S / (S + Ks) * (K_iprod / (K_iprod + s_prod))
          * np.exp(-(-np.log10(H_ph) - PH_opt) ** 2 / 200)
          * np.exp(-(T_mbr - T_opt) ** 2 / 90)
          * Ksi / (Ksi + A))
    q_ox_max = fracc_q_ox_max * qs_max

    q_ox = qs * (1 / ((qs / q_ox_max) ** n_ox + 1)) ** (1 / n_ox) * DOT / (DOT + Ko)
    q_of = qs - q_ox

    qac = qa_max * A / (A + Ka) * Kai / (Kai + S) * DOT / (DOT + Ko)
    qap = q_of * Ya_p
    mu = q_ox * Ys_ox + qac * Ya_c + Yxs_of * q_of

    qp_s = qp_max * s_prod / (s_prod + Ks_prod)
    q_prod = mu * (qp_s ** n_ox / (mu ** n_ox + qp_s ** n_ox)) ** (1 / n_ox)
    mu_net = mu - q_prod

    r_s = k_s * E * Gs / (Gs + Gr + Krs)
    r_r = k_r * E * Gr / (Gs + Gr + Krs)

    dXv = (mu_net * act) * Xv + Dev * Xv
    dS = -qs * Xv + Y_g * (r_s + r_r) + Dev * S
    dA = qap * Xv - qac * Xv + Dev * A
    dDOT = kla * (DO_star - DOT) - (q_ox * Yo_ox + qac * Yo_a) * Xv * H
    dP = q_prod * Y_ps * Xv + Dev * P
    dV = -rev
    de = 1 / (t_lag + 1e-6) * (1 - e)
    dH_ph = a_ph * dXv
    dGs = -r_s + Dev * Gs
    dGr = -r_r + Dev * Gr
    dE = Dev * E

    dX = np.array([dXv, dS, dA, dDOT, dP, dV, de, dH_ph, dGs, dGr, dE])
    return dX


# %%
def intM(ts0, Xo0, u0, TH0):
    """Integrate one interval with BDF; negative values are clamped to zero."""
    tspan = np.array([ts0[0], ts0[-1]])
    Xo1 = Xo0.tolist().copy()

    sol = solve_ivp(lambda t, y: odeFB(t, y, TH0, u0), tspan, Xo1,
                    method="BDF", rtol=1e-4, atol=1e-3, t_eval=ts0)
    y_interm = sol.y
    y_interm[y_interm < 0] = 0
    y_return = y_interm.copy()

    return sol.t, y_return
