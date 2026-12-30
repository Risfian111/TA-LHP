# Panduan proyek termal V2

Urutan tercepat: bagian 1 di komputer kampus, lalu bagian 4. Bagian 2 dan 3 hanya dipakai bila bagian 1 gagal.

## 1. Menjalankan di ANSYS Workbench

Perlu ANSYS 2024 R1 atau lebih baru dengan lisensi resmi dan SpaceClaim, serta sekitar 5 GB ruang kosong.

1. Salin seluruh folder V2 ke disk komputer itu, misalnya `D:\ANSYS_V2`. Jangan dijalankan dari dalam ZIP atau flashdisk.
2. Klik dua kali `JALANKAN_ANSYS_V2.bat`.
3. Pilih **1** (uji cepat, 5–15 menit). Tujuannya hanya memastikan skrip berjalan di komputer itu.
4. Bila keluar `LULUS`, jalankan lagi dan pilih **2** (mesh 6 mm, langkah 5 s, 30–90 menit). Angka run ini yang dipakai di laporan.
5. Bila masih ada waktu, pilih **3** (mesh 4 mm) untuk uji kebebasan mesh di ANSYS.

Proyeknya ada di `ansys_workbench\<nama>.wbpj` dan arsipnya `.wbpz`. Hasil teks ada di `results\S01_A\ANSYS\<nama>`. Buka proyek itu di Workbench, lalu ambil gambar kontur dari objek hasil yang sudah tersedia.

Lama run di atas adalah perkiraan dari run V1, yang selesai dalam 14 menit dengan 97.186 simpul di laptop 8 inti.

`LULUS` berarti selisih kenaikan suhu terhadap FEM Python tidak lebih dari 0,02 K. Pada uji cepat batasnya 0,08 K. Bila keluar `TIDAK LULUS`, jangan kutip angkanya dan periksa folder `logs`.

**Yang sudah dan belum terbukti di ANSYS.** Percobaan 31 Desember 2026 pukul 03.39 berhasil sampai geometri 49 benda, 31 kontak, dan penulisan input solver. MultiZone gagal pada 31 benda kotak tembaga dan jaket, lalu solve berhenti karena mesh cadangannya 735.280 simpul. Skrip sekarang memakai mesh campuran: MultiZone untuk benda yang berhasil dan elemen linear otomatis untuk sisanya. Mesh campuran ini belum pernah dicoba di ANSYS. Bila mesh melebihi 400.000 simpul, skrip berhenti sebelum solve. Bila solve gagal, pesan solver masuk ke log, dan bagian 2 tetap bisa dipakai.

## 2. Menjalankan berkas .dat langsung di solver

Pakai cara ini bila SpaceClaim atau Workbench bermasalah. Klik dua kali `JALANKAN_DAT_V2.bat`. Skrip menjalankan `mechanical\S01_A_V2_M01.dat` tanpa membuka jendela ANSYS. Bila lisensinya membatasi ukuran model, skrip beralih ke `S01_A_V2_M00.dat` dengan 108.116 simpul.

Hasilnya ada di `hasil_dat_<waktu>\<model>`: `hasil_S01_A.txt` berisi ringkasan dan status, `rekap.csv` berisi suhu tiap bagian pada 50 waktu, ditambah gambar PNG dan `S01_A.rth`.

Untuk membukanya di layar, jalankan Mechanical APDL, lalu pilih **File > Read Input from** dan pilih berkas `.dat`. Model termuat dan berhenti sebelum solve.

## 3. Menyusun model secara manual di Workbench

Langkah ini sama dengan isi skrip otomatis.

1. Seret **Transient Thermal** ke Project Schematic.
2. **Engineering Data.** Buat 10 material dari `materials\material_parameters_v2.json`. Konduktivitas `LFP_Cell_Effective` memakai **Orthotropic**: X = 0,52 dan Y = Z = 26,6 W/m·K. Material lain **Isotropic**.
3. **Geometry.** Buka `geometry\simplified\BTMS_LHP_Thermal_Geometry_V2.step` di SpaceClaim. Kelompokkan benda menjadi tiga komponen: `KOTAK` (31 benda), `RUANG` (17 benda), dan `TUTUP` (1 benda). Pembagiannya tertulis di `geometry\simplified\CONTACT_TABLE_V2.json`. Pada tiap komponen, atur **Share Topology** ke **Share**.
4. **Model.** Isi material tiap benda menurut `audit\BODY_REGISTER_V2.csv`.
5. **Connections.** Harus ada 31 kontak **Bonded**. Isi **Thermal Conductance** secara **Manual**:

   | Pasangan | Jumlah | Nilai (W/m²K) |
   |---|---:|---:|
   | Sel ke `Cu_Floor` | 6 | 250 |
   | Udara ruang baterai ke `Cu_Floor` | 9 | 250 |
   | `Cu_Lid` ke `Cu_Ring_Top` | 1 | 250 |
   | Pasangan lain | 15 | 100.000 |

   Rinciannya ada di `audit\kontak_v2.csv`, pada baris dengan cara sambung `kontak`. Hapus kontak yang tidak ada di daftar itu.
