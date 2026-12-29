# Batasan dan uji lanjutan

## Batasan model

| Bagian | Batasan |
|---|---|
| Baterai | Model Rint hanya memuat tegangan jatuh ohmik. Pemulihan tegangan perlahan setelah beban dilepas tidak ada di model |
| Tabel OCV–SOC teoretis | Diambil dari asumsi di proyek MATLAB. Label pada lembar: ILLUSTRATIVE OCV–SOC MODEL / NOT EXPERIMENTALLY VALIDATED |
| OCV semu dari sesi M4 | Memuat polarisasi pada 8,80 A dan hanya berlaku dari 0 sampai 9,08 Ah. Tidak dipakai untuk menebak perilaku setelah titik itu |
| Hambatan kanal sel | Memuat sambungan antarsel dan jalur ukur, bukan hanya hambatan di dalam sel. Nilainya berubah antarsesi |
| JK BMS | Representasi fungsi, bukan rangkaian di dalamnya. Ambang UVP dan OVP diperkirakan dari rekaman; OCP adalah nilai contoh |
| INA226 | Pembulatan dan batas ukur dimodelkan. Offset, galat gain, derau, dan rata-rata ADC tidak dimodelkan |
| Sekering dan sakelar | Dianggap hampir tanpa hambatan karena nilainya belum diukur |
| Komunikasi | Lapisan fisik RS485 dan CAN, suhu, Wi-Fi, MQTT, dan basis data tidak disimulasikan |
| Suhu dan loop heat pipe | Tidak dimodelkan. Hasil di sini tidak dapat dipakai untuk menilai kinerja pendingin |

## Yang tidak boleh disimpulkan dari simulasi

- **Simulasi 4 dan 6 resistor bukan bukti bahwa alat aman.** Rekaman yang ada paling banyak memakai 3 resistor (14 A).
- **Beban 2, 4, dan 6 resistor tidak sama dengan 0,4C, 0,6C, dan 0,8C.** Pada 19,2 V arus idealnya 0,53C, 1,06C, dan 1,59C. Pada data, berkas berlabel 0,4C, 0,6C, dan 0,8C mempunyai arus terukur 0,46C, 0,64C, dan 0,63C.
- **Kecocokan pada sesi M4 bukan validasi**, karena parameternya diambil dari sesi itu. Validasi penuh hanya pada M3. S06 adalah validasi sebagian: hambatannya dibaca dari pelepasan beban di akhir sesi itu sendiri.
- **Muatan 22 Ah tidak tercapai pada susunan uji.** Pada 8,80 A, UVP aktif setelah 9,08 Ah (M4) dan 8,28 Ah (M3).

## Pemeriksaan rating sebelum uji 4 dan 6 resistor

Arus dihitung pada 19,2 V. Pada awal discharge arus di model 5 sampai 8% lebih besar.

