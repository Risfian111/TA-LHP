# Audit hasil ANSYS V1, run S01_A_20261230_234220

Hitungan V1 benar untuk model yang dibuat saat itu. Semua 23 pemeriksaan lolos, dan energinya tertutup dengan sisa 0,03%. Kelemahannya ada pada geometri: celah antarsel, pipa sumbu, dan tutup tidak sesuai CAD terbaru. Tiga hal itu diperbaiki di V2.

Audit membaca langsung `ds.dat` dan `file.rth`, lalu mencocokkannya dengan berkas teks yang diekspor. Berkas V1 tidak diubah.

## Temuan

**Simpul yang tidak dikenal.** Sebanyak 50.910 simpul itu milik 12 benda udara. Jumlahnya cocok: 9.360 simpul sel, 36.916 simpul evaporator, dan 50.910 simpul yang hanya dipakai udara, total 97.186.

**Suhu puncak.** Puncak sebenarnya 21,438 °C pada 1.166,6 s, menurut semua 252 langkah solver. Angka 21,434 °C pada 1.181,6 s berasal dari 40 waktu yang disimpan. Suhu maksimum pada akhir uji 21,416 °C. Titik terpanas ada di sel 3, 134 mm di atas dasar.

**Fluks maksimum 191,7 W/m².** Nilai ini muncul di sudut dasar sel dan naik terus bila mesh dihaluskan, jadi tidak bisa dipakai sebagai besaran desain. Fluks total sama dengan akar jumlah kuadrat tiga komponennya, dalam batas pembulatan ekspor.

**Kontak.** Hantaran ke-20 kontak ditulis manual. Tidak ada yang memakai nilai otomatis program.

**Suhu awal 20,71 °C.** Dokumen V1 menyebutnya asumsi. Nilai itu ternyata sama dengan rata-rata empat NTC yang sah (TT02, TT03, TT05, TT06) selama 60 s pertama sesi S06, yaitu 20,709 °C. NTC belum dikalibrasi dan sebaran awalnya 17,5 sampai 22,5 °C.

**Arus.** S01 memang uji dua resistor. Metadata sesi mencatat dua resistor, dan rekaman menunjukkan satu resistor sejak 68 s lalu dua resistor mulai 80 s. Rasio tegangan terhadap arus 1,90 Ω, 15% di atas nilai nominal 1,65 Ω, kemungkinan karena kabel, sambungan, dan toleransi resistor. Pembacaan INA226 tidak dipakai: arusnya hanya 0,63 kali arus JK BMS dan selisihnya sampai 6,8 A.

**Mutu mesh.** 86.918 elemen, semuanya heksahedral. Element Quality rata-rata 0,87 dan terendah 0,22, rasio aspek terbesar 5,9.

## Suhu tiap bagian pada akhir uji

| Bagian | Minimum (°C) | Rata-rata (°C) | Maksimum (°C) |
|---|---:|---:|---:|
| Sel 1 | 21,121 | 21,321 | 21,388 |
| Sel 2 | 21,139 | 21,345 | 21,409 |
| Sel 3 | 21,184 | 21,357 | 21,416 |
| Sel 4 | 21,162 | 21,354 | 21,415 |
| Sel 5 | 21,146 | 21,348 | 21,411 |
| Sel 6 | 21,108 | 21,317 | 21,385 |
| Evaporator | 20,847 | 20,874 | 20,979 |

Kolom rata-rata memakai bobot volume, sama dengan `Tavg` di `rekap.csv`. Rata-rata yang tampil di Mechanical memakai bobot simpul, sehingga dapat berbeda sampai 0,005 K.

## Neraca energi

| Bagian | Energi (J) |
|---|---:|
| Panas dari enam sel | 2.671,1 |
| Tersimpan di sel | 1.906,1 |
| Tersimpan di evaporator | 604,4 |
| Tersimpan di udara | 3,6 |
| Lepas ke lingkungan | 156,3 |
| Sisa | 0,83 |

## ANSYS terhadap FEM dan FVM Python V1

| Solver | Besaran | RMSE (K) | MAE (K) | MBE (K) | Galat maks (K) | Beda puncak (K) |
|---|---|---:|---:|---:|---:|---:|
| FEM | Maksimum sel | 0,00131 | 0,00126 | 0,00117 | 0,00160 | −0,00057 |
| FVM | Maksimum sel | 0,00209 | 0,00163 | 0,00040 | 0,00538 | 0,00488 |
| FEM | Rata-rata sel | 0,00109 | 0,00106 | 0,00095 | 0,00132 | −0,00072 |
| FVM | Rata-rata sel | 0,00671 | 0,00514 | 0,00471 | 0,01403 | 0,01337 |
| FEM | Rata-rata evaporator | 0,00026 | 0,00023 | 0,00023 | 0,00038 | 0,00031 |
| FVM | Rata-rata evaporator | 0,00505 | 0,00416 | −0,00416 | 0,00870 | −0,00870 |

Tabel ini verifikasi numerik, bukan validasi eksperimen. FEM V1 memakai mesh, kontak, dan kondisi batas dari berkas ANSYS, jadi kecocokannya hanya menguji penyusunan dan penyelesaian persamaan. FVM memakai grid sendiri, tetapi parameter fisiknya sama.

## Yang kurang pada V1

| Masalah | Perbaikan di V2 |
|---|---|
| Celah antarsel 23 mm dari CAD lama | 19 mm dari CAD 29 Desember 2026 |
| Tiga pipa sumbu dan lubang sekat dihapus | Dimodelkan |
| Tutup menyatu dengan atap, tanpa celah 5 mm | Pelat terpisah dengan kontak dan celah |
| Satu nilai konduktivitas udara untuk semua celah di ruang baterai | Dihitung per lebar celah |
| Terminal dan kabel tidak ada | Diuji sebagai kasus terpisah |
| Belum ada studi mesh dan langkah waktu pada V1 ANSYS | Studi lengkap di Python, pilihan mesh 4 mm untuk ANSYS |

Daftar lengkap ada di folder `audit`: `BODY_REGISTER_V1.csv` (22 benda), `kontak_v1.csv` (20 kontak), `berkas_v1.csv` (isi dan SHA-256 berkas ekspor), dan `energi_v1.csv` (energi pada 40 waktu).
