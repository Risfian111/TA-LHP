# Laporan verifikasi V3

Verifikasi numerik S01-A: 2 resistor, arus JK BMS, tanpa pendinginan aktif. Suhu ini belum divalidasi terhadap pengukuran karena NTC belum dikalibrasi.

## Ringkasan

| Solver | Level terhalus | Elemen | Maksimum sel (K) | Rata-rata sel, akhir (K) | Evaporator, akhir (K) |
|---|---|---|---|---|---|
| FEM Python | M04 | 1.964.310 | 0,7299 | 0,6395 | 0,1533 |
| FVM Python | M06 | 9.943.560 | 0,7308 | 0,6409 | 0,1524 |
| ANSYS V3 | NOT_RUN | – | – | – | – |

- ANSYS V3 **belum dijalankan**. Pembandingnya masih satu run ANSYS V2 mesh 6 mm (154.522 simpul, tanpa terminal).
- Bila seluruh panas tertahan di sel, kenaikan rata-ratanya 0,883 K. Itu batas atas untuk arus 10 A dan resistansi 4 mΩ, jadi kenaikan di bawah 1 K bukan akibat mesh kasar.
- Hasil paling bergantung pada resistansi internal sel dan sumber arus. Keduanya belum diukur atau dikalibrasi.

## Mesh M01 sampai M08

Mesh heksahedral yang sama dipakai FEM Python dan deck ANSYS APDL. FVM memakai grid Cartesian sendiri.

| Level | Elemen | Lapis pelat | Jacobian min | Element Quality rata-rata | Skewness maks | FEM | FVM | ANSYS |
|---|---|---|---|---|---|---|---|---|
| M01 | 278.120 | 2 | 0,696 | 0,546 | 0,510 | PASS | PASS | NOT_RUN |
| M02 | 494.952 | 2 | 0,696 | 0,610 | 0,510 | PASS | PASS | NOT_RUN |
| M03 | 953.160 | 4 | 0,696 | 0,496 | 0,510 | PASS | PASS | NOT_RUN |
| M04 | 1.964.310 | 4 | 0,696 | 0,570 | 0,510 | PASS | PASS | NOT_RUN |
| M05 | 4.957.680 | 6 | 0,696 | 0,571 | 0,510 | PENDING_RESOURCES | PASS | NOT_RUN |
| M06 | 9.974.296 | 8 | 0,696 | 0,557 | 0,510 | PENDING_RESOURCES | PASS | NOT_RUN |
| M07 | 19.863.582 | 10 | 0,696 | 0,582 | 0,510 | PENDING_RESOURCES | PENDING_RESOURCES | NOT_RUN |
| M08 | 29.971.242 | 12 | 0,696 | 0,573 | 0,510 | PENDING_RESOURCES | PENDING_RESOURCES | NOT_RUN |

Mutu dihitung dari definisi mesh. Status di tiga kolom terakhir menunjukkan solve. PENDING_RESOURCES berarti RAM laptop pembuat V3 tidak cukup.

![Mesh M01 sampai M08](../figures/kontur/K25_mesh_M01_M08.png)

## Kebebasan mesh

| Solver | Perubahan | Maksimum sel (K) | Rata-rata sel (K) | Evaporator (K) | Batas 0,01 K | Batas 0,005 K |
|---|---|---|---|---|---|---|
| FEM | M01 ke M02 | 0,00147 | 0,00218 | −0,00134 | PASS | PASS |
| FEM | M02 ke M03 | 0,00059 | 0,00065 | −0,00040 | PASS | PASS |
| FEM | M03 ke M04 | 0,00042 | 0,00064 | −0,00039 | PASS | PASS |
| FVM | M01 ke M02 | −0,00049 | −0,00084 | 0,00051 | PASS | PASS |
| FVM | M02 ke M03 | −0,00020 | −0,00032 | 0,00018 | PASS | PASS |
| FVM | M03 ke M04 | −0,00034 | −0,00053 | 0,00032 | PASS | PASS |
| FVM | M04 ke M05 | −0,00029 | −0,00041 | 0,00024 | PASS | PASS |
| FVM | M05 ke M06 | −0,00012 | −0,00019 | 0,00011 | PASS | PASS |

