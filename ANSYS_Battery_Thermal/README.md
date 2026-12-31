# Simulasi termal transien battery pack LiFePO₄ 6S1P 22 Ah

Analisis numerik pendukung tugas akhir monitoring dan proteksi arus–tegangan. Model memakai arus discharge terukur sebagai sumber panas dan geometri dari CAD.

> **Status.** Model terbaru ada di folder [V3](V3/documentation/PANDUAN_V3.md). Hasil ANSYS yang ada berasal dari V1 dan [V2](V2/documentation/PANDUAN_V2.md). V2 dibuat dengan geometri dari CAD 29 Desember 2026. Hasil V2 berasal dari FEM dan FVM Python, dibandingkan dengan satu run ANSYS mesh 6 mm. Run ANSYS V1 `S01_A_20261230_234220` selesai dan lolos pemeriksaan, tetapi memakai geometri lama. Model **belum tervalidasi** terhadap pengukuran suhu.

## Model V3

V3 menambah terminal pada model termal, mesh heksahedral 278 ribu sampai 30 juta elemen untuk ANSYS, dan pemeriksaan RAM sebelum solve. V3 sudah dihitung dengan FEM dan FVM Python. **Di ANSYS, V3 belum dijalankan.**

Kenaikan suhu maksimum S01-A pada V3 adalah 0,730 K (FEM, 1,96 juta elemen) dan 0,731 K (FVM, 9,94 juta elemen).

| Dokumen | Isi |
|---|---|
| [Panduan V3](V3/documentation/PANDUAN_V3.md) | Menjalankan di komputer berlisensi dan menghitung ulang |
| [Verifikasi V3](V3/documentation/LAPORAN_VERIFIKASI_V3.md) | Mesh, langkah waktu, energi, sensitivitas, dan antar solver |
| [Perubahan V3](V3/documentation/CHANGELOG_V3.md) | Beda dari V2 |
| [Status V3](V3/documentation/STATUS_V3.csv) | Yang sudah dan belum dijalankan |

## Model V2

| Dokumen | Isi |
|---|---|
| [Panduan V2](V2/documentation/PANDUAN_V2.md) | Menjalankan di ANSYS, langkah manual, dan menghitung ulang |
| [Audit V1](V2/documentation/LAPORAN_AUDIT_V1.md) | Pemeriksaan hasil ANSYS V1 dari berkas solver |
| [Perubahan V1 ke V2](V2/documentation/LAPORAN_PERUBAHAN_V2.md) | Beda geometri, pengaruhnya, dan hal yang perlu diukur |
| [Verifikasi V2](V2/documentation/LAPORAN_VERIFIKASI_V2.md) | Studi mesh, langkah waktu, energi, dan antarsolver |
| [Draf subbab V2](V2/documentation/SUBBAB_SIMULASI_TERMAL_V2.md) | Bahan laporan |

Kenaikan suhu maksimum S01-A pada V2 adalah 0,733 K (FEM), 0,734 K (FVM), dan 0,730 K (ANSYS, mesh 6 mm). Bagian di bawah ini menjelaskan V1.

## Hasil utama V1

| Skenario | Arus | Kenaikan suhu maksimum, tanpa pendinginan aktif | Dengan pendinginan parametrik |
|---|---|---:|---:|
| S01, 2 resistor | **Terukur**, 25 Des 2026 | 0,73 K | 0,71 K |
| X05, 1–3 resistor | **Terukur**, 20 Des 2026 | 2,82 K | tidak dihitung |
| S02, 4 resistor | **Belum pernah diuji** | – | – |
| S03, 6 resistor | **Belum pernah diuji** | – | – |
| T01, 2 resistor | Teoretis, Simulink V8 | 2,88 K | 1,99 K |
| T02, 4 resistor | Teoretis, Simulink V8 | 8,19 K | 6,72 K |
| T03, 6 resistor | Teoretis, Simulink V8 | 14,13 K | 12,58 K |

