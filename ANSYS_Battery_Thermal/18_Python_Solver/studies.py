"""Skenario produksi, studi grid, studi langkah waktu, dan sensitivitas.

Pakai: python studies.py skenario [ID+ID...]
       python studies.py grid S01_A|T03_A
       python studies.py waktu S01_A|T03_A
       python studies.py sensitivitas S01_A|T03_A
       python studies.py pendinginan S01_B|T03_B
BUKAN ANSYS."""
import copy, csv, json, os, sys
import numpy as np
import pack

R = pack.ROOT
H, DT = 5.0, 5.0            # grid (mm) dan langkah waktu (s) produksi
HS, DTS = 8.0, 10.0         # untuk sensitivitas; hanya selisih terhadap baku yang dipakai
RES = os.path.join(R, "11_Simulation_Results", "Python_FVM")
CACHE = os.path.join(R, "18_Python_Solver", "_cache")


def cases():
    d = pack.load_json("07_ANSYS_Mechanical", "scenarios.json")
    return {s["id"]: dict(s, group=g) for g in d for s in d[g]}


def setup(s, P=None, g=None, h=H):
    g0, P0 = pack.defaults(); g, P = g or g0, copy.deepcopy(P or P0)
    P["T_ambient_C"] = s["Tamb"]
    if s["group"] == "B": P["T_fluid_C"] = s.get("Tfluid", P["T_fluid_C"])
    return pack.build(g, P, h, s["group"])


def table(path, head, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    f = lambda v: v if isinstance(v, (str, int)) else "%.7g" % v
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh); w.writerow(head); w.writerows([[f(v) for v in r] for r in rows])


