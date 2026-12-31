# Changelog

## 3.0.0 – 31 Desember 2026

Model V3 ada di folder `V3`. Rinciannya di [CHANGELOG_V3](V3/documentation/CHANGELOG_V3.md). ANSYS V3 belum dijalankan.

## 2.0.0 – 31 Desember 2026

Model V2 dengan geometri dari CAD terbaru ada di folder `V2`. Rinciannya di [CHANGELOG_V2](V2/documentation/CHANGELOG_V2.md).
- Run ANSYS V1 `S01_A_20261230_234220` selesai di ANSYS 2024 R1 dan lolos 23 pemeriksaan. Salinan hasil kecilnya ada di `V1_Archived`.
- Model V2 dihitung dengan FEM dan FVM Python. Run ANSYS V2 `S01_A_V2_6mm_20261231_083953` memberi kenaikan maksimum 0,730 K.

## 1.0.2 – 30 Desember 2026

Koreksi atas 1.0.1:
- Hasil `study2` **tidak sah**. Ke-20 kontak memakai hantaran otomatis 8,94 × 10⁶ W/m²K, bukan 250 dan 100.000 W/m²K. Run tersebut selesai tanpa galat, tetapi menghitung model yang berbeda.

Ditambahkan:
- `fem_mesh_ansys.py`: FEM Python pada mesh dari berkas input ANSYS. Riwayat suhu `study2` tertiru dengan beda terbesar 0,0015 K.
- `bandingkan_ansys.py`: pemeriksaan LULUS atau TIDAK LULUS untuk `rekap.csv` dari ANSYS, dengan grafik G22.
- `lihat_3d.py`: penampil 3D hasil FEM Python S01-A dalam satu berkas HTML yang dapat dibuka tanpa internet.
- `S01_A_ANSYS.dat` dan `buat_dat_ansys.py`: input Mechanical APDL lengkap untuk S01-A. Kontak, material, dan beban sudah dicocokkan dengan data proyek.
- Paket ANSYS: pilihan uji cepat (mesh 14 mm, langkah 40 s) sebelum run penuh.
- Skrip Mechanical membandingkan hasil dengan acuan setelah solve dan menulis `CEK HASIL LULUS` atau `TIDAK LULUS` pada log.
- Draf subbab ANSYS S01-A. Kolom ANSYS belum terisi.

Diperbaiki:
- Skrip Mechanical memeriksa hantaran kontak pada input solver sebelum solve, dan berhenti bila nilainya bukan yang diminta.
- Kontak udara–lantai menjadi 250 W/m²K pada skrip ANSYS untuk menghilangkan artefak di tepi dasar sel. Hasil FVM tidak diubah.
- Perintah `ansys` dapat menjalankan satu skenario, memakai nama proyek baru, dan memakai langkah waktu 5 s.

Skrip Workbench dan Mechanical diuji utuh di IronPython 2.7 dengan objek ANSYS tiruan. Belum ada run lengkap di ANSYS.

## 1.0.1 - 30 Desember 2026

Ditambahkan:
- Konfirmasi hasil native ANSYS 2024 R1 untuk studi `study2`, S01_A: solver menyelesaikan analisis dengan 97.186 node, 118.208 elemen, dan 0 pesan error.
- Status pemeriksaan lisensi ANSYS v241 dicatat secara eksplisit.

Penting:
- Build batch ANSYS v241 tidak menghasilkan `.wbpj` atau `.wbpz` baru karena utilitas lisensi tidak memperoleh daftar fitur yang dapat dicheckout.
- Status model tetap belum tervalidasi terhadap pengukuran suhu; S01_A native tidak dianggap sebagai pembuktian validasi eksperimental.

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
