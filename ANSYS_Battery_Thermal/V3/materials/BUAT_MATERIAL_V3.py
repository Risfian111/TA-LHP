"""Parameter material dan batas untuk ANSYS V3, diturunkan dari V2 (nilai fisik sama) ditambah data mesh dan resource.  python materials/BUAT_MATERIAL_V3.py"""
import json, os, sys
V3 = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(V3, "config")); import model_v3 as m3
P = json.load(open(os.path.join(m3.V2, "materials", "material_parameters_v2.json"), encoding="utf-8")); P["_catatan"] = "Dibuat materials/BUAT_MATERIAL_V3.py. Properti sama dengan V2. Terminal memakai Copper_Evaporator, jenis logam terminal asli REQUIRES_VERIFICATION."
P["arus"] = {k: v["berkas"] for k, v in m3.baca("config", "current_sources.json")["sumber"].items() if v["berkas"]}; P["ukuran_lokal"] = {"_": 1.0, "sel": 0.75, "terminal": 0.25, "pipa": 0.5}; P["ukuran_lokal"].pop("_"); P["perkiraan"] = m3.baca("config", "resource_limits.json")["perkiraan"]; P["acuan_ina226"] = "results/S01_A/FVM/arus_INA226/riwayat_waktu.csv"; P["acuan"] = dict(S01_A="results/S01_A/FEM/M04/riwayat_waktu.csv", S01_B="results/S01_B/FVM/M03/riwayat_waktu.csv")
json.dump(P, open(os.path.join(V3, "materials", "material_parameters_v3.json"), "w"), indent=1); print(P["perkiraan"], P["arus"])
