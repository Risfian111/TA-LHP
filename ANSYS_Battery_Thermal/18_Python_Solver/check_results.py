"""Pemeriksaan pascaproses FVM tanpa memerlukan cache atau lisensi ANSYS.

Jalankan sesudah tahap gambar. Membaca CSV masukan asli serta seluruh keluaran
per kasus, lalu menulis satu baris per kasus ke 13_Validation/cek_hasil_FVM.csv.
"""
import csv
import hashlib
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

import pack
import studies
from validate import read

ROOT = Path(pack.ROOT)


def check(ok, label):
    if not ok:
        raise ValueError(label)


def check_png(img):
    with Image.open(img) as f:
        dpi = f.info.get("dpi", (0, 0))
        check(min(dpi) >= 299.9, f"Resolusi {img.name} {dpi}")
        f.verify()


def check_case(name, spec):
    folder = Path(studies.RES) / name
    summary = json.loads((folder / "ringkasan.json").read_text(encoding="utf-8"))
    check(summary["masukan"] == spec["input"] and summary["skenario"] == name, "Konfigurasi berubah")
    check(summary["T0_C"] == spec["T0"] and summary["T_lingkungan_C"] == spec["Tamb"], "Suhu acuan berubah")
    src = ROOT / "05_Thermal_Inputs" / spec["input"]
    t, current, power = pack.read_input(spec["input"])
    # Daya CSV sepotong linier, integral trapesium pada waktu asli.
    p = power.sum(1)
    energy = np.sum(0.5 * np.diff(t) * (p[:-1] + p[1:]))
    check(abs(summary["E_bangkit_J"] / energy - 1) < 1e-8, "Energi tidak sesuai masukan")
    h = read(folder / "riwayat_waktu.csv")
    check(all(np.isfinite(v).all() for v in h.values()), "Nilai hilang")
    edges = np.linspace(t[0], t[-1], summary["langkah"] + 1)
    check(np.allclose(edges, h["Time_s"], rtol=1e-6), "Durasi atau langkah berubah")
    check(np.allclose(np.interp(edges, t, current), h["Current_A"], rtol=1e-6, atol=1e-7), "Arus tidak sesuai")
    check(np.allclose(np.interp(edges, t, p), h["Q_pack_W"], rtol=1e-6, atol=1e-7), "Daya tidak sesuai")
    stored = h["E_sel_J"] + h["E_evaporator_J"] + h["E_udara_J"]
    loss = h["E_keluar_lingkungan_J"] + h["E_pendingin_J"]
    rounded = np.max(np.abs(h["E_bangkit_J"] - stored - loss)) / energy
    # Integrasi mundur konsisten dengan skema implisit untuk neraca sel.
    dt = np.diff(edges)
    flows = [np.dot(dt, h[n][1:]) for n in ("Q_dasar_ke_lantai_W", "Q_sisi_ke_udara_W", "Q_atas_sel_W")]
    cells_error = abs(energy - h["E_sel_J"][-1] - sum(flows)) / energy
    check(rounded < 2e-6 and cells_error < 2e-6, "Neraca energi CSV")
    check(summary["selisih_energi_relatif"] < 1e-6, "Neraca energi solver")
    check(abs(h["Tmaks_sel_C"].max() - summary["Tmaks_sel_C"]) < 1e-5, "Puncak berbeda")
    for i in range(1, 7):
        lo, avg, hi = (h[f"T{k}_Cell{i}_C"] for k in ("min", "avg", "maks"))
        check(((lo <= avg) & (avg <= hi)).all(), f"Batas termal sel {i}")
    field = read(folder / "medan_sel_akhir.csv")
    contact = read(folder / "kontak_akhir.csv")
    check(set(field["Sel"]) == set(contact["Sel"]) == set(range(1,7)), "Peta enam sel")
    norm = np.sqrt(sum(field["q"+k+"_Wm2"] ** 2 for k in "xyz"))
    check(np.allclose(norm, field["q_total_Wm2"], rtol=1e-6), "Komponen fluks")
    check(abs(np.sum(contact["Q_ke_Cu_W"]) - h["Q_dasar_ke_lantai_W"][-1]) < 1e-4, "Fluks antarmuka")
    for i in range(1,7):
        check(abs(field["T_C"][field["Sel"] == i].max() - h[f"Tmaks_Cell{i}_C"][-1]) < 1e-4, "Peta suhu")
    maps = list((folder / "kontur").glob(name + "_*.png"))
    check(len(maps) >= 9, "Peta belum lengkap")
    for png in maps: check_png(png)
    video = cv2.VideoCapture(str(ROOT / "15_Animations" / (name + ".mp4")))
    frames = 0
    first = None
    while True:
        ok, frame = video.read()
        if not ok: break
        if first is None: first = frame
        last = frame
        frames += 1
    video.release()
    check(frames >= 120 and cv2.absdiff(first, last).mean() > .5, "MP4 kosong atau tidak lengkap")
    print(f"{name} OK   {energy:.4f} J    {len(maps)} PNG   {frames} bingkai", flush=True)
    return [name, spec["input"], hashlib.sha256(src.read_bytes()).hexdigest(), len(t), t[-1], energy,
            *flows, summary["selisih_energi_relatif"], rounded, cells_error,
            summary["Tmaks_sel_C"], summary["hotspot"]["sel"], summary["hotspot"]["waktu_s"], len(maps), frames]


def main():
    rows = [check_case(k, v) for k, v in studies.cases().items()]
    for g in range(1, 22):
        plots = list((ROOT / "14_Figures").glob(f"G{g:02d}_*.png"))
        check(plots, f"Grafik G{g:02d} tidak ada")
        for png in plots:
            check_png(png)
            check(png.with_suffix(".svg").is_file(), "SVG tidak lengkap")
    for case in ("S01_A", "T03_A"):
        for folder in ("09_Mesh_Independence", "10_Time_Step_Independence"):
            with (ROOT / folder / ("Python_FVM_" + case + ".csv")).open(encoding="utf-8") as f:
                check(len(list(csv.DictReader(f))) >= 3, "Variasi studi kurang dari tiga")
    with (ROOT / "13_Validation" / "cek_hasil_FVM.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["Skenario", "Masukan", "SHA256_input", "Sampel", "Durasi_s", "E_input_J",
                         "E_sel_ke_lantai_J", "E_sel_ke_sisi_J", "E_sel_ke_atas_J",
                         "Residual_solver_relatif", "Residual_CSV_relatif", "Residual_sel_CSV_relatif",
                         "Tmaks_C", "Hotspot_sel", "Hotspot_s", "Kontur", "Bingkai"])
        writer.writerows(rows)
    print("Lulus pemeriksaan FVM, G01-G21, mesh dan langkah waktu.")


if __name__ == "__main__":
    main()
