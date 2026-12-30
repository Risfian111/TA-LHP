"""Grafik akademik G01-G21 (PNG 300 DPI + SVG) ke 14_Figures. BUKAN ANSYS.
Pakai: python charts.py [G01 G05 ...]"""
import csv, os, sys
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
import pack

R = pack.ROOT; RES = os.path.join(R, "11_Simulation_Results", "Python_FVM"); FIG = os.path.join(R, "14_Figures")
C6 = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17"]       # urutan tetap, sudah tervalidasi
INK, INK2, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
SC = {"S01_A": ("S01: 2 resistor, data ukur", C6[0]), "X05_A": ("X05: 1–3 resistor, data ukur", C6[1]),
      "T01_A": ("T01: 2 resistor, teoretis", C6[0]), "T02_A": ("T02: 4 resistor, teoretis", C6[1]), "T03_A": ("T03: 6 resistor, teoretis", C6[2])}
GROUPS = (("Eksperimen (arus JK BMS)", ["S01_A", "X05_A"]), ("Teoretis (arus model Simulink)", ["T01_A", "T02_A", "T03_A"]))
NOTE = "Simulasi volume hingga Python · asumsi 4 mΩ/sel"
plt.rcParams.update({"font.family": "Arial", "font.size": 9, "axes.edgecolor": AXIS, "axes.labelcolor": INK2, "text.color": INK, "xtick.color": INK2, "ytick.color": INK2,
                     "axes.grid": True, "grid.color": GRID, "grid.linewidth": .6, "axes.axisbelow": True, "axes.spines.top": False, "axes.spines.right": False,
                     "lines.linewidth": 1.6, "svg.fonttype": "none", "legend.frameon": False, "legend.fontsize": 8, "axes.titlesize": 9.5, "axes.titlelocation": "left"})
ID = FuncFormatter(lambda v, p: ("%.6g" % v).replace("-", "−").replace(".", ","))
idn = lambda v, f="%.2f": (f % v).replace(".", ",").replace("-", "−")
_c = {}


def hist(s):
    if s not in _c:
        d = np.genfromtxt(os.path.join(RES, s, "riwayat_waktu.csv"), delimiter=",", names=True); _c[s] = {n: d[n] for n in d.dtype.names}
    return _c[s]


def table(*p):
    with open(os.path.join(R, *p), encoding="utf-8") as f: return list(csv.DictReader(f))


def T0(s): return next(x["T0"] for g in pack.load_json("07_ANSYS_Mechanical", "scenarios.json").values() for x in g if x["id"] == s)


def save(f, name, note=NOTE, top=1):
    for a in f.axes:
        if a.get_xscale() == "linear" and not getattr(a, "_xcat", 0): a.xaxis.set_major_formatter(ID)
        if a.get_yscale() == "linear" and not getattr(a, "_ycat", 0): a.yaxis.set_major_formatter(ID)
    if note: f.text(.995, .004, note, ha="right", va="bottom", fontsize=6.5, color=INK2)
    f.tight_layout(rect=(0, .025, 1, top))
    for e in ("png", "svg"): f.savefig(os.path.join(FIG, name + "." + e), dpi=300, facecolor="white")
    plt.close(f); print(name, flush=True)


def pair(h=3.0): return plt.subplots(1, 2, figsize=(7.2, h))


def timeplot(name, fn, ylabel, zero=True, note=NOTE, source=None):
    """Dua panel: eksperimen dan teoretis dipisah agar tidak tercampur."""
    f, ax = pair()
    for a, (ttl, ids) in zip(ax, GROUPS):
        for s in ids:
            if source is None: t, y = hist(s)["Time_s"], fn(s)
            else:
                # Plot arus dan panas pada seluruh sampel CSV, termasuk transien singkat.
                path = next(r["input"] for r in pack.load_json("07_ANSYS_Mechanical", "scenarios.json")["A"] if r["id"] == s)
                t, I, Q = pack.read_input(path)
                y = {"I": I, "P": Q.sum(1), "cell": Q.mean(1)}[source]
            a.plot(t / 60, y, color=SC[s][1], label=SC[s][0])
        a.set_title(ttl); a.set_xlabel("Waktu (menit)"); a.set_xlim(left=0); a.margins(y=.12)
        if zero: a.set_ylim(bottom=0)
        a.legend(loc="lower center", bbox_to_anchor=(.5, 1.07), ncol=1)
    ax[0].set_ylabel(ylabel); save(f, name, note)


