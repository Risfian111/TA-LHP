# Audit sumber simulasi termal 6S

**Hanya S01 mempunyai profil arus perangkat yang sesuai dengan salah satu variasi utama.** Sesi BTMS S06 memuat pemasangan dan pelepasan beban bertahap hingga dua resistor. Arus JK BMS dapat ditelusuri ke rekaman perangkat. Ketidakpastian absolutnya belum diketahui. Tidak ada rekaman empat atau enam resistor yang dapat disahkan dari kedua repositori.

## Cakupan dan bukti

[Inventaris per berkas](inventaris_sumber.csv) mencakup **1.094 jalur sumber**. Setiap baris menyebutkan fungsi, parameter yang ada dan yang hilang, status, kegunaan, identitas objek Git, jumlah byte dan SHA-256.

| Sumber tetap | Cakupan |
|---|---|
| [TA-LHP main, e85152f](https://github.com/Risfian111/TA-LHP/tree/e85152f13b8d68505365e4334649aad9d99c65fd) | 596 berkas Proteus, Simulink V1–V7 dan SolidWorks |
| [TA-LHP revision/simulink-v8, 49fbd6a](https://github.com/Risfian111/TA-LHP/tree/49fbd6a3a59c05d13669a29dcc25cbe17c2abe66/BTMS_Simulink_V8) | 689 berkas, termasuk 596 jalur dan objek yang identik dengan main. Hanya 93 tambahan dicatat lagi |
| [BTMS main, 9ae540b](https://github.com/Risfian111/BTMS/tree/9ae540b6076c62e7a45115c453a62156ceb7f485) | 405 berkas akuisisi, pemrosesan, konfigurasi, dokumentasi dan pengujian |

Inventaris membaca isi setiap objek Git. Pengelompokan memakai jalur, format dan judul kolom bila ada. Pemeriksaan CRC mencakup kedua arsip STEP, kedua DOCX dan kedua SLX. Eksekusi program lama, pembukaan tiap part di SolidWorks serta pemeriksaan visual seluruh gambar berada di luar audit inventaris. Tinjauan mendalam mencakup rekaman, pemetaan beban, kualitas kanal, parameter model, geometri dan dokumen yang mendasari keputusan di bawah.

[Jejak sembilan masukan](asal_input.csv) menghubungkan salinan di `03_Raw_Experimental_Data` dengan V8. Tiga arsip JSONL identik di BTMS dan V8. Tiga CSV Data Streamer identik di V1–V7 dan V8. Tiga profil lainnya berasal dari keluaran pemodelan V8.

## Pemetaan beban dan rekaman

| Variasi termal | Rekaman | Cakupan yang dapat dipakai | Keputusan |
|---|---|---|---|
| S01, 2 × 3,3 Ω paralel | S06, 25 Desember 2026 | 1.242 sampel selama 1.242,782 s, termasuk jeda awal dan akhir | Profil bertahap, maksimal dua cabang |
| S02, 4 × 3,3 Ω paralel | Belum tersedia | Tidak diketahui | Gunakan template kosong. T02 khusus teori |
| S03, 6 × 3,3 Ω paralel | Belum tersedia | Tidak diketahui | Gunakan template kosong. T03 khusus teori |
| X04, tambahan | S04, 19 Desember 2026 | 115 sampel selama 114,159 s, hingga tiga cabang | Uji singkat. Jangan memperpanjang dengan 88 s tanpa sampel yang tercakup pada durasi sesi 203 s |
| X05, tambahan | S05, 20 Desember 2026 | 3.101 sampel selama 3.104,401 s, hingga tiga cabang | Arus akhir masih 13,579 A. Tidak ada bukti waktu pemutusan |

Bukti utama berasal dari [audit Proteus, baris 85–86](https://github.com/Risfian111/TA-LHP/blob/e85152f13b8d68505365e4334649aad9d99c65fd/BTMS_Proteus_Final/09_Documentation/Audit_PHASE00.md#L85-L86), [register sesi V8](https://github.com/Risfian111/TA-LHP/blob/49fbd6a3a59c05d13669a29dcc25cbe17c2abe66/BTMS_Simulink_V8/config/CONFIG_V8.m#L87-L105) dan [batasan pengukuran BTMS](https://github.com/Risfian111/BTMS/blob/9ae540b6076c62e7a45115c453a62156ceb7f485/docs/KNOWN_LIMITATIONS.md). Tidak ada bit sakelar per resistor dalam payload.

Nama sesi lama BTMS S01 dan S02 menunjuk uji simulator, sedangkan S03 tidak memuat arus beban. Indeks lama `data/sessions.json` dan [panduan integritas data](https://github.com/Risfian111/BTMS/blob/9ae540b6076c62e7a45115c453a62156ceb7f485/docs/RESEARCH_DATA_INTEGRITY.md) menghindarkan pencampuran nomor sesi dan skenario. Label C-rate serta jenis fluida di metadata lama tidak membuktikan besaran arus atau kondisi LHP. Perkiraan N≈2/4/6 di [catatan lama S05](https://github.com/Risfian111/BTMS/blob/9ae540b6076c62e7a45115c453a62156ceb7f485/tests/fixtures/README.md#L13) bertentangan dengan register sesi. [Uji importir BTMS](https://github.com/Risfian111/BTMS/blob/9ae540b6076c62e7a45115c453a62156ceb7f485/tests/unit/import-legacy.test.js#L161-L205) mempertahankan metadata terpisah dari jumlah resistor. CSV lama S05 hanya berisi 2.430 sampel, sehingga dipilih 3.101 payload mentah.

## Pemeriksaan arus, tegangan dan penghentian

[Audit frame](audit_frame.csv) memakai selisih `uptime_ms` dari sampel pertama, dibagi 1.000. Stempel penerimaan server dicatat terpisah. Tidak ada waktu mundur, duplikat, lompatan nomor urut modulo 256 atau putus CAN pada tiga rekaman. Selang median 1,001 s dan terbesar 1,003 s. Arus JK dan INA226 negatif selama discharge. Audit membalik tanda masing-masing tanpa menghaluskan profil.

| Sesi | Arus puncak JK (A) | Muatan JK (Ah) | Energi panas pack pada 4 mΩ/sel (J) | Median selisih absolut INA mentah terhadap JK (A) |
|---|---:|---:|---:|---:|
| S04 | 18,181 | 0,250801 | 294,414 | 5,132 |
| S05 | 17,124 | 11,804595 | 14.009,001 | 5,038 |
| S06 | 10,637 | 3,071691 | 2.670,481 | 3,703 |

Daya dihitung pada tiap sampel dengan 6 × 0,004 Ω × I² dan diintegrasikan dengan trapesium terhadap waktu. Nilai 4 mΩ adalah asumsi. Pada 35 sampel awal S06, arus JK belum sah dan |I INA| paling besar 0,013 A. Untuk integrasi model digunakan 0 A saat itu dengan batas pemeriksaan 0,05 A. Status JK tetap hilang. Arus pertama yang melampaui 0,5 A terjadi pada 68,097 s. Arus kembali nol pada 1.171,680 s. S04 kembali nol pada 90,126 s.

[Segmen S06](fase_S06.csv) membagi sesi menurut arus JK menjadi diam (≤0,5 A), rendah (>0,5 hingga 7,5 A) dan tinggi (>7,5 A). Ambang 7,5 A memisahkan dua tingkat pada rekaman ini. Jumlah resistor mengikuti catatan sesi. Tingkat tinggi berlangsung dari 79,113 hingga 1.167,674 s dengan median 10,033 A dan menghasilkan 2.660,46 J menurut model. Median tiap interval memakai sampel mulai hingga sebelum batas akhir. Integrasi menyertakan sampel pada kedua batas agar semua interval hanya terhitung sekali.

- Kriteria diagnostik tegangan memakai 1,5–4,3 V per sel, jumlah enam sel dengan toleransi 0,02 V terhadap BMS, dan 9–25,8 V pada INA. Saat mulai S06 terdapat 38 sampel tegangan pack dan sel yang tidak layak, termasuk tiga baris berisi enam angka nol dengan flag sel sah. Pembacaan pack INA terakhir S04 hanya 2,48 V.
- Bit alarm sah bernilai nol selama S04–S06. Sebanyak 34 sampel awal S06 tidak memiliki status alarm sah. Firmware tidak mengirim status MOSFET dan sebab pemutusan. Pelepasan beban tidak membuktikan trip proteksi.
- [Konfigurasi sistem](https://github.com/Risfian111/BTMS/blob/9ae540b6076c62e7a45115c453a62156ceb7f485/config/system.json) menyebut R100 berstatus PREVIEW dengan `verified=false`. Audit menghitung estimasi terpisah untuk diagnosis menggunakan gain 1,57903 dan offset −0,0054175 A pada tanda asli INA. Median selisih absolut terhadap JK untuk sampel JK >0,5 A berkisar 0,019–0,069 A dan dapat mencapai 5,127 A saat perubahan arus. [Koefisien berasal dari satu titik JK](https://github.com/Risfian111/BTMS/blob/9ae540b6076c62e7a45115c453a62156ceb7f485/docs/CURRENT_COMPENSATION_R100.md). Selisih kecil ini tidak menunjukkan akurasi independen.
- Resolusi JK sekitar 0,075 A dan pembacaan dapat tertinggal 1–3 sampel. Angka 0,05 A dan 0,5 °C pada [konfigurasi lama](https://github.com/Risfian111/BTMS/blob/9ae540b6076c62e7a45115c453a62156ceb7f485/config/calibration.json) merupakan nilai bawaan dengan tanggal kalibrasi kosong. Besarnya ketidakpastian absolut belum diketahui.

## Temperatur dan kondisi pendinginan

[Audit enam NTC per sesi](audit_ntc.csv) menampilkan rentang seluruh sampel berflag sah sebelum penyaringan, termasuk anomali. Kalibrasi dua titik 19,5 dan 29 °C berstatus belum terverifikasi. Lihat [metode kalibrasi](https://github.com/Risfian111/BTMS/blob/9ae540b6076c62e7a45115c453a62156ceb7f485/docs/CALIBRATION_PROCEDURE.md) dan [diagnosis BTMS](https://github.com/Risfian111/BTMS/blob/9ae540b6076c62e7a45115c453a62156ceb7f485/server/analysis/thermal.js).

- S06 mengecualikan TT01 (−21,11 hingga 73,01 °C) dan TT04 (seluruhnya negatif). TT02 dan TT03 berada dalam rentang kalibrasi. TT05 memiliki dua sampel di bawah rentang. Seluruh TT06 berada di bawah rentang.
- S05 mengecualikan TT01 yang tertahan sekitar 54–56,4 °C. Kelima kanal lain memiliki sebagian pembacaan di luar rentang kalibrasi.
- S04 mengecualikan TT01 yang berfluktuasi tajam serta TT04 yang hanya menghasilkan tiga pembacaan berflag sah dan semuanya di bawah −30 °C.

Posisi tepat dan kondisi pemasangan sensor terhadap permukaan CAD tidak diketahui. Selisih simulasi terhadap NTC yang tersisa hanya bermakna sebagai diagnosis. Suhu lingkungan, suhu dinding evaporator, debit, tekanan absolut, kondisi aktif LHP dan fluks panas aktual tidak tersedia pada rekaman ini. Kelompok A maupun B yang diberi profil arus yang sama merupakan skenario batas termal. Kinerja LHP aktual belum terukur.

## CSV Data Streamer dan model listrik

[Audit Data Streamer](audit_streamer.csv) memeriksa jumlah kolom, stempel waktu, status kanal, tegangan sel, jumlah tegangan dan hubungan arus terhadap tegangan shunt. Urutan kolom mengikuti [pembaca V8](https://github.com/Risfian111/TA-LHP/blob/49fbd6a3a59c05d13669a29dcc25cbe17c2abe66/BTMS_Simulink_V8/scripts/IMPORT_EXPERIMENT.m). Nomor baris asli mencakup tiga baris metadata.

| Nama sesi | Lolos / ditolak | Median INA mentah berbeban (A) | Identitas |
|---|---:|---:|---|
| CELL2 | 1.080 / 6 | 6,893 | M2, load tester EBD-A20H. Alarm JK tidak terbaca saat pemutusan |
| CELL3 | 1.632 / 3 | 7,010 | M3, load tester EBD-A20H. Satu bitmask alarm bernilai 2048 |
| CELL4 | 1.360 / 10 | 6,457 | Identitas beban belum terkonfirmasi |

Pada CELL2 baris 1061, sensor INA memberi −0,057 A dengan flag sah dan shunt −0,0425 mV. Kode alarm JK kosong dengan status ERROR. Audit arus mempertahankan sampel INA dan menandai alarm hilang. V8 membuang baris itu sehingga melaporkan tujuh penolakan. Nomor baris lainnya cocok dengan [daftar penolakan V8](https://github.com/Risfian111/TA-LHP/blob/49fbd6a3a59c05d13669a29dcc25cbe17c2abe66/BTMS_Simulink_V8/datasets/processed/baris_ditolak.csv). Jangan gunakan faktor pinjaman M4 pada CELL4 atau faktor R100 sesi Desember pada ketiga CSV lama.

V1–V6 menyediakan skrip pembangun, V7 memeriksa hasil secara luring dan V8 memuat dua berkas SLX. [Audit V1–V7](https://github.com/Risfian111/TA-LHP/blob/49fbd6a3a59c05d13669a29dcc25cbe17c2abe66/BTMS_Simulink_V8/documentation/AUDIT_V1_V7.md) menjelaskan peran tiap model. [Pemeriksaan profil teori](audit_teori.csv) membandingkan kolom `setelah_indikasi_UVP` pada CSV berinterval 5 s dengan [ringkasan V8](https://github.com/Risfian111/TA-LHP/blob/49fbd6a3a59c05d13669a29dcc25cbe17c2abe66/BTMS_Simulink_V8/results/ringkasan_skenario.csv). Akhir sampel dengan flag nol berada pada 6.705, 3.390 dan 2.285 s, masing-masing 3 s lebih lambat daripada waktu indikasi UVP dalam ringkasan. Bedakan batas tabel dari waktu trip fisik.

[Hambatan kanal](https://github.com/Risfian111/TA-LHP/blob/e85152f13b8d68505365e4334649aad9d99c65fd/BTMS_Proteus_Final/07_Data_Validation/Parameter_Identification/hambatan_sel_antarsesi.csv) saat pelepasan S06 berjumlah 43,675 mΩ dengan jalur pack–INA terpisah 41,667 mΩ. Sebagian drop kanal dapat berasal dari sambungan dan polarisasi. [Pembagian berdasarkan multimeter](https://github.com/Risfian111/TA-LHP/blob/e85152f13b8d68505365e4334649aad9d99c65fd/BTMS_Proteus_Final/07_Data_Validation/Parameter_Identification/pembagian_hambatan_multimeter.csv) hanya mencakup empat kanal. Data ini tidak memadai untuk menetapkan enam nilai resistansi internal murni. Tabel OCV ilustratif dan OCV semu M4 tidak menyediakan turunan OCV terhadap suhu pada SOC tetap.

## CAD dan dokumen penelitian

Direktori [SolidWorks V2](https://github.com/Risfian111/TA-LHP/tree/e85152f13b8d68505365e4334649aad9d99c65fd/TA_CAHYO_AS_BUILT_V2) memuat 3 rakitan dan 87 part, termasuk `BATERAI + EVAPORATOR.SLDASM`, `batrai.SLDPRT`, `BOX BATERAI.SLDPRT`, pipa, kondensor, radiator, sensor dan pompa. Arsip lengkap dan tanpa kabel masing-masing memuat satu STEP. Tidak ditemukan SLDDrw, STL, Parasolid, PDF datasheet pabrikan atau naskah TA lengkap dalam tiga snapshot. Dua DOCX teridentifikasi sebagai ringkasan perubahan CAD dan perhitungan Proteus.

| Parameter | Bukti dan perbedaan | Implikasi |
|---|---|---|
| Badan sel | [Ekspor STEP subrakitan](../../01_Geometry/BATERAI_EVAPORATOR_CAD_ASLI.STEP) dan [bidang hasil ekstraksi](../../01_Geometry/audit_cad_step.json) memberikan 22 × 146 × 65 mm pada sumbu X/Y/Z untuk pendekatan prisma | Volume prisma sumber panas 2,0878 × 10⁻⁴ m³. Volume tiap detail CAD dan terminal tidak termasuk |
| Susunan | Pitch 45 mm, lebar 22 mm, celah muka 23 mm. Spesifikasi awal menyebut 19 mm dan clearance 2 mm | Jangan menyimpulkan definisi 19 mm dari penjumlahan nominal. Konfirmasi posisi permukaan ukur |
| Boks | Ukuran luar 344 × 198 × 209 mm. Ruang dalam 304 × 194 × 105 mm. Tebal dinding nominal CAD 2 mm, spesifikasi awal 1,5 mm | Satu boks berjaket pada subrakitan. Pembagian evaporator aktual dan jaringan kontak perlu pengukuran |
| Kapasitas | BTMS mencantumkan 30 Ah nominal dan 22 Ah efektif. Spesifikasi TA menggunakan 22 Ah | Jangan mengubah C-rate dari nama berkas menjadi arus masukan |
| Komponen | Daftar produk ekspor subrakitan memuat bodi sel, boks dan perlengkapan port. Tidak teridentifikasi part busbar tersendiri | Perlu bentuk, bahan, kontak dan lokasi busbar fisik sebelum menghitung panasnya |

[Ringkasan CAD 26 Desember](https://github.com/Risfian111/TA-LHP/blob/e85152f13b8d68505365e4334649aad9d99c65fd/TA_CAHYO_AS_BUILT_V2/deliverables/04_Ringkasan_perubahan_V2.docx) menyebut dimensi baru ditaksir dari foto, bagian internal boks tidak diubah dan **46 interferensi pada rakitan lengkap**. Angka tersebut tidak menentukan jumlah interferensi pada domain termal yang disederhanakan. Pencocokan bidang STEP terhadap parameter simulasi menguji geometri digital, sementara ukuran fisik, massa sel, material dan kontak masih perlu konfirmasi.

[Acuan revisi TA yang ditemukan di audit Proteus](https://github.com/Risfian111/TA-LHP/blob/e85152f13b8d68505365e4334649aad9d99c65fd/BTMS_Proteus_Final/09_Documentation/Audit_PHASE00.md) mencatat perubahan 29 Desember 2026 dan keterbatasan pemakaian hasil simulasi. Referensi ini bersifat sekunder. Kesimpulan mengenai naskah yang lebih baru perlu pemeriksaan langsung pada dokumen bersangkutan. Tujuan monitoring dan proteksi arus–tegangan tetap dipertahankan.

## Reproduksi

Gunakan Git dan Python 3.10 atau lebih baru. Letakkan repositori TA-LHP dan BTMS berdampingan. Ketiga commit pada tabel awal harus tersedia secara lokal. Dari folder ini jalankan `python audit_sumber.py`. Skrip menggunakan pustaka standar Python, membaca objek Git tanpa berpindah cabang, dan menulis ulang tujuh CSV audit di direktori ini. Perbedaan isi salinan, lompatan nomor urut, perubahan daftar penolakan CSV, atau JK hilang saat berbeban akan menghentikan audit untuk ditinjau. Daftar sesi dan pemeriksaan di sini khusus untuk ketiga snapshot tersebut.
