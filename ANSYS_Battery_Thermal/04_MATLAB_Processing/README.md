# Dari rekaman ke beban termal

## Pengoperasian MATLAB R2025b

Dari akar `ANSYS_Battery_Thermal`, jalankan perintah berikut untuk uji regresi tanpa menimpa hasil. MATLAB menuliskan hasil uji ke direktori baru di samping repositori dan mengembalikan lokasinya. Uji memerlukan izin menulis di direktori tersebut.

```matlab
cd 04_MATLAB_Processing
lokasiUji = TEST_THERMAL_INPUT()
```

Untuk regenerasi normal, dari direktori yang sama jalankan `ringkasan = GENERATE_THERMAL_INPUT();`. Perintah ini memperbarui tabel di `05_Thermal_Inputs` dan grafik `14_Figures/Input_*.png`. Jika mengubah sumber arus, material atau dimensi, simpan keluaran pembanding ke direktori terpisah dan buat ulang hasil simulasi yang relevan.

```matlab
cfg = THERMAL_CONFIG();
cfg.currentSource = "INA_RAW";
cfg.outDir = fullfile(tempname, "Pembanding_INA");
cfg.figDir = fullfile(cfg.outDir, "Grafik");
ringkasan = GENERATE_THERMAL_INPUT(cfg);
```

## Pemilihan sesi

