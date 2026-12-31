"""Susun tabel studi V3 dari hasil yang benar-benar ada. Level tanpa hasil ditulis NOT_RUN atau PENDING_RESOURCES, tidak diisi perkiraan.
  python mesh_independence/SUSUN_STUDI.py
Keluaran: mesh_independence/{studi_mesh,kebebasan_mesh,gci}.csv, timestep_independence/studi_waktu.csv, verification/{perbandingan_solver,sensitivitas,neraca_energi,model_lumped}.csv, mechanical/acuan_v3.json"""
import csv, glob, json, os, sys
import numpy as np
V3 = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(V3, "config")); import model_v3 as m3; mv = m3.mv; sys.path.insert(0, os.path.join(m3.V2, "verification")); from COMPARE_ANSYS_FEM_FVM import riwayat, rekap, metrik
KU = ("kenaikan_maks_K", "kenaikan_rata_akhir_K", "kenaikan_evaporator_akhir_K"); NM = ("Maksimum sel", "Rata-rata sel", "Rata-rata evaporator"); LV = m3.baca("config", "mesh_levels.json")["level"]; BT = m3.baca("config", "resource_limits.json"); T0 = 20.71
D = lambda *p: os.path.join(V3, "results", *p)
# Laptop tertidur 1354 s (31-12-2026, 12:25:49 sampai 12:48:23, log Windows) saat run ini. ringkasan.json tetap mencatat waktu mentah.
TIDUR = {("FVM", "M06", 3556.1): 1354}


def info(*p): f = D(*p, "ringkasan.json"); return json.load(open(f, encoding="utf-8")) if os.path.exists(f) else None
def tulis(f, kepala, isi):
    with open(os.path.join(V3, *f.split("/")), "w", newline="", encoding="utf-8-sig") as h: w = csv.writer(h); w.writerow(kepala); w.writerows(isi)
    print("%-48s %d baris" % (f, len(isi)))
g = lambda v, n=5: "" if v is None else "%.*f" % (n, v)


def ansys():
    """Run ANSYS V3 dari komputer berlisensi: APDL (info.json) dan Workbench. -> [(jenis, nama, level, dt, arus, simpul, elemen, t, maks, rata, evap)]"""
    R = []
    for f in sorted(glob.glob(D("S01_A", "ANSYS_APDL", "*", "rekap.csv"))):
        i = json.load(open(os.path.join(os.path.dirname(f), "info.json"), encoding="utf-8-sig")); R.append(("APDL", os.path.basename(os.path.dirname(f)), i["level"], float(i["dt_s"]), i["arus"], i["simpul"], i["elemen"], rekap(f)))
    for f in sorted(glob.glob(D("S01_A", "ANSYS", "*", "rekap.csv"))):
        n = os.path.basename(os.path.dirname(f)); q = os.path.join(V3, "mesh_independence", "ansys", n, "mesh_per_benda.csv"); m = list(csv.DictReader(open(q))) if os.path.exists(q) else []; R.append(("Workbench", n, "", 5.0, "CURRENT_JK_BMS", sum(int(r["Simpul"]) for r in m) or None, sum(int(r["Elemen"]) for r in m) or None, rekap(f)))
    return R


def gci(h, f):
    """Tiga mesh, h dari halus ke kasar. -> orde, ekstrapolasi, GCI halus (%), catatan. Celik dkk. 2008, faktor keamanan 1,25."""
    h1, h2, h3 = h; f1, f2, f3 = f; r21, r32 = h2 / h1, h3 / h2; e21, e32 = f2 - f1, f3 - f2
    if abs(e21) < 1e-6 or abs(e32) < 1e-6: return None, f1, 0.0, "Selisih di bawah ketelitian solver"
    s = np.sign(e32 / e21); p = 2.0
    if s < 0: return None, None, None, "Tidak monoton, GCI tidak berlaku"
    for _ in range(200): q = np.log((r21 ** p - s) / (r32 ** p - s)); p = .5 * p + .5 * abs(np.log(abs(e32 / e21)) + q) / np.log(r21)
    if not .5 <= p <= 4: return p, None, None, "Orde teramati di luar 0,5 sampai 4, GCI tidak dilaporkan"
    x = f1 + (f1 - f2) / (r21 ** p - 1); return p, x, 125 * abs((f1 - f2) / f1) / (r21 ** p - 1), "Berlaku"


