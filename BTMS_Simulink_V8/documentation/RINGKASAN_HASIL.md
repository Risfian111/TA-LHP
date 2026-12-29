# Ringkasan hasil dan keterbatasan V8

Semua angka berasal dari `START_V8` pada MATLAB R2025b. Tabel lengkap ada di `results` dan `validation`.

## Temuan utama

1. **V8 mendekati tegangan pack terukur dengan RMSE 76–289 mV.** Pada CELL2, V6 lebih dekat daripada V8 (102 mV berbanding 282 mV).
2. **Skenario enam resistor melampaui batas pengukuran.** Arus awal pada parameter teori adalah 36,0 A, di atas batas 32,767 A payload CAN 0x103.
3. **Daya resistor mendekati atau melampaui 100 W** pada sebagian skenario. Rating 100 W masih asumsi dan perlu dicocokkan dengan label komponen.
4. **Hambatan paling menentukan kapan UVP muncul.** Dengan hambatan sesi M4, empat resistor mencapai UVP dalam 288 s. Dengan hambatan sesi S06, UVP tidak tercapai sampai ujung data 9,08 Ah.

## Skenario pembebanan

Nilai ini hasil simulasi. Skenario 4 dan 6 resistor belum pernah diuji fisik.

| Skenario | Parameter | Arus awal | Waktu indikasi UVP | Kapasitas | Daya tiap resistor |
|---|---|---:|---:|---:|---:|
| S01, 1,65 Ω | TEORI | 12,36 A | 6702 s | 21,71 Ah | 126 W |
| S02, 0,825 Ω | TEORI | 24,36 A | 3387 s | 21,64 Ah | 122 W |
| S03, 0,55 Ω | TEORI | 36,02 A | 2282 s | 21,57 Ah | 119 W |
| S01 | M4 | 11,08 A | 3025 s | 9,02 Ah | 101 W |
| S02 | M4 | 20,33 A | 288 s | 1,60 Ah | 85 W |
| S03 | M4 | 28,16 A | 5 s | 0,04 Ah | 73 W |
| S01 | S06 | 11,58 A | tidak tercapai | 9,08 Ah | 111 W |
| S02 | S06 | 22,07 A | tidak tercapai | 9,08 Ah | 100 W |
| S03 | S06 | 31,62 A | tidak tercapai | 9,08 Ah | 92 W |

- Baris S06 berhenti di ujung tabel OCV, bukan karena baterai habis.
- Arus S02 dan S03 pada set M4 dan S06 adalah ekstrapolasi dari data arus lebih rendah.
- Garis grafik setelah tanda UVP menunjukkan kelanjutan model tanpa pemutusan beban.
- Batas 20 A pada dashboard terlampaui di semua skenario S02 dan S03.

**Angka ini bukan izin uji fisik.** Periksa dahulu rating resistor, sekring, kabel, dan setelan arus JK BMS.

## Validasi terhadap rekaman

RMSE tegangan pack dalam mV. Persistence berarti menganggap tegangan awal tetap sepanjang sesi.

| Sesi | V8 | Persistence | V6 | R² V8 | Sel terlemah cocok |
|---|---:|---:|---:|---:|---:|
| CELL2 | 282 | 444 | 102 | −2,95 | 4% |
| CELL3 | 114 | 530 | 2 | 0,73 | 88% |
| CELL4 | 76 | 357 | 100 | 0,80 | 91% |
| S04 | 206 | 1785 | 1623 | 0,84 | 97% |
| S05 | 289 | 1965 | 1546 | −1,35 | 87% |
| S06 | 93 | 1224 | 945 | 0,44 | 2% |

Cara membaca tabel:

