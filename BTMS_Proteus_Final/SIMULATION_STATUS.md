# Status simulasi

Keadaan pada 29 Desember 2026. Semua uji memakai Proteus 8.10 (build 29560).

**Arti status.** PASS: diuji dan lulus. PARTIAL: lulus sebagian. FAIL: diuji dan gagal. NOT TESTED: belum diuji. BLOCKED: tidak dapat diuji dengan perangkat yang ada.

**Arti kolom**

- **Uji native Proteus**: proyek dibuka di Proteus, dikompilasi, lolos Electrical Rules Check, dan semua grafiknya dijalankan sampai waktu akhir. Setelah itu proyek disimpan, ditutup, dan dibuka lagi dengan sambungan yang sama.
- **Pemeriksaan numerik**: data grafik Proteus dibandingkan dengan perhitungan terpisah di luar Proteus.
- **Uji akhir di folder lain**: proyek disalin ke lokasi lain, lalu seluruh uji diulang. Berkas CSV hasilnya harus sama persis.

## Proyek

Tabel ini mencakup 25 proyek di GitHub. [Laporan validasi](VALIDATION_REPORT.md) mencatat seluruh 28 proyek yang diuji secara lokal.

| Fase | Proyek | Isi | Uji native Proteus | Grafik dijalankan | Pemeriksaan numerik | Uji akhir di folder lain |
|---|---|---|---|---|---|---|
| 02 | [RC_Charging](01_RC_Dynamics/RC_Charging.pdsprj) | RC charging 5 V, 1 kΩ, 1 mF | PASS | 2/2 | PASS (2 dari 2) | PASS |
| 02 | [RC_Charging_Discharging](01_RC_Dynamics/RC_Charging_Discharging.pdsprj) | RC charge–discharge dengan PWLIN | PASS | 5/5 | PASS (5 dari 5) | PASS |
| 02 | [RC_Equivalent_Load_Discharge](01_RC_Dynamics/RC_Equivalent_Load_Discharge.pdsprj) | RC discharge dengan beban ekuivalen 2/4/6 resistor | PASS | 1/1 | PASS (6 dari 6) | PASS |
| 03 | [Static_Rint](02_Battery_Rint_Model/Static_Rint/Static_Rint.pdsprj) | OCV 20,1 V, Rpack 24 mΩ, arus konstan | PASS | 5/5 | PASS (23 dari 23) | PASS |
| 04 | [SOC_Integrator](02_Battery_Rint_Model/SOC_Integrator/SOC_Integrator.pdsprj) | Integrator muatan dan SOC | PASS | 4/4 | PASS (15 dari 15) | PASS |
| 05 | [Dynamic_OCV_SOC_Linear](02_Battery_Rint_Model/Dynamic_OCV_SOC/Dynamic_OCV_SOC_Linear.pdsprj) | OCV linear 20,1 − 0,6x | PASS | 8/8 | PASS (10 dari 10) | PASS |
| 05 | [Dynamic_OCV_SOC_LUT](02_Battery_Rint_Model/Dynamic_OCV_SOC/Dynamic_OCV_SOC_LUT.pdsprj) | OCV tabel (ilustratif) | PASS | 8/8 | PASS (11 dari 11) | PASS |
| 06 | [Cell_Level_6S_Baseline](02_Battery_Rint_Model/Cell_Level_6S/Cell_Level_6S_Baseline.pdsprj) | Enam sel identik | PASS | 8/8 | PASS (20 dari 20) | PASS |
| 07 | [CC_Discharge_Linear](03_Discharge_Scenarios/Constant_Current/CC_Discharge_Linear.pdsprj) | 8,8/13,2/17,6 A, OCV linear | PASS | 10/10 | PASS (30 dari 30) | PASS |
| 07 | [CC_Discharge_LUT](03_Discharge_Scenarios/Constant_Current/CC_Discharge_LUT.pdsprj) | 8,8/13,2/17,6 A, OCV tabel | PASS | 10/10 | PASS (30 dari 30) | PASS |
| 08 | [Wirewound_2](03_Discharge_Scenarios/Wirewound_2/Wirewound_2.pdsprj) | 2 resistor 3,3 Ω paralel | PASS | 10/10 | PASS (17 dari 17) | PASS |
| 08 | [Wirewound_4](03_Discharge_Scenarios/Wirewound_4/Wirewound_4.pdsprj) | 4 resistor 3,3 Ω paralel | PASS | 10/10 | PASS (16 dari 16) | PASS |
| 08 | [Wirewound_6](03_Discharge_Scenarios/Wirewound_6/Wirewound_6.pdsprj) | 6 resistor 3,3 Ω paralel | PASS | 10/10 | PASS (16 dari 16) | PASS |
| 08 | [Load_Switching](03_Discharge_Scenarios/Load_Switching/Load_Switching.pdsprj) | 0 → 2 → 4 → 6 → 0 resistor | PASS | 10/10 | PASS (17 dari 17) | PASS |
| 08 | [Wirewound_Comparison](03_Discharge_Scenarios/Wirewound_Comparison/Wirewound_Comparison.pdsprj) | Perbandingan 2/4/6 resistor | PASS | 12/12 | PASS (33 dari 33) | PASS |
| 09 | [INA226_Measurement_Model](04_Monitoring_INA226/INA226_Measurement_Model.pdsprj) | Kanal pengukuran INA226 fungsional | PASS | 10/10 | PASS (20 dari 20) | PASS |
| 10 | [BMS_Undervoltage](05_BMS_Protection/BMS_Undervoltage.pdsprj) | UVP | PASS | 10/10 | PASS (43 dari 43) | PASS |
| 10 | [BMS_Overvoltage](05_BMS_Protection/BMS_Overvoltage.pdsprj) | OVP, galat virtual | PASS | 10/10 | PASS (34 dari 34) | PASS |
| 11 | [Integrated_BTMS_Theoretical](06_Integrated_System/Integrated_BTMS_Theoretical.pdsprj) | Sistem lengkap, parameter teoretis | PASS | 15/15 | PASS (40 dari 40) | PASS |
| 11 | [Integrated_BTMS_Identified_M4](06_Integrated_System/Integrated_BTMS_Identified_M4.pdsprj) | Sistem lengkap, parameter dari sesi M4 | PASS | 15/15 | PASS (58 dari 58) | PASS |
| 11 | [BTMS_Comm_UVP](06_Integrated_System/Communication/BTMS_Comm_UVP.pdsprj) | Firmware Mega dengan emulator INA226, JK BMS, dan MCP2515; UVP | PASS | Ko-simulasi 28 s | PASS (15 dari 15) | PASS |
| 11 | [BTMS_Comm_Overrange](06_Integrated_System/Communication/BTMS_Comm_Overrange.pdsprj) | Ko-simulasi yang sama dengan enam resistor; arus di luar rentang | PASS | Ko-simulasi 21 s | PASS (16 dari 16) | PASS |
| 12 | [Replay_M4_Identifikasi](07_Data_Validation/Simulation/Replay_M4_Identifikasi.pdsprj) | Model terhadap data M4 (identifikasi) | PASS | 12/12 | PASS (7 dari 7) | PASS |
| 12 | [Replay_M3_Validasi](07_Data_Validation/Simulation/Replay_M3_Validasi.pdsprj) | Model terhadap data M3 (validasi) | PASS | 12/12 | PASS (7 dari 7) | PASS |
| 12 | [Replay_S06_Wirewound](07_Data_Validation/Simulation/Replay_S06_Wirewound.pdsprj) | Model terhadap data S06, dua resistor | PASS | 12/12 | PASS (7 dari 7) | PASS |