def G01(): timeplot("G01_arus_discharge", None, "Arus discharge (A)", source="I", note="Arus JK BMS belum diverifikasi alat acuan. Arus teoretis dari Simulink V8 set TEORI")
def G02(): timeplot("G02_panas_per_sel", None, "Panas rata-rata per sel (W)", source="cell", note="P = I²R, R = 4 mΩ seragam (asumsi), sehingga keenam sel menerima panas yang sama")
def G03(): timeplot("G03_panas_pack", None, "Panas total pack (W)", source="P", note="P = I²·6R, R = 4 mΩ/sel (asumsi)")


def G04():
    for s in SC:
        r = hist(s); t = r["Time_s"] / 60; f, ax = pair(3.1); m = r["Tavg_pack_C"]
        for i in range(6):
            y = r["Tpusat_Cell%d_C" % (i + 1)]; ax[0].plot(t, y, color=C6[i], label="Sel %d" % (i + 1)); ax[1].plot(t, y - np.mean([r["Tpusat_Cell%d_C" % k] for k in range(1, 7)], 0), color=C6[i])
        ax[0].set_title("Suhu pusat sel"); ax[0].set_ylabel("Suhu (°C)"); ax[1].set_title("Selisih terhadap rata-rata enam sel"); ax[1].set_ylabel("Selisih suhu (K)")
        for a in ax: a.set_xlabel("Waktu (menit)"); a.set_xlim(left=0)
        f.legend(*ax[0].get_legend_handles_labels(), loc="upper center", ncol=6, bbox_to_anchor=(.5, .945)); f.suptitle(SC[s][0], fontsize=9.5, x=.01, ha="left")
        save(f, "G04_suhu_enam_sel_" + s, top=.87)


def G05():
    f, ax = pair()
    for a, (ttl, ids) in zip(ax, GROUPS):
        for s in ids:
            r = hist(s); t = r["Time_s"] / 60; a.plot(t, r["Tmaks_sel_C"] - T0(s), color=SC[s][1], label=SC[s][0] + ", maks"); a.plot(t, r["Tmin_sel_C"] - T0(s), color=SC[s][1], ls=(0, (4, 2)), lw=1.2, label="minimum")
        a.set_title(ttl); a.set_xlabel("Waktu (menit)"); a.set_xlim(left=0); a.legend(loc="upper left" if a is ax[0] else "upper right", fontsize=7)
        a.set_ylim(0, a.get_ylim()[1] * 1.3)
    ax[0].set_ylabel("Kenaikan suhu sel (K)"); save(f, "G05_suhu_maks_min")


def G06(): timeplot("G06_suhu_rata_pack", lambda s: hist(s)["Tavg_pack_C"] - T0(s), "Kenaikan suhu rata-rata pack (K)")
def G07(): timeplot("G07_selisih_suhu_antarsel", lambda s: hist(s)["dT_antarsel_K"], "Selisih suhu rata-rata antarsel (K)")
def G08(): timeplot("G08_suhu_evaporator", lambda s: hist(s)["Tavg_evaporator_C"] - T0(s), "Kenaikan suhu evaporator (K)")
def G09(): timeplot("G09_fluks_dasar_sel", lambda s: hist(s)["fluks_rata_dasar_sel_Wm2"], "Fluks panas dasar sel ke evaporator (W/m²)")


def bars(a, x, v, col, lab=None, w=.36):
    b = a.bar(x, v, w, color=col, label=lab, edgecolor="white", linewidth=1)
    for r, y in zip(b, v): a.text(r.get_x() + r.get_width() / 2, y, idn(y), ha="center", va="bottom", fontsize=8, color=INK)


def G10():
    f, a = plt.subplots(figsize=(5, 3.2)); ids = ["T01_A", "T02_A", "T03_A"]
    bars(a, range(3), [hist(s)["Tmaks_sel_C"].max() - T0(s) for s in ids], C6[0], w=.5); a.set_xticks(range(3), ["2 resistor\n(T01)", "4 resistor\n(T02)", "6 resistor\n(T03)"]); a._xcat = 1
    a.set_ylabel("Kenaikan suhu maksimum sel (K)"); a.grid(axis="x", visible=False); a.set_title("Tiga variasi beban, skenario teoretis"); a.margins(y=.12); save(f, "G10_perbandingan_beban")


