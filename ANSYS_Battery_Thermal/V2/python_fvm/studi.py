"""Studi parametrik V2 dengan FVM. Tiap studi menulis satu CSV; satu proses supaya kernel tidak dikompilasi ulang.

  python studi.py bertahap | waktu | sensitivitas | varian | pendinginan   [--utas 8]"""
import csv, os, sys, time
import numpy as np
import numba
numba.set_num_threads(min(int(sys.argv[sys.argv.index("--utas") + 1]) if "--utas" in sys.argv else 8, numba.config.NUMBA_NUM_THREADS))
from jalankan_fvm import *
V1 = {"geometri.celah": 23.0, "geometri.pipa_y_sisi": [], "geometri.tutup_z1": 52.5, "kontak.tutup_cincin_W_m2K": 1e5, "udara.k_tetap": {"ruang": 0.092, "atas": 0.22, "jaket": 0.18}}
KEL = ["volume_kendali", "dt_s", "kenaikan_maks_K", "t_maks_s", "sel_terpanas", "kenaikan_rata_akhir_K", "kenaikan_evaporator_akhir_K", "beda_antarsel_akhir_K", "beda_dalam_sel_maks_K", "fluks_dasar_rata_akhir_Wm2", "fluks_dasar_maks_akhir_Wm2", "E_sumber_J", "E_sel_J", "E_evaporator_J", "E_udara_J", "E_lingkungan_J", "E_pendingin_J", "sisa_energi_maks_relatif", "massa_sel_kg", "massa_tembaga_kg", "mutu_min", "mutu_rata", "waktu_hitung_s"]


