"""Zip berisi semua yang dibutuhkan ANSYS di komputer berlisensi, tanpa Python dan tanpa folder V2.
  python BUAT_PAKET_V3.py [tujuan.zip]      -> PAKET_ANSYS_V3.zip di folder ANSYS_Battery_Thermal (tidak ikut git)"""
import json, os, sys, zipfile
V3 = os.path.dirname(os.path.abspath(__file__)); out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(V3), "PAKET_ANSYS_V3.zip"); P = json.load(open(os.path.join(V3, "materials", "material_parameters_v3.json"))); D = os.listdir(os.path.join(V3, "mechanical", "dat"))
F = ["JALANKAN_ANSYS_V3.bat", "documentation/PANDUAN_V3.md", "config/mesh_levels.json", "config/resource_limits.json", "geometry/BUILD_SPACECLAIM_V3.py", "geometry/BTMS_LHP_Thermal_Geometry_V3.step", "geometry/BODY_TABLE_V3.json", "geometry/CONTACT_TABLE_V3.json", "materials/material_parameters_v3.json", P["acuan"]["S01_A"], P["acuan"]["S01_B"], P["acuan_ina226"]] + ["mechanical/" + f for f in ("peluncur_v3.ps1", "build_project_v3.wbjn", "mechanical_setup_v3.py", "post_summary_v3.inp", "solusi_v3.inp", "lanjut_v3.inp", "rekap_v3.inp", "acuan_v3.json", "panas_CURRENT_JK_BMS.inp", "panas_CURRENT_INA226.inp")] + ["thermal_inputs/" + f for f in P["arus"].values()] + ["mechanical/dat/" + f for f in sorted(D)]
if len(D) != 8: sys.exit("Deck belum lengkap. Jalankan mechanical/TULIS_DAT_V3.py lebih dulu.")
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z: [z.write(os.path.join(V3, *f.split("/")), "ANSYS_V3/" + f) for f in F]
print(out, len(F), "berkas, %.1f MB" % (os.path.getsize(out) / 1e6))
