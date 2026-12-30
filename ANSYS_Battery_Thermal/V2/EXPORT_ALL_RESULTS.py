"""Buat semua grafik V2 (300 DPI, PNG dan SVG) dari CSV hasil. Tidak menjalankan solver.

  python EXPORT_ALL_RESULTS.py [G01 G02 ...]      -> figures/grafik/Gxx_*.png dan .svg, figures/DAFTAR_GRAFIK.csv
Suhu utama diambil dari FEM Python V2 M04 dan FVM Python V2 M05. Hasil ANSYS V2 (results/S01_A/ANSYS/S01_A_V2*/rekap.csv) ikut digambar bila ada."""
import csv, glob, json, os, sys
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter, MaxNLocator, MultipleLocator
V2 = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(V2, "config"), os.path.join(V2, "verification")]; OUT = os.path.join(V2, "figures", "grafik"); os.makedirs(OUT, exist_ok=True)
import model_v2 as mv, COMPARE_ANSYS_FEM_FVM as K
B, O, H, INK, ABU, GR = "#257de0", "#f47230", "#00b894", "#191919", "#666666", "#e7e7e7"; T0 = 20.71; DAFTAR = []
plt.rcParams.update({"font.family": "Arial", "font.size": 9, "axes.edgecolor": "#b5b5b5", "axes.labelcolor": INK, "text.color": INK, "xtick.color": ABU, "ytick.color": ABU, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GR, "grid.linewidth": .8, "axes.axisbelow": True, "lines.linewidth": 1.8, "legend.frameon": False, "legend.fontsize": 8.5, "svg.fonttype": "none", "axes.titlesize": 10, "axes.titleweight": "bold", "axes.titlelocation": "left"})
F = lambda n: FuncFormatter(lambda v, _: (("%." + str(n) + "f") % v).replace(".", ","))
id_ = lambda v, n: (("%." + str(n) + "f") % v).replace(".", ",")
def baca(*p): r = [x for x in csv.reader(open(os.path.join(V2, *p), encoding="utf-8-sig")) if x]; return r[0], r[1:]
def riw(*p): r = baca("results", *p, "riwayat_waktu.csv"); return dict(zip(r[0], np.array(r[1], float).T))
def gambar(w=16.0, h=8.6, n=1, m=1, **k): f, a = plt.subplots(n, m, figsize=(w / 2.54, h / 2.54), layout="constrained", **k); return f, a
def simpan(f, nama, isi, sumber): [f.savefig(os.path.join(OUT, nama + e), dpi=300) for e in (".png", ".svg")]; plt.close(f); DAFTAR.append([nama, isi, sumber]); print(nama)
def waktu(a, ts=1243): a.set_xlabel("Waktu (s)"); a.set_xlim(0, ts); a.xaxis.set_major_locator(MaxNLocator(7))
def ujung(a, x, y, s, d=0): a.annotate(s, (x, y), xytext=(4, d), textcoords="offset points", va="center", fontsize=8.5, color=INK, annotation_clip=False)
A = riw("S01_A", "FEM", "M04"); V = riw("S01_A", "FVM", "M05"); t = A["Time_s"]; I = [riw("S01_A", "FVM", "M05")]
sel = lambda a, k: np.array([a["%s_Cell%d_C" % (k, i)] for i in range(1, 7)])
G = {}


def g(f): G[f.__name__.upper()] = f; return f


