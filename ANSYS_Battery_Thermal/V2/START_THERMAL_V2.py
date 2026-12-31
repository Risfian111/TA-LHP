"""Menu utama proyek termal V2.

  python START_THERMAL_V2.py            menu
  python START_THERMAL_V2.py 4 6        jalankan nomor 4 lalu 6 tanpa menu
  python START_THERMAL_V2.py semua      semua tahap yang tidak memerlukan ANSYS, MATLAB, atau proyek V1

Tahap 1, 2, dan 8 memerlukan pustaka CAD (config/requirements_cad.txt). Bila pustaka itu ada di Python lain, isi variabel BT_PYTHON_CAD
dengan lokasi python.exe-nya. ANSYS dijalankan lewat JALANKAN_ANSYS_V2.bat atau JALANKAN_DAT_V2.bat."""
import os, subprocess, sys, time
V2 = os.path.dirname(os.path.abspath(__file__)); PY = sys.executable; CAD = os.environ.get("BT_PYTHON_CAD", PY)
T = {
    "1": ("Audit hasil ANSYS V1 (perlu proyek V1 di komputer ini)", [[(CAD, "audit/AUDIT_V1.py")]]),
    "2": ("Validasi geometri V2 dari STEP", [[(CAD, "geometry/VALIDATE_GEOMETRY.py")]]),
    "3": ("Siapkan berkas .dat ANSYS dan periksa isinya", [[(PY, "mechanical/BUILD_MECHANICAL_V2.py", "S01_A", "--level", "M01")]]),
    "4": ("Hitung S01-A dengan FEM dan FVM", [[(PY, "RUN_S01_A.py")]]),
    "5": ("Hitung semua skenario yang datanya ada", [[(PY, "RUN_ALL_THERMAL_SCENARIOS.py")]]),
    "6": ("Periksa kode, energi, antarsolver, dan studi mesh", [[(PY, "verification/UJI_KODE.py"), (PY, "verification/VERIFY_ENERGY_BALANCE.py")], [(PY, "verification/COMPARE_ANSYS_FEM_FVM.py"), (PY, "mesh_study/STUDI_MESH.py")]]),
    "7": ("Buat grafik dan laporan", [[(PY, "EXPORT_ALL_RESULTS.py")], [(PY, "GENERATE_REPORT.py")]]),
    "8": ("Buat gambar 3D dan animasi, perlu medan suhu dari tahap 9", [[(CAD, "figures/GAMBAR_3D.py", *k.split()) for k in ("K01 K02 K03 K04 K05 K06 K07 K08", "K09 K10 K11 K12 K13 K14 K15", "K16 K17 K18 K19 K20 K21 K22")], [(CAD, "figures/GAMBAR_3D.py", "DAFTAR"), (CAD, "animations/BUAT_ANIMASI.py")]]),
    "9": ("Hitung medan suhu untuk gambar 3D, sekitar 10 menit", [[(PY, "python_fem/jalankan_fem.py", "S01_A", "--level", "M03", "--bidang")], [(PY, "python_fvm/jalankan_fvm.py", "S01_A", "--level", "M03", "--tag", "detail_terminal_kabel", "--detail", "--bidang")]]),
}


def tahap(k):
    """Skrip dalam satu kelompok dijalankan serentak, kelompok berikutnya menunggu."""
    print("\n== %s. %s" % (k, T[k][0]), flush=True); t0 = time.time(); ok = True
    for kel in T[k][1]: p = [subprocess.Popen(list(c), cwd=V2, env=dict(os.environ, PYTHONIOENCODING="utf-8")) for c in kel]; ok &= all([q.wait() == 0 for q in p])
    print("%s, %.0f s" % ("Selesai" if ok else "GAGAL", time.time() - t0), flush=True); return ok


def main(a):
    if not a:
        print("Simulasi termal battery pack V2\n"); [print("  %s  %s" % (k, v[0])) for k, v in T.items()]; print("\nANSYS: klik dua kali JALANKAN_ANSYS_V2.bat (Workbench) atau JALANKAN_DAT_V2.bat (solver langsung).\nMATLAB: jalankan matlab/IMPORT_DISCHARGE_DATA.m, lalu matlab/GENERATE_THERMAL_INPUT.m.\n"); a = input("Nomor, boleh lebih dari satu: ").split()
    a = list("23459678") if a == ["semua"] else a; x = [k for k in a if k not in T]
    if x or not a: print("Nomor tidak dikenal: %s" % " ".join(x)); return 2
    h = {k: tahap(k) for k in a}; print("\n" + "\n".join("%-6s %s" % ("OK" if v else "GAGAL", T[k][0]) for k, v in h.items())); return 0 if all(h.values()) else 1


if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
