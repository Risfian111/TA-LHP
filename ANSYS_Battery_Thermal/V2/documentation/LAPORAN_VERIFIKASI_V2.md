# Laporan verifikasi numerik V2, skenario S01-A

Dua solver Python dengan mesh terpisah memberi kenaikan suhu sel maksimum 0,7329 K (FEM) dan 0,7341 K (FVM). Selisihnya 1,2 mK. Yang diperiksa di sini adalah kebenaran hitungan. Kecocokan model dengan alat sebenarnya belum dibuktikan, karena suhu terukur yang terkalibrasi belum ada.

Run ANSYS V2 `S01_A_V2_6mm_20261231_083953` sudah ada dan ikut dibandingkan.

## Status

| Bagian | Status | Bukti |
|---|---|---|
| Audit berkas V1 | PASS | 23 dari 23 pemeriksaan |
| Geometri V2 terhadap CAD | PASS | 8 dari 8 |
| Geometri V2, pembacaan ulang STEP | PASS | 13 dari 13 |
| Arus dan panas masukan (MATLAB) | PASS | 11 dari 11 |
| Uji kode FEM dan FVM | PASS | 15 dari 15 terhadap solusi eksak |
| Kebebasan mesh Python | PASS | Perubahan antarlevel terbesar 0,0047 K |
| Kebebasan langkah waktu Python | PASS | 5 s terhadap 1 s: 0,0004 K |
| FEM V2 terhadap FVM V2 | PASS | Mesh terpisah, batas 0,02 K |
| Neraca energi | PASS | 27 dari 27 run |
| Berkas .dat ANSYS, tanpa ANSYS | PASS | 38 dari 38 pemeriksaan isi, M00 dan M01 |
| Skrip SpaceClaim, Workbench, Mechanical, tanpa ANSYS | PASS | 20 dari 20 keadaan dengan objek tiruan |
| Run ANSYS V2, S01-A | REQUIRES_VERIFICATION | S01_A_V2_6mm_20261231_083953 |
| Kebebasan mesh di ANSYS | NOT_RUN | Pilihan 3 pada JALANKAN_ANSYS_V2.bat |
| S01-B, pendinginan parametrik | REQUIRES_VERIFICATION | Koefisien asumsi, tanpa data LHP |
| S02 dan S03, grup A dan B | PENDING_DATA | Rekaman arus 4 dan 6 resistor belum ada |
| Validasi terhadap suhu terukur | REQUIRES_VERIFICATION | NTC belum dikalibrasi, titik tempel tidak tercatat |

## Uji terhadap solusi eksak

| Uji | Solver | Besaran | Hasil | Acuan | Batas | Status |
|---|---|---|---:|---:|---|---|
| Peluruhan ortotropik 3D | FVM | amplitudo pada t = 0,7/λ | 0,5029 | 0,5026 | 0,005 | PASS |
| Peluruhan ortotropik 3D | FEM | amplitudo pada t = 0,7/λ | 0,5020 | 0,5026 | 0,01 | PASS |
| Uji tambal medan linear | FEM | residu simpul dalam / fluks elemen | 5,4 × 10⁻¹³ | 0 | 10⁻⁶ | PASS |
| Uji tambal medan linear | FEM | galat fluks normal muka x+ relatif | 2,0 × 10⁻¹² | 0 | 10⁻⁶ | PASS |
| Benda serbasama | FVM | kenaikan rata-rata setelah 1200 s | 4,7661 | 4,7660 | 0,00238 K | PASS |
| Benda serbasama | FVM | luas konveksi | 0,2909 | 0,2909 | 10⁻⁹ m² | PASS |
| Benda serbasama | FEM | kenaikan rata-rata setelah 1200 s | 4,7661 | 4,7660 | 0,00238 K | PASS |
| Benda serbasama | FEM | luas konveksi | 0,2909 | 0,2909 | 10⁻⁹ m² | PASS |
| Benda serbasama | FEM | kapasitas panas total | 2.847,0816 | 2.847,0816 | 0,00285 J/K | PASS |
| Dua massa dengan kontak | FVM | kenaikan sel setelah 1200 s | 5,0953 | 5,0952 | 0,0102 K | PASS |
| Dua massa dengan kontak | FVM | kenaikan tembaga setelah 1200 s | 1,2352 | 1,2353 | 0,00247 K | PASS |
| Dua massa dengan kontak | FEM | kenaikan sel setelah 1200 s | 5,0952 | 5,0954 | 0,0102 K | PASS |
| Dua massa dengan kontak | FEM | kenaikan tembaga setelah 1200 s | 1,2344 | 1,2359 | 0,00247 K | PASS |
| Pelat 1D tunak dengan sumber | FVM | orde ruang teramati | 2,0000 | 2,0000 | 0,1 | PASS |
| Pelat 1D tunak dengan sumber | FVM | galat maksimum, 32 volume | 0,0012 | 0 | 0,01 K | PASS |