@g
def g01():
    d = np.genfromtxt(os.path.join(V2, "thermal_inputs", "S01_2WW.csv"), delimiter=",", names=True, encoding="utf-8-sig"); f, a = gambar(); a.plot(d["Time_s"], d["Current_A"], color=B); a.set_ylabel("Arus pack (A)"); a.set_ylim(0, 12); waktu(a); a.set_title("Arus terukur S01: 2 resistor wirewound, sesi BTMS S06")
    a.annotate("Satu resistor, 68 s", (74, 5.2), xytext=(130, 3.6), fontsize=8.5, color=INK, arrowprops=dict(arrowstyle="-", color=ABU, lw=.8)); a.annotate("Puncak %s A" % id_(d["Current_A"].max(), 3), (d["Time_s"][d["Current_A"].argmax()], d["Current_A"].max()), xytext=(170, 11.4), fontsize=8.5, arrowprops=dict(arrowstyle="-", color=ABU, lw=.8)); a.annotate("Beban lepas, 1172 s", (1171.7, 5), xytext=(900, 3.6), fontsize=8.5, arrowprops=dict(arrowstyle="-", color=ABU, lw=.8)); simpan(f, "G01_arus", "Arus terhadap waktu", "Pengukuran JK BMS")


@g
def g02():
    f, a = gambar(); a.plot(t, A["Q_pack_W"], color=O); a.set_ylabel("Panas enam sel (W)"); a.set_ylim(0, 3.1); a.yaxis.set_major_formatter(F(1)); waktu(a); a.set_title("Panas Joule pack, 6 I²R dengan R = 4 mΩ (asumsi)"); a.text(620, A["Q_pack_W"].max() + .12, "Puncak %s W, atau %s W per sel" % (id_(A["Q_pack_W"].max(), 2), id_(A["Q_pack_W"].max() / 6, 2)), ha="center", fontsize=8.5); simpan(f, "G02_panas", "Heat generation", "Dihitung dari arus")


@g
def g03():
    f, a = gambar(); a.plot(t, A["E_sumber_J"] / 1e3, color=O); a.set_ylabel("Energi panas kumulatif (kJ)"); a.set_ylim(0, 3); a.yaxis.set_major_formatter(F(1)); waktu(a, 1330); a.set_title("Energi panas yang dilepas enam sel"); ujung(a, t[-1], A["E_sumber_J"][-1] / 1e3, "%s kJ" % id_(A["E_sumber_J"][-1] / 1e3, 2)); simpan(f, "G03_energi_panas", "Energi panas kumulatif", "FEM V2 M04")


@g
def g04():
    f, a = gambar(h=9.4); T = sel(A, "Tavg"); g_ = [(1, B, "-"), (6, B, "--"), (2, H, "-"), (5, H, "--"), (3, O, "-"), (4, O, "--")]
    for i, w, s in g_: a.plot(t, T[i - 1], color=w, ls=s, label="Sel %d" % i, lw=1.6)
    a.set_ylabel("Suhu rata-rata sel (°C)"); waktu(a); a.yaxis.set_major_formatter(F(1)); a.legend(ncol=3, loc="upper left"); a.set_title("Suhu rata-rata tiap sel, S01-A"); q = a.inset_axes([.56, .13, .4, .38]); m = t > 1090
    for i, w, s in g_: q.plot(t[m], T[i - 1][m], color=w, ls=s, lw=1.4)
    q.set_title("150 s terakhir", fontsize=8, fontweight="normal"); q.tick_params(labelsize=7.5); q.yaxis.set_major_formatter(F(2)); q.set_facecolor("white"); q.xaxis.set_major_locator(MaxNLocator(4)); simpan(f, "G04_suhu_enam_sel", "Suhu enam sel", "FEM V2 M04, rata-rata volume")


@g
def g05():
    f, a = gambar(); hi, lo = sel(A, "Tmaks").max(0), sel(A, "Tmin").min(0); a.fill_between(t, lo, hi, color=B, alpha=.12, lw=0); a.plot(t, hi, color=O, label="Maksimum"); a.plot(t, sel(A, "Tavg").mean(0), color=ABU, lw=1.4, label="Rata-rata volume"); a.plot(t, lo, color=B, label="Minimum"); k = hi.argmax(); a.plot(t[k], hi[k], "o", ms=6, color=O, mec="white", mew=1.5)
    a.annotate("Puncak %s °C pada %s s" % (id_(hi[k], 2), id_(t[k], 0)), (t[k], hi[k]), xytext=(700, 21.48), fontsize=8.5, arrowprops=dict(arrowstyle="-", color=ABU, lw=.8)); a.set_ylabel("Suhu di dalam sel (°C)"); a.set_ylim(20.68, 21.54); a.yaxis.set_major_formatter(F(1)); waktu(a); a.legend(loc="upper left"); a.set_title("Suhu maksimum, rata-rata, dan minimum di seluruh sel"); simpan(f, "G05_suhu_maks_min", "Suhu maksimum dan minimum sel", "FEM V2 M04")


