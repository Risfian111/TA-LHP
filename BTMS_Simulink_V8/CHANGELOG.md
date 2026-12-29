# Riwayat perubahan

## V8 — 29 Desember 2026

### Ditambahkan
- Satu model utama `BTMS_V8_Main.slx` dan satu model teori `BTMS_V8_RC_Series.slx`, keduanya dibangun dari script.
- Enam sel terpisah dengan hambatan, kapasitas, OCV, dan tegangan awal masing-masing.
- Beban wirewound 2, 4, dan 6 resistor sebagai masukan resistansi, sehingga arus mengikuti tegangan baterai.
- Tiga set parameter: TEORI, M4, dan S06. Setiap parameter punya status sumber.
- Instrumentasi: JK BMS, shunt, INA226, Mega, payload CAN 0x100–0x105, ESP32-S3, dan HMI.
- Logika UVP, OVP, OCP, imbalance, sensor tidak valid, dan communication timeout.
- Impor empat format data dengan pencatatan baris yang ditolak.
- Validasi terhadap enam rekaman, pembanding persistence, V3, dan V6.
- Analisis sensitivitas, 16 grafik 300 DPI, ekspor CSV dan MAT, unit test, serta laporan status.

### Diubah dari V1–V7
- Arus acuan sesi load tester menjadi 8,80 A. Arus mentah INA226 tetap disimpan.
- Data identifikasi (sesi M4) dipisahkan dari data pengujian.
- Parameter dipindahkan ke `config/CONFIG_V8.m` dan Model Workspace.

### Tidak dilakukan
- Model 1-RC baterai: R1 dan C1 belum teridentifikasi.
- Model termal, loop heat pipe, SoH, dan MOSFET JK BMS.
- Perubahan pada arsip V1–V7.
