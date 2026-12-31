# Perubahan V3

V1 dan V2 tidak diubah.

## Model

- Dua belas terminal dari CAD masuk model termal. Pada geometri Workbench bentuknya sama dengan CAD.
- Tiga konfigurasi geometri: `CAD_BASELINE`, `AS_BUILT_EXPERIMENT`, dan `DESIGN_VARIATION`.
- Tiga pilihan arus: `CURRENT_JK_BMS`, `CURRENT_INA226`, dan `CURRENT_VALIDATED_REFERENCE` (kosong).

## Mesh

- Delapan level, 278.120 sampai 29.971.242 elemen, dengan 2 sampai 12 lapis melalui tebal pelat.
- Deck APDL yang ringkas. M08 hanya 18 MB karena ANSYS menggandakan satu lapis penampang.
- Komponen KOTAK dipotong menjadi balok dan prisma supaya bisa disapu tanpa MultiZone.
- Ukuran lokal untuk sel, terminal, dan pipa sumbu.
- Tabel mutu, histogram, dan jumlah elemen per benda.

## Solve

- Langkah awal 0,5 s menggantikan 5 s.
- RAM dan ruang simpan diperiksa sebelum solve. Batas 400.000 simpul menjadi profil yang bisa dipilih.
- Mesh saja, solve dari mesh yang sudah ada, dan lanjut dari solve yang terputus.
- Waktu, RAM, dan ukuran hasil dicatat di `resource_monitor/riwayat_ansys.csv`.

## Verifikasi

- Kebebasan mesh dengan GCI, kebebasan langkah waktu, sensitivitas, perbandingan antar solver, dan model lumped.
- Deck diperiksa terhadap matriks FEM Python. Skrip dan peluncur diuji dengan ANSYS tiruan.

## Belum dijalankan

- Semua run ANSYS V3.
- Fluent dan simulasi LHP.
- S02 dan S03, karena rekaman arusnya belum ada.
