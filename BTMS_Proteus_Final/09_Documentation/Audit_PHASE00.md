# Audit awal (PHASE 00)

Audit dilakukan pada 29 Desember 2026 sebelum proyek baru dibuat. Berkas asli hanya dibaca, tidak diubah.

## Temuan utama

1. Proteus yang terpasang adalah **8.10 (build 29560)**, bukan 8.15. Semua proyek di folder ini dibuat dan diuji pada 8.10.
2. Berkas `Documents\New Project.pdsprj` **kosong**: 0 komponen dan 0 grafik. Rangkaian RC yang berhasil disimulasikan hanya tersisa di cadangan otomatis Proteus, `Documents\Last Loaded New Project.pdsbak` (7 Desember 2026). Isinya sudah dipulihkan ke `RC_original_recovered_2026-12-07.pdsprj` (arsip lokal).
3. `BTMS_Proteus_6S_Model_Kit.pdsprj` bukan proyek Proteus. Isinya ZIP berisi netlist SPICE dan CSV yang ekstensinya diganti.
4. MCP Proteus tersedia, tetapi penyunting berkasnya menolak format 8.10. Bagian yang mengendalikan Proteus dapat dipakai.
5. `BTMS_Experimental_Analysis_Workbook.xlsx` berisi data buatan (ditandai SYNTHETIC_DEMO). Berkas itu tidak dipakai sebagai hasil pengukuran.

## Proteus dan ProSPICE

| Kemampuan | Hasil uji |
|---|---|
| Versi | Proteus 8.10.29560, ProSPICE 8.08.00 build 29194 |
| Format proyek | `.pdsprj` berisi PROJECT.XML, ROOT.CDB, ROOT.DSN, dan SCRIPTS/PWRRAILS.DAT (FILEVER 826) |
| Analisis transien dan grafik analog | Berjalan |
| Sumber terkendali (VCVS, VCCS, AVCVS, AVCCS) dan sakelar terkendali (VSWITCH) | Berjalan, dari library bawaan ASIMMDLS |
| Model mikrokontroler AVR dan Virtual Terminal | Berjalan (ATMEGA2560, ATMEGA328P, ATMEGA644P) |
| Model yang disimpan dalam berkas LML, misalnya MAX487 dan seri 74HC | BLOCKED: Proteus tidak dapat memuatnya pada instalasi ini |
| Model SPICE eksternal (SUBCKT) | NOT TESTED: tidak diperlukan, semua model memakai primitif bawaan |

Library bawaan memuat 56.601 perangkat. Tidak ada INA226, JK BMS, MCP2515, ESP32-S3, Nextion, atau sel LiFePO₄. Model INA219 ada, tetapi tidak dipakai sebagai pengganti: susunan register dan resolusinya berbeda dari INA226 yang dibaca firmware.

## MCP Proteus (proteus-mcp 0.2.0)

| Kemampuan | Hasil uji pada 8.10 |
|---|---|
| Diagnosa instalasi | Berjalan. Versi 8.10 diberi peringatan karena alat ini divalidasi untuk 8.13 dan 8.16 |
| Membuka dan menyunting proyek tanpa Proteus | BLOCKED: "Requires CDB v7, one-sheet layout" |
| Membaca library dan geometri pin | Berjalan |
| Membuka Proteus tersembunyi, kompilasi netlist, ERC, ekspor gambar | Berjalan |
| Menjalankan grafik dan ekspor CSV | Berjalan setelah nama jendela disesuaikan dengan 8.10 |
| Menjalankan simulasi interaktif dan membaca log | Berjalan |
| Live probe (MCPBRIDGE.DLL) | BLOCKED: DLL tidak terpasang |

## Proyek Proteus yang ditemukan

| Berkas | Isi | Perlakuan |
|---|---|---|
| `Documents\New Project.pdsprj` (30 Nov) | Lembar kosong | Dicadangkan |
| `Documents\Last Loaded New Project.pdsbak` (7 Des) | V1 5 V, R1 dan R2 1000 Ω, C1 dan C2 1 mF, PWLIN, probe, 5 grafik | Dicadangkan dan dipulihkan |
| `Documents\Discharge4.pdsprj` (28 Nov) | Lembar kosong | Dicadangkan |
| `Downloads\BTMS_Proteus_6S_Model_Kit.pdsprj` (28 Nov) | ZIP berisi 4 netlist `.cir`, CSV acuan, dan `LFP22_MODEL.LIB` | Dicadangkan, tidak dipakai |
| `Downloads\BTMS_6S_Discharge_Rev03.edf` dan dua folder percobaan impor EDIF | Berkas EDIF | Dicadangkan, tidak dipakai |