def scenario(ids):
    C = cases()
    for i in ids or list(C):
        s = C[i]; m = setup(s); t, I, Q = pack.read_input(s["input"])
        col, A, info, (tt, F) = pack.solve(m, t, I, Q, s["T0"], DT, frames=121)
        d = os.path.join(RES, i); os.makedirs(d, exist_ok=True)
        table(os.path.join(d, "riwayat_waktu.csv"), col, A)
        info = dict(skenario=i, jenis=s["jenis"], kelompok=s["group"], masukan=s["input"], **info)
        json.dump(info, open(os.path.join(d, "ringkasan.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
        os.makedirs(CACHE, exist_ok=True); k = sorted(F)
        np.savez(os.path.join(CACHE, i + ".npz"), langkah=np.array(k), t=tt[k], T0=s["T0"], group=s["group"],
                 rise=np.array([F[n] - s["T0"] for n in k], np.float16), akhir=F[k[-1]])
        print(i, "| Tmaks %.3f C, naik %.3f K | dT antarsel %.3f K | hotspot sel %d (%.0f, %.0f, %.0f) mm | energi %.1e | %.0f s" % (
            info["Tmaks_sel_C"], info["kenaikan_maks_K"], info["dT_antarsel_maks_K"], info["hotspot"]["sel"], info["hotspot"]["x_mm"],
            info["hotspot"]["y_mm"], info["hotspot"]["z_mm"], info["selisih_energi_relatif"], info["waktu_hitung_s"]), flush=True)


def metrics(col, A, info, T0):
    c = {n: k for k, n in enumerate(col)}
    return [info["kenaikan_maks_K"], info["kenaikan_rata_akhir_K"], info["dT_antarsel_maks_K"], info["dT_dalam_sel_maks_K"],
            info["Tavg_evaporator_akhir_C"] - T0, info["fluks_maks_sel_Wm2"], A[:, c["fluks_rata_dasar_sel_Wm2"]].max()]


MET = ["Kenaikan_maks_K", "Kenaikan_rata_pack_akhir_K", "dT_antarsel_maks_K", "dT_dalam_sel_maks_K", "Kenaikan_evaporator_akhir_K",
       "Fluks_maks_sel_Wm2", "Fluks_rata_dasar_sel_maks_Wm2"]


def grid_study(i, sizes=None):
    if sizes is None: sizes = (12., 8., 5., 3.5) if i == "S01_A" else (12., 8., 5.)
    s = cases()[i]; t, I, Q = pack.read_input(s["input"]); rows = []
    V = None
    for h in sizes:
        m = setup(s, h=h); col, A, info, _ = pack.solve(m, t, I, Q, s["T0"], DT)
        V = m.vol[m.active].sum(); he = (V / info["volume_aktif"]) ** (1 / 3) * 1e3
        rows.append([i, h, he, info["volume_aktif"], info["titik_grid"], info["mutu_min"], info["mutu_rata"], info["rasio_aspek_maks"]]
                    + metrics(col, A, info, s["T0"]) + [info["waktu_hitung_s"]]); print(rows[-1], flush=True)
    table(os.path.join(R, "09_Mesh_Independence", "Python_FVM_%s.csv" % i),
          ["Skenario", "Ukuran_mm", "Ukuran_efektif_mm", "Elemen", "Node", "Mutu_min", "Mutu_rata", "Rasio_aspek_maks"] + MET + ["Waktu_hitung_s"], rows)


def time_study(i, dts=None):
    if dts is None: dts = (40., 20., 10., 5., 2.5) if i == "S01_A" else (40., 20., 10., 5.)
    s = cases()[i]; t, I, Q = pack.read_input(s["input"]); m = setup(s); rows = []
    for dt in dts:
        col, A, info, _ = pack.solve(m, t, I, Q, s["T0"], dt)
        rows.append([i, dt, info["langkah"]] + metrics(col, A, info, s["T0"]) + [info["selisih_energi_relatif"], info["waktu_hitung_s"]]); print(rows[-1], flush=True)
    table(os.path.join(R, "10_Time_Step_Independence", "Python_FVM_%s.csv" % i),
          ["Skenario", "dt_s", "Langkah"] + MET + ["Selisih_energi_relatif", "Waktu_hitung_s"], rows)


def variants(i):
    """(kelompok parameter, nilai, satuan, fungsi pengubah(g, P, s), pengali panas, dasar rentang)."""
    L = "LFP_Cell_Effective"; none = lambda g, P, s: None
    mat = lambda key, v: (lambda g, P, s: P["materials"][L].update({key: v}))
    par = lambda key, v: (lambda g, P, s: P.update({key: v}))
    amb = lambda d: (lambda g, P, s: s.update(Tamb=s["Tamb"] + d))
    ini = lambda d: (lambda g, P, s: s.update(T0=s["T0"] + d))

    def gap(f):
        def fn(g, P, s):
            for n in ("Air_Gap_Chamber", "Air_Gap_Top", "Air_Gap_Jacket"): P["materials"][n]["k"] *= f
        return fn

    def space(v):
        def fn(g, P, s):
            c = 6 * g["cell_x"] + 5 * (g["pitch"] - g["cell_x"]); mid = g["cell_x0"] + c / 2
            k = P["materials"]["Air_Gap_Chamber"]; old = g["pitch"] - g["cell_x"]
            k["k"] = 0.026 + (k["k"] - 0.026) * v / old          # bagian radiasi sebanding lebar celah
            g["pitch"] = g["cell_x"] + v; g["cell_x0"] = mid - (6 * g["cell_x"] + 5 * v) / 2
        return fn
    v = [("Baku", 0, "-", none, 1.0, "Nilai pada register")]
    v += [("Resistansi internal", x, "mOhm/sel", none, x / 4.0, b) for x, b in
          ((0.43, "Pembanding impedansi AC, bukan resistansi DC"), (2.0, "Variasi numerik"), (8.0, "Variasi numerik"), (24.0, "S05, 142.61 mOhm / 6 dibulatkan, termasuk sambungan"))]
    v += [("Konduktivitas sel arah tebal", x, "W/mK", mat("kx", x), 1.0, "0,5x dan 2x nilai baku") for x in (0.26, 1.04)]
    v += [("Konduktivitas sel dalam bidang", x, "W/mK", lambda g, P, s, x=x: P["materials"][L].update(ky=x, kz=x), 1.0, "0,5x dan 1,5x nilai baku") for x in (13.3, 39.9)]
    v += [("Kalor jenis sel", x, "J/kgK", mat("cp", x), 1.0, "Rentang numerik di sekitar 1106 J/kgK") for x in (900.0, 1300.0)]
    v += [("Massa sel sesuai datasheet LF22K", 628, "g", mat("rho", 0.628 / 208780e-9), 1.0, "Datasheet 628 g; CAD setara 456 g")]
    v += [("Temperatur lingkungan", d, "K terhadap baku", amb(d), 1.0, "Tidak diukur") for d in (-5.0, 5.0, 10.0)]
    v += [("Temperatur awal model", d, "K terhadap baku", ini(d), 1.0, "Variasi numerik seluruh domain, tanpa nilai ketidakpastian terukur") for d in (-5.0, 5.0)]
    v += [("Konduktansi kontak sel-lantai", x, "W/m2K", par("tcc_cell_floor_W_m2K", x), 1.0, "Kontak kering s.d. pasta termal") for x in (50.0, 100.0, 500.0, 2000.0)]
    v += [("Koefisien perpindahan panas luar", x, "W/m2K", par("h_external_W_m2K", x), 1.0, "Konveksi alami + radiasi") for x in (4.0, 12.0, 20.0)]
    v += [("Batas adiabatik (bukan kondisi alat)", 0, "W/m2K", par("h_external_W_m2K", 1e-12), 1.0, "Skenario batas")]
    v += [("Konveksi pada dasar evaporator", 8, "W/m2K", par("h_bottom_W_m2K", 8.0), 1.0, "Baku: dasar adiabatik")]
    v += [("Konduktivitas efektif celah udara", f, "x baku", gap(f), 1.0, "Ketidakpastian Nu dan emisivitas") for f in (0.5, 2.0)]
    v += [("Arus discharge", f, "x baku", none, f * f, "Galat arus belum diketahui") for f in (0.95, 1.05)]
    v += [("Tebal dinding evaporator", x, "mm", lambda g, P, s, x=x: g.update(wall=x), 1.0, "1,5 mm = spesifikasi; 2 mm = CAD") for x in (1.0, 1.5, 3.0)]
    v += [("Jarak antarsel", x, "mm", space(x), 1.0, "19 mm = spesifikasi; 23 mm = CAD") for x in (15.0, 19.0, 27.0)]
    return v


def run_variant(i, fn, scale, h=HS, dt=DTS):
    s = dict(cases()[i]); g, P = pack.defaults(); g = dict(g); base = s["T0"]
    fn(g, P, s); m = setup(s, P, g, h); t, I, Q = pack.read_input(s["input"])
    col, A, info, _ = pack.solve(m, t, I, Q * scale, s["T0"], dt)
    return metrics(col, A, info, s["T0"]), info, s


def sensitivity(i):
    _, I, W = pack.read_input(cases()[i]["input"])
    if not np.allclose(W, .004 * I[:,None]**2):
        raise ValueError("Variasi R terpasang hanya untuk acuan 4 mOhm seragam. Sesuaikan penskalaan.")
    rows = []; b = None
    for name, val, unit, fn, scale, basis in variants(i):
        M, info, s = run_variant(i, fn, scale); b = b or (M, info)
        rows.append([i, name, val, unit, basis, info["Tmaks_sel_C"], info["Tmaks_sel_C"] - b[1]["Tmaks_sel_C"]] + M + [100 * (M[0] / b[0][0] - 1)])
        print("%-40s %8g %-16s Tmaks %.3f (%+.3f) naik %.3f antarsel %.4f" % (name, val, unit, rows[-1][5], rows[-1][6], M[0], M[2]), flush=True)
    table(os.path.join(R, "12_Sensitivity_Analysis", "Python_FVM_sensitivitas_%s.csv" % i),
          ["Skenario", "Parameter", "Nilai", "Satuan", "Dasar_rentang", "Tmaks_C", "Perubahan_Tmaks_K"] + MET + ["Perubahan_kenaikan_maks_persen"], rows)


def cooling(i):
    """Studi parametrik kelompok B. Bukan unjuk kerja LHP hasil ukur."""
    rows = []; T = pack.defaults()[1]
    par = lambda **k: (lambda g, P, s: P.update(k))

    def gapk(v):
        def fn(g, P, s): P["materials"]["Air_Gap_Chamber"]["k"] = v
        return fn
    V = [("h sisi jaket", x, "W/m2K", par(h_lhp_W_m2K=x)) for x in (10., 25., 50., 100., 200., 500., 1000., 2000., 5000.)]
    V += [("Temperatur fluida", d, "K terhadap lingkungan", lambda g, P, s, d=d: s.update(Tfluid=T["T_fluid_C"] + d)) for d in (-5., 0., 5.)]
    V += [("Konduktansi kontak sel-lantai", x, "W/m2K", par(tcc_cell_floor_W_m2K=x)) for x in (100., 250., 500., 1000., 5000.)]
    V += [("Konduktivitas pengisi celah sel", x, "W/mK", gapk(x)) for x in (0.092, 0.3, 1.0, 3.0)]
    for name, val, unit, fn in V:
        M, info, s = run_variant(i, fn, 1.0); rows.append([i, name, val, unit, info["Tmaks_sel_C"]] + M)
        print("%-34s %8g %-22s Tmaks %.3f naik %.3f" % (name, val, unit, info["Tmaks_sel_C"], M[0]), flush=True)
    table(os.path.join(R, "12_Sensitivity_Analysis", "Python_FVM_parametrik_pendinginan_%s.csv" % i),
          ["Skenario", "Parameter", "Nilai", "Satuan", "Tmaks_C"] + MET, rows)


if __name__ == "__main__":
    k = sys.argv[1]; a = sys.argv[2] if len(sys.argv) > 2 else ""
    if k == "skenario": scenario([v for v in a.split("+") if v])
    else: dict(grid=grid_study, waktu=time_study, sensitivitas=sensitivity, pendinginan=cooling)[k](a)