Bentuk kotak dan kontaknya sama dengan model baterai. Penjelasan tiap uji ada di `verification/UJI_KODE.py`.

## Kebebasan mesh

| Solver | Mesh | Elemen | Maks sel (K) | Rata sel akhir (K) | Evaporator akhir (K) | RAM (MB) | Waktu per langkah (s) |
|---|---|---:|---:|---:|---:|---:|---:|
| FVM | M01 | 74.240 | 0,7362 | 0,6467 | 0,1497 | 141 | 0,03 |
| FVM | M02 | 213.840 | 0,7348 | 0,6445 | 0,1510 | 180 | 0,10 |
| FVM | M03 | 473.688 | 0,7345 | 0,6436 | 0,1515 | 243 | 0,29 |
| FVM | M04 | 1.119.744 | 0,7341 | 0,6429 | 0,1519 | 378 | 1,00 |
| FVM | M05 | 2.070.600 | 0,7341 | 0,6424 | 0,1522 | 584 | 1,89 |
| FEM | M00 | 102.420 | 0,7246 | 0,6291 | 0,1605 | 366 | 0,23 |
| FEM | M01 | 174.336 | 0,7292 | 0,6337 | 0,1577 | 525 | 0,42 |
| FEM | M02 | 343.431 | 0,7319 | 0,6384 | 0,1548 | 929 | 0,81 |
| FEM | M03 | 578.049 | 0,7325 | 0,6396 | 0,1541 | 1453 | 1,47 |
| FEM | M04 | 1.010.880 | 0,7329 | 0,6403 | 0,1536 | 2341 | 2,78 |

FVM mendekati nilai akhir dari atas, FEM dari bawah. Ekstrapolasi ke ukuran elemen nol memberi 0,7338 K untuk FVM dan 0,7339 K untuk FEM. FEM M05 tidak dijalankan karena M04 sudah memenuhi batas 0,01 K.

![Kenaikan suhu terhadap jumlah elemen](../figures/grafik/G14_kebebasan_mesh.png)

## Kebebasan langkah waktu

| Langkah (s) | Maks sel (K) | Rata sel akhir (K) | Evaporator akhir (K) | Waktu puncak (s) |
|---:|---:|---:|---:|---:|
| 40,0 | 0,7287 | 0,6418 | 0,1510 | 1.163 |
| 20,0 | 0,7308 | 0,6434 | 0,1510 | 1.163 |
| 10,0 | 0,7336 | 0,6441 | 0,1510 | 1.173 |
| 5,0 | 0,7348 | 0,6445 | 0,1510 | 1.168 |
| 2,5 | 0,7351 | 0,6447 | 0,1510 | 1.168 |
| 1,0 | 0,7352 | 0,6448 | 0,1510 | 1.168 |