## Yang belum atau tidak dapat diuji

| Hal | Status | Keterangan |
|---|---|---|
| Proteus 8.15 | NOT TESTED | Tidak terpasang di komputer ini |
| Setelan asli JK BMS (UVP, OVP, waktu tunda) | NOT TESTED | Diperkirakan dari rekaman, tidak dibaca dari BMS |
| Ambang OCP JK BMS | NOT TESTED | Tidak ada data; nilai pada model hanya peragaan |
| Empat dan enam resistor pada alat | NOT TESTED | Rekaman yang ada paling banyak memakai tiga resistor (14 A) |
| Kurva OCV–SOC setelah istirahat | NOT TESTED | Model memakai tabel ilustratif dan OCV semu dari satu sesi |
| Firmware Mega revisi 5 dan ESP32 revisi 8 | NOT TESTED | Ko-simulasi menjalankan Mega revisi 4 |
| Model SPICE eksternal (SUBCKT) | NOT TESTED | Tidak diperlukan; semua proyek memakai model bawaan |
| INA226, JK BMS, dan MCP2515 sebagai komponen Proteus | BLOCKED | Tidak ada di library; diganti model fungsi dan emulator |
| ESP32-S3, Nextion, Wi-Fi, dan MQTT | BLOCKED | Tidak ada di library; keluarannya diwakili Virtual Terminal |
| Lapisan fisik RS485 dan CAN | BLOCKED | Model MAX487 tidak dapat dimuat di Proteus ini; di ko-simulasi jalurnya disambung langsung |
