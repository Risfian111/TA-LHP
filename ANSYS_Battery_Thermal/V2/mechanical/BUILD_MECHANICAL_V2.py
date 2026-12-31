"""Siapkan model ANSYS Mechanical V2: parameter material, berkas .dat, lalu pemeriksaan isinya tanpa ANSYS.

  python mechanical/BUILD_MECHANICAL_V2.py [S01_A] [--level M01] [--tanpa-periksa]
Model Workbench dibuat oleh JALANKAN_ANSYS_V2.bat di komputer yang punya ANSYS. Berkas .dat dapat dibuka langsung di Mechanical APDL."""
import argparse, os, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); V2 = os.path.dirname(HERE); P = lambda *a: os.path.join(V2, *a)


def jalan(nama, *cmd):
    os.makedirs(P("logs"), exist_ok=True); log = P("logs", nama + ".log"); f = open(log, "w", encoding="utf-8"); return nama, log, f, subprocess.Popen([sys.executable, *cmd], cwd=V2, stdout=f, stderr=subprocess.STDOUT, env=dict(os.environ, PYTHONIOENCODING="utf-8"))


def tunggu(L):
    ok = True
    for nama, log, f, p in L: k = p.wait(); f.close(); ok &= k == 0; t = open(log, encoding="utf-8", errors="replace").read().strip().split("\n"); print("%-4s %-28s %s" % ("OK" if k == 0 else "GAGAL", nama, t[-1][:140] if t else ""))
    return ok


if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("skenario", nargs="?", default="S01_A"); p.add_argument("--level", default="M01"); p.add_argument("--tanpa-periksa", action="store_true"); A = p.parse_args(); t0 = time.time(); d = P("mechanical", "%s_V2_%s.dat" % (A.skenario, A.level))
    if not tunggu([jalan("material", P("materials", "BUAT_MATERIAL.py"))]) or not tunggu([jalan("tulis_dat_%s" % A.level, P("mechanical", "TULIS_DAT_ANSYS.py"), A.skenario, "--level", A.level)]): sys.exit(1)
    ok = A.tanpa_periksa or tunggu([jalan("periksa_dat_%s_%s" % (A.level, b), P("verification", "PERIKSA_DAT.py"), d, "--bagian", b) for b in ("matriks", "solve")]); print("%s %.1f MB, %.0f s. Status ANSYS: NOT_RUN sampai diselesaikan di ANSYS." % (os.path.basename(d), os.path.getsize(d) / 1e6, time.time() - t0)); sys.exit(not ok)
