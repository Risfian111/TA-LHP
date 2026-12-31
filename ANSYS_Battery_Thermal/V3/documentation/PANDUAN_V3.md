# Panduan V3

V3 menambah tiga hal pada V2: terminal ikut dihitung, mesh ANSYS bisa dibuat dari 278 ribu sampai 30 juta elemen, dan peluncur memeriksa RAM serta ruang simpan sebelum solve. Data arus, material, dan syarat batas sama dengan V2.

**Status:** model V3 sudah dihitung dengan FEM dan FVM Python. Di ANSYS, V3 belum dijalankan. Lihat [LAPORAN_VERIFIKASI_V3.md](LAPORAN_VERIFIKASI_V3.md).

## Di komputer kampus

1. Salin folder `V3` ke `Documents` atau `D:\ANSYS_V3`. Bila memakai zip, ekstrak dulu.
2. Klik dua kali `JALANKAN_ANSYS_V3.bat`.
3. Pilih **1** untuk melihat level yang cukup dengan RAM dan ruang simpan komputer itu.
4. Pilih **11** untuk S01-A lengkap di Workbench. Hasilnya bisa dibuka di Mechanical.
5. Pilih **9** untuk kebebasan mesh ANSYS, M01 sampai M04.
6. Pilih **10** untuk kebebasan langkah waktu.
7. Salin folder `results`, `resource_monitor`, `mesh_independence`, dan `logs` ke laptop.
8. Di laptop, jalankan `python START_THERMAL_V3.py --laporan`. Kolom ANSYS terisi dari hasil tadi.

Bila waktu di kampus terbatas, kerjakan nomor 11 lalu 9.

## Isi menu

| Pilihan | Pekerjaan | Jalur |
|---|---|---|
| 1 | Periksa CPU, RAM, ruang simpan, dan kelayakan tiap level | – |
| 2 | Impor dan validasi CAD | SpaceClaim |
| 3 | Mesh baseline 6 mm, tanpa solve | Workbench |
| 4–8 | Mesh 1, 5, 10, 20, dan 30 juta elemen | APDL |
| 9 | Kebebasan mesh | APDL |
| 10 | Kebebasan langkah waktu | APDL |
| 11 | S01-A lengkap | Workbench |
| 12 | Semua skenario yang datanya ada | Workbench |
| 13 | Tabel, grafik, dan laporan | Python |
| 14 | Level, langkah waktu, arus, atau ukuran mesh bebas | APDL atau Workbench |
| L | Lanjutkan solve dari mesh yang sudah ada, atau dari solve yang terputus | keduanya |

Pilihan 4 sampai 8 berhenti setelah mesh jadi, lalu bertanya apakah solve diteruskan.

## Dua jalur ANSYS

| | Workbench | APDL |
|---|---|---|
| Pilihan | 2, 3, 11, 12 | 4 sampai 10 |
| Bisa dibuka di Mechanical | ya | tidak, tetapi `S01_A.rth` bisa dibaca di Mechanical APDL |
| Pembuat mesh | ANSYS Meshing | mesh heksahedral yang ditulis di V3 |
| Terminal | persis CAD | tiang disetarakan jadi persegi |

## Status pada layar

| Status | Arti |
|---|---|
| PASS | Solve selesai dan selisih terhadap acuan Python di bawah batas |
| FAIL | Solve gagal, atau selisihnya di atas batas |
| MESH_SAJA | Mesh jadi, belum solve |
| PENDING_RESOURCES | RAM atau ruang simpan kurang. Mesh yang sudah jadi tetap tersimpan |

Perkiraan RAM dan ruang simpan berasal dari angka kasar di [resource_limits.json](../config/resource_limits.json). Setelah run pertama, bandingkan dengan pemakaian memori di `solve.out`, lalu perbarui angkanya.

Batas simpul pada profil hanya pengaman dari proyek ini. ANSYS Student punya batas simpul sendiri dari ANSYS, jadi level besar akan ditolak di sana.

## Pilihan arus

| Nama | Isi | Status |
|---|---|---|
| CURRENT_JK_BMS | Arus JK BMS, maksimum 10,64 A | REQUIRES_VERIFICATION |
| CURRENT_INA226 | Arus INA226, maksimum 6,86 A | REQUIRES_VERIFICATION |
| CURRENT_VALIDATED_REFERENCE | Kosong | PENDING_DATA |

INA226 membaca sekitar 0,632 kali JK BMS sepanjang uji. Untuk mengetahui mana yang benar, ukur arus dengan clamp meter pada beban yang sama, atau ukur hambatan resistor beban.

## Data yang masih perlu diukur

1. Arus dengan alat ketiga pada beban 2 resistor.
2. Resistansi internal sel.
3. Celah antarsel, clearance samping, dan tebal pelat pada pack terpasang.
4. Berat satu sel.
5. Jenis logam terminal dan jalur kabel antarsel.
6. Rekaman arus untuk 4 dan 6 resistor.

## Menghitung ulang di laptop

```
pip install -r requirements.txt
python V3/START_THERMAL_V3.py
```

Perintah itu menampilkan daftar pekerjaan. Solver V3 memakai kode di folder `V2`, jadi kedua folder harus bersebelahan.
