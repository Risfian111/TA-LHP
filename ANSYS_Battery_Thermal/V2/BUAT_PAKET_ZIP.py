"""Buat paket ZIP V2 yang lengkap untuk dibawa ke komputer dengan ANSYS.

  python BUAT_PAKET_ZIP.py [tujuan.zip]      baku: BTMS_LHP_ANSYS_V2.zip di sebelah folder repo
Medan suhu mentah (_medan*.npz) tidak ikut karena besar dan dapat dihitung ulang dengan START_THERMAL_V2.py nomor 9."""
import csv, hashlib, io, os, sys, zipfile
V2 = os.path.dirname(os.path.abspath(__file__)); BASE = os.path.dirname(V2); AKAR = "BTMS_LHP_ANSYS_V2/"
TUJUAN = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.dirname(BASE)), "BTMS_LHP_ANSYS_V2.zip")
LUAR = ["18_Python_Solver/fem_mesh_ansys.py", "18_Python_Solver/md2docx.py", "11_Simulation_Results/Python_FEM_mesh_ANSYS/S01_A_udara_lantai_250.csv", "11_Simulation_Results/Python_FVM/S01_A/riwayat_waktu.csv", "05_Thermal_Inputs/Eksperimen/S01_2_Wirewound_Thermal_Input.csv"]
BUANG = lambda p: any(k in p for k in ("__pycache__", "_post_apdl", "/_medan", "/hasil_dat_", "_ProjectScratch", "_files/")) or p.endswith((".nbi", ".nbc", ".pyc", ".rth", ".wbpj", ".wbpz", ".scdoc", ".zip", ".tmp"))
BACA = """PAKET ANSYS V2
Simulasi termal battery pack LiFePO4 6S1P, skenario S01-A

DI KOMPUTER KAMPUS
1. Ekstrak seluruh isi zip ke disk komputer, misalnya D:\\ANSYS_V2. Jangan jalankan dari dalam zip.
2. Klik dua kali JALANKAN_ANSYS_V2.bat.
3. Pilih 1 (uji cepat, 5-15 menit). Bila keluar LULUS, jalankan lagi dan pilih 2 (run penuh, 30-90 menit).
4. Buka proyek V2\\ansys_workbench\\S01_A_V2_6mm_....wbpj di Workbench, lalu ambil gambar konturnya.
5. Salin seluruh folder ini kembali ke laptop.

BILA WORKBENCH GAGAL
Klik dua kali JALANKAN_DAT_V2.bat. Solver ANSYS dijalankan langsung tanpa SpaceClaim dan Workbench.
Hasilnya ada di V2\\hasil_dat_....

MEMBUKA BERKASNYA LANGSUNG DI ANSYS
- Geometri termal : V2\\geometry\\simplified\\BTMS_LHP_Thermal_Geometry_V2.step
- Geometri detail : V2\\geometry\\detailed\\BTMS_LHP_High_Fidelity_Geometry_V2.step
- Model lengkap   : V2\\mechanical\\S01_A_V2_M01.dat
                    Mechanical APDL, File > Read Input from. Model termuat lalu berhenti sebelum solve.

STATUS
- Model V2 mesh 6 mm sudah pernah selesai di ANSYS 2024 R1. Mesh 4 mm belum.
- Hasil V2 yang sudah ada berasal dari FEM dan FVM Python: kenaikan suhu maksimum 0,733 dan 0,734 K.
- LULUS berarti selisih ANSYS terhadap FEM Python tidak lebih dari 0,02 K.
- Uji cepat (pilihan 1) hanya untuk memeriksa skrip. Angkanya bukan untuk laporan.

DOKUMEN (V2\\documentation)
- PANDUAN_V2.md                   cara pakai, termasuk langkah manual di Workbench
- LAPORAN_AUDIT_V1.docx           pemeriksaan hasil V1
- LAPORAN_PERUBAHAN_V2.docx       beda V1 dan V2, serta hal yang masih perlu diukur
- LAPORAN_VERIFIKASI_V2.docx      studi mesh, langkah waktu, energi, dan antarsolver
- SUBBAB_SIMULASI_TERMAL_V2.docx  draf subbab, kolom ANSYS masih kosong

BILA GAGAL
Kirim isi folder V2\\logs dan V2\\results\\S01_A\\ANSYS.
"""


def isi():
    for d, _, F in os.walk(V2):
        for f in sorted(F):
            p = os.path.join(d, f); r = "V2/" + os.path.relpath(p, V2).replace("\\", "/")
            if not BUANG(r): yield p, r
    for d, _, F in os.walk(os.path.join(BASE, "V1_Archived")):
        for f in sorted(F): p = os.path.join(d, f); yield p, os.path.relpath(p, BASE).replace("\\", "/")
    for r in LUAR: yield os.path.join(BASE, *r.split("/")), r


if __name__ == "__main__":
    D = []; tmp = TUJUAN + ".tmp"
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for p, r in isi(): b = open(p, "rb").read(); z.writestr(zipfile.ZipInfo.from_file(p, AKAR + r), b, zipfile.ZIP_DEFLATED, 6); D.append([r, len(b), hashlib.sha256(b).hexdigest()])
        tls = lambda n, s, enc: z.writestr(AKAR + n, s.replace("\n", "\r\n").encode(enc)); tls("BACA_DULU.txt", BACA, "utf-8-sig")
        for n in ("JALANKAN_ANSYS_V2.bat", "JALANKAN_DAT_V2.bat"): tls(n, '@echo off\nif not exist "%%~dp0V2\\%s" (echo File pendukung tidak ada. Ekstrak seluruh isi zip dulu.& pause& exit /b 1)\ncall "%%~dp0V2\\%s"\n' % (n, n), "ascii")
        f = io.StringIO(); w = csv.writer(f, lineterminator="\n"); w.writerow(["Berkas", "Byte", "SHA256"]); w.writerows(D); tls("DAFTAR_ISI.csv", f.getvalue(), "utf-8-sig")
    os.replace(tmp, TUJUAN); print("%s, %d berkas, %.1f MB" % (os.path.basename(TUJUAN), len(D) + 4, os.path.getsize(TUJUAN) / 1e6)); [print("  %6.1f MB %s" % (x[1] / 1e6, x[0])) for x in sorted(D, key=lambda x: -x[1])[:8]]