| Solver | Level | Besaran | Orde teramati | Ekstrapolasi (K) | GCI (%) | Keterangan |
|---|---|---|---|---|---|---|
| FEM | M02 M03 M04 | Maksimum sel | 1,88 | 0,7306 | 0,127 | Berlaku |
| FEM | M02 M03 M04 | Rata-rata sel | 0,55 | 0,6440 | 0,877 | Berlaku |
| FEM | M02 M03 M04 | Rata-rata evaporator | 0,52 | 0,1504 | 2,405 | Berlaku |
| FVM | M04 M05 M06 | Maksimum sel | 2,15 | 0,7306 | 0,033 | Berlaku |
| FVM | M04 M05 M06 | Rata-rata sel | 1,89 | 0,6406 | 0,067 | Berlaku |
| FVM | M04 M05 M06 | Rata-rata evaporator | 1,95 | 0,1526 | 0,158 | Berlaku |
| ANSYS APDL | – | Semua besaran | – | – | – | NOT_RUN: butuh tiga level |

GCI hanya dilaporkan bila perubahan monoton dan orde teramati antara 0,5 dan 4. Lapis pelat dan ukuran dekat dinding tidak diperhalus dengan rasio yang persis sama di setiap level, jadi orde teramati bisa jauh dari 2.

![Kebebasan mesh](../figures/grafik/G04_kebebasan_mesh.png)

## Langkah waktu

| Solver | Mesh | Langkah (s) | Maksimum sel (K) | Rata-rata sel (K) | Beda terhadap 1 s (K) | Batas 0,005 K |
|---|---|---|---|---|---|---|
| FVM | M02 | 20,0 | 0,7278 | 0,6412 | 0,00439 | PASS |
| FVM | M02 | 10,0 | 0,7306 | 0,6420 | 0,00158 | PASS |
| FVM | M02 | 5,0 | 0,7317 | 0,6424 | 0,00044 | PASS |
| FVM | M02 | 2,5 | 0,7320 | 0,6426 | 0,00016 | PASS |
| FVM | M02 | 1,0 | 0,7322 | 0,6427 | 0,00000 | PASS |
| FEM | M01 | 20,0 | 0,7235 | 0,6350 | 0,00438 | PASS |
| FEM | M01 | 10,0 | 0,7263 | 0,6357 | 0,00157 | PASS |
| FEM | M01 | 5,0 | 0,7274 | 0,6361 | 0,00044 | PASS |
| FEM | M01 | 2,5 | 0,7277 | 0,6363 | 0,00016 | PASS |
| FEM | M01 | 1,0 | 0,7278 | 0,6364 | 0,00000 | PASS |

Solve ANSYS memakai langkah awal 0,5 s, minimum 0,25 s, dan maksimum 5 s.

## Antar solver

| Perbandingan | Besaran | RMSE (K) | MAE (K) | Galat maks (K) | Beda puncak (K) | Beda waktu puncak (s) | Batas 0,02 K |
|---|---|---|---|---|---|---|---|
| FEM M04 terhadap FVM M06 | Maksimum sel | 0,0004 | 0,0003 | 0,0010 | −0,0009 | 0,0 | PASS |
| FEM M04 terhadap FVM M06 | Rata-rata sel | 0,0007 | 0,0006 | 0,0014 | −0,0013 | 0,0 | PASS |
| FEM M04 terhadap FVM M06 | Rata-rata evaporator | 0,0005 | 0,0004 | 0,0009 | 0,0009 | 0,0 | PASS |
| FEM M04 V3 terhadap ANSYS V2 6 mm | Maksimum sel | 0,0033 | 0,0031 | 0,0042 | −0,0008 | 0,0 | PASS |
| FEM M04 V3 terhadap ANSYS V2 6 mm | Rata-rata sel | 0,0023 | 0,0019 | 0,0054 | 0,0046 | 0,0 | PASS |
| FEM M04 V3 terhadap ANSYS V2 6 mm | Rata-rata evaporator | 0,0026 | 0,0022 | 0,0043 | −0,0043 | 0,0 | PASS |
| FVM M06 V3 terhadap ANSYS V2 6 mm | Maksimum sel | 0,0031 | 0,0029 | 0,0040 | 0,0001 | 0,0 | PASS |
| FVM M06 V3 terhadap ANSYS V2 6 mm | Rata-rata sel | 0,0028 | 0,0023 | 0,0068 | 0,0058 | 0,0 | PASS |
| FVM M06 V3 terhadap ANSYS V2 6 mm | Rata-rata evaporator | 0,0031 | 0,0026 | 0,0052 | −0,0052 | 0,0 | PASS |
| ANSYS V3 | Semua besaran | – | – | – | – | – | NOT_RUN |
| Model lumped 2 simpul terhadap FEM M04 | Maksimum sel | 0,0307 | 0,0248 | 0,0553 | −0,0521 | 0,0 | INFO |
| Model lumped 2 simpul terhadap FEM M04 | Rata-rata sel | 0,0095 | 0,0079 | 0,0158 | 0,0156 | 0,0 | INFO |
| Model lumped 2 simpul terhadap FEM M04 | Rata-rata evaporator | 0,0073 | 0,0060 | 0,0124 | −0,0124 | 0,0 | INFO |

