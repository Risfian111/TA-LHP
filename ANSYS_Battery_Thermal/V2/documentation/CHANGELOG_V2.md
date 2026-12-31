# Changelog V2

## 2.0.2, 31 Desember 2026

- Run ANSYS V2 `S01_A_V2_6mm_20261231_083953` selesai dengan mesh campuran 154.522 simpul. Kenaikan maksimum 0,730 K, beda terbesar terhadap FEM Python 0,006 K.
- Kebebasan mesh di ANSYS belum diuji. Run 4 mm (393.699 simpul) berhenti karena disk penuh.

## 2.0.1, 31 Desember 2026

Run ANSYS V2 pertama gagal saat solve, jadi belum ada hasil ANSYS V2.
- Mesh cadangan tidak lagi kuadratik. Benda yang gagal di MultiZone memakai elemen linear otomatis, sisanya tetap MultiZone.
- Solve dibatalkan bila mesh melebihi 400.000 simpul.
- Pesan Mechanical dan akhir `solve.out` disimpan ke log bila solve gagal.

## 2.0.0, 31 Desember 2026

Geometri:
- Celah antarsel 19 mm menurut CAD terbaru, sebelumnya 23 mm.
- Pipa sumbu, lubang sekat, tutup terpisah, dan celah tutup dimodelkan.
- Geometri detail berisi 79 solid dari SolidWorks, termasuk 12 terminal. Kabel seri AWG 10 ditambahkan dengan jalur skematik.
- Geometri termal berisi 49 benda dengan 31 kontak. Volume, tumpang tindih, dan luas kontaknya diperiksa.

Solver dan verifikasi:
- FEM dan FVM Python baru dengan mesh masing-masing, sampai 1,01 juta elemen dan 2,07 juta volume.
- Lima belas uji terhadap solusi eksak, studi mesh, studi langkah waktu, dan neraca energi untuk setiap run.
- Sensitivitas untuk 15 parameter, delapan varian, dan pendinginan parametrik.

ANSYS:
- Skrip SpaceClaim, Workbench, dan Mechanical untuk geometri V2, dengan pemeriksaan kontak sebelum solve dan pemeriksaan hasil sesudahnya.
- Dua berkas `.dat` siap solve, 108.116 simpul dan 182.965 simpul.
- Hasil disimpan pada 50 waktu, sebelumnya 40. Salah satunya jatuh tepat di puncak suhu, sehingga puncak tidak lagi terbaca 3 mK terlalu rendah.
- **Belum ada run ANSYS V2.** Statusnya `NOT_RUN`.

Audit V1:
- Run V1 dibaca ulang dari `file.rth`. Hitungannya benar untuk geometri lama.
- Asal suhu awal 20,71 °C ditemukan pada rekaman NTC sesi S06.

Belum selesai:
- S02 dan S03 menunggu rekaman arus.
- S01-B memakai koefisien asumsi karena data LHP belum ada.
- Validasi terhadap suhu terukur menunggu kalibrasi NTC.
