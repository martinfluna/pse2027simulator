import numpy as np
from scipy.integrate import solve_ivp


def function_simulation(ts0, Xo0, u0, THs, D0={}):
    """
    Simulate the fed-batch bioreactor ODE model over a time interval.

    The simulation handles discrete feed pulses at specified times,
    applying dilution effects and integrating the ODE system between pulses.

    Parameters
    ----------
    ts0 : array_like
        [start_time, end_time] in hours.
    Xo0 : array_like
        Initial state vector [Xv, S, A, DOT, P, V, e, pH, DOT_ss, pH_ss].
    u0 : array_like
        [glucose_feed_concentration, reactor_index, number_of_reactors,
         induction_time, inductor_conc, pH_setpoint, T_setpoint].
    THs : array_like
        Parameter vector (length 24): 22 shared kinetic parameters + kla + k_sensor.
    D0 : dict
        Design dict with 'time_feed', 'Feed_profile', and 'time_pH_profile' keys.

    Returns
    -------
    tt : ndarray
        Time points of the simulation.
    yy : ndarray
        State trajectories (each row is a time point, columns are species).
    """
# %%    
    # TH1 = np.array(THs[str(int(u0[1]))]) correction new
    TH1 = THs
    k_sensor = TH1[23]
    
    ts_start = ts0[0]
    ts_end = ts0[-1]

    time_feed_all = np.array(D0.get('time_feed', []))
    t_u_pulse = np.round(time_feed_all[(time_feed_all >= ts_start) & (time_feed_all <= ts_end)], decimals=6)
    Feed_profile_all = np.array(D0.get('Feed_profile', []))
    uu_pulse = Feed_profile_all[(time_feed_all >= ts_start) & (time_feed_all <= ts_end)]

    # In this simulator the pH-profile times are only integration nodes: there
    # is no pH control action unless D0['pH_control_enabled'] is True.
    time_pH_all = np.array(D0.get('time_pH_profile', []))
    t_u_pH = np.round(time_pH_all[(time_pH_all >= ts_start) & (time_pH_all <= ts_end)], decimals=6)
    pH_control_enabled = D0.get('pH_control_enabled', False)
    
    # time_sample_all = np.array(D0['time_sample'])
    # t_u_sample = np.round(time_sample_all[(time_sample_all >= ts_start) & (time_sample_all <= ts_end)], decimals=6)

    # time_u_concat = t_u_pulse
    time_u_concat = np.array(t_u_pulse.tolist() + t_u_pH.tolist())

    t_u = np.unique(time_u_concat)
    t_u = np.sort(t_u)


    if len(t_u) == 0:
        t_u = np.array([ts_start, ts_end])
        uu = np.array([0, 0])

    else:
        if ts_start < t_u[0]:
            t_u = np.append(ts_start, t_u)
        if ts_end > t_u[-1]:
            t_u = np.append(t_u, ts_end)

    Xo1 = Xo0[0:-2].copy()
    Xo1[7] = 10**(-Xo1[7])
    Xo2 = Xo0[-2:].copy()
    
    tt = np.array(ts_start)
    yy = np.array([Xo1])
    yy = yy.transpose()
    yy2_dot=np.array([Xo2[-2]]).transpose()
    yy2_ph=np.array([Xo2[-1]]).transpose()

    ni = 0

    # Step through each feed interval, apply pulse then integrate
    for i in t_u[:-1]:
        ts1 = np.linspace(t_u[ni], t_u[ni + 1], 40 + 1)
        # V_old = Xo1[3]
        if i in t_u_pulse:
            index_u_pulse = int(np.where(t_u_pulse == t_u[ni])[0][0])
            # Pulse addition: concentrate feed, dilute biomass & ethanol, add glucose
            Xo1[0] = Xo1[0] / (1 + uu_pulse[index_u_pulse] * 1e-6 / Xo1[5])
            Xo1[1] = Xo1[1] + uu_pulse[index_u_pulse] * 1e-6* u0[0] / Xo1[5]
            Xo1[2] = Xo1[2] / (1 + uu_pulse[index_u_pulse] * 1e-6 / Xo1[5])
            Xo1[4] = Xo1[4] / (1 + uu_pulse[index_u_pulse] * 1e-6 / Xo1[5])
            
        if pH_control_enabled and i in t_u_pH:
            if  Xo2[-1]<(u0[5]*0.99):
                Xo1[7] = 10**(-u0[5])* (1 + np.random.normal(0, 1, size=1)*0.005)
        # V_new = Xo1[3]

        # Volume correction: dilute all species
        # Xo1 = Xo1 * V_old / V_new
        # Xo1[3] = V_new

        t, y = intM(ts1, Xo1, u0, TH1)
        Xo1 = y[:, -1].copy()

        tt = np.append(tt, t[1:])
        yy = np.append(yy, y[:, 1:], axis=1)
        ni = ni + 1
        
        y2_dot = np.zeros((1,len(t)))
        y2_ph = np.zeros((1,len(t)))
        delta_t = np.diff(t)
        
        y2_dot[0,0] = Xo2[0]+0
        y2_ph[0,0] = Xo2[1]+0
        for n1,i1 in enumerate(delta_t):
            y2_dot[0,n1+1] = y2_dot[0,n1] *np.exp(-delta_t[n1]*k_sensor) + y[3,n1] * (1-np.exp(-delta_t[n1]*k_sensor))
            y2_ph[0,n1+1] = y2_ph[0,n1]*np.exp(-delta_t[n1]*k_sensor) + (-np.log10(y[7,n1])) * (1-np.exp(-delta_t[n1]*k_sensor))
        y2_dot[0,1:] = y2_dot[0,1:] * (1 + np.random.normal(0, 1, size=len(y2_dot[0,1:])) * 0.005)
        y2_ph[0,1:] = y2_ph[0,1:] * (1 + np.random.normal(0, 1, size=len(y2_ph[0,1:])) * 0.005)
                              
        Xo2 = [y2_dot[0,-1],y2_ph[0,-1]]
        
        yy2_dot = np.append(yy2_dot, y2_dot[:, 1:])
        yy2_ph = np.append(yy2_ph, y2_ph[:, 1:])
        
    yy[7,:] = - np.log10(yy[7,:])
    
    yy = np.vstack([yy,yy2_dot,yy2_ph])
    
    return tt, yy.transpose()

