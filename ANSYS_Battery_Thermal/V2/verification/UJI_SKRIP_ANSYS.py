"""Uji skrip SpaceClaim, Workbench, dan Mechanical V2 tanpa ANSYS: skrip asli dijalankan IronPython 2.7 di atas objek tiruan bergeometri asli.

  python verification/UJI_SKRIP_ANSYS.py --ipy path/ipy.exe --lib path/Lib      -> verification/uji_skrip_ansys.csv
Yang teruji: alur skrip, pemilihan benda, muka, dan kontak, tabel beban, serta penanganan gangguan. Yang TIDAK teruji: ANSYS itu sendiri."""
import argparse, csv, os, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); V2 = os.path.dirname(HERE); U = os.path.join(HERE, "uji_skrip")
ISI = ["geometry/simplified/BTMS_LHP_Thermal_Geometry_V2.step", "geometry/simplified/BODY_TABLE_V2.json", "geometry/simplified/CONTACT_TABLE_V2.json", "ansys_workbench/BUILD_SPACECLAIM_V2.py", "ansys_workbench/build_project_v2.wbjn", "mechanical/mechanical_setup_v2.py", "mechanical/post_summary_v2.inp", "materials/material_parameters_v2.json", "thermal_inputs/S01_2WW.csv", "results/S01_A/FEM/M04/riwayat_waktu.csv", "results/S01_B/FVM/h_500/riwayat_waktu.csv"]
# nama: (mode tiruan, skenario, teks wajib ada, teks yang tidak boleh ada)
SC = {"STEP normal": ("", ["Komponen KOTAK: 31 benda", "Komponen RUANG: 17 benda", "Komponen TUTUP: 1 benda", "DONE"], ["FAILED"]), "Kotak batas longgar 4 mm": ("longgar", ["49 benda, nama dicocokkan", "DONE"], ["FAILED"]), "Satu benda hilang": ("kurang", ["Terbaca 48 dari 49", "FAILED"], ["DONE"]), "Satu volume bergeser 0,1%": ("volume", ["cocok dengan []", "FAILED"], ["DONE"])}
WB = {"Normal": ("", "S01_A", ["49 benda, material terpasang", "kontak aktif 31 untuk 31", "CEK KONTAK LULUS: 31", "MESH MultiZone", "CEK HASIL LULUS", "arsip dibuat", "KELUARAN 15 berkas"], ["PERINGATAN", "FAILED"]), "Satu kontak tidak terdeteksi": ("kontak_hilang", "S01_A", ["Kontak belum terdeteksi", "FAILED"], ["SOLVE"]), "Kontak otomatis berlebih": ("kontak_lebih", "S01_A", ["Contact Region 99 dimatikan", "CEK KONTAK LULUS: 31", "CEK HASIL LULUS"], ["FAILED"]),
      "Nilai kontak tertulis otomatis": ("otomatis", "S01_A", ["konduktansi otomatis", "FAILED"], ["SOLVE"]), "Luas muka tidak terbaca": ("luas", "S01_A", ["PERINGATAN: luas muka", "CEK HASIL LULUS"], ["FAILED"]), "Sizing ditolak": ("sizing", "S01_A", ["PERINGATAN: pembagian tebal pelat", "CEK HASIL LULUS"], ["FAILED"]), "MultiZone tidak lengkap": ("multizone", "S01_A", ["Automatic linear, sisanya tetap MultiZone", "MESH campuran", "CEK HASIL LULUS"], ["FAILED"]), "MultiZone gagal total": ("multizone_total", "S01_A", ["MESH Automatic", "CEK HASIL LULUS"], ["FAILED"]), "Mesh terlalu besar": ("mesh_besar", "S01_A", ["melebihi batas", "FAILED"], ["SOLVE"]),
      "Rekap terpotong": ("putus", "S01_A", ["CEK HASIL tidak dapat dihitung"], ["CEK HASIL LULUS"]), "Hasil menyimpang 30%": ("hasil_salah", "S01_A", ["CEK HASIL TIDAK LULUS"], ["CEK HASIL LULUS"]), "Solve gagal": ("solve_gagal", "S01_A", ["Gagal solve", "memori tidak cukup", "solver berhenti", "FAILED"], ["CEK HASIL"]), "Lisensi tidak aktif": ("lisensi", "S01_A", ["valid license", "FAILED"], ["material terpasang"]),
      "Kelompok B": ("", "S01_B", ["7 benda dimatikan", "Pendinginan_parametrik", "CEK KONTAK LULUS: 31"], ["FAILED"]), "Skenario tanpa data": ("", "S02_A", ["PENDING_DATA", "FAILED"], ["material LFP"]), "Geometri belum dibuat": ("", "S01_A", ["Jalankan BUILD_SPACECLAIM_V2.py", "FAILED"], ["material LFP"])}


def siap(induk, k, scdoc=False):
    d = os.path.join(induk, "uji %02d (x86) & spasi" % k); [os.makedirs(os.path.join(d, x)) for x in ("logs", "results")]
    for f in ISI: q = os.path.join(d, f); os.makedirs(os.path.dirname(q), exist_ok=True); shutil.copyfile(os.path.join(V2, f), q)
    if scdoc: open(os.path.join(d, "geometry", "simplified", "BTMS_LHP_Thermal_Geometry_V2.scdoc"), "w").close()
    return d


def main():
    p = argparse.ArgumentParser(); p.add_argument("--ipy", required=True); p.add_argument("--lib", required=True); a = p.parse_args(); induk = tempfile.mkdtemp(prefix="uji_ansys_"); baris = []
    baca = lambda f: open(f, encoding="utf-8", errors="replace").read() if os.path.isfile(f) else ""

    def jalan(d, mode, arg, **env):
        e = dict(os.environ, UJI_T=d, UJI_MODE=mode, UJI_GEO=os.path.join(U, "geo_tiruan.json"), UJI_REKAP=os.path.join(U, "rekap_contoh.csv"), IRONPYTHONPATH=a.lib, BT_V2=d, **env); r = subprocess.run([a.ipy] + arg, env=e, capture_output=True, text=True, errors="replace", timeout=100); return r.stdout + r.stderr

    def sc(k, n):
        mode, ada, tidak = SC[n]; d = siap(induk, k); o = jalan(d, mode, [os.path.join(U, "sc_tiruan.py"), "/RunScript=" + os.path.join(d, "ansys_workbench", "BUILD_SPACECLAIM_V2.py"), "/Headless=True", "/Splash=False", "/Welcome=False", "/ExitAfterScript=True"]); return "SpaceClaim", n, ada, tidak, o + baca(os.path.join(d, "logs", "spaceclaim_v2.log"))

    def wb(k, n):
        mode, sk, ada, tidak = WB[n]; nama = "UJI%02d" % k; d = siap(induk, k, n != "Geometri belum dibuat"); o = jalan(d, mode, [os.path.join(U, "wb_tiruan.py"), "-B", "-R", os.path.join(d, "ansys_workbench", "build_project_v2.wbjn")], BT_NAME=nama, BT_SKENARIO=sk, BT_MODE="solve,archive"); h = os.path.join(d, "results", sk, "ANSYS", nama)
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