- Dokumen [Audit_PHASE00](../../BTMS_Proteus_Final/09_Documentation/Audit_PHASE00.md) dan [VALIDATION_REPORT](../../BTMS_Proteus_Final/VALIDATION_REPORT.md) menghubungkan S06 dengan satu lalu dua resistor. Label studi S01 menyatakan beban maksimum dua resistor. Seluruh tahapan pemasangan, pelepasan dan istirahat dipertahankan. S01/S02 pada basis data BTMS lama adalah rekaman simulator yang dikecualikan.
- S04 dan S05 bertahap sampai tiga resistor menurut audit tersebut dan [CONFIG_V8](https://github.com/Risfian111/TA-LHP/blob/49fbd6a/BTMS_Simulink_V8/config/CONFIG_V8.m). Label C-rate pada CSV lama, setpoint, maupun perkiraan hitungan resistor dari arus tidak dipakai untuk menetapkan beban.
- [Integritas Data BTMS](https://github.com/Risfian111/BTMS/blob/main/docs/RESEARCH_DATA_INTEGRITY.md) dan [inventaris fixture](https://github.com/Risfian111/BTMS/blob/main/tests/fixtures/README.md) mendasari penggunaan tiga rekaman JSONL utuh dari `tests/fixtures/raw/`. Dua ekspor CSV lama dari `tests/fixtures/legacy/` dicocokkan dengan waktu terima server dan urutan perangkat. CSV yang lebih jarang tidak ditambahkan ke deret JSONL. Potongan kepala CSV, jendela tambahan S05, rekaman tanpa beban, dan event terpisah tidak dihitung sebagai sesi baru.
- Tiga CSV Data Streamer bersumber dari [raw_experiments](../../BTMS_Simulink_V1_V7/raw_experiments). CELL2 dan CELL3 mengacu pada uji beban elektronik. Alat beban CELL4 belum teridentifikasi sesuai [audit V8](https://github.com/Risfian111/TA-LHP/blob/49fbd6a/BTMS_Simulink_V8/documentation/AUDIT_V1_V7.md). Seluruhnya hanya pembanding. Faktor 1,277 dan 1,255 dari rekonstruksi V8 tidak diterapkan.
- T01–T03 memakai tabel `V8_TEORI_S*.csv` secara terpisah sampai rekaman dengan `setelah_indikasi_UVP=0` terakhir. S02 dan S03 eksperimen belum tersedia. Templat hanya berisi header. Untuk sesi baru tambahkan rekaman JSONL dengan ID perangkat, ID sesi dan bukti jumlah resistor ke konfigurasi, perbarui daftar kanal NTC yang dikecualikan, dan periksa tanda arus serta waktu terlebih dahulu. Template tidak memicu solver.
- `03_Raw_Experimental_Data/SHA256SUMS.txt` berisi sidik jari lengkap data yang disertakan. Sumber mentah tetap utuh. Salinan Data Streamer berasal dari TA-LHP `e85152f`, tabel teori dari `49fbd6a:BTMS_Simulink_V8/results/skenario_S0{1,2,3}_TEORI.csv`, dan rekaman BTMS dari `9ae540b`.

## Sinyal dan satuan

1. `Telemetri/<sesi>.csv` mempertahankan nomor baris data, waktu perangkat dalam ms, `Server_ms` berupa epoch UTC bila tersedia, nomor urut, tanda asli arus JK dan INA dalam A, tegangan aktual INA dan total BMS dalam V, enam tegangan sel, flag CAN, validitas tegangan sel dan alarm, mask proteksi, NTC dalam °C, arus model, indikator beban, dan pelepasan beban. NaN menandai nilai yang tidak tersedia atau gagal pemeriksaan. Nama kanal TT01–TT06 mengikuti akuisisi. Posisi fisik sensornya masih perlu dikonfirmasi.
2. Waktu solver dihitung dari selisih `uptime_ms` dengan sampel pertama dibagi 1.000. Data Streamer memakai kolom pertama dalam ms. Nilai arus discharge diubah tandanya sesuai pemasangan. JK dan INA pada S04–S06 negatif saat discharge, INA pada Data Streamer positif. Metadata `BTMS_ESP32S3`, `esp32_can`, dan nomor sesi dicocokkan sebelum JSONL bisa dipakai.
3. JK dipilih pada JSONL. Sebanyak 35 pembacaan JK pertama S06 belum sah. Nilai JK tetap NaN. Hanya untuk perhitungan panas pra-beban digunakan syarat batas nol, karena |INA| maksimum 0,013 A dan JK sah pertama menunjukkan nol. Beban terdeteksi jauh sesudahnya. Ketentuan ini tidak diterapkan pada celah berbeban. Ketidakpastian absolut kedua sensor belum diketahui. Koefisien R100 dari [konfigurasi BTMS](https://github.com/Risfian111/BTMS/blob/main/config/system.json) hanya dipakai untuk diagnostik antarsensor karena diturunkan dari JK. Nilai `I_INA_EST_diagnostik_A` sudah bertanda positif untuk discharge, sementara `I_INA_A` dan `I_JK_A` menyimpan tanda perangkat.
4. `currentSource="REFERENCE"` memerlukan satu berkas `03_Raw_Experimental_Data/Referensi/<ID_sesi>.csv` untuk setiap sesi JSONL, dengan header seperti `05_Thermal_Inputs/Template/TEMPLATE_Referensi.csv`. Arus harus positif saat discharge, terikat ke waktu perangkat yang sama, dan mencantumkan ketidakpastian diperluas positif, ID kalibrasi, serta status VERIFIED. Pengguna perlu memeriksa sertifikat dan faktor cakupan secara independen. Belum ada data seperti ini untuk pengujian. DATASTREAMER tetap memakai INA226 mentah.
5. Pemetaan kolom Data Streamer masih inferensial sesuai [V4](../../BTMS_Simulink_V1_V7/stages/V4/README.txt) dan [V6](../../BTMS_Simulink_V1_V7/stages/V6/README.txt). Nomor kolom dimulai dari satu. Kolom 2, 3–8, 9, 15, dan 22 memuat status tegangan, enam tegangan sel, total BMS, status proteksi dan mask. Kolom 23–26 memuat status INA, tegangan bus, mV shunt, dan arus. Pemeriksaan mencakup jumlah 28 atau 36 kolom, status INA, angka terbaca, |I − Vshunt/0,75| ≤ 0,02 A dengan Vshunt dalam mV, tegangan sel 1,5–4,3 V dan selisih jumlah tegangan sel terhadap total BMS ≤ 0,02 V jika status sel OK. Ketika BMS berhenti mengirim tetapi INA masih sah, arus terukur dipertahankan dan BMS ditandai hilang. Mask tidak diterjemahkan menjadi penyebab penghentian tanpa pemetaan firmware.
6. Flag tambahan pada telemetri menandai rentang diagnostik 12–24 V untuk pack dan 2–4 V untuk sel, sesuai konfigurasi BTMS. Nilai tegangan tidak dipakai menghitung panas. TT01 dan TT04 dikeluarkan untuk S04 dan S06. TT01 dikeluarkan untuk S05 walaupun bit perangkat sah. Rentang 0–60 °C hanya penyaring kewajaran kanal tersisa untuk sesi ini. Pembacaan mentah dapat diperiksa kembali di JSONL.
7. Data dengan waktu mundur, ganda atau kolom rusak dicatat pada `baris_ditolak.csv`. Pemrosesan JSONL berhenti bila waktu server tidak naik atau perangkat reset. Celah di atas 5 s dan arus aktif yang hilang menghentikan perhitungan. Tidak ada smoothing. Perpindahan melewati 0,5 A dicatat pada `Transisi_lepas`. Ambang ini tidak mengubah arus termal.

## Model dan keluaran

Volume yang dipanaskan diperoleh dari [parameter geometri](../01_Geometry/geometry_parameters.json). Prisma termal 22 × 146 × 65 mm memberi 208.780 mm³ atau 0,00020878 m³ per sel. Volume STEP sebelum penyederhanaan relief sekitar 208.823,6 mm³. Perbedaan sekitar 0,021% terkait penyederhanaan lokal. Dimensi ini melekat pada model V2 dan perlu diperiksa terhadap benda uji.

Semua sel seri memakai arus sama. Tiap kolom daya dihitung dengan `P_i(t) = I(t)^2 R_i` dalam W, lalu `q_i(t) = P_i(t)/V_i` dalam W/m³. Vektor `R_cell_ohm` memuat enam asumsi 0,004 Ω. Identifikasi terdahulu mencakup sambungan dan jalur pengukuran. Belum tersedia dasar untuk memisahkan komponennya per sel atau menerapkan panas entropis Bernardi. Tidak ada perkalian daya keluaran listrik sebagai sumber panas internal.

`ringkasan_input_termal.csv` menyajikan durasi seluruh sesi, arus puncak, RMS berbobot waktu, integral arus bersih, daya puncak, serta integral trapesium daya pack dalam J dan Wh. Daya berubah linear di antara dua sampel yang dipertahankan, termasuk celah kecil setelah penolakan baris. `mutu_data.csv` menyediakan jumlah penolakan, status kanal, selisih sensor, alarm tak tersedia, waktu pemasangan dan pelepasan, dan muatan tiap sensor. Ringkasan perbandingan CSV lama ada di `audit_csv_legacy.csv`. Konfigurasi disimpan sebagai JSON tanpa path mesin. Grafik 300 dpi menampilkan arus, daya per sel, daya pack serta energi kumulatif. Kurva per sel berimpit karena nilai R seragam.

## Hasil uji 30 Desember 2026

[Log MATLAB R2025b Update 1](../17_Test_Logs/matlab_thermal.log) mencatat eksekusi `TEST_THERMAL_INPUT` dengan kode keluar 0. Uji ini membaca ulang sembilan CSV panas, memeriksa 15 kolom, waktu, kesamaan daya terhadap I²R per sel, jumlah daya, hasil kali q dan volume, serta energi. Kesembilan PNG tercatat pada resolusi nominal 300 dpi. Enam CSV daya S01, X04, X05, T01, T02 dan T03 hasil regenerasi identik per byte dengan masukan simulasi sebelumnya. Kanal suhu yang dipakai untuk perbandingan tidak berubah.

| Sesi | Sampel termal | Ditolak | Durasi rekaman (s) | Beban pertama (s) | Sampel lepas terakhir (s) | Energi model (J) |
|---|---:|---:|---:|---:|---:|---:|
| S06 / S01 | 1.242 | 0 | 1.242,782 | 68,097 | 1.171,680 | 2.670,481 |
| S05 / X05 | 3.101 | 0 | 3.104,401 | 4,006 | Belum teramati | 14.009,001 |
| S04 / X04 | 115 | 0 | 114,159 | 21,030 | 90,126 | 294,414 |
| CELL2 | 1.080 | 6 | 2.344,071 | 0 | 2.230,265 | 2.541,159 |
| CELL3 | 1.632 | 3 | 3.485,059 | 0 | 3.374,121 | 3.979,771 |
| CELL4 | 1.360 | 10 | 2.932,166 | 0 | Belum teramati | 2.934,382 |

Waktu 0 pada Data Streamer menunjukkan kondisi sudah berbeban saat perekaman dimulai. Pada CELL2, baris asli 1061 tetap dipakai untuk kanal INA yang sah pada saat pelepasan. Status proteksi gagal dibaca dan dibiarkan kosong. Audit V8 membuang baris tersebut, sehingga jumlah penolakan di sini enam dibanding tujuh pada V8. Celah terpanjang pada seluruh uji ukur adalah 4,286 s. Pada S06 celah terpanjang hanya 1,003 s.

Sebanyak 89 rekaman CSV lama S04 dan 2.430 rekaman S05 cocok dengan waktu server dan urutan data JSONL. Selisih maksimum pembacaan JK pada baris yang berpasangan masing-masing 0,003 dan 0,005 A. CSV lama memberi flag trip pada 33 sampel S04 dan satu sampel S05. Bit alarm JK pada pasangan JSONL seluruhnya nol. Tidak ada dasar untuk menyatakan pemutusan oleh BMS hanya dari flag lama.

Muatan bersih JK S06 mencapai 3,071691 Ah. Pada sampel JK di atas 0,5 A, median selisih absolut INA mentah dan JK mencapai 3,703 A. Nilai ini turun menjadi 0,0313 A setelah menerapkan estimasi diagnostik R100, tetapi lima sampel tetap memiliki selisih di atas 1 A. Estimasi ini bergantung pada JK sehingga selisih kecil tidak membuktikan kalibrasi. Uji awal menemukan bahwa integral INA mentah S06 mencapai 1,943717 Ah, sedangkan dokumen BTMS menyajikan 1,9436 Ah. Mengabaikan |I| di bawah 0,1 A sesuai konfigurasi BTMS menghasilkan 1,943570 Ah. Uji regresi kemudian memeriksa kedua integral secara terpisah. Kolom `Muatan_INA_deadband_BTMS_Ah` hanya untuk rekonsiliasi. Perhitungan panas tetap memakai JK tanpa deadband.