Proyek lain di folder Documents tidak berhubungan dengan BTMS dan tidak disentuh. Sidik jari SHA-256 semua cadangan ada di `SHA256SUMS.txt` (arsip lokal).

## Laporan proyek akhir

Saat audit, versi terbaru adalah laporan 28 Desember 2026. Hal yang menentukan simulasi:

- Batasan Masalah menyebut pemodelan "dibatasi pada rangkaian RC seri".
- Jalur daya: B+ → sekering → shunt di sisi positif → beban 3,3 Ω dengan SW1 sampai SW6 → P− → JK BMS → B−.
- Daya setiap cabang pada 19,2 V melebihi 100 W, sehingga daya nominal resistor perlu dipastikan.
- Pada enam resistor arusnya melampaui batas pesan CAN 0x103, yaitu 32,767 A.

**Pemutakhiran.** Revisi 29 Desember 2026 muncul setelah audit dan sudah dibandingkan dengan versi di atas. Nomor subbab, nomor persamaan, parameter, dan isi Bab 4 tidak berubah. Yang berpengaruh pada pemakaian simulasi:

- Batasan Masalah sekarang menyebut simulasi Proteus sebagai "sarana pendukung verifikasi rancangan, bukan identifikasi parameter elektrokimia atau pengganti data eksperimen".
- Subbab 3.2.6.4 menyebut folder ini, dan menyatakan bahwa hasil simulasi tidak digabungkan dengan data discharge di Bab 4.
- Firmware Mega revisi 5 dan ESP32 revisi 8 disebut sebagai kandidat yang belum dikonfirmasi terpasang. Simulasi tetap memakai Mega revisi 4 dan protokol ESP32 revisi 7.

Cara memakai hasil simulasi dalam batas itu ada di [Perhitungan_Bab_III_IV.docx](Perhitungan_Bab_III_IV.docx).

## MATLAB dan firmware

- Proyek MATLAB `Revisi_ECM_6S_22Ah` memakai tabel OCV–SOC yang ditandai sebagai asumsi. Tabel itu dipakai di model teoretis dengan label ilustratif.
- Nilai R0 di MATLAB dihitung dengan arus INA226 mentah 6,89 A, padahal arus load tester 8,8 A. Akibatnya R0 terlalu besar 1,277 kali dan tidak dipakai di sini.
- Firmware yang dianggap terpasang adalah Mega REV4 dan ESP32 REV7. Alamat, pin, dan format datanya dibaca langsung dari kode sumber.
- Dokumen sistem 26 Desember menyebut resistor R100 pada modul INA226 masih terpasang, sedangkan revisi hardware menyebut sudah dilepas. Model tidak memakai R100. Modulnya perlu diperiksa.

## Data ukur

| Sesi | Isi | Pemakaian |
|---|---|---|
| M1 (25 Okt) | Beban 8,80 A sampai UVP | Kejadian UVP, hambatan |
| M2 (31 Okt) | Beban 8,80 A, komunikasi JK hilang saat pemutusan | Hanya faktor koreksi INA226 |
| M3 (1 Nov dini hari) | Beban 8,80 A dari penuh sampai UVP | Validasi |
| M4 (1 Nov siang) | Beban 8,80 A dari penuh sampai UVP | Identifikasi parameter |
| M5 (1 Nov sore) | Tanpa rekaman load tester | Tidak dipakai untuk model |
| M6 (31 Okt) | Pengisian sekitar 1,4 A dengan OVP berulang | Kejadian OVP |
| S04 (19 Des), S05 (20 Des) | Satu sampai tiga resistor wirewound | Hambatan |
| S06 (25 Des) | Satu sampai dua resistor wirewound | Validasi sebagian |

Jumlah baris valid, data hilang, waktu ganda, dan jeda setiap sesi ada di `inventaris_data.csv` (arsip lokal). Data tidak valid ditandai, tidak diganti.

## Keputusan setelah audit

1. Proyek dibuat dengan penulis berkas yang mengikuti format asli 8.10, lalu setiap proyek dibuka, dikompilasi, disimulasikan, dan **disimpan oleh Proteus sendiri**. EDIF dan netlist SPICE yang diganti ekstensinya tidak dipakai.
2. Hanya komponen dari library bawaan yang dipakai.
3. INA226, JK BMS, MCP2515, ESP32-S3, dan Nextion diwakili model fungsi atau emulator, dan diberi label demikian.
4. Pengendali proteksi pada model adalah representasi JK BMS. Arduino Mega hanya memantau.
5. Simulasi daya dan simulasi komunikasi dipisah, supaya komunikasi tidak mengganggu perhitungan discharge.