Langkah 5 s dipakai sebagai acuan. Beban lepas pada 1.172 s, dan panas tiap langkah dihitung sebagai rata-rata tepat dari rekaman arus. Dengan cara itu energi totalnya sama untuk semua langkah waktu.

## Perbandingan antarsolver

| Perbandingan | Besaran | RMSE (K) | MAE (K) | MBE (K) | Galat maks (K) | Beda puncak (K) | Beda waktu puncak (s) | Batas 0,02 K |
|---|---|---:|---:|---:|---:|---:|---:|---|
| FEM Python V1 terhadap ANSYS V1 | Maksimum sel | 0,00131 | 0,00126 | 0,00117 | 0,0016 | −0,0006 | 0 | PASS |
| FEM Python V1 terhadap ANSYS V1 | Rata-rata sel | 0,00109 | 0,00106 | 0,00095 | 0,0013 | −0,0007 | −30 | PASS |
| FEM Python V1 terhadap ANSYS V1 | Rata-rata evaporator | 0,00026 | 0,00023 | 0,00023 | 0,0004 | 0,0003 | 0 | PASS |
| FVM Python V1 terhadap ANSYS V1 | Maksimum sel | 0,00209 | 0,00163 | 0,00039 | 0,0054 | 0,0049 | 0 | PASS |
| FVM Python V1 terhadap ANSYS V1 | Rata-rata sel | 0,00671 | 0,00514 | 0,00471 | 0,0140 | 0,0134 | 0 | PASS |
| FVM Python V1 terhadap ANSYS V1 | Rata-rata evaporator | 0,00505 | 0,00416 | −0,00416 | 0,0087 | −0,0087 | 0 | PASS |
| FVM V2 pada model V1 terhadap ANSYS V1 | Maksimum sel | 0,00153 | 0,00126 | −0,00022 | 0,0036 | 0,0033 | 0 | PASS |
| FVM V2 pada model V1 terhadap ANSYS V1 | Rata-rata sel | 0,00560 | 0,00430 | 0,00384 | 0,0119 | 0,0113 | 0 | PASS |
| FVM V2 pada model V1 terhadap ANSYS V1 | Rata-rata evaporator | 0,00437 | 0,00360 | −0,00360 | 0,0075 | −0,0075 | 0 | PASS |
| FEM V2 pada model V1 terhadap ANSYS V1 | Maksimum sel | 0,00129 | 0,00120 | −0,00116 | 0,0020 | 0,0002 | 0 | PASS |
| FEM V2 pada model V1 terhadap ANSYS V1 | Rata-rata sel | 0,00258 | 0,00201 | 0,00137 | 0,0060 | 0,0057 | 0 | PASS |
| FEM V2 pada model V1 terhadap ANSYS V1 | Rata-rata evaporator | 0,00230 | 0,00193 | −0,00193 | 0,0038 | −0,0038 | 0 | PASS |
| FEM V2 M04 terhadap FVM V2 M05 | Maksimum sel | 0,00060 | 0,00042 | −0,00041 | 0,0014 | −0,0012 | 0 | PASS |
| FEM V2 M04 terhadap FVM V2 M05 | Rata-rata sel | 0,00108 | 0,00084 | −0,00084 | 0,0021 | −0,0020 | 0 | PASS |
| FEM V2 M04 terhadap FVM V2 M05 | Rata-rata evaporator | 0,00075 | 0,00060 | 0,00060 | 0,0014 | 0,0014 | 0 | PASS |
| FEM V2 M04 terhadap ANSYS V2 S01_A_V2_6mm_20261231_083953 | Maksimum sel | 0,00206 | 0,00176 | −0,00121 | 0,0033 | 0,0022 | 0 | PASS |
| FEM V2 M04 terhadap ANSYS V2 S01_A_V2_6mm_20261231_083953 | Rata-rata sel | 0,00261 | 0,00210 | 0,00065 | 0,0062 | 0,0054 | 0 | PASS |
| FEM V2 M04 terhadap ANSYS V2 S01_A_V2_6mm_20261231_083953 | Rata-rata evaporator | 0,00244 | 0,00206 | −0,00206 | 0,0040 | −0,0040 | 0 | PASS |
| FVM V2 M05 terhadap ANSYS V2 S01_A_V2_6mm_20261231_083953 | Maksimum sel | 0,00222 | 0,00189 | −0,00078 | 0,0045 | 0,0034 | 0 | PASS |
| FVM V2 M05 terhadap ANSYS V2 S01_A_V2_6mm_20261231_083953 | Rata-rata sel | 0,00353 | 0,00277 | 0,00151 | 0,0083 | 0,0073 | 0 | PASS |
| FVM V2 M05 terhadap ANSYS V2 S01_A_V2_6mm_20261231_083953 | Rata-rata evaporator | 0,00320 | 0,00268 | −0,00268 | 0,0053 | −0,0053 | 0 | PASS |

