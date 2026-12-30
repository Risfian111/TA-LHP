# Simulasi Termal Battery Pack pada Discharge Dua Resistor

**Catatan kerja, hapus setelah kolom ANSYS terisi.** Tanda … menunggu run ANSYS V2. Setelah run selesai, jalankan `python GENERATE_REPORT.py` agar kolomnya terisi, lalu cocokkan kalimat pembahasan dengan angkanya.

## Metode

Suhu pack dihitung dengan konduksi panas transien tiga dimensi selama 1.242,8 s, sama dengan durasi uji 25 Desember 2026. Model memuat enam sel, kotak evaporator tembaga berongga beserta sekat dan tiga pipa sumbunya, tutup, serta udara di dalamnya. Seluruhnya ada 49 benda. Dimensinya diambil dari CAD: sel 22 × 65 × 146 mm, celah bersih antarsel 19 mm, dan pelat 2 mm.

Panas tiap sel dihitung dari arus terukur BMS sebagai I²R, dengan R = 4 mΩ yang merupakan asumsi. Arus sama untuk semua sel karena rangkaiannya seri. Panas disebar merata di volume sel.

| Parameter | Nilai | Sumber |
|---|---|---|
| Arus puncak dan RMS | 10,64 A dan 9,46 A | Terukur, JK BMS |
| Resistansi internal | 4 mΩ per sel | Asumsi |
| Massa jenis dan kalor jenis sel | 2.183 kg/m³ dan 1.106 J/kgK | Lin dkk. (2022) |
| Konduktivitas sel, tebal dan bidang | 0,52 dan 26,6 W/mK | Lin dkk. (2022) |
| Tembaga: ρ, cp, k | 8.933 kg/m³, 385 J/kgK, 401 W/mK | Incropera dkk. |
| Kontak sel ke lantai evaporator | 250 W/m²K | Asumsi |
| Perpindahan panas permukaan luar | 8 W/m²K | Asumsi, konveksi alami dan radiasi |
| Suhu awal dan lingkungan | 20,71 °C | Rata-rata empat NTC, 60 s pertama |

Persamaan yang sama diselesaikan dengan ANSYS Mechanical dan dua solver Python, yaitu metode elemen hingga (FEM) dengan 1.010.880 elemen dan metode volume hingga (FVM) dengan 2.070.600 volume. Mesh kedua solver dibuat terpisah. Langkah waktunya 5 s.

## Hasil

| Besaran | ANSYS | FEM | FVM |
|---|---:|---:|---:|
| Kenaikan suhu maksimum sel (K) | … | 0,733 | 0,734 |
| Kenaikan rata-rata enam sel, akhir uji (K) | … | 0,640 | 0,642 |
| Kenaikan rata-rata evaporator, akhir uji (K) | … | 0,154 | 0,152 |

Suhu tertinggi 21,44 °C terjadi di sel 3 pada 1.168 s, sesaat sebelum beban dilepas. Titik itu berada di bagian atas sel, karena bagian bawah sel melepas panas ke lantai evaporator. Suhu rata-rata antarsel berbeda paling besar 0,04 K, dan sel di kedua ujung paling dingin.

![Suhu di potongan memanjang saat puncak](../figures/kontur/K10_potongan_memanjang.png)

![Suhu maksimum, rata-rata, dan minimum sel](../figures/grafik/G05_suhu_maks_min.png)

Dari 2.670 J panas yang timbul, 73% tersimpan di sel, 22% di evaporator, dan 5% dilepas ke lingkungan.

## Pembahasan

Kenaikan suhu kecil karena panasnya kecil. Pada arus puncak, tiap sel hanya melepas 0,45 W, sedangkan kapasitas panas satu sel sekitar 504 J/K. Seandainya tidak ada panas yang keluar dari sel, kenaikannya hanya 0,88 K.

FEM dan FVM berbeda 1,2 mK pada kenaikan maksimum. Penghalusan mesh dari 474 ribu menjadi 2,07 juta volume mengubah kenaikan maksimum kurang dari 1 mK. Ketidakpastian hasil karena itu berasal dari parameter fisik, terutama resistansi internal. Bila resistansinya 3 atau 7 mΩ, kenaikan suhu maksimum menjadi 0,55 atau 1,29 K.

Celah antarsel berpengaruh kecil pada kondisi ini. Celah 16 mm memberi 0,739 K dan celah 19 mm memberi 0,735 K.

## Keterbatasan

1. Resistansi internal, kontak termal, dan koefisien perpindahan panas luar masih asumsi.
2. Metadata sesi uji mencatat celah 16 mm dan fluida aseton di dalam LHP. Model ini memakai celah 19 mm dari CAD dan jaket berisi udara.
3. NTC belum dikalibrasi. Pembacaannya turun sekitar 0,6 K selama uji, sedangkan simulasi naik, jadi model belum tervalidasi.
4. Uji dengan empat dan enam resistor belum ada rekaman arusnya, jadi tidak dihitung.
