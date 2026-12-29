# Catatan perubahan

> Dokumen ini mencatat pekerjaan lokal untuk **28 proyek**. [Daftar proyek di GitHub](SIMULATION_STATUS.md) mencakup 23 proyek dengan 209 grafik serta dua proyek ko-simulasi. Tabel dan gambar yang disertakan mengikuti pilihan ini. Skenario peragaan ketidakseimbangan sel, peragaan arus berlebih, dan pemutaran ulang BMS dengan tiga kejadian parsial hanya dibahas sebagai konteks.

Semua yang tercatat di sini dikerjakan pada 29 Desember 2026. Berkas asli di luar folder ini hanya dibaca.

## Yang dibuat

| Fase | Hasil |
|---|---|
| 00 Audit | Pemeriksaan Proteus, MCP, library, laporan, firmware, dan data ukur ([Audit_PHASE00.md](09_Documentation/Audit_PHASE00.md)) |
| 01 Cadangan | Salinan berkas asli dengan sidik jari SHA-256. Rangkaian RC dipulihkan dari cadangan otomatis Proteus, karena `New Project.pdsprj` ternyata kosong |
| 02 Rangkaian RC | RC_Charging, RC_Charging_Discharging, dan RC_Equivalent_Load_Discharge, dengan nama grafik sesuai permintaan |
| 03 Rint statis | Static_Rint: tegangan jatuh pada 8,8, 13,2, dan 17,6 A |
| 04 Integrator SOC | SOC_Integrator, termasuk uji arus balik |
| 05 OCV–SOC dinamis | Pendekatan linear dan tabel ilustratif |
| 06 Enam sel | Enam sel identik dan varian tidak seimbang untuk peragaan |
| 07 Arus konstan | Tiga arus dalam satu proyek, dengan OCV linear dan OCV tabel |
| 08 Beban resistor | 2, 4, dan 6 resistor, perpindahan beban, dan lembar perbandingan |
| 09 INA226 | Kanal pengukuran dengan pembulatan dan batas ukur |
| 10 JK BMS | UVP, OVP, OCP, dan pembandingan dengan rekaman |
| 11 Sistem terintegrasi | Versi teoretis, versi dengan parameter sesi M4, dan ko-simulasi firmware Mega revisi 4 |
| 12 Data ukur | Data M1 sampai M6 dan S04 sampai S06 dibersihkan tanpa mengganti nilai; model dibandingkan dengan M4, M3, dan S06 |
| 13 Dokumen | Perhitungan, pengawatan, panduan, batasan, daftar komponen, dan daftar parameter |
| 14 Uji akhir | Semua proyek diuji ulang dari folder lain; laporan validasi dan status dibuat dari hasil uji |

## Yang diperbaiki selama pengujian

- **Grafik terpotong tepi lembar.** Baris grafik paling bawah tidak utuh pada Integrated_BTMS_Theoretical, Integrated_BTMS_Identified_M4, dan Wirewound_Comparison. Lembarnya diperbesar, dan pemeriksaan tepi lembar sekarang menjadi bagian dari uji native.
- **Ketelitian Cell_Level_6S_Baseline.** Proyek ini masih memakai RELTOL 1e-5, sedangkan yang lain 1e-6. Proyek dibuat ulang; hasilnya tetap lulus.
- **Judul Replay_S06_Wirewound.** Diubah menjadi "validasi sebagian", karena hambatannya dibaca dari sesi yang sama.
- **Garis peringatan 50 mV** ditambahkan pada grafik selisih tegangan sel.
- **Log simulasi yang tidak lengkap.** Pada 71 dari 233 grafik, jendela log Proteus hanya menampilkan dua baris. Log dibaca ulang dari sesi lain sampai baris penutupnya terlihat untuk semua grafik.
- **Angka terakhir pada dokumen perhitungan.** Tabel P.5, perhitungan 18, dan Tabel P.24 sekarang menjelaskan mengapa hasil bagi angka yang tercetak dapat berbeda pada angka terakhir. Rentang faktor koreksi INA226 disamakan dengan tabelnya.
- **Penyesuaian dengan laporan.** Revisi laporan 29 Desember 2026 muncul setelah audit. Rujukan dan usulan pemakaian di dokumen sudah mengikuti revisi itu.

## Keputusan yang memengaruhi hasil

- Proyek dibuat untuk Proteus 8.10, versi yang terpasang. EDIF dan netlist yang diganti ekstensinya tidak dipakai.
- Hambatan 4 mΩ per sel tetap menjadi asumsi pada model teoretis. Hambatan dari data hanya dipakai pada proyek yang bernama M4, M3, atau S06.
- Resistor R100 pada modul INA226 tidak dimodelkan.
- Proteksi dijalankan oleh model JK BMS. Arduino Mega hanya memantau.