@g
def g06():
    f, a = gambar(); L = [("Tavg_Cu_Lantai_C", "Lantai", O), ("Tavg_evaporator_C", "Seluruh evaporator", INK), ("Tavg_Cu_Dinding_Luar_C", "Dinding luar", B)]
    for k, n, w in L: a.plot(t, A[k], color=w, label=n)
    a.set_ylabel("Suhu rata-rata volume (°C)"); a.yaxis.set_major_formatter(F(2)); waktu(a); a.legend(loc="upper left"); a.yaxis.set_major_locator(MultipleLocator(.05)); a.set_title("Suhu evaporator tembaga"); simpan(f, "G06_suhu_evaporator", "Suhu rata-rata evaporator", "FEM V2 M04, rata-rata volume")


@g
def g07():
    f, a = gambar(2 and 16, 8.6, 1, 2); d = np.ptp(sel(A, "Tavg"), axis=0) * 1e3; a[0].plot(t, d, color=B); a[0].set_title("Beda suhu rata-rata antarsel"); a[0].set_ylabel("Beda suhu (mK)"); e = (sel(A, "Tmaks") - sel(A, "Tmin")).max(0) * 1e3; a[1].plot(t, e, color=O); a[1].set_title("Beda suhu di dalam satu sel")
    for q, v in zip(a, (d, e)): waktu(q); q.set_ylim(0, 320); q.text(1230, v[-1] + 12, "%s mK" % id_(v[-1], 0), ha="right", fontsize=8.5)
    simpan(f, "G07_keseragaman_suhu", "Perbedaan suhu antarsel dan dalam sel", "FEM V2 M04")


@g
def g08():
    f, a = gambar(); d = sel(A, "Tavg").mean(0) - A["Tavg_evaporator_C"]; a.plot(t, d, color=B); a.set_ylabel("Suhu sel − suhu evaporator (K)"); a.set_ylim(0, .6); a.yaxis.set_major_formatter(F(1)); waktu(a); k = d.argmax(); a.text(t[k], d[k] + .025, "Terbesar %s K" % id_(d[k], 2), ha="right", fontsize=8.5); a.set_title("Beda suhu sel terhadap evaporator (rata-rata volume)"); simpan(f, "G08_beda_sel_evaporator", "Perbedaan suhu baterai dan evaporator", "FEM V2 M04")


