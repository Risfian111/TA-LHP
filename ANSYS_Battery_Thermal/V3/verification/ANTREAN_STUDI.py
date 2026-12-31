"""Antrean studi V3 selain kebebasan mesh: langkah waktu, arus, geometri, kontak, clearance, konveksi, kelompok B. Solver Python, bukan ANSYS.
  python verification/ANTREAN_STUDI.py [--utas 2]       Kasus yang sudah punya ringkasan.json dilewati."""
import argparse, os, subprocess, sys, time
V3 = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); a = argparse.ArgumentParser(); a.add_argument("--utas", default="2"); a = a.parse_args(); K = [("FVM", "S01_B", "M03", "M03", [])]
K += [("FVM", "S01_A", "M02", t, ["--arus", "CURRENT_INA226"] if t == "arus_INA226" else ["--geometri", g]) for t, g in (("arus_INA226", ""), ("geo_AS_BUILT_EXPERIMENT", "AS_BUILT_EXPERIMENT"), ("geo_DESIGN_VARIATION", "DESIGN_VARIATION"))]
K += [("FVM", "S01_A", "M02", "dt_%g" % d, ["--dt", str(d)]) for d in (20, 10, 2.5, 1)] + [("FEM", "S01_A", "M01", "dt_%g" % d, ["--dt", str(d)]) for d in (20, 10, 2.5, 1)]
S = dict(kontak_50="kontak.sel_lantai_W_m2K=50", kontak_1000="kontak.sel_lantai_W_m2K=1000", kontak_2000="kontak.sel_lantai_W_m2K=2000", clearance_2="geometri.ruang_z=69", h_4="batas.h_luar_W_m2K=4", h_12="batas.h_luar_W_m2K=12", h_dasar_8="batas.h_dasar_W_m2K=8", udara_0p5="udara.skala_k=0.5", udara_1p5="udara.skala_k=1.5", celah_konveksi="udara.Nu_celah=1.5", tanpa_terminal="terminal=false", R_3="listrik.R_sel_ohm=0.003", R_7="listrik.R_sel_ohm=0.007")
K += [("FVM", "S01_A", "M02", "sens_" + k, ["--ubah", v] + (["geometri.tutup_z0=-34.5", "geometri.tutup_z1=29.5"] if k == "clearance_2" else [])) for k, v in S.items()]
for s, sk, lv, tag, x in K:
    if os.path.exists(os.path.join(V3, "results", sk, s, tag, "ringkasan.json")): continue
    print(time.strftime("%H:%M:%S"), "mulai", s, sk, tag, flush=True)
    with open(os.path.join(V3, "logs", "%s_%s_%s.log" % (s, sk, tag)), "w") as f: r = subprocess.run([sys.executable, "JALANKAN_KASUS.py", s, sk, "--level", lv, "--tag", tag, "--utas", a.utas] + x, cwd=V3, stdout=f, stderr=subprocess.STDOUT)
    print(time.strftime("%H:%M:%S"), "selesai", tag, "kode", r.returncode, flush=True)
