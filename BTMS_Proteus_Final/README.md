# BTMS_Proteus_Final

Simulasi Proteus untuk proyek akhir "Rancang Bangun Sistem Monitoring dan Proteksi Arus–Tegangan Baterai LiFePO₄ 22 Ah pada Operasi Discharge dengan Sistem Pendingin Loop Heat Pipe".

Paket ini memuat 25 proyek Proteus yang mencakup rangkaian RC, model discharge baterai 6S1P, beban resistor, pengukuran INA226, proteksi JK BMS, dan sistem terintegrasi. Simulasi dipakai untuk memeriksa rancangan dan perhitungan. **Hasilnya bukan data pengujian** dan tidak menggantikan pengukuran pada alat.

Semua proyek diuji pada **Proteus 8.10** (build 29560) dan hanya memakai library bawaan. Proteus 8.15 belum diuji.

> Repositori ini memuat **25 proyek** yang lulus pemeriksaan teknis dan numerik. Laporan validasi dan dokumen perhitungan juga membahas skenario di luar paket ini. Dua proyek peragaan dan satu pemutaran ulang BMS dengan hasil parsial hanya disimpan secara lokal, bersama log eksperimen mentah, cadangan, dan skrip pembuat proyek.

## Mulai dari sini

1. Buka [RC_Charging](01_RC_Dynamics/RC_Charging.pdsprj) dan [RC_Charging_Discharging](01_RC_Dynamics/RC_Charging_Discharging.pdsprj). Ini rangkaian RC dari proyek awal, dengan grafik yang sudah terisi.
2. Buka [Integrated_BTMS_Theoretical](06_Integrated_System/Integrated_BTMS_Theoretical.pdsprj). Ini sistem lengkap: enam sel, dua resistor beban, shunt, INA226, dan JK BMS.
3. Baca [Panduan_Menjalankan_Simulasi.md](09_Documentation/Panduan_Menjalankan_Simulasi.md) untuk menjalankan ulang grafik, mengubah nilai, dan mencari grafik tertentu.
4. Untuk ko-simulasi, unduh seluruh folder [Communication](06_Integrated_System/Communication/) dan pertahankan subfolder `firmware` di sebelah [BTMS_Comm_UVP](06_Integrated_System/Communication/BTMS_Comm_UVP.pdsprj) dan [BTMS_Comm_Overrange](06_Integrated_System/Communication/BTMS_Comm_Overrange.pdsprj). Gunakan VSM for AVR. Firmware Mega REV4 tersedia dalam bentuk HEX.

## Hasil pengujian

- [Uji ulang di folder lain](08_Outputs/Calculation_Tables/uji_akhir_folder_lain.csv) mencatat 25 proyek lulus dan 209 berkas CSV sama persis. [Ringkasan log](08_Outputs/Calculation_Tables/log_simulasi.csv) menggabungkan beberapa sesi untuk melengkapi cuplikan log bertanda `SHORT`.
- [Ko-simulasi](08_Outputs/Calculation_Tables/pemeriksaan_kosimulasi.csv) lulus 15 pemeriksaan UVP dan 16 pemeriksaan arus di luar rentang. Uji ini memakai emulator. Lapisan fisik RS485 dan CAN belum diuji.
- Pada [validasi M3](07_Data_Validation/Comparison/kapasitas_sampai_uvp.csv), kapasitas hingga UVP hasil model 9,068 Ah dan hasil ukur 8,284 Ah. Selisihnya +9,465%. Sesi M4 dipakai untuk identifikasi dan S06 untuk validasi sebagian.

[Indeks 209 grafik](08_Outputs/CSV/INDEKS_GRAFIK.csv) · [Skema dan hasil ERC](08_Outputs/Screenshots/) · [Sistem terintegrasi M4](06_Integrated_System/Integrated_BTMS_Identified_M4.pdsprj)

![Profil tegangan sel, arus, dan proteksi pada simulasi M4](08_Outputs/Graphs/Sistem_Terintegrasi_Teridentifikasi_M4.png)

## Isi folder

| Folder | Isi |
|---|---|
| [01_RC_Dynamics](01_RC_Dynamics) | Pengisian dan pengosongan RC, serta pembandingan dengan teori |
| [02_Battery_Rint_Model](02_Battery_Rint_Model) | Model hambatan internal, integrator SOC, OCV–SOC, dan enam sel |
| [03_Discharge_Scenarios](03_Discharge_Scenarios) | Arus konstan 8,8, 13,2, dan 17,6 A; beban 2, 4, dan 6 resistor |
| [04_Monitoring_INA226](04_Monitoring_INA226) | Model fungsi pengukuran INA226 |
| [05_BMS_Protection](05_BMS_Protection) | Proteksi tegangan rendah (UVP) dan berlebih (OVP) |
| [06_Integrated_System](06_Integrated_System) | Sistem lengkap dan ko-simulasi firmware Arduino Mega |
| [07_Data_Validation](07_Data_Validation) | Parameter hasil identifikasi dan perbandingan dengan pengukuran |
| [08_Outputs](08_Outputs) | CSV dari Proteus, gambar, tabel hasil, dan gambar lembar |
| [09_Documentation](09_Documentation) | Dokumen perhitungan, pengawatan, panduan, dan batasan |

## Proyek untuk setiap bagian laporan

Nomor subbab mengikuti laporan 29 Desember 2026.

