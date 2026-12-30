# Panduan penggunaan

## 1. Persiapan (sekali saja)

1. Pasang Python 3.10 atau lebih baru.
2. Buka terminal di folder `ANSYS_Battery_Thermal`, lalu jalankan `pip install -r requirements.txt`.
3. MATLAB R2025b hanya diperlukan bila data arus atau asumsi berubah.

## 2. Menjalankan

| Tujuan | Perintah |
|---|---|
| Semua tahap Python (pembanding, bukan hasil ANSYS) | `python START_THERMAL_SIMULATION.py semua` |
| Verifikasi solver dan audit CAD | `python START_THERMAL_SIMULATION.py periksa` |
| Satu atau beberapa skenario | `python START_THERMAL_SIMULATION.py skenario S01_A+T03_A` |
| Studi grid, langkah waktu, sensitivitas | `python START_THERMAL_SIMULATION.py studi` |
| Grafik, kontur, animasi | `python START_THERMAL_SIMULATION.py gambar` |

Kontur dan animasi memerlukan bidang suhu di `18_Python_Solver/_cache`. Folder itu tidak ikut repository karena besar, jadi jalankan tahap `skenario` lebih dahulu.

## 3. Menambah data uji 4 atau 6 resistor

1. Rekam sesi dengan BTMS. Catat jumlah resistor, suhu ruang, dan suhu awal sel.
2. Salin rekaman mentah ke `03_Raw_Experimental_Data`.
3. Tambahkan satu baris pada `cfg.sessions` di `04_MATLAB_Processing/THERMAL_CONFIG.m`. Nama keluaran: `S02_4_Wirewound_Thermal_Input` atau `S03_6_Wirewound_Thermal_Input`.
4. Jalankan `GENERATE_THERMAL_INPUT` di MATLAB, lalu baca `mutu_data.csv` dan `baris_ditolak.csv`.
5. Tambahkan skenario di `07_ANSYS_Mechanical/scenarios.json` dengan `T0` dan `Tamb` hasil ukur.
6. Jalankan tahap `skenario`, lalu `gambar`.

Pengujian 4 dan 6 resistor menarik sekitar 23 A dan 34 A. BTMS mencatat setiap resistor menerima sekitar 112 W pada rating 100 W, dan arus itu melewati batas pemantauan 20 A. Periksa kabel, sambungan, dan pengaturan JK BMS sebelum menguji.

## 4. Mengubah asumsi

| Yang diubah | Tempat |
|---|---|
| Resistansi internal, sumber arus | `04_MATLAB_Processing/THERMAL_CONFIG.m`, lalu jalankan ulang MATLAB |
| Sifat material, kontak, koefisien h | `02_Material_Properties/material_parameters.json` |
| Dimensi | `01_Geometry/geometry_parameters.json`, lalu jalankan tahap `periksa` |
| Suhu awal dan suhu ruang | `07_ANSYS_Mechanical/scenarios.json` |

Volume sel di `THERMAL_CONFIG.m` harus sama dengan dimensi pada `geometry_parameters.json`.

## 5. Letak hasil

| Hasil | Folder |
|---|---|
| Riwayat suhu, fluks, dan energi (CSV) | `11_Simulation_Results/Python_FVM/<skenario>/riwayat_waktu.csv` |
| Kontur | `11_Simulation_Results/Python_FVM/<skenario>/kontur` |
| Grafik G01–G21 (PNG 300 DPI dan SVG) | `14_Figures` |
| Animasi | `15_Animations` |
| Studi grid dan langkah waktu | `09_Mesh_Independence`, `10_Time_Step_Independence` |
| Sensitivitas | `12_Sensitivity_Analysis` |
| Verifikasi dan perbandingan | `13_Validation` |
