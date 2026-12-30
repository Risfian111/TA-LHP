# Bahan Analisis Pendukung: Simulasi Termal Transien Battery Pack LiFePO₄ 6S1P 22 Ah

Bahan ini mendukung analisis tugas akhir dan tidak mengubah rumusan maupun batasan masalah. Seluruh hasil numerik berasal dari solver volume hingga (FVM) tiga dimensi dalam Python, **bukan dari ANSYS**. Sebutkan metode itu bila angka di bawah dikutip.

# Bab 2. Tinjauan Pustaka

## 2.1 Pembangkitan panas pada baterai

Neraca energi umum sel baterai diturunkan oleh Bernardi dkk. (1985). Bila pengaruh pencampuran dan perubahan fasa diabaikan, laju pembangkitan panas saat discharge dapat ditulis:

Q = I (U − V) − I T (dU/dT)

I adalah arus discharge (A), U tegangan rangkaian terbuka (V), V tegangan terminal (V), dan T suhu mutlak (K). Suku pertama adalah panas takreversibel akibat rugi tegangan. Suku kedua adalah panas reversibel akibat perubahan entropi.

Suku kedua memerlukan koefisien entropi dU/dT yang diukur pada berbagai SOC. Data itu tidak tersedia pada penelitian ini, sehingga persamaan Bernardi tidak diterapkan dan hanya pemanasan resistif yang dihitung.

## 2.2 Pemanasan Joule

Bila rugi tegangan dinyatakan dengan resistansi internal R, panas setiap sel menjadi:

P(t) = I(t)² R

Pada rangkaian seri, arus yang sama mengalir melalui semua sel. Panas pack adalah jumlah panas keenam sel. Daya listrik keluaran V × I bukan panas di dalam sel, karena sebagian besar daya itu dilepas pada beban.

## 2.3 Konduksi, konveksi, dan radiasi

- **Konduksi** mengikuti hukum Fourier, q = −k ∇T. Sel baterai bersifat anisotropik. Lin dkk. (2022) mengukur 0,52 W/m·K pada arah tebal dan 26,6 W/m·K pada arah bidang untuk sel pouch LiFePO₄ 20 Ah.
- **Konveksi** pada permukaan dinyatakan dengan q = h (T − T∞).
- **Radiasi** pada selisih suhu kecil dapat dilinearkan dan digabung ke dalam koefisien h.

## 2.4 Perpindahan panas transien

Persamaan energi untuk benda padat dengan sumber panas:

ρ c ∂T/∂t = ∇·(k ∇T) + q(t), dengan q(t) = P(t)/V

V adalah volume badan sel. Suku kiri menyatakan energi yang tersimpan. Pada pengujian yang singkat, sebagian besar panas masih tersimpan di sel dan evaporator.

## 2.5 Perpindahan panas pada evaporator

Panas sel mencapai dinding evaporator melalui kontak dasar sel dan melalui udara di sekitar sel. Permukaan kontak nyata tidak menempel sempurna, sehingga timbul resistansi kontak. Pada Loop Heat Pipe, fluida kerja menguap di evaporator dan membawa panas laten ke kondensor. Proses perubahan fasa itu tidak dimodelkan di sini.

## 2.6 Metode numerik

Metode volume hingga membagi domain menjadi volume kecil dan menerapkan neraca energi pada masing-masing volume. Metode elemen hingga, yang dipakai ANSYS Mechanical, mendekati suhu di dalam elemen dengan fungsi bentuk. Keduanya menuju solusi yang sama bila mesh cukup halus. Integrasi waktu memakai skema Euler implisit yang stabil untuk langkah waktu besar.

# Bab 3. Metodologi

## 3.1 Geometri

Geometri diturunkan dari rakitan SolidWorks V2.

| Bagian | Ukuran |
|---|---|
| Badan sel, 6 buah | 22 × 65 × 146 mm, volume 208,78 cm³ |
| Jarak antarpermukaan sel | 23 mm |
| Boks evaporator tembaga | 344 × 209 × 198 mm |
| Tebal pelat | 2 mm |

