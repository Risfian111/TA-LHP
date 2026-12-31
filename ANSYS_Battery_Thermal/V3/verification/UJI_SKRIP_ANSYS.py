"""Uji skrip SpaceClaim, Workbench, dan Mechanical V3 tanpa ANSYS: skrip asli dijalankan IronPython 2.7 di atas objek tiruan bergeometri asli.

  python verification/UJI_SKRIP_ANSYS.py --ipy path/ipy.exe --lib path/Lib      -> verification/uji_skrip_ansys.csv
Yang teruji: alur skrip, pemilihan benda, muka, dan kontak, tabel beban, serta penanganan gangguan. Yang TIDAK teruji: ANSYS itu sendiri."""
import argparse, csv, json, os, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); V3 = os.path.dirname(HERE); U = os.path.join(HERE, "uji_skrip")
ISI = ["geometry/BTMS_LHP_Thermal_Geometry_V3.step", "geometry/BODY_TABLE_V3.json", "geometry/CONTACT_TABLE_V3.json", "geometry/BUILD_SPACECLAIM_V3.py", "mechanical/build_project_v3.wbjn", "mechanical/mechanical_setup_v3.py", "mechanical/post_summary_v3.inp", "materials/material_parameters_v3.json", "thermal_inputs/S01_2WW_JK_BMS.csv", "thermal_inputs/S01_2WW_INA226.csv"]
P_ = json.load(open(os.path.join(V3, "materials", "material_parameters_v3.json"))); ACUAN = P_["acuan"]
# nama: (mode tiruan, teks wajib ada, teks yang tidak boleh ada)
SC = {"STEP normal": ("", ["STEP terbaca: 254 benda", "Komponen RUANG: 41 benda", "Komponen TUTUP: 1 benda", "DONE"], ["FAILED"]), "Kotak batas longgar 0,4 mm": ("longgar", ["STEP terbaca: 254 benda", "DONE"], ["FAILED"]), "Satu benda hilang": ("kurang", ["Terbaca 253 dari 254", "FAILED"], ["DONE"]), "Satu volume bergeser 0,1%": ("volume", ["cocok dengan []", "FAILED"], ["DONE"])}
# nama: (mode tiruan, skenario, mode proyek, variabel lingkungan, wajib ada, tidak boleh ada)
SA, SO = "S01_A", "solve,archive"; LL = ["CEK HASIL LULUS"]; WB = {
    "Normal": ("", SA, SO, {}, ["254 benda, material terpasang", "Automatic untuk 1 benda bebas", "untuk 62 pasangan", "CEK KONTAK LULUS: 62", "MESH AUTO", "langkah=5 [s]", "awal=0.5 [s]", "arsip dibuat", "KELUARAN 14 berkas"] + LL, ["PERINGATAN", "FAILED"]),
    "Mesh saja, lalu berhenti": ("", SA, "mesh", {}, ["Mesh dan model siap", "proyek disimpan", "DONE"], ["SOLVE", "FAILED"]), "Lanjut dari proyek bermesh": ("", SA, "lanjut,archive", {"ADA_PROYEK": "1"}, ["Melanjutkan proyek: 127000 simpul", "CEK KONTAK LULUS: 62", "SOLVE"] + LL, ["FAILED"]), "Lanjut tanpa proyek": ("", SA, "lanjut", {}, ["tidak ada", "FAILED"], ["SOLVE"]),
    "Arus INA226, dt 1 s": ("", SA, SO, {"BT_ARUS": "CURRENT_INA226", "BT_DT": "1"}, ["langkah=1 [s]", "CEK HASIL TIDAK LULUS"], ["FAILED"]), "MultiZone tidak lengkap": ("multizone", SA, SO, {"BT_METODE": "MULTIZONE"}, ["dikembalikan ke Automatic"] + LL, ["FAILED"]),
    "Satu kontak tidak terdeteksi": ("kontak_hilang", SA, SO, {}, ["Kontak belum terdeteksi", "FAILED"], ["SOLVE"]), "Kontak otomatis berlebih": ("kontak_lebih", SA, SO, {}, ["Contact Region 99 dimatikan", "CEK KONTAK LULUS: 62"] + LL, ["FAILED"]), "Nilai kontak tertulis otomatis": ("otomatis", SA, SO, {}, ["konduktansi otomatis", "FAILED"], ["SOLVE"]),
    "Luas muka tidak terbaca": ("luas", SA, SO, {}, ["PERINGATAN: luas muka"] + LL, ["FAILED"]), "Sizing ditolak": ("sizing", SA, SO, {}, ["tidak dipasang"] + LL, ["FAILED"]), "Mutu elemen nol": ("mutu", SA, SO, {}, ["bermutu nol", "FAILED"], ["SOLVE"]), "Mesh melebihi batas profil": ("mesh_besar", SA, SO, {}, ["PENDING_RESOURCES", "proyek disimpan", "FAILED"], ["SOLVE"]), "Profil lebih tinggi": ("mesh_besar", SA, SO, {"BT_PROFIL": "HIGH"}, ["SUMBER DAYA: 1270000 simpul"] + LL, ["FAILED"]),
    "RAM tidak cukup": ("mesh_besar", SA, SO, {"BT_PROFIL": "HIGH", "BT_RAM_BEBAS_GB": "2"}, ["PENDING_RESOURCES: RAM", "proyek disimpan", "FAILED"], ["SOLVE"]), "RAM tidak cukup, dipaksa": ("mesh_besar", SA, SO, {"BT_PROFIL": "HIGH", "BT_RAM_BEBAS_GB": "2", "BT_PAKSA": "1"}, ["tetap dilanjutkan"] + LL, ["FAILED"]),
    "Rekap terpotong": ("putus", SA, SO, {}, ["CEK HASIL tidak dapat dihitung"], LL), "Hasil menyimpang 30%": ("hasil_salah", SA, SO, {}, ["CEK HASIL TIDAK LULUS"], LL), "Solve gagal": ("solve_gagal", SA, SO, {}, ["Gagal solve", "memori tidak cukup", "solver berhenti", "proyek disimpan", "FAILED"], ["CEK HASIL"]), "Lisensi tidak aktif": ("lisensi", SA, SO, {}, ["valid license", "FAILED"], ["material terpasang"]),
    "Kelompok B": ("", "S01_B", SO, {}, ["benda dimatikan", "Pendinginan_parametrik", "CEK KONTAK LULUS: 62"], ["FAILED"]), "Skenario tanpa data": ("", "S02_A", SO, {}, ["PENDING_DATA", "FAILED"], ["material LFP"]), "Geometri belum dibuat": ("", SA, SO, {}, ["Jalankan BUILD_SPACECLAIM_V3.py", "FAILED"], ["material LFP"])}