- Semua angka bergantung pada asumsi resistansi internal **4 mΩ/sel**. Bila resistansi dua kali lipat, kenaikan suhu juga dua kali lipat.
- Pendinginan memakai h = 500 W/m²K yang diasumsikan. Angkanya **bukan** unjuk kerja Loop Heat Pipe.
- Titik terpanas ada di bagian atas sel 3 pada semua skenario.

## Menjalankan

```
pip install -r requirements.txt
python START_THERMAL_SIMULATION.py            # daftar perintah
python START_THERMAL_SIMULATION.py skenario S01_A
python START_THERMAL_SIMULATION.py semua      # semua tahap Python, sekitar 1-2 jam
python START_THERMAL_SIMULATION.py ansys S01_A  # model V1, perlu ANSYS berlisensi resmi
python 18_Python_Solver/bandingkan_ansys.py <rekap.csv> <folder_keluaran>   # periksa hasil ANSYS
python 18_Python_Solver/lihat_3d.py <ds.dat>   # penampil 3D hasil FEM Python, satu berkas HTML
```

Input panas dibuat MATLAB R2025b dengan `04_MATLAB_Processing/GENERATE_THERMAL_INPUT.m`.

## Isi folder

| Folder | Isi |
|---|---|
| `01_Geometry` | STEP asli, dimensi, skrip geometri dan audit CAD |
| `02_Material_Properties` | Register material beserta sumber dan status |
| `03_Raw_Experimental_Data` | Rekaman discharge mentah |
| `04_MATLAB_Processing`, `05_Thermal_Inputs` | Pengolah data dan CSV panas terhadap waktu |
| `06_ANSYS_Workbench`, `07_ANSYS_Mechanical` | Skrip Workbench dan Mechanical, input MAPDL |
| `08_ANSYS_Fluent_Optional` | Alasan Fluent belum dijalankan |
| `09_Mesh_Independence`, `10_Time_Step_Independence` | Studi grid dan langkah waktu |
| `11_Simulation_Results` | Riwayat suhu, fluks, energi, dan kontur |
| `12_Sensitivity_Analysis`, `13_Validation` | Sensitivitas, verifikasi, perbandingan NTC |
| `14_Figures`, `15_Animations` | Grafik G01–G22 dan animasi MP4 |
| `16_Documentation` | Panduan, audit, bahan Bab 2–4 |
| `17_Test_Logs`, `18_Python_Solver` | Log uji dan kode solver |

## Dokumen

- [Bahan Bab 2, 3, dan 4](16_Documentation/BAHAN_BAB_2_3_4.md)
- Berkas `.dat` untuk Mechanical APDL tidak disimpan di repo karena besar. Buat dengan `python V2/mechanical/BUILD_MECHANICAL_V2.py`
- [Penampil 3D S01-A](11_Simulation_Results/Python_FEM_mesh_ANSYS/LIHAT_HASIL_3D_S01_A.html), buka di browser. Hasil FEM Python, bukan ANSYS
- [Draf subbab ANSYS S01-A](16_Documentation/SUBBAB_ANSYS_S01_A.md), kolom ANSYS belum terisi
- [Panduan penggunaan](16_Documentation/PANDUAN_PENGGUNAAN.md) dan [panduan ANSYS](16_Documentation/PANDUAN_ANSYS.md)
- [Tabel audit data dan geometri](16_Documentation/TABEL_AUDIT.md)
- [Verifikasi numerik](13_Validation/LAPORAN_VERIFIKASI_NUMERIK.md) dan [sensitivitas](12_Sensitivity_Analysis/LAPORAN_SENSITIVITAS.md)

## Data yang masih diperlukan

1. Resistansi internal tiap sel, diukur dengan metode DC.
2. Suhu ruang dan suhu dinding evaporator selama uji.
3. Kalibrasi NTC dan catatan titik tempelnya.
4. Uji 4 dan 6 resistor, setelah rating resistor, kabel, dan setelan JK BMS diperiksa.
5. Dimensi dan massa sel terpasang. CAD dan spesifikasi LF22K di naskah laporan berbeda.
