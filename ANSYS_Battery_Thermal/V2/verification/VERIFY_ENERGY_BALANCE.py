"""Neraca energi semua run V2, pembacaan ulang neraca ANSYS V1, dan pemeriksaan manual dengan model lumped.

  python verification/VERIFY_ENERGY_BALANCE.py      -> verification/neraca_energi.csv, verification/pemeriksaan_lumped.csv"""
import csv, glob, json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); V2 = os.path.dirname(HERE); sys.path.insert(0, os.path.join(V2, "config"))
from model_v2 import *


def baca(p): r = list(csv.reader(open(p, encoding="utf-8-sig"))); return dict(zip(r[0], np.array(r[1:], float).T))


def neraca():
    """Dua pemeriksaan per run: jumlah suku energi, dan suku energi yang dihitung ulang dari suhu rata-rata serta arus mentah."""
    B = []; SC = json.load(open(os.path.join(V2, "config", "scenarios.json"), encoding="utf-8"))["skenario"]
    for p in sorted(glob.glob(os.path.join(V2, "results", "*", "F?M", "*", "riwayat_waktu.csv"))):
        sk, sol, tag = p.split(os.sep)[-4:-1]; a = baca(p); i = json.load(open(os.path.join(os.path.dirname(p), "ringkasan.json"), encoding="utf-8")); c = konfigurasi(i.get("perubahan", {})); g = lambda k: float(a[k][-1]) if k in a else 0.0; T0 = c["suhu"]["T0_C"]
        t, I, P = sumber(c, SC[sk]["masukan"]); E0 = 6 * float(np.sum(np.diff(t) * (P[1:] + P[:-1]) / 2)); E = [g("E_%s_J" % k) for k in ("sumber", "sel", "evaporator", "udara", "cairan", "lingkungan", "pendingin")]; sisa = E[0] - sum(E[1:])
        L = c["material"]["LFP_Cell_Effective"]; Es = sum(L["rho"] * L["cp"] * Geo(c).v_sel * (a["Tavg_Cell%d_C" % k][-1] - T0) for k in range(1, 7)); rs = abs(sisa) / E[0]; r0 = abs(E[0] - E0) / E0; r1 = abs(Es - E[1]) / E[1]
        B.append([sk, sol + " Python", tag, *["%.3f" % v for v in E], "%.4g" % sisa, "%.3g" % (100 * rs), "%.3g" % (100 * r0), "%.3g" % (100 * r1), "PASS" if rs < 1e-4 and r0 < 2e-3 and r1 < 1e-3 else "FAIL"])
    e = json.load(open(os.path.join(V2, "audit", "hasil_audit_v1.json"), encoding="utf-8"))["energi_akhir"]
    B.append(["S01_A", "ANSYS Mechanical 2024 R1", "V1, dari file.rth", "%.3f" % e["sumber_langkah_J"], "%.3f" % e["sel_J"], "%.3f" % e["evaporator_J"], "%.3f" % e["udara_J"], "0", "%.3f" % e["keluar_J"], "0", "%.4g" % e["sisa_J"], "%.3g" % e["sisa_persen"], "%.3g" % (100 * abs(e["sumber_langkah_J"] / e["sumber_eksak_J"] - 1)), "", "PASS" if abs(e["sisa_persen"]) < 0.5 else "FAIL"]); B.append(["S01_A", "ANSYS V2", "-"] + [""] * 11 + ["NOT_RUN"])
    with open(os.path.join(HERE, "neraca_energi.csv"), "w", newline="", encoding="utf-8-sig") as f: w = csv.writer(f); w.writerow(["Skenario", "Solver", "Run", "E_sumber_J", "E_sel_J", "E_evaporator_J", "E_udara_J", "E_cairan_J", "E_lingkungan_J", "E_pendingin_J", "Sisa_J", "Sisa_persen", "Beda_sumber_dari_CSV_persen", "Beda_Esel_dari_suhu_rata_persen", "Status"]); w.writerows(B)
    return B


