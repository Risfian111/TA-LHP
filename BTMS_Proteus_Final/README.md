# Simulasi BTMS 6S di Proteus

Mulai dari [sistem terintegrasi M4](06_Integrated_System/Integrated_BTMS_Identified_M4.pdsprj) untuk melihat tegangan tiap sel, arus beban, dan respons proteksi tegangan rendah (UVP). Untuk pembanding, buka [model teoretis](06_Integrated_System/Integrated_BTMS_Theoretical.pdsprj). Kedua proyek tersimpan dalam format Proteus 8.10.

[Hasil sistem terintegrasi](08_Outputs/Calculation_Tables/hasil_sistem_terintegrasi.csv) · [Pemeriksaan sistem](08_Outputs/Calculation_Tables/pemeriksaan_sistem_terintegrasi.csv) · [Data grafik M4](08_Outputs/CSV/Integrated_BTMS_Identified_M4/)

![Tegangan sel, arus, dan status proteksi saat UVP pada simulasi M4](08_Outputs/Graphs/Sistem_Terintegrasi_Teridentifikasi_M4.png)

## Isi paket

| Folder | Proyek | Cakupan |
| --- | ---: | --- |
| [01_RC_Dynamics](01_RC_Dynamics/) | 3 | Pengisian, pengosongan, dan beban ekuivalen RC |
| [02_Battery_Rint_Model](02_Battery_Rint_Model/) | 5 | Hambatan internal, integrator SOC, OCV linear dan tabel, serta model dasar 6 sel |
| [03_Discharge_Scenarios](03_Discharge_Scenarios/) | 7 | Arus konstan, peralihan beban, dan perbandingan resistor wirewound |
| [04_Monitoring_INA226](04_Monitoring_INA226/) | 1 | Model pengukuran INA226 |
| [05_BMS_Protection](05_BMS_Protection/) | 2 | Proteksi tegangan rendah dan tegangan berlebih |
| [06_Integrated_System](06_Integrated_System/) | 2 | Sistem teoretis dan sistem dengan parameter dari sesi M4 |
| [07_Data_Validation/Simulation](07_Data_Validation/Simulation/) | 3 | Pemutaran ulang sesi M4, M3, dan S06 |
| **Total** | **23** | |

## Menelusuri hasil

- Cari nama proyek di [CSV](08_Outputs/CSV/) untuk melihat data per grafik dan catatan simulasi `run.json`. Kolom pertama CSV berisi waktu dalam detik.
- [Gambar skema dan hasil ERC](08_Outputs/Screenshots/), [grafik ringkasan](08_Outputs/Graphs/), [tabel perhitungan](08_Outputs/Calculation_Tables/), serta [validasi RC](01_RC_Dynamics/Validation/) tersedia terpisah.
- Lihat [parameter hasil identifikasi](07_Data_Validation/Parameter_Identification/) dan [perbandingan dengan pengukuran](07_Data_Validation/Comparison/). M4 digunakan untuk identifikasi parameter, M3 untuk validasi model sel, dan S06 untuk validasi beban wirewound.

## Batas interpretasi

Catatan simulasi tersimpan menunjukkan `native_pass` dan `erc` bernilai `true` untuk 23 proyek. Semua 209 ekspor grafik mencapai waktu akhir dengan jumlah sampel sesuai catatan. Pada 53 grafik, log Proteus berlabel `SHORT` karena cuplikan log tidak memuat baris `COMPLETE`. Data akhirnya tetap tercatat di CSV.

Selisih terhadap pengukuran perlu dinilai terpisah. Pada M3, [kapasitas hingga UVP](07_Data_Validation/Comparison/kapasitas_sampai_uvp.csv) terukur 8,284 Ah dan model menghasilkan 9,068 Ah (+9,465%). [Parameter proteksi](08_Outputs/Calculation_Tables/parameter_proteksi_bms.csv) berasal dari pengamatan dan estimasi. Nilai tersebut belum dikonfirmasi langsung dari pengaturan BMS.

Paket ini mengecualikan dua skenario demonstrasi (ketidakseimbangan sel dan arus berlebih) serta pemutaran ulang proteksi BMS dengan tiga kejadian pelepasan proteksi berstatus parsial. Tabel gabungan hanya memuat baris untuk skenario yang disertakan. Log eksperimen mentah dan berkas cadangan tidak disertakan.
