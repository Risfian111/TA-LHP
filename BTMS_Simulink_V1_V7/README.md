# BTMS Simulink — discharge V1–V7

Arsip pengembangan simulasi discharge LiFePO4 6S, 22 Ah (MATLAB R2025b).
Folder ini berdiri sendiri dan tidak menggantikan simulasi terbaru pada
folder proyek lainnya di repository ini.

## Menjalankan

Buka folder ini sebagai Current Folder di MATLAB, kemudian jalankan:

```matlab
report = run_all;
```

Untuk memilih versi, gunakan `report = run_all(3:7);` atau
`report = run_all(6:7);`. Gunakan `open_version(3)` untuk membuka
model V3 yang sudah dibuat. V7 adalah diagnostik MATLAB, bukan model SLX.

Baca [README_MULAI.txt](README_MULAI.txt) untuk detail setiap versi,
dependensi, provenance data, dan batasan penelitian. Runner gabungan
telah diperiksa secara statis, tetapi belum diuji ulang di MATLAB.

## Isi repositori

- `stages/`: script pembangun model, data bersih, LUT, dan dokumentasi.
- `raw_experiments/`: tiga rekaman eksperimen asli yang digunakan.
- `previous_results/`: grafik dan CSV dari hasil sebelumnya, bukan
  hasil eksekusi baru. File MAT replay V4 tidak disertakan; builder V4
  dapat membuat kembali file tersebut.
- `runs/`: dibuat lokal saat menjalankan runner dan diabaikan Git.

V1–V6 menghasilkan model di komputer pengguna. V7 merupakan evaluasi
offline; model-model ini tidak dengan sendirinya memvalidasi proteksi JK BMS.