- **CELL3:** V6 dibuat dari data sesi ini, sehingga 2 mV adalah hasil fitting.
- **CELL2:** prediksi V8 lebih lemah daripada V6 dan sel terlemahnya salah. Hasil ini peka terhadap kondisi awal. Semua varian dilaporkan di `validation/varian_kondisi_awal.csv`.
- **CELL4:** faktor arusnya dipinjam dari sesi M4 dan belum diverifikasi.
- **S05:** hanya 76,5% data berada dalam domain model. Sesi aslinya mencapai 11,8 Ah.
- **S06:** hambatannya berasal dari sesi yang sama, sehingga ini validasi sebagian. Dengan set M4, RMSE menjadi 960 mV.
- **S04–S06:** persistence dan V6 tidak mengikuti perubahan arus, sehingga selisihnya terlihat besar. Prediksi satu langkah dari data terukur menghasilkan 2–14 mV, tetapi memerlukan pengukuran terus-menerus.

R² negatif berarti model lebih buruk daripada garis rata-rata data. Model V8 layak dipakai untuk membandingkan skenario, bukan untuk memprediksi tegangan sel secara presisi pada setiap sesi.

## Proteksi

- Sepuluh uji sintetis UVP, OVP, OCP, imbalance, sensor, dan timeout berjalan sesuai rancangan.
- Pada CELL3, indikasi UVP model muncul 0,12 s sebelum alarm JK BMS. Ambangnya berasal dari sesi yang sama, sehingga ini bukan bukti independen.
- Pada CELL2, data JK BMS yang hilang pada 2234,4 s terdeteksi sebagai sensor tidak valid.
- UVP palsu tidak muncul pada sesi lain.

## Sensitivitas

Kasus dasar: S01 dengan parameter M4, mencapai UVP pada 3025 s dan 9,02 Ah.

| Perubahan | Pengaruh pada waktu UVP |
|---|---:|
| Beban −5% | −4,8% |
| Beban menjadi 3,73 Ω tiap resistor | +12,4% |
| Kapasitas ±8,7% | sebanding, ±8,7% |
| Kapasitas satu sel, Sel 4, −8,7% | −8,9% |
| Galat ukur tegangan ±5 mV | paling besar 0,1% |
| Waktu sampling 0,5–5 s | paling besar 0,03% |

Kesalahan faktor INA226 berpengaruh langsung pada kapasitas terhitung. Bila rasio asli 1,255 tetapi firmware memakai 1,57903, muatan terbaca 25,8% terlalu besar.

## Keterbatasan

1. **Arus acuan belum pasti.** Rasio INA226 berbeda antarsesi: sekitar 1,26–1,28 pada load tester dan 1,57–1,58 pada wirewound. Penyebabnya belum diketahui.
2. **OCV yang dipakai adalah OCV semu** dan hanya mencakup 0–9,08 Ah. Simulasi tidak dapat menilai kapasitas di luar rentang itu.
3. **Kapasitas 22 Ah belum dibuktikan.** Register parameter proyek menyebut sel EVE LF22K, 22 Ah. Repo BTMS mencatat nameplate 30 Ah dengan kapasitas efektif 22 Ah, dan header rekaman S05 juga menulis 30 Ah. Muatan terbesar dalam rekaman adalah 11,8 Ah. SOC dan C-rate pada V8 memakai 22 Ah, sehingga keduanya ikut berubah bila angka ini berbeda.
4. **Setelan JK BMS belum diverifikasi.** Ambang OCP 30 A hanya nilai peragaan.
5. **Model tidak memuat dinamika RC, suhu, loop heat pipe, SoH, dan pemutusan MOSFET.**
6. **Hambatan identifikasi memuat sambungan** sehingga tidak boleh disebut hambatan dalam sel murni.

## Data yang masih diperlukan

| Data | Kegunaan |
|---|---|
| Arus dari clamp meter atau multimeter acuan bersamaan dengan INA226 | Memastikan faktor arus |
| Tangkapan layar setelan proteksi JK BMS | Memastikan UVP, OVP, dan OCP |
| Label dan pengukuran tiap resistor | Memastikan rating dan nilai 3,3 Ω |
| Label baterai dan uji kapasitas penuh pada arus rendah | Memastikan 22 Ah atau 30 Ah |
| Uji discharge lambat atau pulsa dengan istirahat | OCV sebenarnya dan parameter R1, C1 |
| Pencatatan identitas tiap sesi | Memisahkan variasi beban dan variasi sesi |
