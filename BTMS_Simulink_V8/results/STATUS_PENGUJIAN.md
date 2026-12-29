# Status pengujian V8

Dibuat otomatis oleh START_V8 pada 29 December 2026 21:05, MATLAB 2025b.

| Kelompok | Pengujian | Status | Rincian |
|---|---|---|---|
| Lingkungan | MATLAB dan Simulink tersedia | PASS | MATLAB 2025b |
| Dataset | Semua berkas rekaman ada | PASS | 6 sesi |
| Model | BTMS_V8_Main: kompilasi | PASS | tanpa peringatan |
| Model | BTMS_V8_Main: semua blok dan garis tersambung | PASS | 414 garis, 686 port, 0 terputus |
| Model | BTMS_V8_Main: tidak ada variabel dari base workspace | PASS | 47 variabel, dari Model Workspace dan mask blok bawaan |
| Model | BTMS_V8_Main: setiap subsystem punya keterangan | PASS | 24 subsystem |
| Model | BTMS_V8_RC_Series: kompilasi | PASS | tanpa peringatan |
| Model | BTMS_V8_RC_Series: semua blok dan garis tersambung | PASS | 23 garis, 27 port, 0 terputus |
| Model | BTMS_V8_RC_Series: tidak ada variabel dari base workspace | PASS | 6 variabel, dari Model Workspace dan mask blok bawaan |
| Konsistensi | Vpack = jumlah enam sel | PASS | selisih terbesar 0 V |
| Konsistensi | Vbeban = I x R (hukum Ohm) | PASS | selisih terbesar 1.1e-14 V |
| Konsistensi | Pbeban = I^2 x R | PASS | selisih terbesar 3.4e-13 W |
| Konsistensi | Pbeban = n x Presistor | PASS | selisih terbesar 1.1e-13 W |
| Konsistensi | Integral arus = Ah | PASS | selisih terbesar 0.00048 fraksi |
| Konsistensi | Integral daya = Wh | PASS | selisih terbesar 0.0005 fraksi |
| Konsistensi | RC: simulasi terhadap solusi analitis | PASS | selisih terbesar 0.00083 V |
| Konsistensi | RC: Vs = VR + VC | PASS | selisih terbesar 4.4e-16 V |
| Konsistensi | Muatan tidak melewati ujung tabel OCV | PASS | kelebihan terbesar 0.00071 Ah |
| Proteksi | Uji logika sintetis | PASS | 10 dari 10 |
| Instrumentasi | Payload CAN 0x103 dan cadangan 0x104 | PASS | galat terbesar 10.1 mA |
| Validasi | Metrik dihitung ulang dengan rumus terpisah | PASS | RMSE, MAE, MBE pack |
| Validasi | RMSE pack lebih kecil daripada persistence awal | PASS | 6 dari 6 sesi |
| Validasi | RMSE pack lebih kecil daripada V6 (tanpa Cell 3) | TIDAK TERCAPAI | 4 dari 5 sesi; V6 lebih baik pada: CELL2 |
| Validasi | Waktu indikasi UVP Cell 3 terhadap alarm JK | PASS | selisih -0.12 s; ambang berasal dari sesi yang sama, bukan validasi independen |
| Sensitivitas | Kasus dasar mencapai UVP dan semua variasi memberi hasil | PASS | 23 variasi, 22 mencapai indikasi UVP |
| Grafik | PNG 300 DPI | PASS | 16 berkas, resolusi terendah 300 DPI |
| Ekspor | CSV dan MAT tidak kosong | PASS | 38 berkas |

PASS berarti pemeriksaan itu benar-benar dijalankan dan memenuhi batasnya. PASS tidak berarti model sudah tervalidasi terhadap baterai atau JK BMS.
