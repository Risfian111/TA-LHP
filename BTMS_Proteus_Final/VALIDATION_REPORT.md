# Laporan validasi

> Dokumen ini mencatat pekerjaan lokal untuk **28 proyek**. [Daftar proyek di GitHub](SIMULATION_STATUS.md) mencakup 23 proyek dengan 209 grafik serta dua proyek ko-simulasi. Tabel dan gambar yang disertakan mengikuti pilihan ini. Skenario peragaan ketidakseimbangan sel, peragaan arus berlebih, dan pemutaran ulang BMS dengan tiga kejadian parsial hanya dibahas sebagai konteks.

Diuji pada 29 Desember 2026 dengan Proteus 8.10 (Build 29560) dan ProSPICE 8.08.00. Angka di laporan ini diambil dari tabel hasil dan kurva Proteus oleh skrip lokal `make_validation_report.py`.

## Ringkasan

| Yang diperiksa | Hasil | Status |
|---|---|---|
| Proyek dibuka, dikompilasi, lolos ERC, semua grafiknya dijalankan, disimpan, lalu dibuka lagi | 28 dari 28 | PASS |
| Uji yang sama di folder lain; berkas CSV harus sama persis | 28 dari 28 proyek, 233 dari 233 berkas | PASS |
| Grafik berjalan sampai waktu akhir tanpa peringatan | 233 dari 233 | PASS |
| Kurva Proteus terhadap perhitungan terpisah | 395 dari 395 | PASS |
| Pemeriksaan angka: neraca, target perhitungan, kuantisasi, dan waktu proteksi | 121 dari 121 | PASS |
| Ko-simulasi firmware Mega | 31 dari 31 | PASS |
| Waktu proteksi model terhadap rekaman JK BMS | 29 dari 32 | PARTIAL |
| Tegangan dan kapasitas model terhadap data ukur | Lihat bagian Perbandingan dengan data ukur | Dilaporkan tanpa status lulus |

Status PASS berarti Proteus menghitung persamaan model dengan benar. Status itu **bukan** bukti bahwa modelnya sama dengan baterai yang sebenarnya:

- Model **teoretis** (4 mΩ per sel) menghasilkan tegangan paket rata-rata 1,72 V (M4) dan 1,81 V (M3) lebih tinggi daripada hasil ukur.
- Model **teridentifikasi**, dengan parameter dari sesi M4, berbeda rata-rata 84,6 mV dari sesi M3 yang tidak dipakai saat identifikasi.

## Cara menguji

1. Setiap proyek dibuka di Proteus 8.10, dikompilasi, dan diperiksa dengan Electrical Rules Check. Daftar sambungan hasil kompilasi dibandingkan dengan rancangan.
2. Semua grafik dijalankan sampai waktu akhir, log dibaca, dan data diekspor ke CSV dari Proteus.
3. Proyek disimpan dan ditutup, lalu dibuka lagi untuk memastikan komponen, sambungan, grafik, dan data tersimpan tetap sama.
4. Kurva CSV dibandingkan titik demi titik dengan perhitungan terpisah di Python. Titik di dalam ramp perubahan arus tidak dibandingkan; jumlahnya tercatat di setiap tabel.
5. Semua proyek diuji ulang dari folder lain untuk memastikan tidak ada ketergantungan pada lokasi folder.

## Hasil per fase

Tiga kolom galat menunjukkan selisih terbesar antara kurva Proteus dan perhitungan terpisah.