@g
def g09():
    f, a = gambar(16, 8.6, 1, 2, width_ratios=[1.1, 1]); hi = sel(A, "Tmaks"); p = hi.max(1); x = np.arange(1, 7); a[0].bar(x, p - T0, width=.62, color=[O if i == p.argmax() else B for i in range(6)]); a[0].set_ylim(0, .85); a[0].set_xlabel("Sel"); a[0].set_ylabel("Kenaikan puncak (K)"); a[0].yaxis.set_major_formatter(F(1)); a[0].grid(axis="x", visible=False); [a[0].text(i, v + .015, id_(v, 3), ha="center", fontsize=8) for i, v in zip(x, p - T0)]; a[0].set_title("Kenaikan puncak tiap sel")
    j = json.load(open(os.path.join(V2, "results", "S01_A", "FEM", "M04", "ringkasan.json"), encoding="utf-8")); h = j["hotspot_mm"]; q = a[1]; q.add_patch(plt.Rectangle((-32.5, 0), 65, 146, fc="#eef4fc", ec=B, lw=1.4)); q.plot(h[2], h[1], "o", ms=9, color=O, mec="white", mew=1.5); q.annotate("y = %s mm\nz = %s mm" % (id_(h[1], 0), id_(abs(h[2]), 0)), (h[2], h[1]), xytext=(0, 102), ha="center", fontsize=8.5); q.plot([-52.5, 52.5], [-3, -3], color="#b0703a", lw=4, solid_capstyle="butt"); q.text(0, -15, "Lantai evaporator", ha="center", fontsize=8.5); q.set_xlim(-56, 56); q.set_ylim(-22, 156); q.set_aspect("equal"); q.set_xlabel("z (mm)"); q.set_ylabel("y (mm)"); q.grid(False); q.set_title("Titik terpanas, di dalam sel %d" % j["sel_terpanas"]); simpan(f, "G09_puncak_dan_hotspot", "Suhu puncak dan lokasi titik terpanas", "FEM V2 M04")


@g
def g10():
    f, a = gambar(); Ak = 22e-3 * 65e-3; q = np.array([A["Q_dasar_Cell%d_W" % i] for i in range(1, 7)]) / Ak
    a.fill_between(t, q.min(0), q.max(0), color=B, alpha=.25, lw=0, label="Rentang enam sel"); a.plot(t, q.mean(0), color=B, label="Rata-rata enam sel"); a.set_ylabel("Fluks panas ke lantai (W/m²)"); waktu(a); a.set_ylim(0, 90); a.legend(loc="upper left"); a.set_title("Fluks panas rata-rata pada dasar sel"); ujung(a, t[-1], q.mean(0)[-1], ""); simpan(f, "G10_fluks_dasar_sel", "Heat flux", "FEM V2 M04, rata-rata luas dasar sel")


@g
def g11():
    f, a = gambar(16, 9.2); E = [("E_sel_J", "Tersimpan di sel", O), ("E_evaporator_J", "Tersimpan di tembaga", B), ("E_lingkungan_J", "Keluar ke lingkungan", H)]; y = np.zeros_like(t)
    for k, n, w in E: v = A[k] / 1e3; a.fill_between(t, y, y + v, color=w, lw=0, alpha=.85, label=n); a.text(1255, (y + v / 2)[-1], "%s\n%s%%" % (n, id_(100 * v[-1] / (A["E_sumber_J"][-1] / 1e3), 1)), va="center", fontsize=8.5, clip_on=False); y = y + v; a.plot(t, y, color="white", lw=1)
    a.plot(t, A["E_sumber_J"] / 1e3, color=INK, lw=1.4, ls="--", label="Panas yang dibangkitkan"); a.set_ylabel("Energi (kJ)"); a.yaxis.set_major_formatter(F(1)); waktu(a); a.set_ylim(0, 3); a.legend(loc="upper left"); a.set_title("Neraca energi S01-A"); simpan(f, "G11_neraca_energi", "Energy balance", "FEM V2 M04")


