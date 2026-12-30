"""Uji silang FVM terhadap FEM independen pada beberapa ukuran grid.
Kontak udara-lantai dimatikan (1e-6 W/m2K) agar kedua diskretisasi menyelesaikan
masalah yang sama; lihat 13_Validation/LAPORAN_VERIFIKASI_NUMERIK.md.
Pakai: python cross_check.py S01_A 12,8,6
       python cross_check.py S01_A 12,8 baseline
Opsi baseline mempertahankan nilai kontak baku dan menulis CSV terpisah."""
import csv, os, sys
import numpy as np
import fem_check, pack

CASE = {"S01_A": ("Eksperimen/S01_2_Wirewound_Thermal_Input.csv", "A"), "T03_A": ("Teoritis/TEORI_S03_6_Wirewound_Thermal_Input.csv", "A"),
        "T03_B": ("Teoritis/TEORI_S03_6_Wirewound_Thermal_Input.csv", "B")}


def main(case, sizes, T0=20.71, dt=10.0, folder=None, baseline=False):
    f, group = CASE[case]; ov = {} if baseline else {"tcc_air_floor_W_m2K": 1e-6}
    g, P = pack.defaults(); P.update(ov); t, I, Q = pack.read_input(f); rows = []
    for h in sizes:
        F, i = fem_check.run(f, T0, h, dt, group, ov)
        m = pack.build(g, P, h, group); col, R, info, _ = pack.solve(m, t, I, Q, T0, dt); c = {n: k for k, n in enumerate(col)}
        A = R[:, [c["Tavg_Cell%d_C" % k] for k in range(1, 7)]]; M = R[:, [c["Tmaks_Cell%d_C" % k] for k in range(1, 7)]]
        rise = F[-1, 1:7].mean() - T0
        r = [case, h, i["simpul"], info["volume_aktif"], F[-1, 1:7].mean() - T0, A[-1].mean() - T0, abs(F[:, 1:7] - A).max(), 100 * abs(F[:, 1:7] - A).max() / rise,
             F[:, 7:13].max() - T0, M.max() - T0, F[-1, 13] - T0, R[-1, c["Tavg_evaporator_C"]] - T0]
        rows.append(r); print(" | ".join(str(v) if isinstance(v, (str, int)) else "%.4f" % v for v in r), flush=True)
    p = folder or os.path.join(pack.ROOT, "13_Validation"); os.makedirs(p, exist_ok=True)
    suffix = "_baseline" if baseline else ""
    with open(os.path.join(p, "uji_silang_FEM_%s%s.csv" % (case,suffix)), "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["Kasus", "Ukuran_mm", "Simpul_FEM", "Volume_FVM", "Kenaikan_rata_FEM_K", "Kenaikan_rata_FVM_K", "Beda_Tavg_sel_maks_K", "Beda_persen_kenaikan",
                                        "Kenaikan_maks_FEM_K", "Kenaikan_maks_FVM_K", "Kenaikan_evaporator_FEM_K", "Kenaikan_evaporator_FVM_K"]); w.writerows(rows)
    return rows


if __name__ == "__main__":
    if len(sys.argv) > 3 and sys.argv[3:] != ["baseline"]: sys.exit("Pilihan yang tersedia hanya baseline")
    main(sys.argv[1], [float(v) for v in sys.argv[2].split(",")], baseline=len(sys.argv) > 3)