| Fase | Isi | Kurva | Pemeriksaan lain | Tegangan (mV) | Arus (mA) | SOC (%) | Status |
|---|---|---|---|---|---|---|---|
| 02 | Rangkaian RC | 10 | 0 | 0,117 | 0,000 | - | PASS (10 dari 10) |
| 03 | Rint statis | 0 | 23 | 0,000 | 0,000 | - | PASS (23 dari 23) |
| 04 | Integrator SOC | 9 | 6 | - | - | 0,0001 | PASS (15 dari 15) |
| 05 | OCV–SOC dinamis | 21 | 0 | 0,150 | 0,000 | 0,0003 | PASS (21 dari 21) |
| 06 | Enam sel | 39 | 0 | 0,056 | 0,000 | 0,0001 | PASS (39 dari 39) |
| 07 | Arus konstan 8,8/13,2/17,6 A | 60 | 0 | 0,276 | 0,000 | 0,0000 | PASS (60 dari 60) |
| 08 | Beban wirewound 2/4/6 | 82 | 16 | 0,190 | 0,317 | 0,0001 | PASS (98 dari 98) |
| 09 | INA226 | 5 | 15 | 0,055 | 0,053 | - | PASS (20 dari 20) |
| 10 | Proteksi JK BMS, skenario virtual | 72 | 38 | 0,380 | 0,134 | 0,0013 | PASS (110 dari 110) |
| 11 | Sistem terintegrasi | 76 | 23 | 0,673 | 1,700 | 0,0001 | PASS (99 dari 99) |
| 11 | Ko-simulasi firmware Mega | 0 | 31 | - | - | - | PASS (31 dari 31) |
| 12 | Model yang diberi data rekaman | 21 | 0 | 0,235 | - | - | PASS (21 dari 21) |
| 12 | Proteksi model terhadap rekaman JK BMS | 0 | 32 | - | - | - | PARTIAL (29 dari 32) |

Batas untuk setiap kurva tercatat di kolom "batas" pada tabel di [Calculation_Tables](08_Outputs/Calculation_Tables). Galat arus INA226 sengaja mencakup kuantisasi setengah LSB (1,67 mA). Angka 0,000 berarti di bawah 0,0005. Satu sinyal tidak masuk kolom tegangan karena bukan tegangan baterai: pewaktu UVP pada sistem terintegrasi (skala 0 sampai 1 V), dengan selisih terbesar 12,1 mV dan batas 30 mV.

### Nilai sasaran perhitungan

| Arus | Tegangan jatuh Rpack | Vpack statis (OCV 20,1 V) | Vshunt | Muatan setelah 1500 s | SOC |
|---|---|---|---|---|---|
| 8,8 A (0,4C) | 0,2112 V | 19,8888 V | 6,6 mV | 3,6667 Ah | 83,333% |
| 13,2 A (0,6C) | 0,3168 V | 19,7832 V | 9,9 mV | 5,5000 Ah | 75,000% |
| 17,6 A (0,8C) | 0,4224 V | 19,6776 V | 13,2 mV | 7,3334 Ah | 66,666% |

Target perhitungannya 3,6667/5,5000/7,3333 Ah dan 83,333/75,000/66,667%. Selisih satu angka terakhir pada 17,6 A berasal dari ramp naik dan turun arus, masing-masing 10 ms, yang bersama-sama menambah 0,00005 Ah. Konstanta waktu RC dari Proteus adalah 1,00001 s saat pengisian dan 0,999968 s saat pengosongan; nilai teorinya 1 s.

## Perbandingan dengan data ukur

Model teridentifikasi memakai OCV semu dan hambatan dari sesi M4, sehingga hasil M4 hanya menunjukkan kecocokan identifikasi. Sesi M3 adalah validasi. Sesi S06 adalah validasi sebagian, karena hambatannya dibaca dari akhir sesi itu sendiri.

| Sesi | Peran | Sampel | MAE (mV) | RMSE (mV) | Galat maks (mV) | Bias model − ukur (mV) |
|---|---|---|---|---|---|---|
| M4 | identifikasi | 1667 | 6,9 | 11,5 | 153 | 0,0 |
| M3 | validasi | 1578 | 84,6 | 111,7 | 509 | 84,5 |
| S06 | validasi sebagian | 859 | 87,3 | 88,8 | 139 | 81,3 |

Tegangan paket adalah jumlah enam sel dari JK BMS selama beban tersambung.

| Sesi | Peran | Muatan sampai UVP, ukur (Ah) | Muatan sampai UVP, model (Ah) | Selisih |
|---|---|---|---|---|
| M4 | identifikasi | 9,075 | 9,068 | -0,1% |
| M3 | validasi | 8,284 | 9,068 | 9,5% |

