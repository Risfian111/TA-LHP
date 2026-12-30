"""Membaca rekap.csv dari post_summary.inp dan menghitung neraca energi."""
import numpy as np

RHO_CP = {"cell": 2183.0 * 1106.0, "cu": 8933.0 * 385.0}
V_CELL = 208780e-9
V_CU = (589840 + 193920 + 2 * 143792) * 1e-9
COLS = (["Time_s"] + [f"Tavg_Cell{i}_C" for i in range(1, 7)] + [f"Tmax_Cell{i}_C" for i in range(1, 7)]
        + [f"Tmin_Cell{i}_C" for i in range(1, 7)] + [f"Tpusat_Cell{i}_C" for i in range(1, 7)]
        + [f"Tsisi_Cell{i}_C" for i in range(1, 7)] + ["Tavg_Evaporator_C", "Tmax_Evaporator_C", "Tmax_model_C",
        "Tmin_model_C", "Tavg_permukaan_luar_C", "Luas_luar_m2", "Fluks_maks_sel_Wm2", "Q_sel_ke_lantai_W", "cadangan"])


def read_rekap(path):
    raw = np.loadtxt(path, delimiter=",", skiprows=1)
    n = len(raw) // 4          # empat blok berisi 10 kolom, urut K = 0..3
    a = np.hstack([raw[i * n:(i + 1) * n, 1:] for i in range(4)])
    return {c: a[:, j] for j, c in enumerate(COLS)}


def read_input(path):
    d = np.genfromtxt(path, delimiter=",", names=True)
    return d["Time_s"], d["Current_A"], d["Q_Pack_W"]


def energy(df, q_csv, h_ext, t_amb, t0, rc_cell=RHO_CP["cell"], scale=1.0):
    """Neraca energi (J): dibangkitkan = tersimpan di sel + evaporator + keluar."""
    tq, _, qp = read_input(q_csv)
    t = np.r_[0.0, df["Time_s"]]
    cum = np.r_[0, np.cumsum(np.diff(tq) * 0.5 * (qp[1:] + qp[:-1]))]
    egen = np.interp(t, tq, cum) * scale
    cells = np.array([df[f"Tavg_Cell{i}_C"] for i in range(1, 7)])
    ecell = np.r_[0, rc_cell * V_CELL * (cells - t0).sum(axis=0)]
    ecu = np.r_[0, RHO_CP["cu"] * V_CU * (df["Tavg_Evaporator_C"] - t0)]
    qout = np.r_[h_ext * df["Luas_luar_m2"][0] * (t0 - t_amb),
                 h_ext * df["Luas_luar_m2"] * (df["Tavg_permukaan_luar_C"] - t_amb)]
    eout = np.r_[0, np.cumsum(np.diff(t) * 0.5 * (qout[1:] + qout[:-1]))]
    return {"Time_s": t, "E_bangkit_J": egen, "E_sel_J": ecell, "E_evaporator_J": ecu,
            "E_keluar_J": eout, "Selisih_J": egen - ecell - ecu - eout}