def siap(induk, k, scdoc=False):
    d = os.path.join(induk, "uji %02d (x86) & spasi" % k); [os.makedirs(os.path.join(d, x)) for x in ("logs", "results", "mechanical/proyek")]
    for f in ISI: q = os.path.join(d, f); os.makedirs(os.path.dirname(q), exist_ok=True); shutil.copyfile(os.path.join(V3, f), q)
    for f in list(ACUAN.values()) + [P_["acuan_ina226"]]:
        q = os.path.join(d, f); os.makedirs(os.path.dirname(q), exist_ok=True); shutil.copyfile(next(p for p in (os.path.join(V3, f), os.path.join(V3, "results", "S01_A", "FVM", "M03", "riwayat_waktu.csv")) if os.path.isfile(p)), q)
    if scdoc: open(os.path.join(d, "geometry", "BTMS_LHP_Thermal_Geometry_V3.scdoc"), "w").close()
    return d


def main():
    p = argparse.ArgumentParser(); p.add_argument("--ipy", required=True); p.add_argument("--lib", required=True); a = p.parse_args(); induk = tempfile.mkdtemp(prefix="uji_ansys_"); baris = []
    baca = lambda f: open(f, encoding="utf-8", errors="replace").read() if os.path.isfile(f) else ""

    def jalan(d, mode, arg, **env):
        e = dict(os.environ, UJI_T=d, UJI_MODE=mode, UJI_GEO=os.path.join(U, "geo_tiruan.json"), UJI_REKAP=os.path.join(U, "rekap_contoh.csv"), IRONPYTHONPATH=a.lib, BT_V3=d, **env); r = subprocess.run([a.ipy] + arg, env=e, capture_output=True, text=True, errors="replace", timeout=100); return r.stdout + r.stderr

    def sc(k, n):
        mode, ada, tidak = SC[n]; d = siap(induk, k); o = jalan(d, mode, [os.path.join(U, "sc_tiruan.py"), "/RunScript=" + os.path.join(d, "geometry", "BUILD_SPACECLAIM_V3.py"), "/Headless=True", "/Splash=False", "/Welcome=False", "/ExitAfterScript=True"]); return "SpaceClaim", n, ada, tidak, o + baca(os.path.join(d, "logs", "spaceclaim_v3.log"))

    def wb(k, n):
        mode, sk, mp, lk, ada, tidak = WB[n]; lk = dict(lk); nama = "UJI%02d" % k; d = siap(induk, k, n != "Geometri belum dibuat"); [open(os.path.join(d, "mechanical", "proyek", nama + ".wbpj"), "w").close() for _ in range(1 if lk.pop("ADA_PROYEK", 0) else 0)]; o = jalan(d, mode, [os.path.join(U, "wb_tiruan.py"), "-B", "-R", os.path.join(d, "mechanical", "build_project_v3.wbjn")], BT_NAME=nama, BT_SKENARIO=sk, BT_MODE=mp, **lk); h = os.path.join(d, "results", sk, "ANSYS", nama)
        return "Workbench", n, ada, tidak, o + "".join(baca(os.path.join(d, "logs", x + "_%s.log" % nama)) for x in ("workbench", "mechanical")) + baca(os.path.join(d, "jejak.txt")) + "KELUARAN %d berkas" % (len(os.listdir(h)) if os.path.isdir(h) else 0)
    try:
        with ThreadPoolExecutor(6) as ex:
            tugas = [ex.submit(sc, i, n) for i, n in enumerate(SC)] + [ex.submit(wb, 50 + i, n) for i, n in enumerate(WB)]
            for t in tugas:
                b, n, ada, tidak, o = t.result(); kurang = [x for x in ada if x not in o]; lebih = [x for x in tidak if x in o]; ok = not kurang and not lebih; baris.append([b, n, "PASS" if ok else "FAIL", "; ".join(ada), "; ".join(tidak)]); print("%-4s %-10s %s" % (baris[-1][2], b, n))
                if not ok: print("   tidak ada:", kurang, "| terlarang:", lebih, "\n", o[-2500:])
                if n in ("Normal", "Kelompok B"): print("\n".join("     " + l[:210] for l in o.splitlines() if l.startswith(("mesh", "solve", "NS ")) or "Luas" in l))
    finally: shutil.rmtree(induk)
    with open(os.path.join(HERE, "uji_skrip_ansys.csv"), "w", newline="", encoding="utf-8-sig") as f: w = csv.writer(f); w.writerow(["Skrip", "Keadaan", "Status", "Harus_ada", "Tidak_boleh_ada"]); w.writerows(baris)
    n = sum(r[2] == "PASS" for r in baris); print("%d dari %d PASS" % (n, len(baris))); return n != len(baris)


if __name__ == "__main__": sys.exit(main())