![Antar solver](../figures/grafik/G03_antar_solver.png)

## Neraca energi

| Skenario | Solver | Level | Masuk (J) | Sel (J) | Evaporator (J) | Lingkungan (J) | Sisa relatif | Status |
|---|---|---|---|---|---|---|---|---|
| S01_A | FEM | M01 | 2.670,5 | 1.923,8 | 594,5 | 145,1 | 1,4e-09 | PASS |
| S01_A | FEM | M02 | 2.670,5 | 1.930,4 | 589,3 | 143,7 | 2,7e-09 | PASS |
| S01_A | FEM | M03 | 2.670,5 | 1.932,4 | 587,8 | 143,2 | 1,9e-09 | PASS |
| S01_A | FEM | M04 | 2.670,5 | 1.934,3 | 586,3 | 142,8 | 1,0e-09 | PASS |
| S01_A | FVM | M01 | 2.670,5 | 1.945,4 | 577,9 | 140,1 | 8,6e-09 | PASS |
| S01_A | FVM | M02 | 2.670,5 | 1.942,8 | 579,9 | 140,7 | 1,2e-08 | PASS |
| S01_A | FVM | M03 | 2.670,5 | 1.941,8 | 580,6 | 141,0 | 4,3e-09 | PASS |
| S01_A | FVM | M04 | 2.670,5 | 1.940,2 | 581,8 | 141,4 | 5,0e-09 | PASS |
| S01_A | FVM | M05 | 2.670,5 | 1.939,0 | 582,7 | 141,7 | 4,2e-09 | PASS |
| S01_A | FVM | M06 | 2.670,5 | 1.938,4 | 583,1 | 141,9 | 3,9e-09 | PASS |
| S01_B | FVM | M03 | 2.670,5 | 1.820,3 | 57,2 | 14,0 | 5,2e-09 | PASS |

Pada S01_B sisa panas keluar lewat pendingin parametrik.

## Sensitivitas

FVM M02. Setiap baris mengubah satu asumsi dari model acuan.

| Parameter | Nilai | Maksimum sel (K) | Rata-rata sel (K) | Perubahan maksimum (%) | Status |
|---|---|---|---|---|---|
| Acuan | Kontak 250, clearance 20 mm, h 8, R 4 mΩ, JK BMS | 0,7317 | 0,6424 | 0,0 | PASS |
| Kontak sel ke lantai | 50 W/m²K | 0,7776 | 0,7264 | 6,3 | PASS |
| Kontak sel ke lantai | 1000 W/m²K | 0,6932 | 0,5735 | −5,3 | PASS |
| Kontak sel ke lantai | 2000 W/m²K | 0,6822 | 0,5548 | −6,8 | PASS |
| Clearance samping | 2 mm | 0,6802 | 0,5972 | −7,0 | PASS |
| Konveksi luar | 4 W/m²K | 0,7328 | 0,6447 | 0,1 | PASS |
| Konveksi luar | 12 W/m²K | 0,7308 | 0,6403 | −0,1 | PASS |
| Konveksi dasar kotak | 8 W/m²K | 0,7301 | 0,6389 | −0,2 | PASS |
| k efektif udara | x 0,5 | 0,7580 | 0,6685 | 3,6 | PASS |
| k efektif udara | x 1,5 | 0,7095 | 0,6201 | −3,0 | PASS |
| Nu celah antarsel dan samping | 1,5 | 0,7279 | 0,6379 | −0,5 | PASS |
| Terminal | dihapus | 0,7346 | 0,6436 | 0,4 | PASS |
| Resistansi internal sel | 3 mΩ | 0,5488 | 0,4818 | −25,0 | PASS |
| Resistansi internal sel | 7 mΩ | 1,2806 | 1,1241 | 75,0 | PASS |
| Sumber arus | INA226 | 0,2925 | 0,2567 | −60,0 | PASS |
| Geometri | AS_BUILT_EXPERIMENT | 0,7356 | 0,6458 | 0,5 | PASS |
| Geometri | DESIGN_VARIATION | 0,6923 | 0,6146 | −5,4 | PASS |