# %%
def odeFB(t, Xo, THo, u):
    """
    Fed-batch ODE right-hand side for the 96-well plate simulator.

    States: Xv (biomass), S (glucose), A (acetate), DOT (dissolved oxygen),
    P (product/GFP proxy), V (volume), e (induction state), H_ph (H+).
    u: [feed_conc, reactor_index, n_reactors, induction_time, inductor_conc,
        pH_setpoint, T_setpoint].
    """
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
    a_ph = TH[14]
    qp_max = TH[15]
    K_iprod = TH[16]
    Ks_prod = TH[17]
    PH_opt = TH[18]
    T_opt = TH[19]
    Ko = TH[20]
    t_lag = TH[21]
    kla = TH[22]
    k_sensor = TH[23]
    n_ox = 4

    DO_star = 100
    H = 13000
    rev = 30 * 1e-6 * 0
    Dev = rev / V

    T_mbr = u[6]

    act = (1 + np.tanh((e - 0.9) / 0.1)) / 2

    if t >= u[3]:
        s_prod = u[4]
    else:
        s_prod = 0

    qs = qs_max * S / (S + Ks) * (K_iprod / (K_iprod + s_prod)) * np.exp(-(-np.log10(H_ph) - PH_opt) ** 2 / 200) * np.exp(-(T_mbr - T_opt) ** 2 / 90) * Ksi / (Ksi + A)
    q_ox_max = fracc_q_ox_max * qs_max

    # 96-well simulator uses the sensor (smoothed) DOT variable for kinetics
    DOT_ss = DOT

    q_ox = qs * (1 / ((qs / q_ox_max) ** n_ox + 1)) ** (1 / n_ox) * DOT_ss / (DOT_ss + Ko)
    q_of = qs - q_ox

    qac = qa_max * A / (A + Ka) * Kai / (Kai + S) * DOT_ss / (DOT_ss + Ko)

    qap = q_of * Ya_p

    mu = q_ox * Ys_ox + qac * Ya_c + Yxs_of * q_of

    qp_s = qp_max * s_prod / (s_prod + Ks_prod)
    q_prod = mu * (qp_s ** n_ox / (mu ** n_ox + qp_s ** n_ox)) ** (1 / n_ox)

    mu_net = mu - q_prod

    dXv = (mu_net * act) * Xv + Dev * Xv
    dS = -qs * Xv + Dev * S
    dA = qap * Xv - qac * Xv + Dev * A
    dDOT = kla * (DO_star - DOT) - (q_ox * Yo_ox + qac * Yo_a) * Xv * H
    dP = q_prod * Y_ps * Xv + Dev * P
    dV = -rev

    de = 1 / (t_lag + 1e-6) * (1 - e)

    dH_ph = a_ph * dXv

    dX = np.array([dXv, dS, dA, dDOT, dP, dV, de, dH_ph])
    return dX

# %%
def intM(ts0, Xo0, u0, TH0):
    """
    Integrate the ODE system over a time interval using the BDF solver.

    Returns time points and state matrix with negative values clamped to zero.
    """
    tspan = np.array([ts0[0], ts0[-1]])
    Xo1 = Xo0.tolist().copy()

    sol = solve_ivp(lambda t, y: odeFB(t, y, TH0, u0), tspan, Xo1,
                    method="BDF", rtol=1e-4, atol=1e-3, t_eval=ts0)
    y_interm = sol.y
    y_interm[y_interm < 0] = 0
    y_return = y_interm.copy()

    return sol.t, y_return