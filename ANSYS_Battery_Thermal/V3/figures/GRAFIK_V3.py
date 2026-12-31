"""Grafik V3, 300 DPI (PNG dan SVG), dari CSV hasil. Tidak menjalankan solver. Kasus yang belum ada tidak digambar.
  python figures/GRAFIK_V3.py [G01 ...]      -> figures/grafik/*, figures/DAFTAR_GRAFIK.csv"""
import csv, glob, json, os, sys
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
V3 = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [os.path.join(V3, "config"), os.path.join(V3, "mesh_independence")]; OUT = os.path.join(V3, "figures", "grafik"); os.makedirs(OUT, exist_ok=True); import SUSUN_STUDI as S; m3 = S.m3
B, O, H, INK, ABU = "#257de0", "#f47230", "#00b894", "#191919", "#666666"; T0 = 20.71; DAFTAR, G = [], {}
plt.rcParams.update({"font.family": "Arial", "font.size": 9, "axes.edgecolor": "#b5b5b5", "axes.labelcolor": INK, "text.color": INK, "xtick.color": ABU, "ytick.color": ABU, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": "#e7e7e7", "grid.linewidth": .8, "axes.axisbelow": True, "lines.linewidth": 1.8, "legend.frameon": False, "legend.fontsize": 8.5, "svg.fonttype": "none", "axes.titlesize": 10, "axes.titleweight": "bold", "axes.titlelocation": "left"})
ko = lambda v, n: (("%." + str(n) + "f") % v).replace(".", ","); F = lambda n: FuncFormatter(lambda v, _: ko(v, n)); D = S.D
def tab(f): return list(csv.DictReader(open(os.path.join(V3, *f.split("/")), encoding="utf-8-sig")))
def riw(*p): r = [x for x in csv.reader(open(D(*p, "riwayat_waktu.csv"))) if x]; return dict(zip(r[0], np.array(r[1:], float).T))
def fig(w=16.0, h=8.6, n=1, m=1, **k): return plt.subplots(n, m, figsize=(w / 2.54, h / 2.54), layout="constrained", **k)
def g(f): G[f.__name__.upper()] = f; return f
def simpan(f, nama, isi): [f.savefig(os.path.join(OUT, nama + e), dpi=300) for e in (".png", ".svg")]; plt.close(f); DAFTAR.append([nama, isi]); print(nama)
def juta(a): v = [.25, .5, 1, 2, 5, 10]; a.set_xlim(.2, 13); a.set_xticks(v, [("%g" % q).replace(".", ",") for q in v]); a.minorticks_off()
halus = lambda s: max(l for l in S.LV if S.info("S01_A", s, l)); el = lambda s, l: "{:,}".format(S.info("S01_A", s, l).get("volume_kendali") or S.info("S01_A", s, l)["elemen"]).replace(",", ".")
def sumbu(a, yl, n=2): a.set_xlabel("Waktu (s)"); a.set_ylabel(yl); a.set_xlim(0, 1243); a.yaxis.set_major_formatter(F(n))


@g
def g01():
    f, a = fig()
    for n, w, s in (("JK_BMS", B, "JK BMS"), ("INA226", O, "INA226")): d = np.genfromtxt(os.path.join(V3, "thermal_inputs", "S01_2WW_%s.csv" % n), delimiter=",", names=True, encoding="utf-8-sig"); a.plot(d["Time_s"], d["Current_A"], color=w, label=s)
    sumbu(a, "Arus (A)", 0); a.set_ylim(0, 12); a.legend(loc="center", bbox_to_anchor=(.5, .25)); a.set_title("Arus S01 dari dua sensor. Keduanya belum dikalibrasi"); simpan(f, "G01_arus_dua_sensor", "Arus JK BMS dan INA226")
@g
def g02():
    l = halus("FEM"); r = riw("S01_A", "FEM", l); f, ax = fig(16, 8.6, 1, 2, sharey=True); W = ["#0a2a52", "#144f96", "#257de0", "#6aa5ec", "#f3984a", "#8f4310"]
    for a, k, t in zip(ax, ("Tmaks", "Tavg"), ("Suhu maksimum tiap sel", "Suhu rata-rata tiap sel")): [a.plot(r["Time_s"], r["%s_Cell%d_C" % (k, i)], color=W[i - 1], lw=1.4, ls="-" if i < 4 else "--", label="Sel %d" % i) for i in range(1, 7)]; sumbu(a, "Suhu (°C)" if k == "Tmaks" else ""); a.set_title(t)
    ax[0].legend(ncols=2, loc="upper left"); f.suptitle("FEM Python %s, %s elemen. Bukan keluaran ANSYS" % (l, el("FEM", l)), fontsize=8.5, color=ABU, x=.01, ha="left"); simpan(f, "G02_suhu_enam_sel", "Suhu maksimum dan rata-rata enam sel")
@g
def g03():
    f, ax = fig(16, 9.5, 1, 2); le, lv = halus("FEM"), halus("FVM"); K = [("FEM Python " + le, S.riwayat(D("S01_A", "FEM", le, "riwayat_waktu.csv")), dict(color=B)), ("FVM Python " + lv, S.riwayat(D("S01_A", "FVM", lv, "riwayat_waktu.csv")), dict(color=O, ls="--"))]
    K += [("ANSYS V2, 6 mm", S.rekap(p), dict(color=INK, ls="", marker="o", ms=3)) for p in glob.glob(os.path.join(m3.V2, "results", "S01_A", "ANSYS", "*", "rekap.csv"))] + [("ANSYS V3 " + q[1], q[7], dict(color=H, ls="", marker="s", ms=3)) for q in S.ansys()[:1]] + [("Model lumped", S.lumped(K[0][1]), dict(color="#9a9a9a", lw=1.2))]
    for a, k, t in zip(ax, (2, 3), ("Rata-rata enam sel", "Rata-rata evaporator")): [a.plot(r[0], r[k], label=n, **s) for n, r, s in K]; sumbu(a, "Kenaikan suhu (K)"); a.set_title(t)
    ax[0].legend(loc="upper left"); simpan(f, "G03_antar_solver", "Perbandingan FEM, FVM, ANSYS V2, dan model lumped")
@g
def g04():
    M = tab("mesh_independence/studi_mesh.csv"); f, ax = fig(16, 7.6, 1, 3)
    for a, k, t in zip(ax, S.NM, ("Maksimum sel", "Rata-rata sel, akhir", "Evaporator, akhir")):
        for s, w, mk in (("FEM", B, "o"), ("FVM", O, "s"), ("ANSYS APDL", H, "^")):
            q = [(int(r["Elemen"]) / 1e6, float(r[k.replace(" ", "_") + "_K"])) for r in M if r["Solver"] == s and r["Status"] == "PASS"]; q and a.plot(*zip(*q), color=w, marker=mk, ms=5, label=s + " Python" if s != "ANSYS APDL" else s)
        a.set_xscale("log"); a.set_title(t); a.set_xlabel("Juta elemen"); juta(a); a.yaxis.set_major_formatter(F(3)); a.margins(y=.35)
    ax[0].set_ylabel("Kenaikan suhu (K)"); ax[0].legend(loc="lower right"); simpan(f, "G04_kebebasan_mesh", "Kenaikan suhu terhadap jumlah elemen")
@g
def g05():
    M = tab("mesh/histogram_mutu.csv"); f, ax = fig(16, 12, 3, 8, sharex="row", sharey="row")
    for i, (k, t) in enumerate((("jacobian_terskala", "Jacobian terskala"), ("mutu_elemen", "Element Quality"), ("skewness", "Skewness"))):
        for j, l in enumerate(m3.LEVEL):
            q = [r for r in M if r["Level"] == l and r["Metrik"] == k]; a = ax[i, j]; a.bar([float(r["Dari"]) + .025 for r in q], [float(r["Persen"]) for r in q], width=.045, color=B); a.tick_params(labelsize=7); a.set_xticks([0, 1]); a.grid(axis="x", visible=False)
            if i == 0: a.set_title(l, fontsize=9)
        ax[i, 0].set_ylabel(t + "\n(% elemen)", fontsize=8)
    simpan(f, "G05_histogram_mutu", "Histogram mutu elemen M01 sampai M08")
@g
def g06():
    M = tab("timestep_independence/studi_waktu.csv"); f, ax = fig(16, 7.6, 1, 2)
    for a, k, t in zip(ax, S.NM[:2], ("Maksimum sel", "Rata-rata sel, akhir")):
        for s, w, mk in (("FEM", B, "o"), ("FVM", O, "s"), ("ANSYS APDL", H, "^")):
            q = [(float(r["dt_maks_s"]), float(r[k.replace(" ", "_") + "_K"]), r["Level_mesh"]) for r in M if r["Solver"] == s and r["Maksimum_sel_K"]]; q and a.plot([v[0] for v in q], [v[1] for v in q], color=w, marker=mk, ms=5, label="%s %s" % (s, q[0][2]))
        a.set_xscale("log"); a.set_xticks([1, 2.5, 5, 10, 20], ["1", "2,5", "5", "10", "20"]); a.minorticks_off(); a.set_xlabel("Langkah waktu (s)"); a.set_title(t); a.yaxis.set_major_formatter(F(3)); a.margins(y=.3)
    ax[0].set_ylabel("Kenaikan suhu (K)"); ax[0].legend(); simpan(f, "G06_kebebasan_langkah_waktu", "Kenaikan suhu terhadap langkah waktu")
@g
def g07():
    M = [r for r in tab("verification/sensitivitas.csv")[1:] if r["Status"] == "PASS"]; M.sort(key=lambda r: abs(float(r["Perubahan_maks_sel_persen"]))); f, a = fig(16, 10); v = [float(r["Perubahan_maks_sel_persen"]) for r in M]; a.barh(range(len(M)), v, color=[O if x > 0 else B for x in v], height=.62); a.set_yticks(range(len(M)), ["%s: %s" % (r["Parameter"], r["Nilai"].replace("m2K", "m²K").replace("mOhm", "mΩ").replace("_", " ").lower() if "_" in r["Nilai"] else r["Nilai"].replace("m2K", "m²K").replace("mOhm", "mΩ")) for r in M], color=INK); a.grid(axis="y", visible=False); a.axvline(0, color="#9a9a9a", lw=1); m = max(map(abs, v)); a.set_xlim(-m * 1.2, m * 1.2)
    [a.text(x + (1 if x >= 0 else -1) * m * .015, i, "%s%s" % ("+" if x > 0 else "−" if x < 0 else "", ko(abs(x), 1)), va="center", ha="left" if x >= 0 else "right", fontsize=8) for i, x in enumerate(v)]; a.set_xlabel("Perubahan kenaikan suhu maksimum sel (%)"); a.set_title("Acuan %s K, FVM M02" % ko(float(tab("verification/sensitivitas.csv")[0]["Maksimum_sel_K"]), 3)); simpan(f, "G07_sensitivitas", "Pengaruh kontak, udara, konveksi, geometri, resistansi, dan sumber arus")
@g
def g08():
    r = riw("S01_A", "FEM", halus("FEM")); f, a = fig(); k = ["E_sel_J", "E_evaporator_J", "E_udara_J", "E_lingkungan_J"]; a.stackplot(r["Time_s"], *[r[x] for x in k], colors=[B, "#c77b45", "#9a9a9a", "#bcd6f7"], labels=["Sel", "Evaporator", "Udara dan terminal", "Keluar ke lingkungan"], edgecolor="white", lw=.8); a.plot(r["Time_s"], r["E_sumber_J"], color=INK, ls="--", lw=1.2, label="Panas masuk"); sumbu(a, "Energi (J)", 0); a.legend(loc="upper left"); simpan(f, "G08_neraca_energi", "Neraca energi S01-A")
@g
def g09():
    f, ax = fig(16, 7.8, 1, 2); q = [("Tanpa pendinginan aktif", riw("S01_A", "FVM", "M03"), B), ("Pendinginan parametrik h = 500 W/m²K", riw("S01_B", "FVM", "M03"), O)]
    for n, r, w in q: ax[0].plot(r["Time_s"], np.max([r["Tmaks_Cell%d_C" % i] for i in range(1, 7)], 0) - T0, color=w, label=n); ax[1].plot(r["Time_s"], r["Tavg_evaporator_C"] - T0, color=w)
    sumbu(ax[0], "Kenaikan suhu (K)"); sumbu(ax[1], ""); ax[0].set_title("Maksimum sel"); ax[1].set_title("Rata-rata evaporator"); ax[0].legend(loc="upper left", fontsize=7.5); ax[0].set_ylim(0, 1); simpan(f, "G09_kelompok_A_dan_B", "S01-A dan S01-B, koefisien pendingin asumsi")
@g
def g10():
    M = [r for r in tab("mesh_independence/studi_mesh.csv") if r["Status"] == "PASS" and r["RAM_puncak_GB"]]; f, ax = fig(16, 7.4, 1, 2)
    for a, k, t in zip(ax, ("RAM_puncak_GB", "Waktu_s"), ("RAM puncak (GB)", "Waktu hitung (menit)")):
        for s, w, mk in (("FEM", B, "o"), ("FVM", O, "s")): q = [(int(r["Elemen"]) / 1e6, float(r[k]) / (60 if k == "Waktu_s" else 1)) for r in M if r["Solver"] == s]; a.plot(*zip(*q), color=w, marker=mk, ms=5, label=s + " Python")
        a.set_xscale("log"); a.set_yscale("log"); a.set_title(t); a.set_xlabel("Juta elemen"); juta(a); y = [.2, .5, 1, 2, 4] if k[0] == "R" else [.3, 1, 3, 10, 30, 100]; a.set_yticks(y, [("%g" % v).replace(".", ",") for v in y]); a.minorticks_off()
    ax[0].legend(); simpan(f, "G10_kebutuhan_komputer", "RAM dan waktu terukur tiap level pada laptop ini, sebagian dihitung bersamaan dengan run lain. FVM M06 sudah dikurangi 1.354 s saat laptop tidur")


if __name__ == "__main__":
    m = [x.upper() for x in sys.argv[1:]]; gagal = 0
    for k in m or G:
        try: G[k]()
        except (FileNotFoundError, KeyError, TypeError, ValueError) as e: gagal += 1; print("LEWAT", k, type(e).__name__, e); plt.close("all")
    if not m:
        with open(os.path.join(V3, "figures", "DAFTAR_GRAFIK.csv"), "w", newline="", encoding="utf-8-sig") as f: w = csv.writer(f); w.writerow(["Berkas", "Isi"]); w.writerows(DAFTAR)
    sys.exit(gagal)