Busbar dan terminal tidak dimodelkan karena tidak ada sebagai komponen terpisah pada CAD. Tiga perbedaan berikut perlu dikonfirmasi dengan pengukuran:

| Besaran | CAD | Sumber lain |
|---|---|---|
| Ukuran sel | 22 × 65 × 146 mm | 17,7 × 131,8 × 148,7 mm, LF22K pada naskah laporan |
| Jarak antarsel | 23 mm | 19 mm, spesifikasi awal |
| Tebal pelat | 2 mm | 1,5 mm, spesifikasi awal |

## 3.2 Material

| Material | Massa jenis (kg/m³) | Kalor jenis (J/kg·K) | Konduktivitas (W/m·K) | Sumber |
|---|---:|---:|---|---|
| Sel LiFePO₄ efektif | 2.183 | 1.106 | 0,52 arah tebal; 26,6 arah bidang | Lin dkk. (2022), sel sejenis |
| Tembaga | 8.933 | 385 | 401 | Incropera dkk. |
| Udara di celah | 1,16 | 1.007 | 0,092–0,22 efektif | Dihitung, termasuk konveksi dan radiasi |

## 3.3 Data arus discharge

| Kode | Beban | Durasi | Arus maksimum | Muatan | Jenis |
|---|---|---:|---:|---:|---|
| S01 | 1 lalu 2 resistor | 1.243 s | 10,64 A | 3,07 Ah | Terukur, 25 Desember 2026 |
| X05 | 1 sampai 3 resistor | 3.104 s | 17,12 A | 11,81 Ah | Terukur, 20 Desember 2026 |
| T01 | 2 resistor | 6.705 s | 12,36 A | 21,71 Ah | Teoretis |
| T02 | 4 resistor | 3.390 s | 24,36 A | 21,65 Ah | Teoretis |
| T03 | 6 resistor | 2.285 s | 36,02 A | 21,58 Ah | Teoretis |

Arus terukur berasal dari JK BMS, tanpa smoothing. INA226 tidak dipakai sebagai sumber panas karena berbeda sekitar 3,7 A dari JK BMS saat berbeban dan kompensasinya belum terverifikasi. Pengujian 4 dan 6 resistor belum pernah dilakukan, sehingga T02 dan T03 memakai arus model Simulink V8.

## 3.4 Pembangkitan panas

P = I²R dihitung pada setiap sampel dengan R = 4 mΩ/sel. Nilai ini **asumsi**, bukan hasil ukur. Panas dibagi volume badan sel lalu dimasukkan sebagai fungsi waktu.

## 3.5 Kondisi batas

| Kondisi | Kelompok A, tanpa pendinginan aktif | Kelompok B, parametrik |
|---|---|---|
| Permukaan luar | h = 8 W/m²K | h = 8 W/m²K |
| Dasar boks | Adiabatik | Adiabatik |
| Kontak sel–lantai | 250 W/m²K | 250 W/m²K |
| Jaket evaporator | Udara | h = 500 W/m²K, fluida 20,71 °C |
| Suhu awal dan lingkungan | 20,71 °C; X05 15,16 °C | 20,71 °C |

Semua nilai h, hantaran kontak, dan suhu lingkungan adalah asumsi.

## 3.6 Diskretisasi dan solver

Grid produksi berukuran maksimum 5 mm dengan sekitar 183.000 volume. Langkah waktu sekitar 5 s. Panas setiap langkah dihitung dari integral arus pada waktu sampel asli, sehingga perubahan arus yang singkat tidak hilang.

## 3.7 Verifikasi

Verifikasi mencakup 13 uji terhadap solusi analitis dan sifat fisis, neraca energi, studi grid dan langkah waktu, model dua simpul, serta solver FEM yang terpisah.

# Bab 4. Hasil dan Pembahasan Pendukung

## 4.1 Pembangkitan panas

![Gambar 4.1 Arus discharge masukan](../14_Figures/G01_arus_discharge.png)

![Gambar 4.2 Pembangkitan panas pack](../14_Figures/G03_panas_pack.png)