def G11():
    f, a = plt.subplots(figsize=(6.4, 3.3)); ids = ["S01", "T01", "T02", "T03"]; x = np.arange(4)
    for k, (g, l) in enumerate((("A", "Tanpa pendinginan aktif"), ("B", "Pendinginan parametrik, h = 500 W/m²K (asumsi)"))):
        bars(a, x + (k - .5) * .38, [hist(i + "_" + g)["Tmaks_sel_C"].max() - T0(i + "_" + g) for i in ids], C6[k], l)
    a.set_xticks(x, ["S01\n2 resistor, data ukur", "T01\n2 resistor, teoretis", "T02\n4 resistor, teoretis", "T03\n6 resistor, teoretis"]); a._xcat = 1
    a.set_ylabel("Kenaikan suhu maksimum sel (K)"); a.grid(axis="x", visible=False); a.margins(y=.12); a.legend(loc="upper left"); save(f, "G11_dengan_tanpa_pendinginan", NOTE + ". Bukan unjuk kerja LHP terukur")


def G12():
    f, a = plt.subplots(figsize=(5, 3.3)); I = np.linspace(0, 37, 200)
    for k, (r, l) in enumerate(((2, "2 mΩ"), (4, "4 mΩ (dipakai)"), (8, "8 mΩ"))):
        y = 6 * r * 1e-3 * I ** 2; a.plot(I, y, color=C6[k], label=l + " per sel"); a.text(37.3, y[-1], l.split(" (")[0], va="center", fontsize=8, color=INK2)
    for s, m in (("S01_A", "o"), ("X05_A", "s")): _, i0, q0 = pack.read_input(next(x["input"] for x in pack.load_json("07_ANSYS_Mechanical", "scenarios.json")["A"] if x["id"] == s)); a.plot(i0.max(), q0.sum(1).max(), m, color=INK, ms=6, mec="white", label="Arus terbesar " + s[:3] + " (data ukur)")
    a.set_xlabel("Arus discharge (A)"); a.set_ylabel("Panas pack, 6·I²R (W)"); a.set_ylim(0); a.set_xlim(0, 41); a.legend(); save(f, "G12_arus_terhadap_panas", "Hubungan analitis P = 6·I²R")


def G13(): timeplot("G13_energi_panas_kumulatif", lambda s: hist(s)["E_bangkit_J"] / 1000, "Energi panas kumulatif pack (kJ)")


def study(name, folder, xkey, xlabel, note):
    f, ax = plt.subplots(1, 3, figsize=(7.2, 2.9)); K = (("Kenaikan_maks_K", "Kenaikan maksimum"), ("Kenaikan_rata_pack_akhir_K", "Kenaikan rata-rata pack"), ("Fluks_rata_dasar_sel_maks_Wm2", "Fluks dasar sel"))
    ticks = set()
    for k, s in enumerate(("S01_A", "T03_A")):
        t = table(folder, "Python_FVM_%s.csv" % s); x = [float(r[xkey]) for r in t]
        for a, (c, ttl) in zip(ax, K):
            y = np.array([float(r[c]) for r in t]); a.plot(x, 100 * (y / y[-1] - 1), "o-", color=C6[k], ms=5, mec="white", label=SC[s][0]); a.set_title(ttl); a.set_xlabel(xlabel); a.set_xscale("log"); a._xcat = 1
            ticks.update(x); ordered = sorted(ticks)
            a.set_xticks(ordered, [idn(v, "%g") for v in ordered]); a.minorticks_off()
    ax[0].set_ylabel("Beda terhadap yang terhalus (%)"); f.legend(*ax[0].get_legend_handles_labels(), loc="upper center", ncol=2); f.subplots_adjust(top=.8)
    for a in ax: a.set_title(a.get_title(loc="left"), pad=8)
    save(f, name, note, top=.9)


def G14(): study("G14_studi_mesh", "09_Mesh_Independence", "Ukuran_mm", "Ukuran grid (mm)", NOTE)
def G15(): study("G15_studi_langkah_waktu", "10_Time_Step_Independence", "dt_s", "Langkah waktu (s)", NOTE)


