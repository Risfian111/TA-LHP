"""Periksa rekap.csv dari ANSYS terhadap FEM Python pada mesh yang sama dan FVM Python.

  python bandingkan_ansys.py <rekap.csv> [folder_keluaran]     tabel, CSV, dan grafik
  python bandingkan_ansys.py acuan                             grafik G22: FEM pada mesh ANSYS terhadap FVM, tanpa ANSYS

Keluar 0 bila LULUS. Batas: kenaikan suhu maksimum, rata-rata sel, dan evaporator harus dalam 2% dari acuan FEM.
Membaca dua format: rekap baru (Time_s,Body,...) dan rekap study2 (4 blok kolom)."""
import csv, os, sys
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); T0 = 20.71; BATAS = 2.0
RES = os.path.join(ROOT, "11_Simulation_Results")
FEM = os.path.join(RES, "Python_FEM_mesh_ANSYS", "S01_A_udara_lantai_250.csv"); FVM = os.path.join(RES, "Python_FVM", "S01_A", "riwayat_waktu.csv")


def baca(path):
    """-> waktu, rata-rata sel (n,6), maksimum sel (n,6), rata-rata evaporator (n)."""
    r = [x for x in csv.reader(open(path)) if x and any(v.strip() for v in x)]
    if [v.strip() for v in r[0][:2]] == ["Time_s", "Body"]:
        a = np.array([[float(v) for v in x[:8]] for x in r[1:]]); n = len(a) // 7
        if len(a) != 7 * n or not (a[:, 1].reshape(n, 7) == np.arange(1, 8)).all(): raise SystemExit("rekap.csv tidak lengkap: tiap waktu harus berisi 7 bagian")
        a = a.reshape(n, 7, 8); t, av, hi, ev = a[:, 0, 0], a[:, :6, 2], a[:, :6, 3], a[:, 6, 2]
    else:
        a = [[float(v) for v in x if v.strip()] for x in r[1:]]; n = len(a) // 4
        if len(a) != 4 * n or any(len(x) != 11 or x[0] != i // n for i, x in enumerate(a)): raise SystemExit("Format rekap.csv tidak dikenal")
        a = np.hstack([np.array(a[k * n:(k + 1) * n])[:, 1:] for k in range(4)]); t, av, hi, ev = a[:, 0], a[:, 1:7], a[:, 7:13], a[:, 31]
    if (np.diff(t) <= 0).any(): raise SystemExit("Waktu pada rekap.csv tidak naik")
    return t, av - T0, hi - T0, ev - T0


def acuan(path, t):
    d = np.genfromtxt(path, delimiter=",", names=True); f = lambda c: np.interp(t, d["Time_s"], d[c]) - T0
    return np.array([f("Tavg_Cell%d_C" % i) for i in range(1, 7)]).T, np.array([f("Tmaks_Cell%d_C" % i) for i in range(1, 7)]).T, f("Tavg_evaporator_C")


def gambar(path, ansys=None):
    """Tiga besaran (warna) x metode (gaya garis). ansys = (t, maksimum, rata-rata, evaporator) bila tersedia."""
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    plt.rcParams.update({"font.family": "Arial", "font.size": 9, "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#c9c9c9", "axes.labelcolor": "#666666", "xtick.color": "#666666", "ytick.color": "#666666"})
    f, ax = plt.subplots(figsize=(6.9, 3.9)); t = np.linspace(0, 1242.782, 500); a, b = acuan(FEM, t), acuan(FVM, t); kom = lambda v, _=None: ("%.1f" % v).replace(".", ",")
    for c, nama, x, y, k in (("#257de0", "Maksimum sel", a[1].max(1), b[1].max(1), 1), ("#f47230", "Rata-rata sel", a[0].mean(1), b[0].mean(1), 2), ("#00b894", "Rata-rata evaporator", a[2], b[2], 3)):
        ax.plot(t, x, color=c, lw=2, solid_capstyle="round"); ax.plot(t, y, color=c, lw=1.4, ls=(0, (4, 2.5)))
        if ansys: ax.plot(ansys[0], ansys[k], "o", ms=5, color=c, mec="white", mew=.8, zorder=4)
        ax.annotate("%s\n%s K" % (nama, ("%.2f" % x[-1]).replace(".", ",")), (t[-1], x[-1]), xytext=(7, 0), textcoords="offset points", va="center", fontsize=8, color="#191919")
    ink = "#666666"; h = [Line2D([], [], color=ink, lw=2), Line2D([], [], color=ink, lw=1.4, ls=(0, (4, 2.5)))]; l = ["FEM Python pada mesh ANSYS", "FVM Python"]
    if ansys: h.insert(0, Line2D([], [], color=ink, marker="o", ls="", ms=5)); l.insert(0, "ANSYS Mechanical")
    ax.legend(h, l, frameon=False, loc="upper left", fontsize=8, labelcolor=ink); ax.grid(color="#e7e7e7", lw=.7); ax.set_axisbelow(True); ax.tick_params(length=0)
    ax.set(xlim=(0, 1243), ylim=(0, .8), xlabel="Waktu (s)", ylabel="Kenaikan suhu (K)"); ax.set_xticks(range(0, 1201, 200), ["{:,}".format(v).replace(",", ".") for v in range(0, 1201, 200)]); ax.yaxis.set_major_formatter(kom)
    f.tight_layout(); f.savefig(path, dpi=300, facecolor="white"); plt.close(f)


if __name__ == "__main__":
    if len(sys.argv) < 2: sys.exit(__doc__)
    if sys.argv[1] == "acuan":
        p = os.path.join(ROOT, "14_Figures", "G22_FEM_mesh_ANSYS_terhadap_FVM_S01_A.png"); gambar(p); print(p); sys.exit(0)
    t, av, hi, ev = baca(sys.argv[1]); a, b = acuan(FEM, t), acuan(FVM, t)
    if t[-1] < 1242: sys.exit("BELUM SELESAI: hasil baru sampai %.1f s dari 1242,8 s" % t[-1])
    S = [("Kenaikan suhu maksimum sel (K)", hi.max(), a[1].max(), b[1].max()), ("Kenaikan rata-rata sel, akhir (K)", av[-1].mean(), a[0][-1].mean(), b[0][-1].mean()), ("Kenaikan rata-rata evaporator, akhir (K)", ev[-1], a[2][-1], b[2][-1])]
    print("%-42s %8s %11s %7s %11s %7s" % ("Besaran", "ANSYS", "FEM Python", "beda", "FVM Python", "beda")); ok = True
    for n, x, y, z in S: e = 100 * (x / y - 1); ok &= abs(e) <= BATAS; print("%-42s %8.4f %11.4f %6.1f%% %11.4f %6.1f%%" % (n, x, y, e, z, 100 * (x / z - 1)))
    i = np.unravel_index(hi.argmax(), hi.shape); print("Titik terpanas: sel %d pada %.0f s, %.2f C" % (i[1] + 1, t[i[0]], hi.max() + T0))
    if len(sys.argv) > 2:
        os.makedirs(sys.argv[2], exist_ok=True)
        with open(os.path.join(sys.argv[2], "perbandingan.csv"), "w", newline="") as f:
            w = csv.writer(f); w.writerow(["Time_s", "dTmaks_ANSYS_K", "dTmaks_FEM_K", "dTmaks_FVM_K", "dTrata_ANSYS_K", "dTrata_FEM_K", "dTrata_FVM_K", "dTevap_ANSYS_K", "dTevap_FEM_K", "dTevap_FVM_K"])
            w.writerows([["%.5f" % v for v in q] for q in zip(t, hi.max(1), a[1].max(1), b[1].max(1), av.mean(1), a[0].mean(1), b[0].mean(1), ev, a[2], b[2])])
        gambar(os.path.join(sys.argv[2], "perbandingan.png"), (t, hi.max(1), av.mean(1), ev))
    print("LULUS: hasil ANSYS cocok dengan acuan (batas %g%%)" % BATAS if ok else "TIDAK LULUS: periksa kontak, satuan panas, dan mesh. Jangan kutip hasil ini.")
    sys.exit(0 if ok else 1)