@g
def g12():
    v1 = K.rekap(os.path.join(K.BASE, "V1_Archived", "Original_Results", "rekap.csv")); P = [("FEM V1, mesh ANSYS", K.riwayat(os.path.join(K.BASE, "11_Simulation_Results", "Python_FEM_mesh_ANSYS", "S01_A_udara_lantai_250.csv")), B), ("FEM V2, mesh sendiri", K.riwayat(K.R("FEM", "setara_V1")), O), ("FVM V2, mesh sendiri", K.riwayat(K.R("FVM", "tahap0_setara_V1")), H)]
    f, a = gambar(16, 11.5, 2, 1, sharex=True, height_ratios=[1.25, 1]); a[0].plot(v1[0], v1[1], "o", ms=4.5, color=INK, mec="white", mew=.6, label="ANSYS V1 (40 waktu)", zorder=5)
    for n, p, w in P: a[0].plot(p[0], p[1], color=w, lw=1.5, label=n); a[1].plot(v1[0], (np.interp(v1[0], p[0], p[1]) - v1[1]) * 1e3, color=w, lw=1.5)
    a[0].set_ylabel("Kenaikan maksimum sel (K)"); a[0].yaxis.set_major_formatter(F(1)); a[0].legend(loc="upper left"); a[0].set_title("Model V1 pada ANSYS dan tiga solver Python"); a[1].axhline(0, color=INK, lw=1); a[1].set_ylabel("Selisih dari ANSYS (mK)"); a[1].set_ylim(-6, 6); waktu(a[1]); simpan(f, "G12_ANSYS_FEM_FVM", "Perbandingan ANSYS, FEM, dan FVM pada model V1", "ANSYS V1 dan solver Python")


@g
def g13():
    k, r = baca("verification", "bertahap_V1_ke_V2.csv"); n = [x[0].split(". ", 1)[1] if ". " in x[0] else x[0] for x in r]; f, a = gambar(16, 9, 1, 3, sharey=True, width_ratios=[1, 1, 1]); y = np.arange(len(r))[::-1]
    for q, c, s in zip(a, ("kenaikan_maks_K", "kenaikan_rata_akhir_K", "kenaikan_evaporator_akhir_K"), ("Maksimum sel", "Rata-rata sel, akhir", "Evaporator, akhir")): v = np.array([float(x[k.index(c)]) for x in r]); q.hlines(y, 0, v, color=GR, lw=5); q.plot(v, y, "o", ms=7, color=B, mec="white"); [q.annotate(id_(u, 3), (u, w), xytext=(7, 0), textcoords="offset points", va="center", fontsize=8) for u, w in zip(v, y)]; q.set_title(s, fontsize=9); q.set_xlim(0, 1.05 if c != "kenaikan_evaporator_akhir_K" else .3); q.xaxis.set_major_formatter(F(1)); q.grid(axis="y", visible=False); q.set_xlabel("Kenaikan (K)")
    a[0].set_yticks(y, n, fontsize=8.5, color=INK); f.suptitle("Perubahan V1 ke V2, satu demi satu (solver dan mesh sama)", x=.01, ha="left", fontsize=10, fontweight="bold"); simpan(f, "G13_V1_ke_V2_bertahap", "Perbandingan V1 dan V2", "FVM M03")


@g
def g14():
    k, r = baca("mesh_study", "studi_mesh.csv"); f, a = gambar(16, 8.6, 1, 3)
    for q, c, s in zip(a, ("Kenaikan_maks_sel_K", "Kenaikan_rata_sel_akhir_K", "Kenaikan_evaporator_akhir_K"), ("Maksimum sel", "Rata-rata sel, akhir", "Evaporator, akhir")):
        for o, w, m in (("FVM", B, "o"), ("FEM", O, "s")): p = [(float(x[2]) / 1e6, float(x[k.index(c)])) for x in r if x[0] == o and x[k.index(c)]]; q.plot(*zip(*p), color=w, marker=m, ms=5, mec="white", label=o + " V2")
        q.set_title(s, fontsize=9); q.set_xscale("log"); q.set_xticks([.1, .3, 1, 2], ["0,1", "0,3", "1", "2"]); q.minorticks_off(); q.set_xlabel("Elemen (juta)"); q.yaxis.set_major_formatter(F(3)); q.yaxis.set_major_locator(MultipleLocator(.005)); m = np.mean([p[-1][1]]); lo, hi = q.get_ylim(); c0 = (lo + hi) / 2; q.set_ylim(c0 - .011, c0 + .011)
    a[0].set_ylabel("Kenaikan suhu (K)"); a[0].legend(); f.suptitle("Kebebasan mesh: tinggi tiap panel 0,022 K", x=.01, ha="left", fontsize=10, fontweight="bold"); simpan(f, "G14_kebebasan_mesh", "Mesh independence study", "FVM M01-M05 dan FEM M00-M04")


