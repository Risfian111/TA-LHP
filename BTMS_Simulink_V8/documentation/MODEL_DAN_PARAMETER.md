# Model dan parameter

## Persamaan

Untuk sel ke-j, dengan arus discharge I bernilai positif:

| Besaran | Persamaan |
|---|---|
| Muatan | q = q0 + ∫ I dt / 3600 (Ah) |
| Tegangan sel | Vj = OCVj(q · 22/Qj) + ΔVj − I · Rj |
| Tegangan pack | Vpack = V1 + V2 + … + V6 |
| Beban n resistor | Rbeban = 3,3 Ω / n |
| Arus | I = ΣOCV / (Rbeban + ΣRj + Rjalur) |
| Tegangan beban | Vbeban = Vpack − I · Rjalur |
| Daya tiap resistor | P = Vbeban · I / n |
| SOC estimasi | SOC = SOC0 − q / Qj |

Persamaan arus adalah bentuk tertutup hukum Kirchhoff, sehingga model tidak memuat algebraic loop. Simulasi memakai langkah tetap 0,1 s (`ode3`).

Model 1-RC tidak dipakai. R1 dan C1 memerlukan uji pulsa dengan waktu istirahat, dan data itu belum ada.

## Set parameter

| Set | OCV | Jumlah hambatan sel | Hambatan jalur | Status |
|---|---|---:|---:|---|
| TEORI | Ilustratif dari V3 | 24 mΩ | 0,75 mΩ | Asumsi |
| M4 | OCV semu sesi M4 | 146,9 mΩ | 16,4 mΩ | Identifikasi, 1 November 2026 |
| S06 | OCV semu sesi M4 | 43,7 mΩ | 41,7 mΩ | Identifikasi, 25 Desember 2026 |

- **Hambatan** set M4 dan S06 memuat sambungan antarsel dan jalur ukur JK BMS, bukan hanya hambatan di dalam sel.
- **OCV semu** adalah tegangan berbeban 8,80 A ditambah I·R. Nilainya masih memuat polarisasi dan hanya berlaku dari 0 sampai 9,08 Ah. Simulasi berhenti di ujung tabel.
- **Perbedaan antarsel** pada M4 dan S06 berasal dari data, bukan angka acak.

## Instrumentasi

| Bagian | Yang dimodelkan |
|---|---|
| Shunt | 0,75 mΩ |
| INA226 | Pelemahan jalur ukur, offset nol, LSB 2,5 µV dan 1,25 mV, batas 81,92 mV, sampel 1 s |
| JK BMS | Resolusi 1 mV dan 0,075 A, arus tertunda 2 sampel |
| Mega | Payload 0x100, 0x101, 0x103, 0x104, dan 0x105 menurut firmware |
| CAN | Kehilangan frame dari sinyal `CAN_ok` |
| ESP32-S3 | Pembacaan payload, faktor 1,57903, dan timeout 5 s |

Lapisan fisik CAN, RS485, WiFi, MQTT, dan database tidak dimodelkan. Pada rekaman mentah S04–S06, nomor `seq` tidak menunjukkan sampel hilang, sehingga kehilangan frame hanya muncul pada uji sintetis.

## Proteksi

| Fungsi | Aktif | Lepas | Tunda aktif | Tunda lepas | Status nilai |
|---|---:|---:|---:|---:|---|
| UVP sel | 2,60 V | 2,70 V | 4,2 s | 3 s | Diidentifikasi dari rekaman |
| OVP sel | 3,60 V | 3,55 V | 3 s | 1 s | Diidentifikasi dari rekaman |
| OCP | 30 A | 29 A | 5 s | 60 s | Nilai peragaan |
| Imbalance | 50 mV | 40 mV | 3 s | 3 s | Batas sementara dashboard |
| Sensor tidak valid | di luar 1,5–4,3 V atau flag nol | – | langsung | langsung | Rancangan V8 |
| Communication timeout | 5 s tanpa data | data diterima | – | – | Firmware ESP32-S3 |

**Semua setelan JK BMS belum terverifikasi.** Indikasi pada model tidak memutus beban. Imbalance di bawah beban didominasi drop I·R, sehingga indikasinya hampir selalu aktif saat discharge.