Pada S01, panas pack mencapai paling tinggi 2,72 W dengan energi total 2.670 J atau 0,74 Wh. Pada X05 nilainya 7,04 W dan 14.009 J. Panas sebanding dengan kuadrat arus, sehingga kenaikan arus kecil memberi pengaruh yang lebih besar pada panas.

## 4.2 Distribusi temperatur

| Skenario | Suhu maksimum (°C) | Kenaikan maksimum (K) | Selisih antarsel (K) | Selisih di dalam sel (K) |
|---|---:|---:|---:|---:|
| S01-A, terukur | 21,44 | 0,73 | 0,03 | 0,20 |
| X05-A, terukur | 17,98 | 2,82 | 0,17 | 0,64 |
| T01-A, teoretis | 23,59 | 2,88 | 0,21 | 0,58 |
| T02-A, teoretis | 28,91 | 8,20 | 0,52 | 1,81 |
| T03-A, teoretis | 34,84 | 14,13 | 0,79 | 3,39 |

![Gambar 4.3 Kontur suhu akhir S01-A](../11_Simulation_Results/Python_FVM/S01_A/kontur/S01_A_akhir_isometrik.png)

Keenam sel hampir sama panasnya. Penyebabnya, model memberi panas yang sama pada setiap sel. Pada alat nyata, perbedaan resistansi dan sambungan dapat membuat selisih antarsel lebih besar.

## 4.3 Perbandingan beban

![Gambar 4.4 Kenaikan suhu maksimum menurut beban](../14_Figures/G10_perbandingan_beban.png)

Pada skenario teoretis, kenaikan suhu bertambah dari 2,88 K pada 2 resistor menjadi 14,13 K pada 6 resistor. S01 lebih rendah daripada T01 meskipun bebannya sama. Uji S01 berlangsung 1.243 s dan T01 6.705 s. Data terukur dan teoretis tidak boleh digabung dalam satu tren.

## 4.4 Hotspot

Titik terpanas berada pada bagian atas sel 3, sekitar 134 mm dari dasar. Letaknya masuk akal karena jalur pelepasan panas utama ada di dasar sel. Sel 4 hampir sama panasnya, sehingga nomor sel terpanas pada alat belum dapat dipastikan dari model ini.

## 4.5 Perpindahan panas

Sampai akhir uji S01-A, energi 2.670 J terbagi sebagai berikut:

| Tujuan | Energi (J) | Bagian |
|---|---:|---:|
| Tersimpan di sel | 1.949 | 73,0% |
| Tersimpan di evaporator | 572 | 21,4% |
| Lepas ke lingkungan | 146 | 5,5% |
| Tersimpan di udara | 3 | 0,1% |

Dari panas yang keluar dari sel, sekitar 68% menuju lantai evaporator, 26% ke udara di samping sel, dan 6% ke udara di atas sel.

## 4.6 Pengaruh pendinginan parametrik

![Gambar 4.5 Dengan dan tanpa pendinginan parametrik](../14_Figures/G11_dengan_tanpa_pendinginan.png)

Pada T03, pendinginan dinding menurunkan kenaikan maksimum dari 14,13 K menjadi 12,58 K. Menaikkan h dari 500 ke 5.000 W/m²K hanya menambah penurunan 0,16 K. Menaikkan hantaran kontak sel–lantai dari 250 ke 1.000 W/m²K menambah penurunan sekitar 2,2 K. Menurut model ini, hambatan utama berada pada kontak sel, bukan pada sisi fluida.

Hasil tersebut **tidak menunjukkan efektivitas LHP yang sebenarnya**, karena h dan suhu fluida diasumsikan.

## 4.7 Verifikasi numerik

- Neraca energi menutup dengan selisih relatif di bawah 10⁻⁷.
- Kenaikan maksimum S01-A berada pada 0,731–0,733 K untuk grid 12 sampai 3,5 mm.
- Kenaikan maksimum S01-A berada pada 0,726–0,732 K untuk langkah waktu 40 sampai 2,5 s.
- Model dua simpul berbeda 0,6–2,0% pada kenaikan rata-rata.
- FEM terpisah semula berbeda 16–18%. Penyebabnya fluks di tepi dasar sel yang tidak tertangkap grid kasar. Setelah tepi diperhalus pada irisan 2D, FEM dan FVM berbeda paling banyak 0,11%.
- Akibat efek tepi yang sama, suhu puncak hasil produksi diperkirakan terlalu tinggi 0,7–2,6%.