@g
def g15():
    k, r = baca("timestep_study", "studi_waktu_FVM.csv"); d = np.array([float(x[0]) for x in r]); f, a = gambar(16, 8.2, 1, 2)
    for q, c, s in zip(a, ("kenaikan_maks_K", "kenaikan_rata_akhir_K"), ("Maksimum sel", "Rata-rata sel, akhir")): v = np.array([float(x[k.index(c)]) for x in r]); q.plot(d, v, "o-", color=B, ms=6, mec="white"); q.set_xscale("log"); q.set_xticks(d, [("%g" % x).replace(".", ",") for x in d]); q.minorticks_off(); q.set_xlabel("Langkah waktu (s)"); q.yaxis.set_major_formatter(F(3)); q.set_title(s); w = v[list(d).index(5)]; q.plot(5, w, "o", ms=8, color=O, mec="white"); q.annotate("Dipakai: 5 s", (5, w), xytext=(6, 6), textcoords="offset points", fontsize=8.5); m = v.mean(); q.set_ylim(m - .006, m + .006)
    a[0].set_ylabel("Kenaikan suhu (K)"); simpan(f, "G15_kebebasan_langkah_waktu", "Time-step study", "FVM M02")


@g
def g16():
    k, r = baca("sensitivity", "sensitivitas_S01_A.csv"); P = {}
    for x in r:
        if x[0] != "Acuan": P.setdefault(x[0], {})[x[1]] = (x[2], float(x[3]))
    L = sorted(P.items(), key=lambda p: max(abs(v[1]) for v in p[1].values())); f, a = gambar(16, 15); y = np.arange(len(L)); n = lambda s: s.replace(".", ",")
    for s, w, l in (("bawah", B, "Nilai bawah"), ("atas", O, "Nilai atas")): v = [p[1].get(s, ("", 0))[1] for p in L]; a.barh(y, v, height=.62, color=w, label=l)
    for i, (p, d) in enumerate(L):
        for s in ("bawah", "atas"):
            if s in d and abs(d[s][1]) >= .05: a.text(d[s][1] + (1 if d[s][1] > 0 else -1), i, ("%+.1f" % d[s][1]).replace(".", ",").replace("-", "−"), va="center", ha="left" if d[s][1] > 0 else "right", fontsize=7.5)
    sat = lambda s: s.replace("mOhm", "mΩ").replace("m3", "m³").replace("m2K", "m²K").replace("(C)", "(°C)"); a.set_yticks(y, ["%s: %s sampai %s" % (sat(p), n(d["bawah"][0]), n(d["atas"][0])) for p, d in L], fontsize=8, color=INK); a.axvline(0, color=INK, lw=1); a.set_xlim(-40, 90); a.set_xlabel("Perubahan kenaikan maksimum sel (%)"); a.grid(axis="y", visible=False); a.legend(loc="lower right"); f.suptitle("Sensitivitas kenaikan maksimum sel terhadap tiap masukan, acuan 0,735 K", x=.01, ha="left", fontsize=10, fontweight="bold"); simpan(f, "G16_sensitivitas", "Sensitivity analysis", "FVM M02")


