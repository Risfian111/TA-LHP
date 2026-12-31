# Perubahan model dari V1 ke V2

Geometri V2 mengikuti CAD terbaru, tetapi kenaikan suhu maksimum tetap sekitar 0,73 K. Penyebabnya adalah panas yang kecil: rata-rata 0,36 W per sel selama uji, bukan bentuk model yang terlalu sederhana. Tidak ada parameter yang diubah untuk mengejar suhu tertentu. Resistansi, arus, kapasitas panas, dan koefisien konveksi sama dengan V1.

## Yang diubah

| Bagian | V1 | V2 | Sumber |
|---|---|---|---|
| Celah antarsel | 23 mm | 19 mm, jarak pusat 41 mm | CAD 29 Desember 2026 |
| Pipa sumbu | Dihapus | Tiga pipa tembaga 30/28 mm | CAD |
| Lubang keempat pada sekat | Ditutup | Terbuka, tanpa pipa | CAD |
| Tutup | Menyatu dengan atap | Pelat terpisah, kontak 250 W/m²K, celah 5 mm | CAD |
| Konduktivitas efektif udara | Tiga nilai | Delapan nilai menurut lebar celah, konveksi, dan radiasi | Dihitung |
| Kontak | 20 pasangan | 31 pasangan, luas diperiksa satu per satu | STEP V2 |
| Terminal dan kabel | Tidak ada | Diuji sebagai kasus terpisah | DED lembar 6 |

Sekat membagi rongga jaket menjadi ruang evaporator dan ruang kompensasi. Sekat itu sudah ada di V1. Port luar ditutup di kedua model karena pada alat tersambung ke soket dan pipa.

## Pengaruh tiap perubahan

Dihitung satu per satu dengan FVM pada mesh M03. Setiap baris melanjutkan baris sebelumnya.

| Tahap | Maks sel (K) | Rata sel akhir (K) | Evaporator akhir (K) |
|---|---:|---:|---:|
| 0. Geometri dan parameter V1 | 0,7301 | 0,6421 | 0,1565 |
| 1. Celah antarsel 23 menjadi 19 mm | 0,7342 | 0,6468 | 0,1537 |
| 2. Pipa sumbu dan lubang sekat | 0,7336 | 0,6458 | 0,1495 |
| 3. Tutup terpisah dengan celah 5 mm | 0,7335 | 0,6460 | 0,1500 |
| 4. k efektif udara dihitung per celah (V2) | 0,7345 | 0,6436 | 0,1515 |
| 5. V2 ditambah terminal dan kabel AWG 10 | 0,7285 | 0,6412 | 0,1516 |

Terminal dan kabel menurunkan puncak menjadi 0,729 K karena menambah kapasitas panas tepat di dekat titik terpanas. Jalur kabelnya skematik, jadi kasus itu tidak dijadikan acuan.

## V1 dan V2 berdampingan

| Besaran | V1, ANSYS | V2, FEM Python M04 | V2, ANSYS |
|---|---:|---:|---:|
| Celah antarsel (mm) | 23 | 19 |  |
| Volume satu sel (mm³) | 208.780 | 208.780 |  |
| Massa enam sel (kg) | 2,735 | 2,735 |  |
| Volume tembaga (mm³) | 1.071.344 | 1.111.846 |  |
| Massa tembaga (kg) | 9,570 | 9,932 |  |
| Tebal pelat (mm) | 2,0 | 2,0 |  |
| Pipa sumbu | 0 | 3 |  |
| Celah tutup (mm) | 0 | 5 |  |
| Jumlah benda | 22 | 49 |  |
| Pasangan kontak | 20 | 31 |  |
| Simpul | 97.186 | 1.046.049 |  |
| Elemen padat | 86.918 | 1.010.880 |  |
| Element Quality rata-rata dan terendah | 0,87 dan 0,22 | 0,55 dan 0,06 |  |
| Rasio aspek terbesar | 5,9 | 9,6 |  |
| Suhu maksimum sel (°C) | 21,438 | 21,443 |  |
| Kenaikan maksimum sel (K) | 0,728 | 0,733 | 0,730 |
| Kenaikan rata-rata sel, akhir (K) | 0,630 | 0,640 | 0,634 |
| Kenaikan rata-rata evaporator, akhir (K) | 0,164 | 0,154 | 0,158 |
| Energi panas (J) | 2.671 | 2.670 |  |
| Lepas ke lingkungan (J) | 156 | 143 |  |
| Waktu hitung (s) | 831 | 759 |  |

Element Quality di bawah 0,1 pada V2 hanya ada di pelat tembaga, karena tebal 2 mm dibagi empat lapis. Studi mesh menunjukkan hasilnya tidak bergantung pada elemen tersebut.

## Jalur panas

![Energi yang lewat tiap jalur sampai akhir uji](../figures/grafik/G20_jalur_panas.png)

Sebagian besar panas tinggal di sel. Dari panas yang keluar, dua pertiga lewat kontak dasar dan sepertiga lewat udara.

## Hal yang perlu dipastikan

| Hal | Sumber yang berbeda | Dipakai | Pengaruh pada kenaikan maksimum |
|---|---|---|---|
| Celah antarsel saat uji S06 | CAD 19 mm, metadata sesi 16 mm | 19 mm | +0,5% bila 16 mm |
| Tebal pelat | CAD 2,0 mm, gambar kerja 2,1 mm, brief 1,5 mm | 2,0 mm | +1,1% bila 1,5 mm |
| Clearance 2 mm | Tidak ditemukan di CAD dan gambar. Jarak sel ke dinding samping 20 mm | 20 mm | −6,6% bila 2 mm |
| Resistansi internal sel | Brief 4 mΩ, datasheet LF22K paling besar 3 mΩ, lereng V–I pack 7 mΩ termasuk sambungan | 4 mΩ | −25,0% bila 3 mΩ, +75,0% bila 7 mΩ |
| Ukuran dan tipe sel | CAD 22 × 65 × 146 mm, datasheet LF22K 17,7 × 131,8 × 148,7 mm. Foto cocok dengan CAD | CAD | Lewat massa: +15,6% bila 1.800 kg/m³ |
| Pipa sumbu keempat | CAD hanya berupa lubang | Lubang | Kecil, ketiga pipa lain hanya mengubah 0,1% |
| Nomor sel | DED: OUT+ di sel 1. Laporan: kutub negatif di sel 1 | Sel 1 di sisi kiri CAD | Tidak ada, hanya penamaan |
| Isi LHP | Metadata: aseton, volume tidak dicatat | Udara | −1,5% bila 60% terisi aseton |
| Suhu ruang | Tidak direkam | Sama dengan suhu awal | ±12,5% untuk ±1 °C |

Yang paling perlu diukur adalah resistansi internal sel, lalu massa sel dan suhu ruang.