6. **Named Selections.** `Battery_Cell_01` sampai `Battery_Cell_06`, `Evaporator_01` (16 benda `Cu_`), `Battery_Terminals` (muka atas sel), `Thermal_Contact_Surface` (muka dasar sel), `Ambient_Exposed_Surface` (semua muka luar kecuali dasar, 0,2909 m²), dan `Cooling_Interface` (muka tembaga yang menghadap `Air_Evap_`).
7. **Mesh.** Metode MultiZone, **Element Order** Linear, ukuran 6 mm. Tambahkan Sizing **Number of Divisions** = 2 pada semua rusuk sepanjang 2 mm.
8. **Analysis Settings.** Step End Time 1242,782 s, Auto Time Stepping On, Initial dan Maximum 5 s, Minimum 1 s. Store Results At: Equally Spaced Points, 50.
9. **Initial Temperature** 20,71 °C.
10. **Internal Heat Generation**, satu untuk tiap sel. Pilih **Tabular Data**, lalu tempel kolom `Time_s` dan `q_CellN_Wm3` dari `thermal_inputs\S01_2WW.csv`. Satuannya W/m³ dan s.
11. **Convection** 8 W/m²K pada `Ambient_Exposed_Surface`, suhu 20,71 °C. Dasar kotak dibiarkan adiabatik.
12. **Solution.** Temperature untuk semua benda, untuk enam sel, dan untuk evaporator, lalu Total Heat Flux dan Directional Heat Flux pada sel.
13. Solve, periksa hasilnya dengan tabel di bagian 5, lalu **File > Archive**.

## 4. Setelah ANSYS selesai

Salin seluruh folder V2 dari komputer kampus ke laptop, lalu jalankan:

```
python verification/COMPARE_ANSYS_FEM_FVM.py
python EXPORT_ALL_RESULTS.py
python GENERATE_REPORT.py
```

Run ANSYS yang ada di `results\S01_A\ANSYS\S01_A_V2*` terbaca otomatis. Grafik G12 dan kolom ANSYS pada draf subbab ikut terisi. Untuk hasil dari bagian 2, buat folder `results\S01_A\ANSYS\S01_A_V2_dat`, lalu salin `rekap.csv` ke dalamnya.

## 5. Angka pembanding S01-A

| Besaran | FEM M01 | FEM M04 | FVM M05 |
|---|---:|---:|---:|
| Kenaikan maksimum sel (K) | 0,729 | 0,733 | 0,734 |
| Kenaikan rata-rata sel, akhir (K) | 0,634 | 0,640 | 0,642 |
| Kenaikan rata-rata evaporator, akhir (K) | 0,158 | 0,154 | 0,152 |

`rekap.csv` menyimpan 50 waktu berjarak sama. Salah satunya 1.168 s, tepat pada puncak suhu, jadi maksimumnya bisa langsung dibandingkan dengan tabel ini.

## 6. Menghitung ulang dengan Python

```
pip install -r config/requirements.txt
python START_THERMAL_V2.py
```

Menu menampilkan sembilan tahap. Tahap 2 dan 8 memerlukan `config/requirements_cad.txt`. Tahap 1 juga memerlukan proyek V1 di komputer yang sama. Satu kasus dapat dihitung langsung, misalnya:

```
python python_fvm/jalankan_fvm.py S01_A --level M03 --tag celah16 --ubah geometri.celah=16
```

## 7. Menambah skenario S02 atau S03

Rekaman arus uji empat dan enam resistor belum ada, sehingga statusnya `PENDING_DATA`. Setelah ada:

1. Isi `rekaman` untuk skenario itu di `config/scenarios.json`.
2. Di MATLAB, jalankan `matlab/IMPORT_DISCHARGE_DATA.m`, lalu `matlab/GENERATE_THERMAL_INPUT.m`. CSV masuk ke `thermal_inputs`.
3. Ubah `status_data` menjadi `TERSEDIA`.
4. Jalankan `python materials/BUAT_MATERIAL.py` supaya ANSYS mengenali skenario itu, lalu `python RUN_ALL_THERMAL_SCENARIOS.py`.

Periksa rating daya resistor dan batas arus BMS sebelum menguji empat atau enam resistor.

## 8. Mengubah parameter

Semua parameter ada di `config/thermal_v2.json`. Setelah mengubah geometri, jalankan berurutan `geometry/BUILD_GEOMETRY_V2.py`, `geometry/DAFTAR_KONTAK.py`, `materials/BUAT_MATERIAL.py`, dan `mechanical/BUILD_MECHANICAL_V2.py`. Hapus juga berkas `.scdoc` lama supaya SpaceClaim membuatnya ulang.

## 9. Isi folder

| Folder | Isi |
|---|---|
| `config` | Parameter, skenario, dan model bersama |
| `audit` | Audit V1, daftar benda, daftar kontak, validasi geometri |
| `geometry` | CAD asal, geometri detail, dan geometri termal |
| `materials` | Material ANSYS dan register sumbernya |
| `experimental_data`, `matlab`, `thermal_inputs` | Rekaman arus, pengolahnya, dan panas terhadap waktu |
| `ansys_workbench`, `mechanical` | Skrip Workbench dan Mechanical, berkas `.dat` |
| `python_fem`, `python_fvm` | Dua solver pembanding |
| `mesh_study`, `timestep_study`, `sensitivity`, `verification` | Tabel studi dan pemeriksaan |
| `results`, `figures`, `animations` | Riwayat suhu, grafik, kontur, dan animasi |
| `documentation` | Laporan, panduan, dan status |
