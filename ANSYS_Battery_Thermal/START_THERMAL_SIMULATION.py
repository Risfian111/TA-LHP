"""Titik masuk tunggal simulasi termal pack LiFePO4 6S.

  python START_THERMAL_SIMULATION.py              tampilkan bantuan ini
  python START_THERMAL_SIMULATION.py semua        semua tahap Python, PEMBANDING, bukan hasil ANSYS (sekitar 1-2 jam)
  python START_THERMAL_SIMULATION.py periksa      verifikasi solver dan audit CAD saja
  python START_THERMAL_SIMULATION.py skenario S01_A+T03_A
  python START_THERMAL_SIMULATION.py studi        grid, langkah waktu, sensitivitas, pendinginan
  python START_THERMAL_SIMULATION.py gambar       validasi, grafik, kontur, animasi
  python START_THERMAL_SIMULATION.py ansys S01_A  ANSYS Workbench, satu skenario. Perlu lisensi ANSYS resmi. Model V1, sudah berjalan untuk S01_A
  python START_THERMAL_SIMULATION.py ansys        sama, semua skenario kelompok A dan B (berjam-jam)

Masukan panas (05_Thermal_Inputs) dibuat MATLAB: jalankan 04_MATLAB_Processing/GENERATE_THERMAL_INPUT.m
bila data atau THERMAL_CONFIG.m berubah. Log ada di 17_Test_Logs."""
import glob, os, subprocess, sys, time

R = os.path.dirname(os.path.abspath(__file__)); PY = os.path.join(R, "18_Python_Solver"); LOG = os.path.join(R, "17_Test_Logs")
ALL = ["S01_A", "X05_A", "T01_A", "T02_A", "T03_A", "S01_B", "T01_B", "T02_B", "T03_B"]


def run(tag, *cmd, env=None):
    t = time.time(); os.makedirs(LOG, exist_ok=True); print("mulai  ", tag, flush=True)
    with open(os.path.join(LOG, "python_%s.log" % tag), "w", encoding="utf-8") as f:
        rc = subprocess.call([sys.executable, "-u", *cmd], cwd=PY, stdout=f, stderr=subprocess.STDOUT, env={**os.environ, "PYTHONIOENCODING": "utf-8", **(env or {})})
    print("%s %s (%.0f s)" % ("selesai" if rc == 0 else "GAGAL  ", tag, time.time() - t), flush=True)
    if rc: sys.exit("Tahap %s gagal. Baca 17_Test_Logs/python_%s.log" % (tag, tag))


def check():
    run("audit_cad", os.path.join(R, "01_Geometry", "AUDIT_CAD.py")); run("verifikasi_solver", "verify_solver.py")


def scenarios(ids):
    for i in ids: run("skenario_" + i, "studies.py", "skenario", i)


def studies():
    run("tepi_2D", "edge_study.py")
    for c in ("S01_A", "T03_A", "S01_B", "T03_B"): run("tepi_3D_" + c, "edge_3d.py", c, "8")
    for c in ("S01_A", "T03_A", "T03_B"): run("uji_silang_" + c, "cross_check.py", c, "12,8")
    for c in ("S01_A", "T03_A"):
        for k in ("grid", "waktu", "sensitivitas"): run("%s_%s" % (k, c), "studies.py", k, c)
    for c in ("S01_B", "T03_B"): run("pendinginan_" + c, "studies.py", "pendinginan", c)


def pictures():
    run("validasi", "validate.py"); run("grafik", "charts.py"); run("kontur", "contours.py", "kontur", *ALL); run("animasi", "contours.py", "animasi", *ALL)


def ansys(only=""):
    if only and only not in ALL: sys.exit("Skenario tidak dikenal. Pilihan: " + ", ".join(ALL))
    roots = [os.environ[k] for k in sorted(os.environ) if k.startswith("AWP_ROOT")]
    exe = next((p for r in roots[::-1] for p in glob.glob(os.path.join(r, "Framework", "bin", "Win64", "RunWB2.exe"))), None)
    if not exe: sys.exit("ANSYS Workbench tidak ditemukan. Lihat 16_Documentation/PANDUAN_ANSYS.md")
    print("Skrip ini hanya untuk instalasi ANSYS berlisensi resmi (kampus atau Student).")
    if input("Ketik YA bila lisensi Anda resmi: ").strip() != "YA": sys.exit("Dibatalkan.")
    if not os.path.exists(os.path.join(R, "01_Geometry", "BATTERY_PACK_THERMAL.scdoc")):
        sys.exit("Buat geometri lebih dahulu: powershell -File 01_Geometry/run_spaceclaim.ps1")
    name = "%s_%s" % (only or "Battery_Pack_Thermal", time.strftime("%Y%m%d_%H%M"))   # nama baru tiap run, proyek lama tidak ditimpa
    env = dict(os.environ, BT_ROOT=R, BT_MODE="solve,archive", BT_SIZE="6", BT_NAME=name, BT_GROUPS=only[-1] if only else "A,B", BT_ONLY=only)
    env.setdefault("BT_DT", "5")
    subprocess.call([exe, "-B", "-R", os.path.join(R, "06_ANSYS_Workbench", "build_project.wbjn")], env=env)
    log = os.path.join(LOG, "workbench_%s.log" % name); txt = open(log).read() if os.path.exists(log) else "log tidak dibuat"
    print(txt); sys.exit(0 if "\nFAILED" not in txt and "DONE" in txt else 1)


if __name__ == "__main__":
    a = sys.argv[1] if len(sys.argv) > 1 else "bantuan"
    if a == "periksa": check()
    elif a == "skenario": scenarios(sys.argv[2].split("+") if len(sys.argv) > 2 else ALL)
    elif a == "studi": studies()
    elif a == "gambar": pictures()
    elif a == "ansys": ansys(sys.argv[2] if len(sys.argv) > 2 else "")
    elif a == "semua": check(); scenarios(ALL); studies(); pictures()
    else: sys.exit(__doc__)
