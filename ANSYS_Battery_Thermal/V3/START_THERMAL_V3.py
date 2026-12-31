"""Menu V3 untuk bagian yang tidak memerlukan ANSYS.
  python START_THERMAL_V3.py                 daftar perintah
  python START_THERMAL_V3.py --laporan       susun tabel, grafik, dan laporan dari hasil yang ada (juga dipanggil pilihan 13 peluncur ANSYS)
  python START_THERMAL_V3.py --mesh          hitung level mesh yang belum ada dengan FEM dan FVM Python
  python START_THERMAL_V3.py --studi         langkah waktu, arus, geometri, kontak, dan konveksi
  python START_THERMAL_V3.py --periksa       periksa deck M01, uji peluncur dengan ANSYS tiruan
  python START_THERMAL_V3.py --deck          tulis deck ANSYS M01 sampai M08
  python START_THERMAL_V3.py --gambar        gambar 4K dan animasi. Butuh pustaka CAD; isi BT_PYTHON_CAD dengan python.exe yang memilikinya
ANSYS dijalankan lewat JALANKAN_ANSYS_V3.bat."""
import os, subprocess, sys, time
V3 = os.path.dirname(os.path.abspath(__file__)); PY = sys.executable; CAD = os.environ.get("BT_PYTHON_CAD", PY); PS = ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File"]
FEM = [[PY, "JALANKAN_KASUS.py", s, "S01_A", "--level", l] + (["--bidang"] if (s, l) == ("FEM", "M03") else []) for s, l in (("FVM", "M01"), ("FEM", "M01"), ("FVM", "M02"), ("FEM", "M02"), ("FVM", "M03"), ("FEM", "M03"), ("FVM", "M04"), ("FEM", "M04"), ("FVM", "M05"), ("FVM", "M06"))]
T = {"--laporan": [[PY, "mesh_independence/SUSUN_STUDI.py"], [PY, "audit/AUDIT_V3.py"], [PY, "figures/GRAFIK_V3.py"], [PY, "documentation/BUAT_LAPORAN_V3.py"]], "--mesh": FEM, "--studi": [[PY, "verification/ANTREAN_STUDI.py", "--utas", "6"]], "--periksa": [[PY, "verification/PERIKSA_DAT_V3.py", "M01"], PS + ["verification/UJI_PELUNCUR.ps1"]], "--deck": [[PY, "mechanical/TULIS_DAT_V3.py"]], "--gambar": [[CAD, "figures/GAMBAR_3D.py"], [CAD, "animations/BUAT_ANIMASI.py"]]}
if __name__ == "__main__":
    a = sys.argv[1:]; x = [k for k in a if k not in T]
    if not a or x: print(__doc__); sys.exit(2 if x else 0)
    g = 0
    for k in a:
        for c in T[k]:
            if k == "--mesh" and os.path.exists(os.path.join(V3, "results", "S01_A", c[2], c[5], "ringkasan.json")): continue
            t = time.time(); r = subprocess.run(c, cwd=V3, env=dict(os.environ, PYTHONIOENCODING="utf-8")).returncode; g += r != 0; print("%-5s %s (%.0f s)" % ("OK" if r == 0 else "GAGAL", " ".join(os.path.basename(q) for q in c[1:]), time.time() - t), flush=True)
    sys.exit(g)