![Gambar 4.6 Konvergensi hantaran tepi pada FEM dan FVM](../14_Figures/G21_tepi_dasar_sel.png)

## 4.8 Sensitivitas

| Perubahan parameter | Perubahan suhu maksimum S01-A (K) |
|---|---:|
| Resistansi 8 mΩ, dua kali acuan | +0,73 |
| Suhu lingkungan +5 K | +0,91 |
| Kalor jenis 900 J/kg·K | +0,12 |
| Kontak sel–lantai 50 W/m²K | +0,05 |
| Jarak antarsel 19 mm | +0,007 |
| Tebal pelat 1,5 mm | +0,009 |

Resistansi internal dan suhu lingkungan paling menentukan hasil. Keduanya belum diukur. Perbedaan jarak dan tebal pelat antara CAD dan spesifikasi hampir tidak mengubah hasil. Ukuran sel LF22K belum disimulasikan.

## 4.9 Perbandingan dengan sensor NTC

![Gambar 4.7 Simulasi terhadap NTC](../14_Figures/G17_simulasi_terhadap_NTC.png)

| Uji | Perubahan NTC (K) | Simulasi pada titik yang dianggap sama (K) |
|---|---:|---:|
| X05 | +13,5 sampai +22,4 | +2,5 sampai +2,7 |
| S01 | −0,66 sampai −0,56 | +0,65 sampai +0,68 |

**Simulasi dan sensor tidak sesuai, sehingga model belum tervalidasi.** Pada X05, sel yang tidak melepas panas sama sekali hanya naik 4,63 K dengan R = 4 mΩ. Bila pembacaan NTC benar dan seluruh kenaikan berasal dari panas sel, resistansi efektif sedikitnya sekitar 12–19 mΩ/sel. Kesimpulan itu belum dapat ditarik, karena suhu ruang tidak direkam, NTC belum dikalibrasi, dan titik tempelnya tidak tercatat. Pemanasan dari resistor atau sambungan juga mungkin ikut terbaca.

## 4.10 Keterbatasan

1. Resistansi internal diasumsikan, seragam, dan tetap terhadap suhu serta SOC.
2. Panas reversibel, busbar, terminal, dan panas sambungan tidak dimodelkan.
3. Suhu lingkungan, hantaran kontak, dan koefisien h diasumsikan.
4. Sifat material sel berasal dari sel lain yang sejenis.
5. Arus JK BMS belum diverifikasi dengan alat acuan.
6. Skenario 4 dan 6 resistor bersifat teoretis.
7. Hasil tidak boleh dipakai untuk menetapkan batas aman suhu atau setelan proteksi.

# Daftar Pustaka

- Bernardi, D., Pawlikowski, E., & Newman, J. (1985). A General Energy Balance for Battery Systems. *Journal of The Electrochemical Society*, 132(1), 5–12. https://doi.org/10.1149/1.2113792
- Lin, J., Chu, H. N., Monroe, C. W., & Howey, D. A. (2022). Anisotropic Thermal Characterisation of Large-Format Lithium-Ion Pouch Cells. *Batteries & Supercaps*. Pracetak: https://arxiv.org/abs/2112.09768
- Lidbeck, A., & Syed, K. R. (2017). Experimental Characterization of Li-ion Battery Cells for Thermal Management in Heavy Duty Hybrid Applications. Tesis magister, Chalmers University of Technology. https://odr.chalmers.se/handle/20.500.12380/252994
- Incropera, F. P., DeWitt, D. P., Bergman, T. L., & Lavine, A. S. *Fundamentals of Heat and Mass Transfer*. Wiley. Lengkapi edisi dan tahun sesuai buku yang dipakai.