Model teoretis terhadap data yang sama:

| Sesi | Kondisi | Besaran | RMSE | Bias model − ukur |
|---|---|---|---|---|
| M4 | arus konstan 8,80 A, 1500 s pertama | V pack (V) | 1,75 | 1,72 |
| M3 | arus konstan 8,80 A, 1500 s pertama | V pack (V) | 1,83 | 1,81 |
| S06 | dua resistor wirewound | I (A) | 2,06 | 2,06 |
| S06 | dua resistor wirewound | V pack (V) | 0,94 | 0,90 |

Selisih terbesar berasal dari hambatan. Dari lepasnya beban, hambatan sel dan jalur terukur 164 sampai 169 mΩ pada 1 November, 163 mΩ pada 20 Desember, dan 85 mΩ pada 25 Desember, sedangkan asumsi teoretisnya 24 mΩ untuk enam sel. Kapasitas sampai UVP juga berubah antarsesi, sehingga model dari M4 meramalkan M3 terlalu besar 9,5%.

Tiga pelepasan OVP di model terjadi 27,6 sampai 29,7 s lebih awal daripada rekaman, karena bacaan sel menetap di 3,551 V, tepat di atas ambang lepas 3,550 V. Ini berada di dalam ketelitian bacaan 1 mV, tetapi tetap dicatat sebagai PARTIAL.

Data asli tidak diubah. Bacaan yang rusak diberi tanda dan tidak dipakai; tidak ada data pengganti yang dibuat. Tabel lengkap ada di [Comparison](07_Data_Validation/Comparison).

## Daftar periksa

### Kelistrikan

| Butir | Bukti dari Proteus | Status |
|---|---|---|
| KCL | Jumlah arus cabang terhadap arus total, selisih terbesar 0,060 mA pada 2, 4, dan 6 resistor | PASS |
| KVL | Jumlah enam tegangan sel terhadap Vpack pada empat proyek, selisih terbesar 0,070 mV; residu Rint statis di bawah 0,001 mV | PASS |
| Konektivitas | Sambungan hasil kompilasi sama dengan rancangan pada 28 dari 28 proyek (729 jaringan) | PASS |
| Referensi ground | Jaringan GND ada pada 28 dari 28 proyek; ERC bersih | PASS |
| Polaritas sumber | Discharge: Vpack = 20,1 − I·Rpack pada tiga arus. Pengisian: tegangan sel turun 5,04 mV saat arus 1,26 A terputus, sama dengan I·Rcell | PASS |
| Arah arus | SOC turun saat discharge dan naik saat arus dibalik; pada 8,8 A: 100% → 83,33% → 88,89% | PASS |
| Gain sumber terkendali | Kanal INA226 dari −20 A sampai 109 A: galat gain di bawah 0,0001%, offset 0,012 mA | PASS |
| Polaritas shunt | Arus discharge terbaca positif dan arus pengisian terbaca negatif | PASS |
| Skala integrator | 6 nilai kapasitas dan SOC sama dengan It/3600 dan It/79200 | PASS |
| Nilai awal kapasitor | Vc = 0 V (selisih di bawah 1 µV) dan SOC = 100% pada t = 0 | PASS |
| Konvergensi | 233 dari 233 grafik mencapai waktu akhir; 0 peringatan di log dari 59 sesi Proteus | PASS |
| Simpul mengambang | Tidak ada jaringan berpin tunggal tanpa generator atau probe pada 28 dari 28 proyek; ERC bersih pada 28 proyek. Hanya pin mikrokontroler dan terminal yang tidak dipakai di dua ko-simulasi yang terbuka | PASS |
| Referensi ganda | 0 referensi ganda pada 915 komponen | PASS |

### Matematis