| Komponen | Beban pada 2 / 4 / 6 resistor | Rating yang diketahui | Status |
|---|---|---|---|
| Resistor 3,3 Ω | 111,7 W per resistor, sama untuk semua variasi; 130 W pada awal simulasi; 145 W pada 21,9 V (3,65 V per sel) | 100 W menurut dokumen sistem; laporan menulisnya bersyarat | **Melebihi 100 W.** Pastikan dari label dan lembar data |
| Sakelar cabang | 5,8 A per sakelar | Belum diketahui | Periksa rating DC, bukan AC |
| Sekering | 11,6 / 23,3 / 34,9 A | Belum diketahui | Periksa |
| JK BMS | 11,6 / 23,3 / 34,9 A | 100 A menurut laporan | Baca setelan OCP dan waktu tundanya |
| Shunt | 8,7 / 17,5 / 26,2 mV; 0,1 / 0,4 / 0,9 W | 100 A/75 mV | Cukup menurut label |
| INA226 | 26,2 mV pada 6 resistor | 81,92 mV | Cukup |
| Pesan CAN 0x103 | 34,9 A pada 6 resistor | 32,767 A | **Tidak cukup.** Firmware mengirim nol; pakai 0x104 atau 0x105. Mega revisi 5 menambahkan 0x108, tetapi belum dikonfirmasi terpasang |
| Batas pemantauan dashboard | 23,3 dan 34,9 A | 20 A | Alarm akan aktif pada 4 dan 6 resistor |
| Kabel dan sambungan | Rugi 46 W pada 23,3 A dan 104 W pada 34,9 A dengan hambatan total 25 Desember (85 mΩ) | Belum diketahui | **Perbaiki sambungan dulu**, lalu ukur ulang |
| Load tester EBD-A20H | 8,8 A setara 172 W; 13,2 A setara 257 W; 17,6 A setara 343 W pada 19,5 V | [30 V, 20 A, 200 W](https://files.seeedstudio.com/Bazaar/product_pdf/106990329.pdf) | Hanya 8,8 A yang dapat diuji |

Pada 6 resistor, beban menghasilkan panas sekitar 670 W. Pendinginan resistor dan jaraknya dari baterai perlu diperiksa tersendiri.

## Uji yang masih diperlukan

Diurutkan dari yang paling mudah dan paling besar pengaruhnya.

| No. | Yang diuji | Cara | Mengganti nilai |
|---|---|---|---|
| 1 | Resistor R100 pada modul INA226 | Lepas kabel ukur, lalu ukur hambatan antara IN+ dan IN−. Sekitar 0,1 Ω berarti masih terpasang | Bila sudah dilepas, INA_CAL_MODE harus 0 |
| 2 | Arah IN+ dan IN− | Beri beban satu resistor beberapa detik; arus harus positif | Tanda arus Desember |
| 3 | Setelan JK BMS | Baca dari aplikasi: UVP, OVP, OCP, ambang pemulihan, dan semua waktu tunda | Tabel parameter proteksi |
| 4 | Hambatan sambungan | Pada arus tetap 8,8 A, ukur tegangan jatuh tiap penghubung sel, sekering, sakelar, dan kabel. R = V/I | R_JALUR, R_FU, hambatan kanal |
| 5 | Hambatan internal sel | Ukur tegangan di terminal sel sesaat sebelum dan sesudah beban dilepas | 4 mΩ per sel (asumsi) |
| 6 | Kalibrasi arus INA226 | Bandingkan dengan alat acuan pada paling sedikit tiga arus, setelah nomor 1 dan 2 selesai | Faktor koreksi |
| 7 | Hambatan resistor beban | Ukur tiap cabang saat dingin dan saat panas | 3,3 Ω; nilai efektif terukur 3,68 dan 3,73 Ω |
| 8 | Kapasitas | Isi penuh dengan prosedur yang sama, kosongkan pada 8,8 A sampai UVP, ulangi tiga kali | 22 Ah, 9,08 Ah, 8,28 Ah |
| 9 | Kurva OCV–SOC | Kosongkan bertahap 5 sampai 10%, istirahatkan paling sedikit satu jam, lalu catat tegangan setiap sel | Tabel OCV ilustratif dan OCV semu |
| 10 | Beban 2 resistor sampai UVP | Buka sakelar beban setelah UVP | Validasi model beban |
| 11 | Beban 4 lalu 6 resistor | Hanya setelah pemeriksaan rating selesai | Validasi arus besar |
| 12 | Proyek ini di Proteus 8.15 | Buka satu proyek, jalankan grafiknya, bandingkan dengan CSV | Status NOT TESTED |

Uji OCP dan OVP tidak disarankan dilakukan langsung pada alat. Pakai simulasi untuk memperagakan logikanya, dan cukup baca setelannya dari JK BMS.

## Perilaku yang perlu diperhatikan saat uji

Bila sakelar resistor tetap tertutup setelah UVP, tegangan sel naik lagi begitu arus berhenti. Pada model, jalur discharge lalu tersambung dan terputus berulang sekitar setiap 7 detik. Hal ini belum pernah diamati pada alat karena load tester berhenti sendiri. **Buka sakelar beban segera setelah UVP.**
