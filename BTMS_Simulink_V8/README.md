# BTMS Simulink V8

Simulasi monitoring dan proteksi arus–tegangan baterai LiFePO₄ 6S 22 Ah pada operasi discharge. V8 menggabungkan simulasi beban wirewound, pembandingan dengan rekaman pengujian, rantai instrumentasi, dan logika proteksi dalam satu proyek.

Loop heat pipe, suhu, SoH, dan MOSFET JK BMS tidak dimodelkan.

## Menjalankan

Kebutuhan: MATLAB dan Simulink R2025b. Toolbox lain, Python, dan compiler C tidak diperlukan.

1. Buka folder `BTMS_Simulink_V8` sebagai Current Folder.
2. Jalankan `START_V8`. Waktunya sekitar 5 menit.
3. Baca `results/STATUS_PENGUJIAN.md`.

| Perintah | Kegunaan |
|---|---|
| `START_V8` | Semua tahap |
| `START_V8(Bangun=true)` | Membangun ulang SLX lebih dahulu |
| `START_V8(Sensitivitas=false)` | Tanpa sensitivitas dan grafik |
| `OPEN_V8` | Membuka model utama |
| `OPEN_V8('RC')` | Membuka model RC seri |
| `runtests('tests/test_V8.m')` | Menjalankan unit test |

Untuk memakai fungsi satu per satu, tambahkan folder `config` dan `scripts` ke path:

```matlab
addpath config scripts
C = CONFIG_V8();
R = SIM_V8(C,'M4',struct('n_res',2));               % satu simulasi
D = IMPORT_EXPERIMENT("datasets/raw/CELL4(2).csv"); % satu berkas data
```

## Isi folder

| Folder | Isi |
|---|---|
| `config` | `CONFIG_V8.m`, tabel OCV, dan hambatan hasil identifikasi |
| `models` | `BTMS_V8_Main.slx` dan `BTMS_V8_RC_Series.slx` |
| `scripts` | Pembangun model, skenario, validasi, sensitivitas, impor, grafik, dan ekspor |
| `datasets/raw` | Rekaman asli, tidak diubah |
| `datasets/processed` | Data seragam, mutu data, dan baris yang ditolak |
| `validation` | Metrik, residual, uji proteksi, dan uji payload CAN |
| `results` | Hasil skenario, rating, sensitivitas, register parameter, dan status |
| `figures` | Grafik 300 DPI |
| `documentation` | Audit V1–V7, model dan parameter, serta ringkasan hasil |
| `tests` | Unit test |

## Mengubah parameter

Ubah `config/CONFIG_V8.m`, lalu jalankan `START_V8(Bangun=true)`. Setiap parameter punya status sumber di `results/register_parameter.csv`.

Setelan JK BMS **belum diverifikasi**. Setelah membacanya dari aplikasi JK BMS, isi `C.prot` dan ubah `C.prot.verified`.

## Menambah rekaman

1. Salin berkas ke `datasets/raw`.
2. Tambahkan satu baris pada fungsi `sessions` di `CONFIG_V8.m`: nama berkas, sumber arus acuan, dan set parameter.
3. Jalankan `START_V8`.

Impor berhenti dengan pesan jelas bila kolom atau satuan waktu tidak dapat dipastikan.

## Dokumentasi

- [Audit V1–V7](documentation/AUDIT_V1_V7.md)
- [Model dan parameter](documentation/MODEL_DAN_PARAMETER.md)
- [Ringkasan hasil dan keterbatasan](documentation/RINGKASAN_HASIL.md)
- [Riwayat perubahan](CHANGELOG.md)