def mesh(A):
    B, K, G = [], [], []; ukuran = lambda n: 1e3 * (14235408e-9 / n) ** (1 / 3)
    for s in ("FEM", "FVM", "ANSYS APDL"):
        P = {}
        for l in LV:
            n = LV[l]["FEM" if s != "FVM" else "FVM"]["elemen"]
            if s == "ANSYS APDL":
                a = [q for q in A if q[0] == "APDL" and q[2] == l and q[3] == 5 and q[4] == "CURRENT_JK_BMS"]
                if a: _, _, _, _, _, si, el, r = a[-1]; P[l] = (el, [r[1].max(), r[2][-1], r[3][-1]]); B.append([s, l, n, el, si, g(ukuran(el), 3)] + [""] * 4 + [g(v) for v in P[l][1]] + [""] * 3 + ["PASS"])
                else: B.append([s, l, n, "", "", ""] + [""] * 10 + ["NOT_RUN"])
                continue
            i = info("S01_A", s, l)
            if not i:
                but = n * (2900 if s == "FEM" else 310) / 1e9; B.append([s, l, n, "", "", g(ukuran(n), 3)] + [""] * 10 + ["PENDING_RESOURCES" if but > BT["komputer_ini"]["ram_bisa_dipakai_GB"] else "NOT_RUN"]); continue
            e = i.get("volume_kendali") or i["elemen"]; P[l] = (e, [i[k] for k in KU]); B.append([s, l, n, e, i.get("simpul", e), g(ukuran(e), 3), g(i["mutu_min"], 4), g(i["mutu_rata"], 4), g(i.get("jacobian_terskala_min"), 3), g(i.get("rasio_aspek_maks"), 1), *[g(i[k]) for k in KU], g(i["ram_puncak_GB"], 2), g(i["waktu_total_s"] - TIDUR.get((s, l, i["waktu_total_s"]), 0), 0), "%.1e" % i["sisa_energi_maks_relatif"], "PASS"])
        L = list(P)
        for a, b in zip(L, L[1:]): e = [P[b][1][k] - P[a][1][k] for k in range(3)]; m = max(map(abs, e)); K.append([s, "%s ke %s" % (a, b), *[g(v) for v in e], g(100 * abs(e[0]) / P[b][1][0], 2), "PASS" if m <= .01 else "FAIL", "PASS" if m <= .005 else "FAIL"])
        if len(L) >= 3:
            for k in range(3): p, x, q, c = gci([ukuran(P[l][0]) for l in L[:-4:-1]], [P[l][1][k] for l in L[:-4:-1]]); G.append([s, " ".join(L[-3:]), NM[k], g(p, 2), g(P[L[-1]][1][k]), g(x), g(q, 3), c])
        else: G.append([s, "", "Semua besaran", "", "", "", "", "NOT_RUN: butuh tiga level"])
    tulis("mesh_independence/studi_mesh.csv", ["Solver", "Level", "Target_konfigurasi", "Elemen", "Simpul_atau_volume", "Ukuran_setara_mm", "Mutu_min", "Mutu_rata", "Jacobian_min", "Rasio_aspek_maks", *[n.replace(" ", "_") + "_K" for n in NM], "RAM_puncak_GB", "Waktu_s", "Sisa_energi_relatif", "Status"], B)
    tulis("mesh_independence/kebebasan_mesh.csv", ["Solver", "Perubahan", *["Beda_" + n.replace(" ", "_") + "_K" for n in NM], "Beda_maks_persen", "Batas_0.01_K", "Batas_0.005_K"], K); tulis("mesh_independence/gci.csv", ["Solver", "Level", "Besaran", "Orde_teramati", "Nilai_terhalus_K", "Ekstrapolasi_K", "GCI_halus_persen", "Keterangan"], G)


def waktu(A):
    B = []
    for s, l in (("FVM", "M02"), ("FEM", "M01"), ("ANSYS APDL", "M01")):
        P = {}
        for d in (20, 10, 5, 2.5, 1):
            if s == "ANSYS APDL": a = [q for q in A if q[0] == "APDL" and q[2] == l and q[3] == d and q[4] == "CURRENT_JK_BMS"]; v = [a[-1][7][1].max(), a[-1][7][2][-1], a[-1][7][3][-1]] if a else None; w = None
            else: i = info("S01_A", s, l if d == 5 else "dt_%g" % d); v = [i[k] for k in KU] if i else None; w = i["waktu_total_s"] if i else None
            P[d] = v; B.append([s, l, d, *([g(q) for q in v] if v else [""] * 3), g(w, 0), d, v])
        for b in B[-5:]: a = P[1]; b[7:] = ["" if not (a and b[8]) else g(max(abs(x - y) for x, y in zip(a, b[8]))), "NOT_RUN" if not b[8] else "" if not a else "PASS" if max(abs(x - y) for x, y in zip(a, b[8])) <= .005 else "FAIL"]
    tulis("timestep_independence/studi_waktu.csv", ["Solver", "Level_mesh", "dt_maks_s", *[n.replace(" ", "_") + "_K" for n in NM], "Waktu_hitung_s", "Beda_maks_terhadap_1_s_K", "Status_batas_0.005_K"], B)


