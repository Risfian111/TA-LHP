# Laporan Kemajuan: Simulasi Termal Transien Battery Pack LiFePO₄ 6S1P 22 Ah

30 Desember 2026

**Status metode.** Seluruh hasil numerik di laporan ini berasal dari solver volume hingga (FVM) tiga dimensi yang ditulis dalam Python, **bukan dari ANSYS Mechanical**. Geometri dan skrip penyiapan ANSYS sudah dibuat, tetapi simulasi ANSYS belum dijalankan karena lisensi resmi belum tersedia.

## 1. Model

- Enam sel prismatik 22 × 65 × 146 mm, jarak antarsel 45 mm, dalam kotak tembaga 344 × 198 × 209 mm dengan tebal dinding 2 mm.
- Panas sel dihitung dari arus discharge. Resistansi 4 mΩ per sel adalah asumsi.
- Konveksi luar 8 W/m²K dan hantaran kontak 250 W/m²K adalah asumsi.
- Suhu awal dan suhu lingkungan 20,71 °C.
- Kelompok A tanpa pendinginan aktif. Kelompok B adalah studi parametrik pendinginan dengan koefisien asumsi 500 W/m²K, bukan unjuk kerja LHP terukur.

![Gambar 1. Arus discharge masukan](../14_Figures/G01_arus_discharge.png)

![Gambar 2. Pembangkitan panas pack](../14_Figures/G03_panas_pack.png)

## 2. Hasil

| Skenario | Sumber arus | Kenaikan suhu maksimum A, tanpa pendinginan (K) | Kenaikan suhu maksimum B, parametrik (K) |
|---|---|---|---|
| S01, 2 resistor | Eksperimen | 0,732 | 0,711 |
| X05, 3 resistor | Eksperimen | 2,816 | Tidak dihitung |
| T01, 2 resistor | Teoretis | 2,882 | 1,987 |
| T02, 4 resistor | Teoretis | 8,195 | 6,718 |
| T03, 6 resistor | Teoretis | 14,130 | 12,581 |

Pengujian 4 dan 6 resistor belum pernah dilakukan, sehingga T02 dan T03 tidak boleh dibaca sebagai hasil eksperimen. Titik terpanas S01-A berada pada sel 3.

![Gambar 3. Suhu enam sel, S01-A](../14_Figures/G04_suhu_enam_sel_S01_A.png)

![Gambar 4. Perbandingan beban](../14_Figures/G10_perbandingan_beban.png)

![Gambar 5. Kontur suhu akhir S01-A, solver FVM Python](../11_Simulation_Results/Python_FVM/S01_A/kontur/S01_A_akhir_isometrik.png)

## 3. Verifikasi numerik

- Semua 13 uji verifikasi solver lulus.
- Selisih terhadap solver elemen hingga terpisah 0,8–2,9% bila kontak udara–lantai dimatikan, dan 16–18% pada kontak acuan. Penyebab selisih kedua adalah tepi dasar sel yang tidak tertangkap grid kasar. Setelah sudut diperhalus pada irisan 2D, kedua metode berbeda paling banyak 0,11%.
- Akibat efek tepi itu, suhu puncak hasil produksi terlalu tinggi sekitar 0,7–2,6%.
- Ukuran grid 12 sampai 3,5 mm menghasilkan kenaikan maksimum S01-A 0,731–0,733 K.
- Langkah waktu 40 sampai 2,5 s menghasilkan 0,726–0,732 K.

## 4. Perbandingan dengan NTC

Model **belum tervalidasi** terhadap pengukuran.

| Uji | Perubahan suhu NTC (K) | Simulasi di titik NTC (K) |
|---|---|---|
| X05 | 13,5 sampai 22,4 | 2,5 sampai 2,7 |
| S01 | −0,66 sampai −0,56 | 0,65 sampai 0,68 |

Angka NTC memakai konversi firmware. NTC belum dikalibrasi dan suhu ruang tidak direkam. Pada X05, model tanpa pelepasan panas sekalipun hanya naik 4,63 K dengan resistansi 4 mΩ. Selisih itu mengarah pada asumsi panas, suhu ruang, atau pembacaan NTC, bukan hanya pendinginan.

![Gambar 6. Simulasi terhadap NTC](../14_Figures/G17_simulasi_terhadap_NTC.png)

## 5. Pekerjaan berikutnya

1. Memperoleh lisensi ANSYS resmi dan menjalankan Transient Thermal.
2. Mengukur resistansi sel, mengkalibrasi NTC, dan merekam suhu ruang.
3. Menguji beban 4 dan 6 resistor.
4. Membandingkan hasil ANSYS, FVM, dan pengukuran.