![Sensitivitas](../figures/grafik/G07_sensitivitas.png)

## Celah udara dan konveksi

| Celah | L (mm) | Rayleigh | Nu korelasi | Nu model | Kesimpulan |
|---|---|---|---|---|---|
| Antarsel | 19 | 21 | 1,00 | 1,00 | Sesuai |
| Samping sel | 20 | 401 | 1,03 | 1,00 | Sesuai |
| Ujung kiri | 30 | 1.353 | 1,58 | 1,00 | Beda; rentangnya diuji pada sensitivitas |
| Ujung kanan | 47 | 5.202 | 2,53 | 1,00 | Beda; rentangnya diuji pada sensitivitas |
| Atas sel | 48 | 5.541 | 2,00 | 2,00 | Sesuai |
| Jaket samping | 48 | 571 | 1,46 | 1,50 | Sesuai |

Radiasi celah sudah ada di dalam konduktivitas efektif udara. Permukaan luar hanya memakai satu koefisien gabungan 8 W/m²K. Jadi konveksi dan radiasi tidak terhitung dua kali.

## Pemeriksaan skrip dan deck ANSYS

| Pemeriksaan | PASS | Jumlah | Berkas |
|---|---|---|---|
| Geometri untuk Workbench | 7 | 7 | audit/validasi_geometri_v3.csv |
| Deck APDL M01 | 16 | 16 | verification/periksa_dat_v3_M01.csv |
| Deck APDL M02 | 12 | 12 | verification/periksa_dat_v3_M02.csv |
| Skrip SpaceClaim, Workbench, Mechanical dengan objek tiruan | 27 | 27 | verification/uji_skrip_ansys.csv |
| Peluncur dengan ANSYS tiruan | 24 | 24 | verification/uji_peluncur.csv |

Uji ini memeriksa isi berkas dan alur skrip. Uji ini **tidak** membuktikan ANSYS sudah menyelesaikan model V3.

## Status

| Bagian | Status | Keterangan |
|---|---|---|
| CAD_BASELINE | PASS | Ukuran dari STEP SolidWorks |
| AS_BUILT_EXPERIMENT | REQUIRES_VERIFICATION | Hanya celah 16 mm yang punya catatan sesi |
| DESIGN_VARIATION | REQUIRES_VERIFICATION | Pelat 1,5 mm dan clearance 2 mm |
| Kebebasan mesh Python | PASS | FEM M04, FVM M06 |
| Kebebasan mesh ANSYS | NOT_RUN | 0 level selesai |
| ANSYS Workbench V3 6 mm | NOT_RUN | 0 run |
| ANSYS M05 sampai M08 | NOT_RUN | Deck siap. Pada laptop ini PENDING_RESOURCES |
| CURRENT_JK_BMS | REQUIRES_VERIFICATION | Belum dikalibrasi |
| CURRENT_INA226 | REQUIRES_VERIFICATION | Rasio 0,632 terhadap JK BMS |
| CURRENT_VALIDATED_REFERENCE | PENDING_DATA | Butuh clamp meter atau shunt terkalibrasi |
| S01_A | PASS | Python |
| S01_B | PASS | Python, pendingin parametrik |
| S02_A, S02_B, S03_A, S03_B | PENDING_DATA | Belum ada rekaman arus 4 dan 6 resistor |
| Fluent dan LHP | NOT_RUN | Data LHP belum ada |
| Validasi terhadap suhu terukur | PENDING_DATA | NTC belum dikalibrasi |
