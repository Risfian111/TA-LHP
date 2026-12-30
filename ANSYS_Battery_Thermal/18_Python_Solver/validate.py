"""Perbandingan simulasi dengan NTC, dengan model lumped dua simpul, dan neraca energi.

Keluaran di 13_Validation: perbandingan_NTC.csv, perbandingan_NTC_<ID>.csv (riwayat),
perbandingan_lumped.csv, neraca_energi.csv. BUKAN ANSYS.
NTC belum dikalibrasi dan suhu ruang tidak direkam, jadi hasilnya disebut
PERBANDINGAN, bukan validasi eksperimental."""
import csv, json, os
import numpy as np
from scipy.linalg import expm
from functools import lru_cache
import pack

R = pack.ROOT; RES = os.path.join(R, "11_Simulation_Results", "Python_FVM"); OUT = os.path.join(R, "13_Validation")
# Kanal yang dipakai. TT01 S05 tertahan 54-56 C; TT01 dan TT04 S06 tidak sah (BTMS/docs/RESEARCH_DATA_INTEGRITY.md).
NTC = {"X05_A": ("Eksperimen/X05_3_Wirewound_Thermal_Input_NTC.csv", [2, 3, 4, 5, 6]),
       "S01_A": ("Eksperimen/S01_2_Wirewound_Thermal_Input_NTC.csv", [2, 3, 5, 6])}
# Koefisien firmware REV4 (BTMS/docs/HARDWARE_CONFIGURATION.md bagian 4).
OFFSET = [1.56, 1.98, 1.86, 0.16, 1.24, 0.68]; HIGH = [25.00, 25.07, 24.89, 23.56, 24.36, 23.72]


def read(path):
    d = np.genfromtxt(path, delimiter=",", names=True); return {n: d[n] for n in d.dtype.names}


def b3950(T, ch):
    """Suhu firmware -> tegangan pembagi -> suhu kurva B3950 (10 k/10 k, 5 V). Nilai resistor belum diperiksa."""
    o, h = OFFSET[ch - 1], HIGH[ch - 1]
    ts = 19.5 + (T - 19.5) * (h - 19.5) / 9.5
    v = 2.66 + (ts - o - 19.9) * (2.23 - 2.66) / (24.6 - 19.9)
    r = 1e4 * v / (5.0 - v)
    return 1 / (1 / 298.15 + np.log(r / 1e4) / 3950) - 273.15


def write(name, head, rows):
    with open(os.path.join(OUT, name), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh); w.writerow(head)
        w.writerows([[v if isinstance(v, (str, int)) else "%.12g" % v for v in r] for r in rows])


def ntc():
    rows = []
    for sid, (f, chs) in NTC.items():
        s = read(os.path.join(RES, sid, "riwayat_waktu.csv")); e = read(os.path.join(R, "05_Thermal_Inputs", f)); t = e["Time_s"]
        hist = [t]; head = ["Time_s"]
        for c in chs:
            sim = np.interp(t, s["Time_s"], s["Tsisi_Cell%d_C" % c]); raw = e["TT%02d_C" % c]
            for label, x in (("firmware", raw), ("kurva B3950", b3950(raw, c))):
                ok = np.isfinite(x) & np.isfinite(t) & (t >= 0) & (t <= s["Time_s"][-1] + 1e-6)
                b = ok & (t <= 30)                   # acuan: rata-rata 30 s pertama
                if not b.any() or not (ok & (t >= t[-1] - 30)).any():
                    raise ValueError("Data NTC tidak mencakup awal/akhir sesi " + sid)
                rise = x - x[b].mean(); srise = sim - sim[b].mean()
                d = (srise - rise)[ok]; last = ok & (t >= t[-1] - 30)
                rows.append([sid, "TT%02d" % c, label, int(ok.sum()), float(x[b].mean()), float(rise[last].mean()), float(srise[last].mean()),
                             float(np.sqrt((d ** 2).mean())), float(abs(d).mean()), float(d.mean()), float(abs(d).max()),
                             float(srise[last].mean() - rise[last].mean()), float(np.sqrt((((sim - x)[ok]) ** 2).mean())),
                             np.abs(sim-x)[ok].mean(), (sim-x)[ok].mean(), np.abs(sim-x)[ok].max()])
                hist.append(rise); head.append("naik_TT%02d_%s_K" % (c, label.replace(" ", "_")))
            hist.append(srise); head.append("naik_simulasi_Cell%d_K" % c)
        write("perbandingan_NTC_%s.csv" % sid, head, np.array(hist).T.tolist())
    write("perbandingan_NTC.csv", ["Skenario", "Kanal", "Konversi_NTC", "Sampel", "Suhu_awal_NTC_C", "Kenaikan_akhir_NTC_K", "Kenaikan_akhir_simulasi_K",
                                   "RMSE_kenaikan_K", "MAE_kenaikan_K", "MBE_kenaikan_K", "Galat_abs_maks_K", "Galat_kenaikan_akhir_K", "RMSE_suhu_mutlak_K",
                                   "MAE_suhu_mutlak_K", "MBE_suhu_mutlak_K", "Galat_abs_maks_suhu_mutlak_K"], rows)
    for r in rows: print(r[0], r[1], r[2], *("%.2f" % v for v in r[4:]))