@g
def g17():
    f, a = gambar(16, 9.4, 1, 2); L = [("S01-A, acuan", riw("S01_A", "FVM", "M05"), INK)]
    for h, w in (("h_50", B), ("h_500", O), ("h_5000", H)): L.append(("S01-B, h = %s" % id_(float(h[2:]), 0), riw("S01_B", "FVM", h), w))
    for n, d, w in L: a[0].plot(d["Time_s"], sel(d, "Tmaks").max(0), color=w, label=n, lw=1.6); a[1].plot(d["Time_s"], d["Tavg_evaporator_C"], color=w, lw=1.6)
    a[0].set_title("Maksimum sel"); a[1].set_title("Rata-rata evaporator"); a[0].set_ylabel("Suhu (°C)"); [(waktu(q), q.yaxis.set_major_formatter(F(1)), q.set_ylim(20.65, 21.55)) for q in a]; a[0].legend(loc="upper left", title="h pendingin (W/m²K)", title_fontsize=8, alignment="left"); f.suptitle("Kelompok A dan B. Pendinginan B parametrik, bukan data LHP", x=.01, ha="left", fontsize=10, fontweight="bold"); simpan(f, "G17_kelompok_A_dan_B", "Perbandingan kelompok A dan B", "FVM")


@g
def g18():
    a_, b_ = K.riwayat(K.R("FEM", "M04")), K.riwayat(K.R("FVM", "M05")); f, a = gambar(16, 11, 2, 1, sharex=True, height_ratios=[1.3, 1])
    for k, n, w in ((1, "Maksimum sel", O), (2, "Rata-rata sel", INK), (3, "Evaporator", B)): a[0].plot(a_[0], a_[k], color=w, label=n); a[0].plot(b_[0][::12], b_[k][::12], "o", ms=3.6, color=w, mec="white", mew=.5); a[1].plot(a_[0], (a_[k] - np.interp(a_[0], b_[0], b_[k])) * 1e3, color=w)
    a[0].plot([], [], "-", color=ABU, label="Garis: FEM, 1,01 juta elemen"); a[0].plot([], [], "o", ms=3.6, color=ABU, label="Titik: FVM, 2,07 juta volume"); a[0].legend(loc="upper left"); a[0].set_ylabel("Kenaikan suhu (K)"); a[0].yaxis.set_major_formatter(F(1)); a[0].set_title("V2: dua solver Python dengan mesh terpisah"); a[1].axhline(0, color=INK, lw=1); a[1].set_ylabel("FEM − FVM (mK)"); a[1].set_ylim(-3, 3); waktu(a[1]); simpan(f, "G18_FEM_dan_FVM_V2", "Perbandingan FEM dan FVM V2", "FEM M04, FVM M05")


@g
def g19():
    f, a = gambar(); P = sorted(glob.glob(os.path.join(V2, "results", "S0*_A", "FVM", "*", "riwayat_waktu.csv"))); S = {}
    for p in P: S.setdefault(p.split(os.sep)[-4], []).append(p)
    w = [B, O, H]
    for (s, L), c in zip(sorted(S.items()), w): d = riw(s, "FVM", "M05" if s == "S01_A" else os.path.basename(os.path.dirname(L[0]))); a.plot(d["Time_s"], sel(d, "Tmaks").max(0) - T0, color=c, label="%s, arus puncak %s A" % (s.replace("_", "-"), id_(d["Current_A"].max(), 1)))
    a.set_ylabel("Kenaikan maksimum sel (K)"); a.set_ylim(0, .9); a.yaxis.set_major_formatter(F(1)); waktu(a); a.legend(loc="upper left"); a.set_title("Skenario discharge yang datanya tersedia"); a.text(.98, .06, "S02 dan S03: PENDING_DATA, belum ada rekaman arus", transform=a.transAxes, ha="right", fontsize=8.5, color=ABU); simpan(f, "G19_skenario_discharge", "Perbandingan kondisi discharge", "FVM M05; S02 dan S03 PENDING_DATA")