def G16():
    for s in ("S01_A", "T03_A"):
        t = [r for r in table("12_Sensitivity_Analysis", "Python_FVM_sensitivitas_%s.csv" % s) if r["Parameter"] != "Baku"]; names = []
        for r in t:
            if r["Parameter"] not in names: names.append(r["Parameter"])
        base = float(next(r["Tmaks_C"] for r in table("12_Sensitivity_Analysis", "Python_FVM_sensitivitas_%s.csv" % s) if r["Parameter"] == "Baku"))
        span = lambda n: max(abs(float(r["Perubahan_Tmaks_K"])) for r in t if r["Parameter"] == n); names.sort(key=span)
        f, a = plt.subplots(figsize=(7.2, 5.4)); U = {"-": ""}
        for y, n in enumerate(names):
            v = [(float(r["Perubahan_Tmaks_K"]), r["Nilai"], r["Satuan"]) for r in t if r["Parameter"] == n]; lo = min(v + [(0, "", "")]); hi = max(v + [(0, "", "")])
            a.barh(y, hi[0], .6, color=C6[1]); a.barh(y, lo[0], .6, color=C6[0])
            for q, side in ((lo, "right"), (hi, "left")):
                if q[1]: a.annotate("%s (%s)" % (idn(q[0], "%+.4f" if abs(q[0]) < .01 else "%+.2f"), q[1].replace(".", ",")), (q[0], y), xytext=(-3 if side == "right" else 3, 0), textcoords="offset points", ha=side, va="center", fontsize=7, color=INK)
        lab = [n + " (" + next(r["Satuan"] for r in t if r["Parameter"] == n) + ")" for n in names]
        a.set_yticks(range(len(names)), lab, fontsize=7.5); a._ycat = 1; a.grid(axis="y", visible=False); a.axvline(0, color=INK2, lw=.8); a.margins(x=.2)
        a.set_xscale("symlog", linthresh=.1 if s == "S01_A" else 1); a.set_xlabel("Perubahan suhu maksimum sel terhadap kasus baku (K), skala simetris-logaritmik"); a.xaxis.set_major_formatter(ID)
        a.set_title("%s. Kasus baku: %s °C. Nilai parameter dalam kurung" % (SC[s][0], idn(base))); save(f, "G16_sensitivitas_" + s)


def G17():
    f, ax = plt.subplots(1, 2, figsize=(7.2, 3.4)); spec = (("X05_A", [2, 3, 4, 5, 6]), ("S01_A", [2, 3, 5, 6]))
    for a, (s, ch) in zip(ax, spec):
        d = np.genfromtxt(os.path.join(R, "13_Validation", "perbandingan_NTC_%s.csv" % s), delimiter=",", names=True); t = d["Time_s"] / 60
        for c in ch: a.plot(t, d["naik_TT%02d_firmware_K" % c], color=C6[c - 1], lw=.6, label="TT%02d" % c)
        a.plot(t, np.mean([d["naik_simulasi_Cell%d_K" % c] for c in ch], 0), color=INK, lw=2.2, label="Simulasi, rata-rata")
        a.set_title("Uji 20 Des (X05)" if s == "X05_A" else "Uji 25 Des (S01)"); a.set_xlabel("Waktu (menit)"); a.set_xlim(left=0); a.legend(ncol=2, fontsize=7)
        a.set_ylim(top=a.get_ylim()[1] * 1.25)
    ax[0].set_ylabel("Kenaikan suhu permukaan sel (K)"); save(f, "G17_simulasi_terhadap_NTC", "NTC firmware, lokasi dan kalibrasi belum terverifikasi. Perbandingan indikatif dengan probe sisi FVM Python")


def G18():
    t = [r for r in table("13_Validation", "neraca_energi.csv")]; f, a = plt.subplots(figsize=(7.2, 3.4)); left = np.zeros(len(t))
    for k, (c, l) in enumerate((("E_sel_J", "Tersimpan di sel"), ("E_evaporator_J", "Tersimpan di evaporator"), ("E_keluar_lingkungan_J", "Keluar ke udara luar"), ("E_pendingin_J", "Keluar ke pendingin parametrik"), ("E_udara_J","Tersimpan di udara"))):
        v = np.array([100 * float(r[c]) / float(r["E_bangkit_J"]) for r in t]); a.barh(range(len(t)), v, .62, left=left, color=C6[k], label=l, edgecolor="white", linewidth=1.5)
        for y, (x, w) in enumerate(zip(left, v)):
            if w > 5: a.text(x + w / 2, y, idn(w, "%.0f"), ha="center", va="center", fontsize=7.5, color="#0b0b0b" if k in (1, 2, 3) else "white")
        left += v
    a.set_yticks(range(len(t)), ["%s (%s kJ)" % (r["Skenario"], idn(float(r["E_bangkit_J"]) / 1000, "%.1f")) for r in t]); a._ycat = 1; a.invert_yaxis(); a.grid(axis="y", visible=False); a.set_xlim(0, 100)
    a.set_xlabel("Bagian dari panas yang dibangkitkan (%)"); a.legend(ncol=2, loc="lower center", bbox_to_anchor=(.45, 1)); save(f, "G18_neraca_energi")