def lumped():
    """Dua simpul (sel dan evaporator). Konduktansi dihitung tangan dari data material, bukan dicocokkan ke FVM."""
    g, P = pack.defaults(); M = P["materials"]; L = M["LFP_Cell_Effective"]; cu = M["Copper_Evaporator"]; mm = 1e-3
    V = g["cell_x"] * g["cell_y"] * g["cell_z"] * mm ** 3; Cc = 6 * V * L["rho"] * L["cp"]
    X, Y, Z, w = g["outer_x"], g["chamber_y"], g["outer_z"], g["wall"]; cx, cz = g["chamber_x"], g["chamber_z"]
    Vcu = (2 * X * Z * w + 2 * (X + Z - 2 * w) * w * Y + 2 * (cx + cz + 2 * w) * w * Y + 2 * w * ((Z - cz) / 2 - 2 * w) * Y) * mm ** 3
    Ce = Vcu * cu["rho"] * cu["cp"]
    A = g["cell_x"] * g["cell_z"] * mm ** 2; H = g["cell_y"] * mm
    Gf = 6 * A / (1 / P["tcc_cell_floor_W_m2K"] + H / (3 * L["ky"]))
    ka, kt = M["Air_Gap_Chamber"]["k"], M["Air_Gap_Top"]["k"]
    Gz = 6 * 2 * g["cell_x"] * mm * H * ka / ((cz - g["cell_z"]) / 2 * mm)
    dx1 = g["cell_x0"] + cx / 2
    dx6 = cx / 2 - (g["cell_x0"] + 5 * g["pitch"] + g["cell_x"])
    Gx = g["cell_z"] * mm * H * ka * (1 / dx1 + 1 / dx6) / mm
    Gt = 6 * A * kt / ((Y - g["cell_y"]) * mm)
    G = Gf + Gz + Gx + Gt; hA = P["h_external_W_m2K"] * (X * Z + 2 * (X + Z) * (Y + 2 * w)) * mm ** 2
    rows = []; S = {s["id"]: s for s in pack.load_json("07_ANSYS_Mechanical", "scenarios.json")["A"]}
    for sid, s in S.items():
        p = os.path.join(RES, sid, "riwayat_waktu.csv")
        if not os.path.exists(p): continue
        r = read(p); t = r["Time_s"]
        ti, _, Qi = pack.read_input(s["input"])
        # Masukan asli di setiap titik patah CSV. Integrasi eksak per ruas linier.
        # Keadaan [kenaikan sel, kenaikan evaporator, Q(t), dQ/dt].
        times = np.union1d(ti, t)
        q = np.interp(times, ti, Qi.sum(axis=1))
        mat = np.array([[-G/Cc, G/Cc, 1/Cc, 0], [G/Ce, -(G+hA)/Ce, 0, 0],
                        [0, 0, 0, 1], [0, 0, 0, 0]])
        @lru_cache(maxsize=1024)
        def propagate(dt): return expm(mat * dt)[:2]
        vals = np.zeros((2, len(times)))
        vals[:,0] = s["T0"] - s["Tamb"]
        for i, dt in enumerate(np.diff(times)):
            vals[:,i+1] = propagate(dt) @ [*vals[:,i], q[i], (q[i+1] - q[i])/dt]
        y = vals[:,np.searchsorted(times, t)] - (s["T0"] - s["Tamb"])
        fv = r["Tavg_pack_C"] - s["T0"]; fe = r["Tavg_evaporator_C"] - s["T0"]; ad = r["E_bangkit_J"][-1] / Cc
        rows.append([sid, fv[-1], y[0, -1], 100 * (y[0, -1] / fv[-1] - 1), fe[-1], y[1, -1], ad, float(abs(y[0] - fv).max())])
        write("lumped_%s.csv" % sid, ["Time_s", "Naik_sel_FVM_K", "Naik_sel_lumped_K", "Naik_evaporator_FVM_K", "Naik_evaporator_lumped_K"], np.array([t, fv, y[0], fe, y[1]]).T.tolist())
        print(sid, *("%.3f" % v for v in rows[-1][1:]))
    write("perbandingan_lumped.csv", ["Skenario", "Naik_rata_sel_FVM_K", "Naik_rata_sel_lumped_K", "Beda_persen", "Naik_evaporator_FVM_K", "Naik_evaporator_lumped_K",
                                      "Naik_adiabatik_sel_K", "Beda_maks_sel_K"], rows)
    json.dump(dict(C_sel_total_J_K=Cc, C_evaporator_J_K=Ce, G_lantai_W_K=Gf, G_sisi_z_W_K=Gz, G_sisi_x_W_K=Gx, G_atas_W_K=Gt, hA_luar_W_K=hA),
              open(os.path.join(OUT, "parameter_lumped.json"), "w"), indent=1)


def energy():
    rows = []
    for sid in sorted(os.listdir(RES)):
        p = os.path.join(RES, sid, "riwayat_waktu.csv")
        if not os.path.exists(p): continue
        r = read(p); k = ["E_bangkit_J", "E_sel_J", "E_evaporator_J", "E_udara_J", "E_keluar_lingkungan_J", "E_pendingin_J", "E_selisih_J"]
        v = [float(r[n][-1]) for n in k]; rows.append([sid] + v + [100 * abs(v[-1]) / v[0]])
    write("neraca_energi.csv", ["Skenario"] + k + ["Selisih_persen"], rows)
    for r in rows: print(r[0], *("%.4g" % v for v in r[1:]))


if __name__ == "__main__":
    ntc(); lumped(); energy()