| Butir | Bukti dari Proteus | Status |
|---|---|---|
| Satuan | Acuan dihitung dalam satuan SI dan dibandingkan dengan satuan pada sumbu grafik; semua kurva cocok | PASS |
| Tanda arus | Arus paket positif saat discharge, sesuai Vpack = OCV − I·Rpack. Register arus JK BMS memakai tanda sebaliknya, seperti pada alat | PASS |
| Domain SOC | 0,1% sampai 100,0% pada 50 kurva; integrator berhenti saat x mencapai 0,999 | PASS |
| Kekekalan muatan | Integral kurva arus terhadap kurva kapasitas pada 12 skenario, selisih terbesar 0,037 mAh | PASS |
| Interpolasi OCV–SOC | Kurva OCV terhadap tabel pada 5 kurva, selisih terbesar 0,175 mV | PASS |
| Tegangan jatuh resistif | 0,2112/0,3168/0,4224 V tepat; loncatan saat beban berpindah berbeda paling besar 0,36 mV dari ΔI·Rpack | PASS |
| Neraca daya | OCV·I − beban − rugi Rpack − rugi shunt, selisih terbesar 3,8 mW | PASS |
| Integrasi energi | Integral daya beban terhadap integrator energi, selisih terbesar 0,43 mWh | PASS |

### Proteus

| Butir | Bukti | Status |
|---|---|---|
| Berkas asli Proteus | 28 dari 28 proyek dibuka, disimpan, dan dibuka lagi oleh Proteus 8.10 | PASS |
| Library | Hanya library bawaan: ASIMMDLS, AVR2, DEVICE, DSIMMDLS, SYSDVC | PASS |
| Model komponen | 0 log melaporkan model yang tidak ditemukan; 2 ko-simulasi memuat semua berkas HEX | PASS |
| Simbol dan sambungan | Gambar lembar semua proyek dilihat satu per satu; 28 dari 28 lembar utuh, tidak ada bagian yang terpotong tepi lembar. Gambarnya ada di [Screenshots](08_Outputs/Screenshots) | PASS |
| Trace pada simpul yang benar | Nama dan ekspresi trace diekspor dari Proteus; 395 kurva cocok dengan perhitungan simpulnya | PASS |
| Grafik dan log | Baris Simulation COMPLETE terbaca untuk 233 dari 233 grafik, tanpa peringatan | PASS |
| Simpan dan buka lagi | Komponen dan sambungan sama pada 28 dari 28 proyek | PASS |
| Ketergantungan folder | 28 dari 28 proyek memberi hasil sama persis di folder lain | PASS |
| Proteus 8.15 | Tidak terpasang di komputer ini | NOT TESTED |

## Gangguan Proteus yang ditemui

- **Jendela laporan ERC kadang kosong atau berisi karakter acak.** Ini terjadi 4 kali dari 25 pada proyek RC asli dan 7 kali dari 25 pada RC_Charging_Discharging, jadi bukan akibat berkas di folder ini. Penguji membaca ulang sampai laporannya utuh.
- **Proteus pernah berhenti sendiri satu kali saat menampilkan laporan ERC** (access violation di NTDLL.DLL), pada uji akhir RC_Charging_Discharging. Pengulangan berikutnya lulus, dan kejadian itu tidak muncul lagi pada 50 kali ERC tambahan. Simpan proyek sebelum menjalankan ERC.
- **Jendela log simulasi kadang hanya menampilkan dua baris ProSPICE**, tanpa baris penutup. Ini berganti dari sesi ke sesi untuk proyek yang sama. Karena itu log dibaca dari beberapa sesi sampai versi lengkapnya terlihat untuk setiap grafik ([log_simulasi.csv](08_Outputs/Calculation_Tables/log_simulasi.csv)).
- **Ko-simulasi berjalan lebih lambat daripada waktu nyata**, sekitar 5 sampai 6 kali. Log Proteus mencatat hal ini; waktu di hasil adalah waktu simulasi.

## Yang belum diuji

Daftar lengkap dan cara mengujinya ada di [Batasan_dan_Uji_Lanjutan.md](09_Documentation/Batasan_dan_Uji_Lanjutan.md). Yang terpenting: setelan asli JK BMS, ambang OCP, beban 4 dan 6 resistor pada alat, kurva OCV setelah istirahat, dan proyek ini di Proteus 8.15.