def kasus(ubah, level="M02", dt=5.0, detail=False, simpan=None, skenario="S01_A"):
    SC = json.load(open(os.path.join(V2, "config", "scenarios.json"), encoding="utf-8"))["skenario"][skenario]; u = dict(SC.get("ubah", {})); u.update(ubah); c = konfigurasi(u); m = bangun(c, c["mesh"][level], detail); R, info, F, e = hitung(m, c, SC["masukan"], dt)
    if simpan:
        D = os.path.join(V2, "results", skenario, "FVM", simpan); os.makedirs(D, exist_ok=True); np.savetxt(os.path.join(D, "riwayat_waktu.csv"), R, "%.8g", ",", header=",".join(KOLOM), comments=""); info.update(skenario=skenario, level=level, perubahan=u, detail_terminal_kabel=detail); json.dump(info, open(os.path.join(D, "ringkasan.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    return info, R


def tulis(path, kepala, baris):
    p = os.path.join(V2, path); os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", newline="", encoding="utf-8-sig") as f: w = csv.writer(f); w.writerow(kepala + KEL); w.writerows([b[0] + [("%.7g" % b[1][k]) if isinstance(b[1][k], float) else b[1][k] for k in KEL] for b in baris])


def lapor(n, i): print("%-58s maks %.4f rata %.4f evap %.4f (%.0f s)" % (n, i["kenaikan_maks_K"], i["kenaikan_rata_akhir_K"], i["kenaikan_evaporator_akhir_K"], i["waktu_hitung_s"]), flush=True)


def bertahap():
    """Perubahan V1 ke V2 satu demi satu pada solver dan mesh yang sama."""
    A = dict(V1); T = [("0. Geometri dan parameter V1", dict(A), "tahap0_setara_V1")]; A.pop("geometri.celah"); T.append(("1. Celah antarsel 23 menjadi 19 mm", dict(A), None)); A.pop("geometri.pipa_y_sisi"); T.append(("2. Pipa sumbu dan lubang sekat", dict(A), None)); A.pop("geometri.tutup_z1"); A.pop("kontak.tutup_cincin_W_m2K"); T.append(("3. Tutup terpisah dengan celah 5 mm", dict(A), None)); A.pop("udara.k_tetap"); T.append(("4. k efektif udara dihitung per celah (V2)", dict(A), None)); out = []
    for n, u, s in T: i, _ = kasus(u, "M03", simpan=s); out.append(([n], i)); lapor(n, i)
    i, _ = kasus({}, "M03", detail=True, simpan="detail_terminal_kabel"); out.append((["5. V2 ditambah terminal dan kabel AWG 10"], i)); lapor(out[-1][0][0], i); tulis("verification/bertahap_V1_ke_V2.csv", ["Tahap"], out)


def waktu():
    out = []
    for dt in (40, 20, 10, 5, 2.5, 1.0): i, _ = kasus({}, "M02", dt=dt, simpan="dt_%g" % dt); out.append((["%g" % dt], i)); lapor("dt %g s" % dt, i)
    tulis("timestep_study/studi_waktu_FVM.csv", ["dt_nominal_s"], out)


SENS = [("Resistansi internal sel (mOhm)", "listrik.R_sel_ohm", 0.003, 0.007, 1e3, "3 = batas DC datasheet LF22K; 7 = lereng V-I pack S06 dibagi enam, termasuk sambungan"), ("Arus (skala)", "listrik.skala_arus", 0.95, 1.05, 1, "Ketidakpastian sensor arus belum dikalibrasi, dicoba 5 persen"), ("Massa jenis sel (kg/m3)", "material.LFP_Cell_Effective.rho", 1800.0, 2400.0, 1, "1800 = 618 g / 347 mL (datasheet LF22K)"), ("Kalor jenis sel (J/kgK)", "material.LFP_Cell_Effective.cp", 900.0, 1300.0, 1, "Rentang literatur LFP"),
        ("k sel dalam bidang (W/mK)", "k_bidang", 15.0, 35.0, 1, "Rentang literatur LFP"), ("k sel arah tebal (W/mK)", "k_tebal", 0.3, 1.2, 1, "Rentang literatur LFP"), ("Kontak sel ke lantai (W/m2K)", "kontak.sel_lantai_W_m2K", 50.0, 2000.0, 1, "Asumsi; tekanan dan pelapis tidak diketahui"), ("Suhu lingkungan (C), suhu awal tetap 20,71", "suhu.T_lingkungan_C", 19.71, 21.71, 1, "Asumsi beda 1 K"), ("Koefisien luar h (W/m2K)", "batas.h_luar_W_m2K", 4.0, 12.0, 1, "Konveksi alami dan radiasi"), ("Koefisien dasar kotak (W/m2K)", "batas.h_dasar_W_m2K", 0.0, 8.0, 1, "Baku adiabatik"),
        ("Celah samping sel ke dinding (mm)", "samping", 2.0, 20.0, 1, "2 = clearance pada brief; CAD 20"), ("Celah antarsel (mm)", "geometri.celah", 16.0, 23.0, 1, "16 = metadata sesi S06; 23 = V1"), ("Tebal pelat evaporator (mm)", "geometri.tebal", 1.5, 2.1, 1, "1,5 = brief; 2,1 = gambar kerja"), ("k efektif udara (skala)", "udara.skala_k", 0.5, 1.5, 1, "Emisivitas dan konveksi celah tidak diukur"), ("Kontak tutup ke cincin (W/m2K)", "kontak.tutup_cincin_W_m2K", 10.0, 1e5, 1, "10 = tutup longgar; 100000 = menyatu")]


def ubah_sens(k, v):
    if k == "k_bidang": return {"material.LFP_Cell_Effective.k": [0.52, v, v]}
    if k == "k_tebal": return {"material.LFP_Cell_Effective.k": [v, 26.6, 26.6]}
    if k == "samping": z = 65.0 + 2 * v; return {"geometri.ruang_z": z, "geometri.luar_z": z + 104.0, "geometri.tutup_z0": -z / 2, "geometri.tutup_z1": z / 2 - min(5.0, v / 2)}
    return {k: v}


def sensitivitas():
    b, _ = kasus({}, simpan="acuan_M02"); out = [(["Acuan", "", "", "", ""], b)]; lapor("Acuan", b)
    for n, k, lo, hi, s, note in SENS:
        for lab, v in (("bawah", lo), ("atas", hi)):
            i, _ = kasus(ubah_sens(k, v)); d = 100 * (i["kenaikan_maks_K"] / b["kenaikan_maks_K"] - 1); out.append(([n, lab, "%g" % (v * s), "%+.2f" % d, note], i)); lapor("%s = %g (%+.1f%%)" % (n, v * s, d), i)
    tulis("sensitivity/sensitivitas_S01_A.csv", ["Parameter", "Sisi", "Nilai", "Perubahan_kenaikan_maks_persen", "Dasar_rentang"], out)


def varian():
    out = []
    for n, u, det in (("V2 acuan, celah 19 mm", {}, False), ("Celah 16 mm (metadata sesi S06)", {"geometri.celah": 16.0}, False), ("Celah 18 mm", {"geometri.celah": 18.0}, False), ("Celah 20 mm", {"geometri.celah": 20.0}, False), ("Celah 22 mm", {"geometri.celah": 22.0}, False), ("Celah 23 mm (V1)", {"geometri.celah": 23.0}, False), ("Lapisan elektroda menghadap z", {"material.LFP_Cell_Effective.k": [26.6, 26.6, 0.52]}, False), ("Jaket berisi aseton cair setinggi 60%", {"cairan": {"tinggi_mm": 116.0, "rho": 784.0, "cp": 2160.0, "k": 3.0}}, False), ("Jaket berisi aseton cair setinggi 30%", {"cairan": {"tinggi_mm": 58.0, "rho": 784.0, "cp": 2160.0, "k": 3.0}}, False)): i, _ = kasus(u, detail=det); out.append(([n], i)); lapor(n, i)
    tulis("sensitivity/varian_S01_A.csv", ["Varian"], out)


def pendinginan():
    out = []
    for h in (10.0, 50.0, 100.0, 500.0, 1000.0, 5000.0):
        i, _ = kasus({"batas.h_lhp_W_m2K": h}, skenario="S01_B", simpan="h_%g" % h); out.append((["%g" % h, "20.71"], i)); lapor("B, h = %g" % h, i)
    for T in (18.71, 22.71): i, _ = kasus({"suhu.T_fluida_C": T}, skenario="S01_B"); out.append((["500", "%g" % T], i)); lapor("B, h = 500, T fluida %g" % T, i)
    tulis("sensitivity/pendinginan_parametrik_S01_B.csv", ["h_pendingin_W_m2K", "T_fluida_C"], out)


if __name__ == "__main__":
    t0 = time.time(); globals()[sys.argv[1]](); print("selesai %.0f s" % (time.time() - t0))