def G19():
    f, ax = pair()
    for a, (ttl, ids) in zip(ax, GROUPS):
        for s in ids:
            d = np.genfromtxt(os.path.join(R, "13_Validation", "lumped_%s.csv" % s), delimiter=",", names=True); a.plot(d["Time_s"] / 60, d["Naik_sel_FVM_K"], color=SC[s][1], label=SC[s][0] + ", 3D"); a.plot(d["Time_s"] / 60, d["Naik_sel_lumped_K"], color=INK, ls=(0, (3, 3)), lw=1, label="_" if s != ids[-1] else "Lumped dua simpul")
        a.set_title(ttl); a.set_xlabel("Waktu (menit)"); a.set_xlim(left=0); a.set_ylim(0, a.get_ylim()[1] * 1.3); a.legend(fontsize=7, loc="upper left" if a is ax[0] else "upper right")
    ax[0].set_ylabel("Kenaikan suhu rata-rata sel (K)"); save(f, "G19_model_lumped")


def G20():
    f, ax = plt.subplots(1, 2, figsize=(7.2, 3.1), sharey=True); t = table("12_Sensitivity_Analysis", "Python_FVM_parametrik_pendinginan_T03_B.csv")
    for a, n, xl in zip(ax, ("h sisi jaket", "Konduktansi kontak sel-lantai"), ("h pada dinding jaket (W/m²K)", "Konduktansi kontak sel–lantai (W/m²K)")):
        r = [q for q in t if q["Parameter"] == n]; x = [float(q["Nilai"]) for q in r]; y = [float(q["Kenaikan_maks_K"]) for q in r]; a.plot(x, y, "o-", color=C6[2], ms=5.5, mec="white"); a.set_xscale("log"); a._xcat = 1
        a.set_xticks(x, [idn(v, "%g") for v in x], rotation=45); a.minorticks_off(); a.set_xlabel(xl); a.set_ylim(0, 16)
        for i in (0, -1): a.annotate(idn(y[i]), (x[i], y[i]), xytext=(0, 6), textcoords="offset points", ha="center", fontsize=8)
    ax[0].set_ylabel("Kenaikan suhu maksimum sel (K)"); f.suptitle("T03: 6 resistor, teoretis. Studi parametrik, bukan unjuk kerja LHP terukur", fontsize=9.5, x=.01, ha="left"); save(f, "G20_parametrik_pendinginan")


def G21():
    f, ax = plt.subplots(1, 2, figsize=(7.2, 3.1)); t = table("13_Validation", "tepi_2D_konvergensi.csv")
    for a, e, ttl in zip(ax, "xz", ("Tepi panjang sel (arah x)", "Tepi pendek sel (arah z)")):
        r = sorted((q for q in t if q["Tepi"] == e), key=lambda q: float(q["Ukuran_terkecil_mm"])); x = [float(q["Ukuran_terkecil_mm"]) for q in r]
        for c, k, n in ((C6[0], "Hantaran_FVM_WmK", "FVM"), (C6[1], "Hantaran_FEM_WmK", "FEM")): a.plot(x, [float(q[k]) for q in r], "o-", color=c, ms=4.5, mec="white", label=n)
        a.set_xscale("log"); a._xcat = 1; a.set_xticks([1e-4, 1e-3, 1e-2, .1, 1, 10], ["0,0001", "0,001", "0,01", "0,1", "1", "10"], rotation=30); a.minorticks_off()
        a.axvspan(3.5, 12, color=GRID, alpha=.6, lw=0); a.set_ylim(bottom=0); a.set_xlabel("Ukuran elemen terkecil di tepi (mm)"); a.set_title(ttl); a.legend(loc="lower left")
    ax[0].set_ylabel("Hantaran sel ke lantai (W/m·K)"); save(f, "G21_tepi_dasar_sel", "Irisan 2D, lantai isotermal. Area abu-abu: ukuran grid model 3D. BUKAN ANSYS")


if __name__ == "__main__":
    for n in sys.argv[1:] or ["G%02d" % i for i in range(1, 22)]: globals()[n]()