FEM Python V1 memakai mesh dari ANSYS, jadi galat mesh keduanya sama dan tidak ikut teruji. FEM V2 dan FVM V2 membuat mesh sendiri. Rincian kesamaan dan perbedaan solver ada di `verification/independensi_solver.csv`.

## Neraca energi

| Solver | Run | Sumber (J) | Sel (J) | Evaporator (J) | Lingkungan (J) | Pendingin (J) | Sisa (%) | Status |
|---|---|---:|---:|---:|---:|---:|---:|---|
| FEM Python | M04 | 2.670 | 1.937 | 587 | 143 | 0 | < 0,001 | PASS |
| FEM Python | setara_V1 | 2.670 | 1.924 | 590 | 152 | 0 | < 0,001 | PASS |
| FVM Python | M04 | 2.670 | 1.945 | 581 | 141 | 0 | < 0,001 | PASS |
| FVM Python | M05 | 2.670 | 1.943 | 583 | 142 | 0 | < 0,001 | PASS |
| FVM Python | tahap0_setara_V1 | 2.670 | 1.942 | 577 | 148 | 0 | < 0,001 | PASS |
| FVM Python | h_500 | 2.670 | 1.829 | 57 | 14 | 769 | < 0,001 | PASS |
| ANSYS Mechanical 2024 R1 | V1, dari file.rth | 2.671 | 1.906 | 604 | 156 | 0 | 0,031 | PASS |

Sisa pada ANSYS V1 lebih besar karena keluarannya diintegralkan dari 40 waktu tersimpan, bukan dari semua langkah solver.

## Pemeriksaan manual

| Besaran | Nilai | Satuan | Catatan |
|---|---:|---|---|
| Arus puncak | 10,637 | A |  |
| Arus RMS seluruh durasi | 9,462 | A |  |
| Panas puncak per sel, I²R | 0,453 | W | R = 4 mΩ, asumsi |
| Sumber volumetrik puncak q = P/V | 2.167,8 | W/m³ |  |
| Energi panas enam sel, integral I²R | 2.670,5 | J |  |
| Kontrol: 6 R I²rms t | 2.670,5 | J | Harus sama dengan baris di atas |
| Kapasitas panas enam sel | 3.024,5 | J/K | ρ V cp |
| Kapasitas panas tembaga | 3.823,9 | J/K | ρ V cp |
| Kapasitas panas udara | 13,883 | J/K | Diabaikan pada model lumped |
| Kenaikan sel bila adiabatik | 0,883 | K | Batas atas, tidak ada panas keluar dari sel |
| Kenaikan bila sel dan tembaga menyatu | 0,390 | K | Batas bawah tanpa kehilangan ke lingkungan |
| Resistansi kontak enam sel ke lantai | 0,466 | K/W | 1/(h A) |
| Resistansi konduksi dalam sel | 0,213 | K/W | H/(3 k A), sumber merata |
| Konduktansi jalur udara | 0,286 | W/K | Sisi, ujung, dan atas |
| Konduktansi total sel ke evaporator | 1,758 | W/K |  |
| Konduktansi luar h A | 2,327 | W/K |  |
| Konstanta waktu sel ke evaporator | 1.720,2 | s | Sebanding dengan durasi uji 1243 s, jadi belum tunak |
| Kenaikan rata-rata sel akhir, lumped 2 simpul | 0,655 | K | Model 3D: FEM 0,6403, FVM 0,6424 |
| Kenaikan evaporator akhir, lumped 2 simpul | 0,141 | K | Model 3D: FEM 0,1536, FVM 0,1522 |

