# Sensitivitas model termal pembanding

## Temuan utama

Untuk arus S01 selama 1.242,782 s, FVM Python memprediksi kenaikan maksimum sekitar 0,73 K dengan resistansi asumsi 4 mΩ/sel. Menggandakan resistansi memberi tambahan 0,73 K, sedangkan mengubah suhu lingkungan dari sama dengan suhu awal menjadi 5 K lebih tinggi memberi tambahan 0,91 K. Dua pengaruh ini jauh melebihi beda model antara A dan B pada S01, sekitar 0,021 K. **Data ini belum cukup untuk menyimpulkan efektivitas LHP pada alat.**

## Rancangan studi

Setiap baris mengubah satu parameter atau satu kelompok parameter yang saling terkait. Studi memakai grid 8 mm dan langkah nominal 10 s untuk menjaga biaya. Seluruh sel, udara efektif dan tembaga diberi suhu awal sama. Pada A, dinding atas dan empat sisi luar menerima koefisien gabungan 8 W/(m²·K). Bidang bawah luar dianggap adiabatik. Kontak dasar sel–tembaga memakai konduktansi 250 W/(m²·K), setara resistansi kontak per satuan luas 0,004 m²·K/W.

Terdapat 36 baris termasuk acuan pada masing-masing [S01_A](Python_FVM_sensitivitas_S01_A.csv) dan [T03_A](Python_FVM_sensitivitas_T03_A.csv). Dua studi pendinginan masing-masing mencakup 21 kombinasi. S01 memakai rekaman arus S06 dan T03 memakai Simulink V8 untuk enam resistor. Nilai dalam tabel adalah prediksi bersyarat. Rentang simulasi tidak mendefinisikan interval kepercayaan alat.

Suhu awal dan ambien acuan 20,71 °C. Puncak acuan studi S01_A mencapai 21,44184 °C, atau +0,73184 K. Puncak T03_A mencapai 34,87942 °C, atau +14,16942 K. Hasil produksi dengan grid 5 mm dan langkah nominal 5 s masing-masing 21,44172 dan 34,84007 °C. Perbedaan antarkasus sensitivitas dihitung terhadap acuan 8 mm yang sama. Jangan menggabungkan dua tingkat diskretisasi untuk menghitung pengaruh satu parameter.

## Pengaruh terhadap puncak

Angka kiri dan kanan di kolom hasil mengikuti urutan nilai uji di kolom kedua. Tanda positif menunjukkan suhu maksimum lebih tinggi dari acuan.

| Parameter | Dua nilai uji | ΔTmaks S01_A (K) | ΔTmaks T03_A (K) |
|---|---|---:|---:|
| Resistansi per sel | 2 dan 8 mΩ | −0,366 / +0,732 | −7,085 / +14,169 |
| Arus setiap sampel | 95% dan 105% | −0,071 / +0,075 | −1,382 / +1,452 |
| Kalor jenis | 900 dan 1.300 J/(kg·K) | +0,121 / −0,087 | +1,724 / −1,345 |
| Konduktivitas arah tebal | 0,26 dan 1,04 W/(m·K) | +0,0025 / −0,0016 | +0,051 / −0,031 |
| Konduktivitas dalam bidang | 13,3 dan 39,9 W/(m·K) | +0,035 / −0,020 | +1,070 / −0,494 |
| Suhu lingkungan | −5 dan +5 K | −0,432 / +0,910 | −1,384 / +1,384 |
| Suhu awal seluruh model | −5 dan +5 K | −4,090 / +4,568 | −3,616 / +3,616 |
| Konduktansi kontak | 50 dan 2.000 W/(m²·K) | +0,049 / −0,052 | +2,011 / −1,643 |
| Koefisien luar gabungan | 4 dan 20 W/(m²·K) | +0,0011 / −0,0027 | +0,189 / −0,362 |
| Konduktivitas efektif semua celah | 0,5 dan 2 kali acuan | +0,027 / −0,043 | +0,775 / −1,175 |
| Tebal dinding | 1,5 dan 3 mm | +0,009 / −0,010 | +0,401 / −0,522 |
| Jarak bebas antarsel | 19 dan 27 mm | +0,007 / −0,007 | +0,216 / −0,213 |

## Penafsiran spasial

