# Arsip V1, run S01_A_20261230_234220

Folder ini berisi salinan berkas kecil dari run ANSYS V1. Proyek aslinya tetap di tempat semula dan tidak diubah, karena memindahkannya dapat merusak referensi Workbench.

| Folder | Isi |
|---|---|
| `Original_Results` | Suhu dan fluks yang diekspor Mechanical, serta `rekap.csv` |
| `Original_Comparison` | Perbandingan V1 dengan FEM dan FVM Python |
| `Original_Project` | Skrip, konfigurasi, dan log run |

## Proyek native

Lokasi di laptop: `PAKET_ANSYS_S01_A/ANSYS_S01_A/06_ANSYS_Workbench/`, di sebelah folder repo TA-LHP. Ukurannya 1,2 GB, terlalu besar untuk GitHub, jadi tidak ikut di repo.

| Berkas | Ukuran (byte) | SHA-256 |
|---|---:|---|
| `S01_A_20261230_234220.wbpj` | 58.282 | `0d6001c544d0f055997a6373c73ce7e1e1cdbdadd6880e548d835be74779a45b` |
| `S01_A_20261230_234220.wbpz` | 307.949.072 | `e3035ddff0c95e3b62e0e292a4175d451d393a9f96d770d1ab1b5dcff1622190` |
| `..._files/dp0/SYS/MECH/ds.dat` | 25.161.211 | `964d43365787cc7585bfed5aa6c8fb10a1f5c3e81fb7cbbd43a11076b141019a` |
| `..._files/dp0/SYS/MECH/file.rth` | 867.041.280 | `c2bd0b9336574e2e903e76b4ce4680252beaf6f575ded2585ed5c03ae02ca598` |
| `..._files/dp0/SYS/MECH/solve.out` | 244.863 | `b4678df2bc08d686cffc0140ab6f9533e93c0da06430d0e32c1fba518f2277fc` |

SHA-256 dihitung pada 31 Desember 2026. SHA-256 `.wbpj` berubah bila proyek dibuka lalu disimpan lagi.

Untuk cadangan, simpan `.wbpz` di flashdisk atau penyimpanan awan. Berkas itu memuat seluruh proyek dan dapat dibuka dengan **File > Restore Archive** di Workbench.

Audit isinya ada di `V2/documentation/LAPORAN_AUDIT_V1.md`.
