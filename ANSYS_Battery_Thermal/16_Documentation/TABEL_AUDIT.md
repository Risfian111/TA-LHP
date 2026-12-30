# Audit masukan simulasi termal

**S01 dapat dianalisis menggunakan rekaman S06 dengan beban bertahap hingga dua resistor.** Arus berasal dari pengukuran JK BMS dengan ketidakpastian absolut yang belum diketahui. S02 dan S03 belum memiliki rekaman empat dan enam resistor yang dapat disahkan. Belum tersedia kondisi batas LHP terukur maupun bukti lokasi sensor yang cukup untuk validasi temperatur.

Audit per 30 Desember 2026 mencakup TA-LHP `main` (`e85152f`), TA-LHP `revision/simulink-v8` (`49fbd6a`) dan BTMS `main` (`9ae540b`). [Inventaris lengkap 1.094 berkas](Audit/inventaris_sumber.csv) memuat jejak Git dan SHA-256. [Metode audit dan sumber primer proyek](Audit/README.md) menjelaskan keputusan, kriteria pemeriksaan dan cara mengulang audit.

## Rekaman dan pemilihan arus

| Nama berkas | Sumber | Fungsi | Tersedia | Belum tersedia | Validitas | Penggunaan |
|---|---|---|---|---|---|---|
| `s06_raw_frames.jsonl.gz` | BTMS, 25 Des | S01, 1–2 resistor | 1.242 sampel, 1.242,782 s, arus JK dan INA, tegangan pack dan sel, alarm, enam NTC | Kalibrasi independen, posisi sensor, kondisi LHP | 35 arus JK kosong sebelum beban. TT01 dan TT04 terganggu | Profil utama |
| `s05_raw_frames.jsonl.gz` | BTMS, 20 Des | X05, 1–3 resistor | 3.101 sampel, 3.104,401 s, kanal sama seperti S06 | Waktu pelepasan beban | TT01 tertahan pada 54–56,4 °C | Tambahan di luar matriks utama |
| `s04_raw_frames.jsonl.gz` | BTMS, 19 Des | X04, 1–3 resistor | 115 sampel, 114,159 s, kanal sama seperti S06 | Sampel setelah akhir rekaman | Tegangan INA terakhir 2,48 V. TT01 dan TT04 terganggu | Masukan uji singkat |
| `cell 2 pengujian tanpa CAN(2).csv` | V1–V7 dan V8 | M2, penguji beban EBD-A20H | INA mentah, tegangan sel dan pack, 2.344,071 s | Alarm JK saat lepas, suhu sel | 6 baris rusak. Status alarm kosong satu sampel lebih awal daripada tegangan JK | Arsip terpisah |
| `cell 3 discharge tanpa CAN(2).csv` | V1–V7 dan V8 | M3, penguji beban EBD-A20H | INA mentah, tegangan sel dan pack, 3.485,059 s | Suhu sel | 3 baris rusak, satu sampel alarm 2048 | Arsip terpisah |
| `CELL4(2).csv` | V1–V7 dan V8 | Beban belum teridentifikasi | INA mentah, tegangan sel dan pack, 2.932,166 s | Identitas penguji beban, suhu sel | 10 baris rusak. Faktor arus M4 tidak terverifikasi untuk sesi ini | Arsip terpisah |
| Rekaman 4 dan 6 resistor | BTMS dan TA-LHP | S02, S03 | Konfigurasi rancangan | Rekaman perangkat yang sesuai | Data belum tersedia | [Template](../05_Thermal_Inputs/Template/) |
| `V8_TEORI_S01.csv` hingga `V8_TEORI_S03.csv` | Simulink V8 | Beban nominal 2, 4 dan 6 resistor | Profil I(t), tegangan, indikasi UVP | Pengukuran perangkat | Keluaran model listrik | T01, T02, T03 terpisah dari eksperimen |

