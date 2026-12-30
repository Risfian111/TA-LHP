# Changelog

## 1.0.0 – 30 Desember 2026

Ditambahkan:
- Input panas terhadap waktu dari enam rekaman discharge dan tiga profil teoretis.
- Solver FVM 3D Python, sembilan skenario, studi grid, langkah waktu, sensitivitas, dan pendinginan parametrik.
- Verifikasi: 13 uji kode, neraca energi, model dua simpul, dan FEM terpisah.
- Skrip Workbench dan Mechanical serta input MAPDL. Belum ada hasil ANSYS.
- Studi tepi dasar sel (`edge_study.py`, `edge_3d.py`, grafik G21).
- README, changelog, dan bahan Bab 2–4.

Diperbaiki:
- Selisih FEM–FVM 16–18% pada kontak acuan kini terjelaskan. Penyebabnya fluks di tepi dasar sel yang tidak tertangkap grid kasar.
- Laporan kemajuan sebelumnya hanya menyebut selisih 0,8–2,9%. Selisih pada kontak acuan sekarang ikut dicantumkan.
- Panduan ANSYS diselaraskan dengan skrip: langkah waktu 1 s dan peringatan tentang tepi sel.
- Tabel audit memuat spesifikasi sel dari naskah laporan dan gambar teknik lokal.
