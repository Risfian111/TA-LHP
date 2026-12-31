"""Perbandingan lintas solver: ANSYS, FEM Python, dan FVM Python. Ini verifikasi numerik, bukan validasi terhadap eksperimen.

  python verification/COMPARE_ANSYS_FEM_FVM.py      -> verification/metrik_lintas_solver.csv, verification/independensi_solver.csv
Run ANSYS V2 yang ditaruh di results/S01_A/ANSYS/<nama>/rekap.csv ikut dibandingkan secara otomatis."""
import csv, glob, json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); V2 = os.path.dirname(HERE); BASE = os.path.dirname(V2); sys.path.insert(0, os.path.join(V2, "config")); T0 = 20.71
C = json.load(open(os.path.join(V2, "config", "thermal_v2.json"), encoding="utf-8"))["v1"]; R = lambda *p: os.path.join(V2, "results", "S01_A", *p, "riwayat_waktu.csv"); TOL = 0.02


def riwayat(p):
    """-> t, maks sel, rata-rata sel, rata-rata evaporator (kenaikan, K)."""
    r = list(csv.reader(open(p, encoding="utf-8-sig"))); a = dict(zip(r[0], np.array([x for x in r[1:] if x], float).T)); c = lambda k: np.array([a[k % i] for i in range(1, 7)])
    return a["Time_s"], c("Tmaks_Cell%d_C").max(0) - T0, c("Tavg_Cell%d_C").mean(0) - T0, a["Tavg_evaporator_C"] - T0


def rekap(p):
    d = np.array([[float(v) for v in x[:8]] for x in csv.reader(open(p)) if len(x) >= 8 and "Time" not in x[0]]).reshape(-1, 7, 8); return d[:, 0, 0], d[:, :6, 3].max(1) - T0, d[:, :6, 2].mean(1) - T0, d[:, 6, 2] - T0


def metrik(a, b, t):
    e = a - b; ia, ib = int(a.argmax()), int(b.argmax()); return [np.sqrt((e ** 2).mean()), abs(e).mean(), e.mean(), abs(e).max(), t[abs(e).argmax()], a[ia] - b[ib], t[ia] - t[ib], e[-1]]


def banding(nama, uji, acu, H, status_info=""):
    """uji dibaca pada waktu acuan. H: daftar baris keluaran."""
    t = acu[0]
    for k, n in ((1, "Maksimum sel"), (2, "Rata-rata sel"), (3, "Rata-rata evaporator")):
        m = metrik(np.interp(t, uji[0], uji[k]), acu[k], t); H.append([nama, n, len(t), *["%.5f" % v for v in m[:4]], "%.1f" % m[4], "%.5f" % m[5], "%.1f" % m[6], "%.5f" % m[7], "%.2f" % (100 * m[0] / acu[k].max()), "PASS" if m[3] <= TOL else "FAIL", status_info])


def semua():
    H = []; v1 = rekap(os.path.join(BASE, "V1_Archived", "Original_Results", "rekap.csv")); kirim = "Mesh dan kode terpisah"
    banding("FEM Python V1 terhadap ANSYS V1", riwayat(os.path.join(BASE, "11_Simulation_Results", "Python_FEM_mesh_ANSYS", "S01_A_udara_lantai_250.csv")), v1, H, "FEM memakai mesh ANSYS: tidak independen terhadap galat mesh"); banding("FVM Python V1 terhadap ANSYS V1", riwayat(os.path.join(BASE, "11_Simulation_Results", "Python_FVM", "S01_A", "riwayat_waktu.csv")), v1, H, kirim)
    for n, p in (("FVM V2 pada model V1 terhadap ANSYS V1", R("FVM", "tahap0_setara_V1")), ("FEM V2 pada model V1 terhadap ANSYS V1", R("FEM", "setara_V1"))):
        if os.path.exists(p): banding(n, riwayat(p), v1, H, kirim)
    fe, fv = riwayat(R("FEM", "M04")), riwayat(R("FVM", "M05")); banding("FEM V2 M04 terhadap FVM V2 M05", fe, fv, H, "Berbagi config/model_v2.py; mesh, diskretisasi, dan penyelesai terpisah")
    A = sorted(glob.glob(os.path.join(V2, "results", "S01_A", "ANSYS", "S01_A_V2*", "rekap.csv")))
    for p in A: a = rekap(p); n = os.path.basename(os.path.dirname(p)); banding("FEM V2 M04 terhadap ANSYS V2 " + n, fe, a, H, kirim); banding("FVM V2 M05 terhadap ANSYS V2 " + n, fv, a, H, kirim)
    if not A: H.append(["ANSYS V2", "Semua besaran", 0] + [""] * 9 + ["NOT_RUN", "Menunggu run di komputer berlisensi"])
    return H


if __name__ == "__main__":
    H = semua()
    with open(os.path.join(HERE, "metrik_lintas_solver.csv"), "w", newline="", encoding="utf-8-sig") as f: w = csv.writer(f); w.writerow(["Perbandingan", "Besaran", "Jumlah_waktu", "RMSE_K", "MAE_K", "MBE_K", "Galat_maks_abs_K", "Waktu_galat_maks_s", "Beda_puncak_K", "Beda_waktu_puncak_s", "Galat_akhir_K", "RMSE_persen_kenaikan", "Status_batas_0.02_K", "Catatan"]); w.writerows(H)
    D = [["Geometri", "CAD yang disederhanakan (22 benda)", "Mesh ANSYS V1", "Grid sendiri dari ukuran yang sama", "Mesh heksahedral sendiri", "Grid sendiri"], ["Mesh", "MultiZone 6 mm, 97.186 simpul", "Sama dengan ANSYS", "Terpisah", "Terpisah, 1.010.880 elemen", "Terpisah, 2.070.600 volume"], ["Diskretisasi", "Elemen hingga, SOLID278", "Elemen hingga, matriks sendiri", "Volume hingga", "Elemen hingga, matriks sendiri", "Volume hingga"], ["Penyelesai linear", "ANSYS", "SciPy", "SciPy", "PCG multigrid agregasi", "PCG multigrid geometris"], ["Waktu", "Euler implisit, panas dibaca di akhir langkah", "Meniru ANSYS", "Euler implisit", "Euler implisit, panas dirata-rata per langkah", "Euler implisit, panas dirata-rata per langkah"], ["Material, kontak, beban, syarat batas", "Definisi V1", "Sama", "Sama", "config/model_v2.py", "config/model_v2.py"], ["Galat yang bisa terungkap", "-", "Perakitan matriks, waktu, kontak. Galat mesh TIDAK terungkap", "Mesh, diskretisasi, waktu", "Mesh, diskretisasi, waktu", "Mesh, diskretisasi, waktu"], ["Galat yang tidak terungkap", "-", "Asumsi material, R sel, kontak, geometri", "Sama", "Sama", "Sama"]]
    with open(os.path.join(HERE, "independensi_solver.csv"), "w", newline="", encoding="utf-8-sig") as f: w = csv.writer(f); w.writerow(["Aspek", "ANSYS V1", "FEM Python V1", "FVM Python V1", "FEM Python V2", "FVM Python V2"]); w.writerows(D)
    for h in H: print("%-46s %-21s RMSE %s MAE %s MBE %s maks %s puncak %s (%s s) %s" % (h[0], h[1], h[3], h[4], h[5], h[6], h[8], h[9], h[12]))
    sys.exit(any(h[12] == "FAIL" for h in H))
