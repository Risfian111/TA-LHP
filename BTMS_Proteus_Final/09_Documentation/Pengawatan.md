# Pengawatan

Dokumen ini menjelaskan sambungan pada proyek Proteus dan padanannya pada alat. Daftar lengkap 616 jaringan hasil kompilasi Proteus ada di [Daftar_Sambungan.csv](Daftar_Sambungan.csv), dan fungsi setiap komponen ada di [COMPONENT_LIST.csv](../COMPONENT_LIST.csv).

## 1. Rangkaian RC

| Rangkaian | Sambungan |
|---|---|
| Pengisian | V1(+) → R1 → C1 → GND; V1(−) → GND |
| Pengisian dan pengosongan | Generator PWLIN → R2 → C2 → GND |
| Beban ekuivalen | Kapasitor 1 mF bermuatan awal → 1,65 Ω, 0,825 Ω, atau 0,55 Ω → GND |

Probe tegangan berada di C1(1), C2(1), dan R2(1). Probe arus berada di R1(2) dan R2(2).

## 2. Jalur daya

```
Model baterai (+) → R_PACK → FU → R_SHUNT → SW1..SW6 → R_LOAD_1..6 (3,3 Ω) → (−)
```

- Shunt berada di **sisi positif**, sama dengan alat. Jaringan sebelum shunt bernama SP dan sesudah shunt bernama SN.
- Tegangan shunt adalah V(SP) − V(SN), positif saat discharge.
- Setiap cabang resistor mempunyai sakelar sendiri. Pada Wirewound_2, SW1 dan SW2 tertutup, sedangkan SW3 sampai SW6 terbuka.
- Pada proyek dengan JK BMS, ujung bawah beban tidak langsung ke negatif baterai. Arus kembali lewat P− → Q_CHG → Q_DSG → R_JK → B− (GND).
- Pada Static_Rint, kanal A, B, dan C memakai urutan OCV → R_PACK → beban → shunt → GND untuk perhitungan dasar. Kanal D menunjukkan shunt di sisi positif; tegangannya sama, 6,6 mV pada 8,8 A.

## 3. Alat hitung di dalam simulasi

Bagian ini tidak ada pada alat. Fungsinya menghitung SOC dan energi di dalam ProSPICE.

| Bagian | Sambungan | Arti |
|---|---|---|
| Integrator muatan | G_INT membaca SP–SN, arusnya mengisi C_INT 0,0792 F pada jaringan X | 1 V pada X = 22 Ah terpakai; SOC = 100(1 − X) |
| OCV | E_OCV membaca X | Tegangan baterai turun menurut tabel atau garis lurus |
| Integrator energi | G_E membaca SP–SN dan SN, arusnya mengisi C_E 3,6 mF | 1 V = 100 Wh |

G_INT dipasang terbalik (keluaran + ke GND) supaya X **naik** saat discharge dan turun saat arus berbalik.

## 4. Model enam sel

Setiap sel terdiri dari E_CELL (OCV), R_INT (hambatan), dan C_INT (muatan). Sel disusun seri: B− → sel 1 → C1 → sel 2 → C2 → … → sel 6 → C6. Tegangan sel 2 adalah V(C2) − V(C1), dan seterusnya. JK BMS pada alat membaca titik yang sama lewat kabel sel.

## 5. INA226

| Alat | Proyek Proteus |
|---|---|
| IN+ ke shunt sisi baterai, IN− ke shunt sisi beban | E_VSH membaca SP − SN |
| VBUS ke sisi beban, GND ke P− | E_ADCB membaca SN − P− |
| Konversi 2,5 µV dan 1,25 mV | E_ADCS dan E_ADCB membulatkan dengan langkah yang sama |
| I = V_shunt/0,75 mΩ | E_IINA |

Pin analog Arduino tidak dipakai untuk membaca shunt sisi positif. Sesi November mencatat arus discharge positif, sesi Desember negatif, jadi arah IN+ dan IN− pada alat perlu diperiksa.

## 6. JK BMS

| Fungsi | Komponen |
|---|---|
| Tegangan tiap sel, terendah, tertinggi, selisih | E_VC, E_MIN, E_MAX, E_DELTA |
| Pembanding ambang | K_UV, K_OV, K_OC, K_CO |
| Waktu tunda | G_xx mengisi atau mengosongkan C_xx |
| Penyimpan status | S_xx dengan histeresis |
| Jalur discharge dan charge | Q_DSG dan Q_CHG di sisi negatif, dengan dioda D_DSG dan D_CHG |

UVP dan OCP discharge membuka Q_DSG. OVP dan OCP pengisian membuka Q_CHG. Peringatan selisih sel tidak membuka jalur. Tidak ada sambungan dari Arduino ke bagian ini.

## 7. Komunikasi

Pada proyek BTMS_Comm, U1 menjalankan HEX firmware Mega REV4 tanpa perubahan. Perangkat lain adalah emulator.

| Jalur | Pin Arduino Mega | Pin ATMEGA2560 | Pasangan di Proteus | Pasangan pada alat |
|---|---|---|---|---|
| I²C SDA, SCL | D20, D21 | PD1, PD0 | U2 (ATMEGA328P), alamat 0x40 | Modul INA226 |
| Serial1 RX, TX, 115.200 baud | D19, D18 | PD2, PD3 | U3 (ATMEGA328P), Modbus alamat 0x01 | JK BMS lewat adaptor RS485 |
| SPI MISO, MOSI, SCK, CS | D51, D49, D47, D53 | PB2, PL0, PL2, PB0 | U4 (ATMEGA644P) | MCP2515 |
| INT MCP2515 | D45 | PL4 | Pull-up 10 kΩ | Tersambung, tidak dipakai firmware |
| USB, 9.600 baud | D1 | PE1 | VT_USB | Laptop |
| NTC 1 sampai 6 | A0 sampai A5 | PF0 sampai PF5 | Ditahan 0 V | Enam NTC |

Keluaran U4 ke VT_RX mewakili data yang dikirim ESP32-S3, dan keluaran ke VT_HMI mewakili perintah teks Nextion.

Perbedaan dengan alat:

- Adaptor RS485 pada alat mengatur arah sendiri, sehingga firmware tidak memakai pin arah. Di Proteus UART disambung langsung. Beda tegangan A–B, terminasi, dan gangguan jalur tidak disimulasikan.
- U4 menggabungkan MCP2515, bus CAN, dan penerima. Lapisan fisik CAN tidak disimulasikan.
- Suhu, Wi-Fi, MQTT, dan basis data tidak disimulasikan.
- Tegangan dan arus yang dikirim emulator diambil dari hasil simulasi [Integrated_BTMS_Identified_M4](../06_Integrated_System/Integrated_BTMS_Identified_M4.pdsprj) atau [INA226_Measurement_Model](../04_Monitoring_INA226/INA226_Measurement_Model.pdsprj), bukan nilai bebas.