def solver(A, acu):
    H = []; fe, fv = [(max((l for l in LV if info("S01_A", s, l)), default=None)) for s in ("FEM", "FVM")]; FE, FV = riwayat(D("S01_A", "FEM", fe, "riwayat_waktu.csv")), riwayat(D("S01_A", "FVM", fv, "riwayat_waktu.csv")); en = lambda s, l: "%.1e" % info("S01_A", s, l)["sisa_energi_maks_relatif"]
    def b(nama, uji, a, e, ket):
        for k in (1, 2, 3): m = metrik(np.interp(a[0], uji[0], uji[k]), a[k], a[0]); H.append([nama, NM[k - 1], len(a[0]), g(m[0]), g(m[1]), g(m[3]), g(m[5]), g(m[6], 1), e, "PASS" if m[3] <= .02 else "FAIL", ket])
    b("FEM %s terhadap FVM %s" % (fe, fv), FE, FV, en("FEM", fe), "Mesh, diskretisasi, dan penyelesai terpisah")
    v2 = sorted(glob.glob(os.path.join(m3.V2, "results", "S01_A", "ANSYS", "*", "rekap.csv")))
    for p in v2: r = rekap(p); [b("%s V3 terhadap ANSYS V2 6 mm" % n, q, r, e, "ANSYS V2 tanpa terminal, mesh campuran 154.522 simpul") for n, q, e in (("FEM " + fe, FE, en("FEM", fe)), ("FVM " + fv, FV, en("FVM", fv)))]
    a = [q for q in A if q[3] == 5 and q[4] == "CURRENT_JK_BMS"]
    for q in a: b("FEM %s terhadap ANSYS V3 %s" % (fe, q[1]), FE, q[7], en("FEM", fe), q[0]); b("FVM %s terhadap ANSYS V3 %s" % (fv, q[1]), FV, q[7], en("FVM", fv), q[0])
    if not a: H.append(["ANSYS V3", "Semua besaran", 0] + [""] * 6 + ["NOT_RUN", "Menunggu run di komputer berlisensi"])
    lp = lumped(FE); b("Model lumped 2 simpul terhadap FEM %s" % fe, lp, FE, "", "Batas 0,02 K tidak dituntut dari model lumped"); [h.__setitem__(9, "INFO") for h in H[-3:]]
    tulis("verification/perbandingan_solver.csv", ["Perbandingan", "Besaran", "Jumlah_waktu", "RMSE_K", "MAE_K", "Galat_maks_K", "Beda_puncak_K", "Beda_waktu_puncak_s", "Sisa_energi_relatif", "Status_batas_0.02_K", "Catatan"], H); return lp


def lumped(FE):
    """Sel dan evaporator sebagai dua massa. Tahanan sel ke tembaga: konduksi tegak sel (H/3kA) seri kontak lantai, sejajar celah udara samping, ujung, dan atas."""
    c = m3.konfigurasi(); G = m3.Geo(c); K, RC = mv.material(c, G); s = c["material"]["LFP_Cell_Effective"]; A0 = 6 * 22e-3 * 65e-3; H = .146; ku = mv.k_udara(c, G); C1 = s["rho"] * s["cp"] * 6 * G.v_sel; m = info("S01_A", "FEM", "M01"); C2 = m["massa_tembaga_kg"] * 385.0
    Gk = 1 / (1 / (c["kontak"]["sel_lantai_W_m2K"] * A0) + H / (3 * s["k"][1] * A0)); Gu = 12 * 22e-3 * H * ku[mv.SIDE] / (G.L["samping"] * 1e-3) + 65e-3 * H * (ku[mv.ENDL] / (G.L["ujung_kiri"] * 1e-3) + ku[mv.ENDR] / (G.L["ujung_kanan"] * 1e-3)) + A0 * ku[mv.HEAD] / (G.L["atas"] * 1e-3)
    G12, Ga = Gk + Gu, c["batas"]["h_luar_W_m2K"] * m["luas_luar_m2"]; t, I, P = m3.sumber(c); P = P * 6 if np.ndim(P) == 1 else P.sum(-1); T = np.zeros((len(t), 2)); 
    for i in range(1, len(t)): d = t[i] - t[i - 1]; q = .5 * (P[i] + P[i - 1]); M = np.array([[C1 / d + G12, -G12], [-G12, C2 / d + G12 + Ga]]); T[i] = np.linalg.solve(M, [C1 / d * T[i - 1, 0] + q, C2 / d * T[i - 1, 1]])
    tulis("verification/model_lumped.csv", ["Besaran", "Nilai", "Satuan"], [["Kapasitas panas enam sel", g(C1, 1), "J/K"], ["Kapasitas panas tembaga", g(C2, 1), "J/K"], ["Konduktansi lewat lantai", g(Gk, 3), "W/K"], ["Konduktansi lewat udara", g(Gu, 3), "W/K"], ["Konduktansi ke lingkungan", g(Ga, 3), "W/K"], ["Kenaikan rata-rata sel, akhir", g(T[-1, 0]), "K"], ["Kenaikan rata-rata evaporator, akhir", g(T[-1, 1]), "K"], ["Batas atas adiabatik tiap sel", g(np.trapezoid(P, t) / C1 if hasattr(np, "trapezoid") else np.trapz(P, t) / C1), "K"]])
    return t, T[:, 0], T[:, 0], T[:, 1]