| Bagian laporan | Proyek | Gambar siap pakai |
|---|---|---|
| 3.2.6.4 Respons RC seri | RC_Charging, RC_Charging_Discharging, RC_Equivalent_Load_Discharge | [Pengisian](01_RC_Dynamics/Validation/RC_charging.png), [pengisian dan pengosongan](01_RC_Dynamics/Validation/RC_charge_discharge.png), [2/4/6 resistor](01_RC_Dynamics/Validation/RC_beban_ekuivalen.png) |
| 3.2.6.2 Arus dan daya beban | Wirewound_2, Wirewound_4, Wirewound_6, Wirewound_Comparison | [Beban 2/4/6 resistor](08_Outputs/Graphs/Wirewound_2_4_6.png) |
| 3.2.6.3 Tegangan shunt dan rentang 0x103 | INA226_Measurement_Model, BTMS_Comm_Overrange | [Kanal INA226](08_Outputs/Graphs/INA226_Kanal_Pengukuran.png), [arus di luar rentang](08_Outputs/Graphs/Kosimulasi_over.png) |
| 3.2.4 Perangkat lunak dan CAN | BTMS_Comm_UVP | [Ko-simulasi saat UVP](08_Outputs/Graphs/Kosimulasi_uvp.png) |
| 3.4.1 Pengamatan proteksi | BMS_Undervoltage, BMS_Overvoltage | [UVP](08_Outputs/Graphs/BMS_Undervoltage.png), [OVP](08_Outputs/Graphs/BMS_Overvoltage.png) |
| Model discharge, belum ada subbabnya | Static_Rint, SOC_Integrator, Dynamic_OCV_SOC_LUT, CC_Discharge_LUT, Cell_Level_6S_Baseline | [Rint](08_Outputs/Graphs/Static_Rint.png), [SOC](08_Outputs/Graphs/SOC_Integrator.png), [arus konstan](08_Outputs/Graphs/Arus_Konstan_0C4_0C6_0C8.png) |
| Pembandingan dengan data ukur, belum ada subbabnya | Replay_M4_Identifikasi, Replay_M3_Validasi, Replay_S06_Wirewound | [Tegangan sel M3](08_Outputs/Graphs/Validasi_M3_Tegangan_Sel.png) |

Laporan menyatakan hasil simulasi tidak digabungkan dengan data discharge di Bab 4. Usulan tempat setiap gambar ada di [Perhitungan_Bab_III_IV.docx](09_Documentation/Perhitungan_Bab_III_IV.docx).

## Arti label pada lembar dan tabel

| Label | Arti |
|---|---|
| ASUMSI, ILUSTRATIF, ILLUSTRATIVE | Belum diukur, misalnya hambatan 4 mΩ per sel dan tabel OCV–SOC. Dipakai pada model teoretis |
| IDENTIFIKASI | Dihitung dari rekaman satu sesi, misalnya M4 (1 November 2026). Tidak berlaku otomatis untuk sesi lain |
| UNVERIFIED SETTING | Setelan yang diperkirakan dari rekaman dan belum dibaca dari JK BMS |
| PERAGAAN, DEMO, DEMONSTRATION ONLY | Nilai contoh untuk menunjukkan cara kerja, misalnya ambang OCP |
| UKUR | Dibaca dari log pengujian |
| LEMBAR DATA, RANCANGAN, TURUNAN | Berturut-turut: dari lembar data, dipilih saat perancangan, dan dihitung dari nilai lain |
| EMULATOR | Mikrokontroler pengganti INA226, JK BMS, atau MCP2515 pada ko-simulasi |

## Yang perlu diingat saat memakai hasilnya

- Beban 2, 4, dan 6 resistor **tidak sama** dengan 0,4C, 0,6C, dan 0,8C. Pada 19,2 V arusnya 0,53C, 1,06C, dan 1,59C.
- Empat dan enam resistor belum pernah diuji pada alat. Simulasinya bukan bukti bahwa pengujian itu aman; periksa dulu [rating komponennya](09_Documentation/Batasan_dan_Uji_Lanjutan.md).
- Model teoretis memberi tegangan paket sekitar 1,7 sampai 1,8 V lebih tinggi daripada data pada 8,8 A. Hambatan sambungan pada alat jauh lebih besar daripada asumsi 24 mΩ.
- Ambang UVP dan OVP diperkirakan dari rekaman, bukan dibaca dari JK BMS. Ambang OCP hanya contoh.

## Dokumen

| Dokumen | Isi |
|---|---|
| [Perhitungan_Bab_III_IV.docx](09_Documentation/Perhitungan_Bab_III_IV.docx) | 26 perhitungan dengan persamaan, satuan, dan hasil |
| [VALIDATION_REPORT.md](VALIDATION_REPORT.md) | Laporan lengkap pengujian 28 proyek lokal dan perbandingan dengan data ukur |
| [SIMULATION_STATUS.md](SIMULATION_STATUS.md) | Status 25 proyek di GitHub dan hal yang belum diuji |
| [Batasan_dan_Uji_Lanjutan.md](09_Documentation/Batasan_dan_Uji_Lanjutan.md) | Batasan model, pemeriksaan rating, dan 12 uji yang masih diperlukan |
| [Pengawatan.md](09_Documentation/Pengawatan.md) | Sambungan pada proyek dan padanannya pada alat |
| [Audit_PHASE00.md](09_Documentation/Audit_PHASE00.md) | Kondisi awal perangkat, berkas, laporan, dan data |
| [COMPONENT_LIST.csv](COMPONENT_LIST.csv), [PARAMETER_REGISTER.csv](PARAMETER_REGISTER.csv) | Semua komponen dan parameter beserta statusnya |
| [CHANGELOG.md](CHANGELOG.md) | Yang dibuat dan diperbaiki pada setiap fase |

Skrip lokal yang digunakan saat pengujian memakai [proteus-mcp](https://github.com/mahmoud-elghamry/proteus-mcp) 0.2.0 (lisensi MIT, © 2026 Mahmoud Elghamry) untuk membaca library dan mengendalikan Proteus.
