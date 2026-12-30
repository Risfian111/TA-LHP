"""Dampak hantaran tepi pada model pack 3D. BUKAN ANSYS.

1. Koreksi tepi dari edge_study.py ditambahkan pada beberapa grid. Bila koreksinya benar,
   hasil tiap grid harus bertemu pada nilai yang sama.
2. Hantaran tepi setara FEM kasar disuntikkan ke FVM. Bila tepi adalah penyebab selisih
   kedua solver, FVM harus meniru hasil FEM 3D pada uji_silang_FEM_S01_A_baseline.csv.

Pakai: python edge_3d.py S01_A 12,8 [fem]
"""
import os, sys
import numpy as np
from scipy.optimize import brentq
import edge_study as E, pack, studies


def add_edge(m, gx, gz):
    """Tambahkan hantaran gx, gz (W/mK) dari volume tepi dasar sel ke lantai."""
    G = m.G[1]; dx, dz = m.d[0], m.d[2]
    for X, Y, Z in m.box:
        j = Y.start + 1; k = np.arange(Z.start, Z.stop); i = np.arange(X.start, X.stop)
        for e in (X.start, X.stop - 1): G[e + 1, j, k + 1] += gx * dz[k]
        for e in (Z.start, Z.stop - 1): G[i + 1, j, e + 1] += gz * dx[i]


def femlike(h):
    return [brentq(lambda g: E.fvm(e, *E.mesh(e, h=h), g) - E.fem(e, *E.mesh(e, h=h)), -1, 500, xtol=1e-8) for e in "xz"]


def main(case, sizes, fem):
    s = studies.cases()[case]; t, I, Q = pack.read_input(s["input"]); C = E.corrections(sizes); rows = []
    for h in sizes:
        var = [("tanpa koreksi", 0.0, 0.0), ("koreksi tepi", C[h]["x"], C[h]["z"])] + ([("setara FEM", *femlike(h))] if fem else [])
        for name, gx, gz in var:
            m = studies.setup(s, h=h); add_edge(m, gx, gz); col, A, info, _ = pack.solve(m, t, I, Q, s["T0"], 10.0 if h > 6 else 5.0)
            rows.append([case, h, name, gx, gz, info["kenaikan_maks_K"], info["kenaikan_rata_akhir_K"], info["Tavg_evaporator_akhir_C"] - s["T0"], info["selisih_energi_relatif"], info["waktu_hitung_s"]])
            print("%s %4.1f mm %-14s puncak %.5f  rata-rata %.5f  evaporator %.5f  energi %.1e  %.0f s" % tuple(rows[-1][:3] + rows[-1][5:]), flush=True)
    p = os.path.join(pack.ROOT, "13_Validation", "tepi_3D_%s.csv" % case); old = []
    if os.path.exists(p):
        import csv; old = [r for r in list(csv.reader(open(p, encoding="utf-8")))[1:] if float(r[1]) not in sizes]
    studies.table(p, ["Skenario", "Ukuran_mm", "Varian", "Hantaran_tepi_x_WmK", "Hantaran_tepi_z_WmK", "Kenaikan_maks_K", "Kenaikan_rata_akhir_K", "Kenaikan_evaporator_K", "Selisih_energi_relatif", "Waktu_hitung_s"], old + rows)


if __name__ == "__main__": main(sys.argv[1], [float(v) for v in sys.argv[2].split(",")], len(sys.argv) > 3)
