# Panduan menjalankan simulasi

## Yang diperlukan

- Proteus 8.10 Professional. Semua proyek diuji pada build 29560. Pembukaan di 8.15 belum diuji.
- Lisensi simulasi grafik (Advanced Simulation) untuk semua proyek, dan VSM for AVR untuk dua proyek di `06_Integrated_System/Communication`.
- Tidak perlu library tambahan. Semua komponen berasal dari library bawaan.

Folder boleh dipindah ke mana saja. Khusus proyek komunikasi, folder `firmware` harus tetap berada di sebelah berkas proyeknya.

## Melihat dan menjalankan grafik

1. Buka berkas `.pdsprj` dengan klik ganda. Grafik sudah berisi hasil simulasi terakhir.
2. Untuk memperbesar satu grafik, buka menu **Graph** dan pilih nama grafiknya di bagian bawah menu.
3. Untuk menjalankan ulang, pilih **Graph → Simulate Graph** atau tekan spasi. Satu grafik selesai dalam waktu kurang dari 3 detik, kecuali pada Integrated_BTMS_Identified_M4 yang memerlukan sampai sekitar 1 menit.
4. Log simulasi ada di **Graph → View Simulation Log**.
5. Data grafik diekspor dengan **Graph → Export Graph Data...**.

Simpan proyek dengan nama lain sebelum mencoba nilai baru, supaya hasil yang sudah diuji tetap utuh.

## Mengubah nilai

Klik ganda komponennya, lalu ubah nilainya. **Pakai titik sebagai tanda desimal** di Proteus, misalnya `0.024`.

| Yang ingin diubah | Komponen | Cara menghitung |
|---|---|---|
| Hambatan internal paket | R_PACK | ohm, misalnya `0.024` |
| Hambatan sel | R_INT_1 sampai R_INT_6 | ohm |
| Kapasitas baterai | C_INT | C = 0,0036 × Ah. Untuk 22 Ah hasilnya `0.0792` F |
| Resistor beban | R_LOAD_1 sampai R_LOAD_6 | ohm |
| Jumlah cabang aktif | Generator ON_A, ON_B, dan ON_C pada Load_Switching | Tiap generator mengatur dua sakelar; 1 V = tertutup. Untuk jumlah tetap, pakai proyek Wirewound_2, _4, atau _6 |
| SOC awal | Label `IC=` pada jaringan X | x awal = 1 − SOC; SOC 90% berarti `IC=0.1` |
| Ambang UVP, OVP, OCP | Ekspresi K_UV, K_OV, K_OC, K_CO | Lihat [Pengawatan.md](Pengawatan.md) bagian 6 |

Kapasitas 22 Ah juga dipakai di ekspresi grafik Ah, misalnya `22*P1`. Bila C_INT diubah, ubah juga angka itu lewat klik ganda pada nama trace.

## Letak grafik yang diminta

Data setiap grafik ada di `08_Outputs/CSV/<nama proyek>/`. Daftar lengkap 209 grafik beserta ekspresi, probe, dan asal datanya ada di [INDEKS_GRAFIK.csv](../08_Outputs/CSV/INDEKS_GRAFIK.csv).

| Grafik | Proyek | Nama grafik di Proteus |
|---|---|---|
| Tegangan masukan RC | RC_Charging_Discharging | Input Voltage |
| Tegangan dan arus pengisian RC | RC_Charging | Charging Voltage Response, Charging Current Response |
| Tegangan dan arus pengosongan RC | RC_Charging_Discharging | Capacitor Voltage Response, Capacitor Current Response |
| OCV paket | Wirewound_2, _4, _6 | OCV and Terminal Voltage |
| Tegangan terminal paket | Wirewound_Comparison | Pack Terminal Voltage |
| Tegangan sel 1 sampai 6 | Integrated_BTMS_Theoretical | Cell Voltages |
| Arus discharge | Wirewound_Comparison | Discharge Current |
| SOC | Wirewound_Comparison | State of Charge |
| Kapasitas terpakai dan sisa | CC_Discharge_LUT | Discharged Capacity, Remaining Capacity |
| Tegangan shunt | INA226_Measurement_Model | Shunt Voltage |
| Daya beban | Wirewound_Comparison | Load Power, Power per Resistor |
| Rugi internal | Wirewound_Comparison | Internal Power Loss |
| Energi terakumulasi | CC_Discharge_LUT | Accumulated Energy |
| Sel terendah dan tertinggi | BMS_Undervoltage | Cell Minimum and Maximum |
| Selisih tegangan sel | Integrated_BTMS_Identified_M4 | Cell Voltage Delta |
| Status MOSFET | BMS_Undervoltage | MOSFET State |
| Status proteksi | BMS_Undervoltage | BMS Protection Status |
| Perbandingan arus 8,8/13,2/17,6 A | CC_Discharge_LUT | semua grafik |
| Perbandingan 2/4/6 resistor | Wirewound_Comparison | semua grafik |
| Simulasi terhadap pengukuran | Replay_M3_Validasi, Replay_S06_Wirewound | Cell n Measured vs Model, Load Voltage INA226 vs Model |

Gambar siap pakai untuk laporan ada di `08_Outputs/Graphs` dan `01_RC_Dynamics/Validation`.

## Proyek komunikasi

1. Buka `BTMS_Comm_UVP.pdsprj` atau `BTMS_Comm_Overrange.pdsprj`.
2. Tekan tombol Play di kiri bawah, atau **Debug → Run Simulation**.
3. Tiga jendela terminal terbuka: VT_USB (CSV dari Mega), VT_RX (hasil dekode CAN), dan VT_HMI (perintah teks layar). Bila tertutup, buka lagi dari menu **Debug**.
4. Baris pertama muncul sekitar 3 detik waktu simulasi. Kecepatannya sekitar 5 sampai 6 kali lebih lambat dari waktu nyata.
5. Pada skenario UVP, status berubah menjadi ACTIVE sekitar detik ke-10 waktu simulasi.

Kolom `INA_Candidate_A` menampilkan arus yang dikalikan 1,579, karena firmware memakai INA_CAL_MODE = 1. Kolom `Pack_Arus_A` adalah arus tanpa faktor itu.

## Membuka CSV di Excel

- CSV per grafik dalam subfolder proyek di `08_Outputs/CSV` memakai format asli Proteus dengan pemisah koma dan desimal titik. Buka lewat **Data → From Text/CSV** dan pilih lokal *English (United States)*.
- Tabel lain memakai pemisah titik koma dan desimal koma, sehingga dapat dibuka langsung di Excel berbahasa Indonesia.

## Gangguan yang dikenal pada Proteus 8.10

| Gejala | Penyebab | Yang dilakukan |
|---|---|---|
| Laporan ERC kosong atau berisi karakter acak | Cacat Proteus 8.10. Terjadi pada 4 dari 25 percobaan dengan proyek RC asli | Tutup jendela ERC, jalankan lagi |
| "Fatal Error ... access violation" saat ERC | Cacat yang sama; terjadi sekali selama uji akhir | Simpan proyek sebelum menjalankan ERC, lalu buka lagi |
| Grafik ke-17 dan seterusnya tidak muncul di menu | Menu Graph memuat paling banyak 16 grafik | Pakai paling banyak 16 grafik per proyek |
| Proteus berhenti saat membuka proyek setelah nama grafik diubah | Nama grafik paling panjang 31 karakter | Pendekkan nama grafik |
| "Load partial results?" | Penyelesai berhenti sebelum waktu akhir | Baca log; biasanya karena nilai yang baru diubah |