* **Sumber panas.** Jika suhu awal sama dengan semua suhu batas dan properti konstan, kenaikan sebanding dengan R dan I². Variasi arus −5% dan +5% memberi perubahan −9,75% dan +10,25% pada kenaikan. Ini uji skala terhadap seluruh deret arus. Bentuk sinyal tidak dikoreksi.
* **Kapasitas termal.** Massa efektif dari volume dan densitas acuan sekitar 456 g per sel. Memaksakan 628 g pada volume sama dengan menaikkan densitas menurunkan puncak 0,166 K pada S01 dan 2,631 K pada T03. Ini uji massa hipotetis. Nomor tipe dan massa unit fisik tetap harus diperiksa. Kalor jenis 900–1.300 J/(kg·K) mengubah rentang antarsel S01 dari 0,0395 menjadi 0,0228 K.
* **Arah konduksi.** Pada T03, konduktivitas dalam bidang yang lebih besar memperkecil rentang suhu internal maksimum dari 5,13 menjadi 2,39 K. Perubahan arah tebal memberi efek lebih kecil dalam konfigurasi sumber volumetrik seragam dan kontak di dasar.
* **Kontak.** Pada S01, menaikkan konduktansi 50 menjadi 2.000 W/(m²·K) menurunkan puncak suhu, tetapi menaikkan fluks rata-rata dasar maksimum dari 28,7 ke 119,1 W/m² dan rentang suhu internal dari 0,088 ke 0,290 K. Pelepasan panas yang lebih besar lewat dasar meningkatkan gradien menuju dasar.
* **Kondisi batas.** Lingkungan 5 K lebih dingin dapat membuat rata-rata akhir S01 turun 0,080 K meskipun puncak pernah naik 0,300 K. Nilai puncak dihitung sejak t = 0. Nilai nol pada kolom maksimum fluks dasar dapat terjadi apabila setelah awal arah aliran selalu menuju sel. Suhu awal dalam studi diubah bersama-sama untuk semua bagian. Mengubah suhu awal sel saja merupakan percobaan berbeda.
* **Geometri.** Acuan komputasi memakai dinding 2 mm dan celah 23 mm. Uji dinding turut mengubah massa tembaga dan lebar jaket. Variasi jarak mempertahankan pusat susunan dan ukuran ruang, mengubah celah tepi serta menskalakan komponen nonkonduktif k efektif ruang. Efek yang diperoleh adalah gabungan perubahan tersebut. Variasi ini tidak memilih dimensi final.

Nilai ekstrem 0,43 mΩ dan 24 mΩ hanya pembanding. Impedansi AC tidak dapat langsung diperlakukan sebagai resistansi rugi DC. Nilai 24 mΩ berasal dari pembulatan 142,61 mΩ dibagi enam pada transisi S05 dalam `BTMS_Proteus_Final/07_Data_Validation/Parameter_Identification/hambatan_sel_antarsesi.csv`. Pengaruh sambungan dan respons dinamis ikut terbaca. Model konstan yang diekstrapolasi ke suhu tinggi tidak sah untuk menilai batas aman atau proteksi. Analisis satu per satu tidak memberikan efek interaksi, ketidakpastian gabungan atau probabilitas kejadian.

## Pendinginan parametrik B

Pada B, jaket udara diganti kondisi film pada sisi vertikal yang menghadap jaket. Lantai dan tutup yang semula menghadap jaket tidak menerima film pendingin. Suhu fluida acuan 20,71 °C dan h acuan 500 W/(m²·K). Perubahan A ke B mencakup perubahan domain termal. Tidak tersedia bukti bahwa kondisi ini terjadi di LHP fisik.

| h sisi jaket (W/(m²·K)) | ΔT puncak S01_B (K) | ΔT puncak T03_B (K) |
|---:|---:|---:|
| 10 | 0,728 | 13,691 |
| 100 | 0,716 | 12,909 |
| 500 | 0,711 | 12,642 |
| 1.000 | 0,709 | 12,574 |
| 5.000 | 0,707 | 12,478 |

Pada T03_B, kenaikan h dari 500 ke 5.000 W/(m²·K) menurunkan puncak sekitar 0,164 K. Sementara itu peningkatan konduktansi kontak dari 250 ke 1.000 W/(m²·K) menurunkan puncak sekitar 2,21 K. Ketika suhu fluida 5 K di atas suhu awal, puncak S01_B justru naik 3,83 K. Karena itu data suhu dinding atau fluida, kondisi kontak dan suhu lingkungan diperlukan untuk menafsirkan arah aliran panas.

Data lengkap [S01_B](Python_FVM_parametrik_pendinginan_S01_B.csv) dan [T03_B](Python_FVM_parametrik_pendinginan_T03_B.csv) mencakup pula pengisi celah hipotetis. Kenaikan k pengisi bukan bukti adanya material antarmuka pada alat. Lihat grafik [sensitivitas S01_A](../14_Figures/G16_sensitivitas_S01_A.png) dan [pendinginan T03_B](../14_Figures/G20_parametrik_pendinginan.png).

## Reproduksi

Dari direktori `18_Python_Solver`, jalankan `python studies.py sensitivitas S01_A`, `python studies.py sensitivitas T03_A`, `python studies.py pendinginan S01_B`, `python studies.py pendinginan T03_B`, lalu `python charts.py G16 G20`. Studi A memakai hasil numerik yang telah tersedia dengan revisi label dasar rentang. Kedua studi B dihitung ulang. Gunakan [laporan verifikasi](../13_Validation/LAPORAN_VERIFIKASI_NUMERIK.md) untuk memeriksa resolusi dan perbandingan sensor.