[Register V8](https://github.com/Risfian111/TA-LHP/blob/49fbd6a3a59c05d13669a29dcc25cbe17c2abe66/BTMS_Simulink_V8/config/CONFIG_V8.m#L87-L105) dan [audit Proteus](https://github.com/Risfian111/TA-LHP/blob/e85152f13b8d68505365e4334649aad9d99c65fd/BTMS_Proteus_Final/09_Documentation/Audit_PHASE00.md#L85-L86) menetapkan jumlah cabang untuk S04–S06. [BTMS](https://github.com/Risfian111/BTMS/blob/9ae540b6076c62e7a45115c453a62156ceb7f485/docs/KNOWN_LIMITATIONS.md) menyebut pengujian empat dan enam resistor belum dilakukan. Angka pada nama Cell 2, Cell 3 dan CELL4 tidak menunjukkan jumlah cabang. Awalan S01 dan S02 pada CSV lama BTMS menunjuk sesi simulator. S03 lama tidak mencatat arus beban.

### Hasil pemeriksaan independen S06

- [Urutan waktu](Audit/audit_frame.csv) berdasarkan `uptime_ms` naik tanpa duplikat. Selang median 1,001 s dan selang maksimum 1,003 s. Pada 35 sampel awal tanpa arus JK sah, nilai mutlak INA tidak melebihi 0,013 A. Model memakai 0 A selama jeda ini. Kanal JK asli ditandai hilang.
- [Profil beban](Audit/fase_S06.csv) mulai melampaui 0,5 A pada 68,097 s. Tingkat tinggi berlangsung pada 79,113–1.167,674 s dengan median 10,033 A. Arus kembali nol pada 1.171,680 s. Tidak ada alarm aktif pada sampel dengan status sah. Status alarm kosong pada 34 sampel awal. Penyebab pelepasan tidak dapat ditentukan dari bit alarm saja.
- Tanda arus discharge dibalik dari negatif menjadi positif. Integrasi trapesium memberikan **3,07169 Ah**. Dengan asumsi 4 mΩ/sel, energi panas pack selama rekaman mencapai **2.670,48 J**. Energi ini dihitung dari I²R. Data kalorimetri tidak tersedia.
- Selisih absolut median antara INA mentah dan JK saat berbeban mencapai 3,703 A. Estimasi INA dengan kompensasi R100 berbeda 0,031 A pada median dan hingga 5,096 A saat transisi. [Faktor R100](https://github.com/Risfian111/BTMS/blob/9ae540b6076c62e7a45115c453a62156ceb7f485/docs/CURRENT_COMPENSATION_R100.md) berasal dari satu titik pembanding JK. Hasil kompensasi hanya untuk diagnosis.
- [NTC](Audit/audit_ntc.csv) TT02 dan TT03 berada dalam rentang kalibrasi dua titik 19,5–29 °C. Dua pembacaan TT05 dan seluruh TT06 berada di bawah rentang. Kalibrasi berstatus belum terverifikasi. Perbandingan suhu hanya bersifat diagnostik.

## Geometri dan parameter fisik

| Nama berkas | Sumber | Fungsi | Tersedia | Belum tersedia | Validitas | Penggunaan |
|---|---|---|---|---|---|---|
| `BATERAI + EVAPORATOR.SLDASM` | SolidWorks V2 | Subrakitan sel dan boks | Posisi enam sel serta boks berjaket | Pemetaan pasti jalur pendinginan | Geometri digital | Acuan model |
| `batrai.SLDPRT` | SolidWorks V2 | Badan sel | Prisma 22 × 146 × 65 mm pada sumbu X/Y/Z | Massa aktual, susunan internal | Perlu ukur | Aproksimasi badan seragam |
| `BOX BATERAI.SLDPRT` | SolidWorks V2 | Boks evaporator | 344 × 198 × 209 mm, pelat 2 mm | Tebal aktual, jenis paduan | Berbeda dari spesifikasi awal | Geometri acuan sementara |
| [Ekspor STEP](../01_Geometry/BATERAI_EVAPORATOR_CAD_ASLI.STEP) | Subrakitan SolidWorks | Ekstraksi dimensi | 74 kemunculan solid, 11 kecocokan bidang/ukuran dalam [audit CAD](../01_Geometry/audit_cad_step.json) | Interferensi fisik dan konduktansi kontak | Konsisten dengan parameter geometri | Dasar penyederhanaan |
| `deliverables/*STEP.zip` | SolidWorks V2 | Rakitan alat lengkap dan tanpa kabel | Pipa, kondensor, radiator, komponen sekitar | Kondisi operasi | CRC kedua arsip sesuai | Tata letak |
| [Register material](../02_Material_Properties/MATERIAL_PROPERTY_REGISTER.csv) | Literatur dan asumsi | Properti termal | Massa jenis, kalor jenis, konduktivitas, kontak dan konveksi | Nilai spesifik komponen uji terkalibrasi | Parameter sementara | Model dan sensitivitas |

### Perbedaan yang memerlukan konfirmasi fisik

| Parameter | Bukti | Keputusan sementara |
|---|---|---|
| Identitas sel | BTMS mencatat 30 Ah nominal dan 22 Ah efektif. [Katalog resmi EVE LF22K](https://www.evemall.com/prismatic-lfp-cell/square-lithium-iron-phosphate-battery/lf22k) mencantumkan 22 Ah, 628 ± 10 g dan 131,8 × 148,7 × 17,7 mm | **LF22K hanya pembanding.** Belum ada bukti bahwa keenam sel terpasang merupakan model tersebut |
| Volume | Balok pembatas dari dimensi LF22K sekitar 346,90 mL. Prisma termal turunan CAD 208,78 mL | Pembagi untuk sumber panas memakai volume badan model 2,0878 × 10⁻⁴ m³, tanpa terminal. Jangan menskalakan CAD berdasarkan kapasitas |
| Resistansi | Katalog LF22K menyebut resistansi awal 0,43 ± 0,1 mΩ tanpa rincian metode pada tabel ringkas. Hambatan kanal JK mengandung pengaruh sambungan | Asumsi 4 mΩ/sel memerlukan studi sensitivitas. Tidak tersedia pengukuran resistansi internal murni tiap sel |
| Jarak dan tebal | Celah antarpermukaan pada CAD 23 mm dari pitch 45 mm dikurangi tebal sel 22 mm. Pelat CAD 2 mm | Konfirmasi definisi jarak 19 mm, clearance 2 mm dan tebal pelat 1,5 mm terhadap benda fisik |
| Jumlah evaporator | Subrakitan memuat satu boks berjaket. Jumlah sirkuit fisik independen belum dapat ditetapkan | Jangan menyimpulkan jumlah evaporator hanya dari jumlah komponen CAD |
| Busbar dan terminal | Part busbar terpisah tidak teridentifikasi dalam ekspor. Kontak, material dan rugi sambungan tidak terukur | Tidak ada dasar menetapkan distribusi panas sambungan aktual |

[Ringkasan perubahan CAD V2](https://github.com/Risfian111/TA-LHP/blob/e85152f13b8d68505365e4334649aad9d99c65fd/TA_CAHYO_AS_BUILT_V2/deliverables/04_Ringkasan_perubahan_V2.docx) menyatakan revisi berbasis foto masih memerlukan pengukuran. Laporan itu mencatat 46 interferensi pada rakitan lengkap. Integritas domain termal perlu diperiksa tersendiri.

## Batas penggunaan dalam tugas akhir

Kedua repositori memuat dokumen pendukung CAD dan Proteus serta rujukan sekunder ke revisi laporan 29 Desember 2026. Naskah TA lengkap tidak ada di kedua repositori. Salinan lokal yang diperiksa kemudian, revisi sidang progres 26 November 2026, menyebut sel **LiFePO₄ LF22K, 148,7 × 17,7 × 131,8 mm**. Dimensi itu tidak sama dengan sel CAD 22 × 146 × 65 mm. Gambar teknik lokal memuat boks 344 × 209 × 198 mm, cocok dengan CAD, tetapi tidak memuat tebal pelat. **Dimensi sel final perlu dikonfirmasi** dengan mengukur sel terpasang. Setiap klaim tentang isi naskah terbaru harus dibandingkan langsung dengan dokumennya.

Belum tersedia rekaman suhu ruang, suhu dinding evaporator, laju alir, tekanan absolut atau fluks kalor terukur. Kelompok B merupakan studi parameter kondisi batas. Efektivitas LHP aktual dan akurasi eksperimental prediksi temperatur belum dapat ditetapkan. Hasil termal hanya mendukung penelitian monitoring dan proteksi arus–tegangan.