Hasil 3D berada di antara batas adiabatik dan batas sel menyatu dengan tembaga. Model dua simpul memakai parameter yang sama dengan model 3D.

## Sensitivitas kenaikan suhu maksimum

Acuan 0,7348 K, FVM mesh M02.

| Parameter | Nilai yang diuji | Perubahan kenaikan maksimum |
|---|---:|---:|
| Resistansi internal sel (mΩ) | 3 dan 7 | −25,0% dan +75,0% |
| Kalor jenis sel (J/kgK) | 900 dan 1.300 | +16,7% dan −12,0% |
| Massa jenis sel (kg/m³) | 1.800 dan 2.400 | +15,6% dan −7,2% |
| Suhu lingkungan (°C), suhu awal tetap 20,71 | 19,71 dan 21,71 | −12,5% dan +12,5% |
| Arus (skala) | 0,95 dan 1,05 | −9,8% dan +10,2% |
| Kontak sel ke lantai (W/m²K) | 50 dan 2.000 | +6,3% dan −6,8% |
| Celah samping sel ke dinding (mm) | 2 dan 20 | −6,6% dan 0,0% |
| k sel dalam bidang (W/mK) | 15 dan 35 | +4,1% dan −1,9% |
| k efektif udara (skala) | 0,5 dan 1,5 | +3,5% dan −3,0% |
| Tebal pelat evaporator (mm) | 1,5 dan 2,1 | +1,1% dan −0,2% |
| Celah antarsel (mm) | 16 dan 23 | +0,5% dan −0,7% |
| k sel arah tebal (W/mK) | 0,3 dan 1,2 | +0,3% dan −0,2% |
| Koefisien dasar kotak (W/m²K) | 0 dan 8 | 0,0% dan −0,2% |
| Koefisien luar h (W/m²K) | 4 dan 12 | +0,1% dan −0,1% |
| Kontak tutup ke cincin (W/m²K) | 10 dan 100.000 | 0,0% dan 0,0% |

Resistansi internal paling menentukan. Nilai 4 mΩ adalah asumsi, sehingga resistansi hasil ukur akan mengubah kenaikan suhu secara sebanding.

![Perubahan kenaikan maksimum bila satu masukan diubah](../figures/grafik/G16_sensitivitas.png)

## Pendinginan parametrik, S01-B

| h (W/m²K) | Suhu fluida (°C) | Maks sel (K) | Rata sel akhir (K) | Evaporator akhir (K) |
|---:|---:|---:|---:|---:|
| 10 | 20,71 | 0,7313 | 0,6367 | 0,1125 |
| 50 | 20,71 | 0,7239 | 0,6223 | 0,0569 |
| 100 | 20,71 | 0,7203 | 0,6156 | 0,0373 |
| 500 | 20,71 | 0,7138 | 0,6048 | 0,0149 |
| 1.000 | 20,71 | 0,7121 | 0,6019 | 0,0112 |
| 5.000 | 20,71 | 0,7097 | 0,5981 | 0,0077 |
| 500 | 18,71 | 0,0719 | −0,4165 | −1,8744 |
| 500 | 22,71 | 1,8158 | 1,6260 | 1,9043 |

Koefisien 10 sampai 5.000 W/m²K dan suhu fluida di sini adalah nilai coba. Tabel ini bukan unjuk kerja Loop Heat Pipe.