def sensitivitas():
    J = dict(sens_kontak_50=("Kontak sel ke lantai", "50 W/m2K"), sens_kontak_1000=("Kontak sel ke lantai", "1000 W/m2K"), sens_kontak_2000=("Kontak sel ke lantai", "2000 W/m2K"), sens_clearance_2=("Clearance samping", "2 mm"), sens_h_4=("Konveksi luar", "4 W/m2K"), sens_h_12=("Konveksi luar", "12 W/m2K"), sens_h_dasar_8=("Konveksi dasar kotak", "8 W/m2K"), sens_udara_0p5=("k efektif udara", "x 0,5"), sens_udara_1p5=("k efektif udara", "x 1,5"), sens_celah_konveksi=("Nu celah antarsel dan samping", "1,5"), sens_tanpa_terminal=("Terminal", "dihapus"), sens_R_3=("Resistansi internal sel", "3 mOhm"), sens_R_7=("Resistansi internal sel", "7 mOhm"), arus_INA226=("Sumber arus", "INA226"), geo_AS_BUILT_EXPERIMENT=("Geometri", "AS_BUILT_EXPERIMENT"), geo_DESIGN_VARIATION=("Geometri", "DESIGN_VARIATION")); a = info("S01_A", "FVM", "M02")
    B = [["Acuan", "Kontak 250, clearance 20 mm, h 8, R 4 mOhm, JK BMS", *[g(a[k]) for k in KU], "0.0", "PASS"]]
    for t, (p, v) in J.items(): i = info("S01_A", "FVM", t); B.append([p, v, *([g(i[k]) for k in KU] + ["%+.1f" % (100 * (i[KU[0]] / a[KU[0]] - 1)), "PASS"] if i else [""] * 4 + ["NOT_RUN"])])
    tulis("verification/sensitivitas.csv", ["Parameter", "Nilai", *[n.replace(" ", "_") + "_K" for n in NM], "Perubahan_maks_sel_persen", "Status"], B)


if __name__ == "__main__":
    A = ansys(); mesh(A); waktu(A); sensitivitas(); E = []
    for f in sorted(glob.glob(D("*", "*", "*", "ringkasan.json"))): i = json.load(open(f, encoding="utf-8")); s = f.replace("\\", "/").split("/")[-4:-1]; E.append([*s, *[g(i.get(k), 2) for k in ("E_sumber_J", "E_sel_J", "E_evaporator_J", "E_udara_J", "E_lingkungan_J")], "%.1e" % i["sisa_energi_maks_relatif"], "PASS" if i["sisa_energi_maks_relatif"] < 1e-3 else "FAIL"])
    tulis("verification/neraca_energi.csv", ["Skenario", "Solver", "Kasus", "E_sumber_J", "E_sel_J", "E_evaporator_J", "E_udara_J", "E_lingkungan_J", "Sisa_maks_relatif", "Status_batas_0.1_persen"], E); solver(A, None)
    q = {l: [info("S01_A", "FEM", l)[k] for k in KU] for l in LV if info("S01_A", "FEM", l)}; ac = {"CURRENT_JK_BMS": {**q, "terhalus": q[max(q)]}}; i = info("S01_A", "FVM", "arus_INA226")
    if i: ac["CURRENT_INA226"] = {"terhalus": [i[k] for k in KU]}
    json.dump(ac, open(os.path.join(V3, "mechanical", "acuan_v3.json"), "w"), indent=1)