@g
def g20():
    """Jalur panas dari sel sampai lingkungan. Lebar panah sebanding energi sampai akhir uji."""
    d = V; J = lambda n: float(np.trapezoid(d[n], d["Time_s"])) if hasattr(np, "trapezoid") else float(np.trapz(d[n], d["Time_s"])); das = sum(J("Q_dasar_Cell%d_W" % i) for i in range(1, 7)); sis = J("Q_sisi_x_sel_W") + J("Q_sisi_z_sel_W"); ats = J("Q_atas_sel_W"); lk = d["E_lingkungan_J"][-1]; rb = lambda v: "{:,.0f}".format(v).replace(",", ".")
    f, a = plt.subplots(figsize=(16 / 2.54, 8.6 / 2.54)); a.set_position([0, 0, 1, 1]); a.set(xlim=(0, 16), ylim=(0, 8.6)); a.axis("off"); kot = lambda x, y, w, h, c, **k: a.add_patch(matplotlib.patches.FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=.12", fc=c, ec="none", **k)); tk = lambda x, y, s, **k: a.text(x, y, s, ha=k.pop("ha", "center"), va="center", fontsize=k.pop("fs", 8.5), color=k.pop("color", INK), **k)
    def panah(x0, x1, y, e, c): w = .0019 * e; a.add_patch(matplotlib.patches.FancyArrow(x0, y, x1 - x0, 0, width=w, head_width=w + .34, head_length=.34, length_includes_head=True, fc=c, ec="none"))
    kot(.3, 2.7, 3.3, 3.7, "#fde0b5"); kot(8.5, 2.7, 3.1, 3.7, "#f0d3bf"); kot(13.5, 3.5, 2.2, 2.1, "#eef2f6"); tk(1.95, 5.6, "Enam sel", weight="bold", fs=9.5); tk(1.95, 4.55, "Panas I²R %s J\nTersimpan %s J" % (rb(d["E_sumber_J"][-1]), rb(d["E_sel_J"][-1])), linespacing=1.5); tk(10.05, 5.6, "Evaporator", weight="bold", fs=9.5); tk(10.05, 4.55, "Tembaga 2 mm\nTersimpan %s J" % rb(d["E_evaporator_J"][-1]), linespacing=1.5); tk(14.6, 4.9, "Lingkungan", weight="bold", fs=9.5); tk(14.6, 4.2, "%s J" % rb(lk))
    panah(3.7, 8.4, 5.45, sis + ats, B); tk(6.05, 6.15, "Udara ruang baterai"); tk(6.0, 4.88, "sisi %s J, atas %s J" % (rb(sis), rb(ats)), color=ABU, fs=8); panah(3.7, 8.4, 3.45, das, O); tk(6.05, 4.25, "Kontak dasar, 250 W/m²K"); tk(6.0, 2.68, "%s J" % rb(das), color=ABU, fs=8); panah(11.7, 13.4, 4.55, lk, ABU); tk(12.5, 5.25, "h luar\n8 W/m²K", fs=8)
    a.add_patch(matplotlib.patches.FancyBboxPatch((8.5, 1.15), 3.1, 1.1, boxstyle="round,pad=0,rounding_size=.12", fc="white", ec=ABU, lw=1, ls=(0, (4, 3)))); tk(10.05, 1.7, "Jaket: udara (A) atau\nfluida, parametrik (B)", fs=8); a.plot([10.05, 10.05], [2.25, 2.7], color=ABU, lw=1, ls=(0, (4, 3))); tk(.3, 8.15, "Jalur panas S01-A sampai akhir uji, 1243 s", ha="left", weight="bold", fs=10); tk(.3, .45, "Selubung sel menyatu dalam sifat efektif sel. TIM tidak ada pada CAD maupun foto, jadi tidak dimodelkan. Dasar kotak adiabatik.", ha="left", color=ABU, fs=7.6); simpan(f, "G20_jalur_panas", "Jalur panas sel ke lingkungan", "FVM V2 M05")


if __name__ == "__main__":
    m = [x.upper() for x in sys.argv[1:]] or list(G); [G[x]() for x in m]
    if len(m) == len(G):
        with open(os.path.join(V2, "figures", "DAFTAR_GRAFIK.csv"), "w", newline="", encoding="utf-8-sig") as f: w = csv.writer(f); w.writerow(["Berkas", "Isi", "Sumber"]); w.writerows(DAFTAR)