def lumped():
    """Tiga tingkat pemeriksaan tangan dengan parameter yang sama dengan model 3D."""
    c = konfigurasi(); G = Geo(c); m = c["material"]; K, RC = material(c, G); ku = k_udara(c, G); t, I, P = sumber(c, "S01_2WW.csv"); E = 6 * float(np.sum(np.diff(t) * (P[1:] + P[:-1]) / 2)); rms = float(np.sqrt(np.sum(np.diff(t) * (I[1:] ** 2 + I[:-1] ** 2) / 2) / t[-1]))
    mm = 1e-3; V = {n: v["volume_mm3"] * 1e-9 for n, v in ((b["nama"], b) for b in json.load(open(os.path.join(V2, "geometry", "simplified", "BODY_TABLE_V2.json")))["benda"])}; Vcu = sum(v for n, v in V.items() if n.startswith("Cu_")); Vud = sum(v for n, v in V.items() if n.startswith("Air_"))
    L, S = m["LFP_Cell_Effective"], m["Copper_Evaporator"]; Cs = 6 * G.v_sel * L["rho"] * L["cp"]; Cc = Vcu * S["rho"] * S["cp"]; Cu = Vud * c["udara"]["rho"] * c["udara"]["cp"]; A = 2 * (2 * G.X + 2 * G.Z) * mm * (G.ytop + G.t) * mm + 4 * G.X * G.Z * mm * mm; h = c["batas"]["h_luar_W_m2K"]; Ak = 22 * 65 * mm * mm
    Rk = 1 / (c["kontak"]["sel_lantai_W_m2K"] * Ak * 6); Rd = G.hs * mm / (3 * L["k"][1] * Ak * 6); Hs = G.hs * mm; g = lambda i, a, l: ku[i] * a / (l * mm)
    Gu = g(SIDE, 12 * 22 * mm * Hs, G.L["samping"]) + g(ENDL, 65 * mm * Hs, G.L["ujung_kiri"]) + g(ENDR, 65 * mm * Hs, G.L["ujung_kanan"]) + g(HEAD, 6 * Ak, G.L["atas"]); Gt = 1 / (Rk + Rd) + Gu
    e = np.linspace(0, t[-1], int(round(t[-1])) + 1); dt = e[1]; ku_ = np.r_[0, np.cumsum(np.diff(t) * (P[1:] + P[:-1]) / 2)]; q = 6 * np.diff(np.interp(e, t, ku_)) / dt; x = np.zeros(2); y = 0.0; X = []; M = np.linalg.inv(np.array([[Cs / dt + Gt, -Gt], [-Gt, Cc / dt + Gt + h * A]]))
    for v in q: x = M @ np.array([Cs * x[0] / dt + v, Cc * x[1] / dt]); y = (y * Cs / dt + v) / (Cs / dt); X.append(x.copy())
    X = np.array(X); F = json.load(open(os.path.join(V2, "results", "S01_A", "FEM", "M04", "ringkasan.json"), encoding="utf-8")); V = json.load(open(os.path.join(V2, "results", "S01_A", "FVM", "M05", "ringkasan.json"), encoding="utf-8")); a3, c3 = F["kenaikan_rata_akhir_K"], F["kenaikan_evaporator_akhir_K"]
    b = [("Arus puncak", I.max(), "A", ""), ("Arus RMS seluruh durasi", rms, "A", ""), ("Panas puncak per sel, I2R", I.max() ** 2 * c["listrik"]["R_sel_ohm"], "W", "R = 4 mOhm, asumsi"), ("Sumber volumetrik puncak q = P/V", I.max() ** 2 * c["listrik"]["R_sel_ohm"] / G.v_sel, "W/m3", ""), ("Energi panas enam sel, integral I2R", E, "J", ""), ("Kontrol: 6 R I_rms^2 t", 6 * c["listrik"]["R_sel_ohm"] * rms ** 2 * t[-1], "J", "Harus sama dengan baris di atas"),
         ("Kapasitas panas enam sel", Cs, "J/K", "rho V cp"), ("Kapasitas panas tembaga", Cc, "J/K", "rho V cp"), ("Kapasitas panas udara", Cu, "J/K", "Diabaikan pada model lumped"), ("Kenaikan sel bila adiabatik", E / Cs, "K", "Batas atas, tidak ada panas keluar dari sel"), ("Kenaikan bila sel dan tembaga menyatu", E / (Cs + Cc), "K", "Batas bawah tanpa kehilangan ke lingkungan"),
         ("Resistansi kontak enam sel ke lantai", Rk, "K/W", "1/(h A)"), ("Resistansi konduksi dalam sel", Rd, "K/W", "H/(3 k A), sumber merata"), ("Konduktansi jalur udara", Gu, "W/K", "Sisi, ujung, dan atas"), ("Konduktansi total sel ke evaporator", Gt, "W/K", ""), ("Konduktansi luar h A", h * A, "W/K", ""), ("Konstanta waktu sel ke evaporator", Cs / Gt, "s", "Sebanding dengan durasi uji 1243 s, jadi belum tunak"), ("Kenaikan rata-rata sel akhir, lumped 2 simpul", X[-1, 0], "K", "Model 3D: FEM %.4f, FVM %.4f" % (a3, V["kenaikan_rata_akhir_K"])), ("Kenaikan evaporator akhir, lumped 2 simpul", X[-1, 1], "K", "Model 3D: FEM %.4f, FVM %.4f" % (c3, V["kenaikan_evaporator_akhir_K"]))]
    u = [("Energi: integral = RMS", abs(b[4][1] / b[5][1] - 1) < 1e-9), ("Lumped sel dalam 5% dari FEM 3D", abs(X[-1, 0] / a3 - 1) < 0.05), ("Lumped evaporator dalam 10% dari FEM 3D", abs(X[-1, 1] / c3 - 1) < 0.10), ("Hasil 3D di antara dua batas", E / (Cs + Cc) < a3 < E / Cs)]
    with open(os.path.join(HERE, "pemeriksaan_lumped.csv"), "w", newline="", encoding="utf-8-sig") as f: w = csv.writer(f); w.writerow(["Besaran", "Nilai", "Satuan", "Catatan"]); w.writerows([[n, "%.6g" % v, s, k] for n, v, s, k in b]); w.writerow([]); w.writerow(["Pemeriksaan", "Status"]); w.writerows([[n, "PASS" if o else "FAIL"] for n, o in u])
    return b, u


if __name__ == "__main__":
    B = neraca(); r = [x for x in B if x[-1] in ("PASS", "FAIL")]; print("Neraca energi: %d dari %d PASS, sisa terbesar Python %s persen, ANSYS V1 %s persen" % (sum(x[-1] == "PASS" for x in r), len(r), max((x[11] for x in r if "ANSYS" not in x[1]), key=float), r[-1][11])); [print("  FAIL", x) for x in r if x[-1] == "FAIL"]
    b, u = lumped(); [print("  %-46s %12.6g %-6s %s" % x) for x in b]; [print("PASS" if o else "FAIL", n) for n, o in u]; sys.exit(any(x[-1] == "FAIL" for x in B) or not all(o for _, o in u))
