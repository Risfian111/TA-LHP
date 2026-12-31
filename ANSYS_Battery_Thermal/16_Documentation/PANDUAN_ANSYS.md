# Panduan menjalankan di ANSYS

**Panduan ini untuk model V1 dengan geometri lama. Model terbaru memakai [Panduan V2](../V2/documentation/PANDUAN_V2.md).** Run V1 `S01_A_20261230_234220` sudah selesai dan lolos [audit](../V2/documentation/LAPORAN_AUDIT_V1.md). Jangan memakai `study2`: hantaran kontaknya otomatis, bukan nilai model.

Jalankan skrip pada instalasi berlisensi resmi, misalnya komputer lab atau ANSYS Student.

## 1. Cara otomatis

Skrip ditulis untuk ANSYS 2024 R1 (v241). Versi yang lebih lama tidak dapat membuka geometri `.scdoc` ini. Versi yang lebih baru belum dicoba.

**Paling mudah: `PAKET_ANSYS_S01_A.zip`.** Ekstrak, lalu klik dua kali `JALANKAN_ANSYS_S01_A.bat`. Pilih 1 untuk uji cepat (mesh 14 mm, langkah 40 s, batas 10%). Bila LULUS, pilih 2 untuk run penuh (mesh 6 mm, langkah 5 s, batas 2%). Hanya angka dari run penuh yang boleh dikutip.

**File ANSYS langsung: `07_ANSYS_Mechanical/S01_A_ANSYS.dat`** (juga ada di paket). Isinya model lengkap untuk Mechanical APDL: mesh 6 mm, material, 20 kontak, beban, dan perintah solve. Di GUI, buka lewat File > Read Input from. Model termuat dan berhenti sebelum solve. Pada mode batch, solve, rekap, dan lima gambar berjalan otomatis. Berkas ini dibuat oleh `07_ANSYS_Mechanical/buat_dat_ansys.py` dari `ds.dat` proyek `Battery_Pack_Thermal`, dengan kontak udara–lantai 250 W/m²K.

Tanpa paket:

1. Buat geometri: `powershell -File 01_Geometry/run_spaceclaim.ps1`. Hasilnya `BATTERY_PACK_THERMAL.scdoc` dengan 22 benda.
2. Jalankan `python START_THERMAL_SIMULATION.py ansys S01_A`. Run serupa sebelumnya memerlukan sekitar 25 menit.
3. Periksa `17_Test_Logs/mechanical_*.log`. Log harus memuat `CEK KONTAK LULUS` dan `CEK HASIL LULUS`, lalu berakhir dengan `DONE`.
4. Untuk grafik pembanding, jalankan `python 18_Python_Solver/bandingkan_ansys.py <rekap.csv> <folder_keluaran>`. Hasil hanya boleh dikutip bila keluarannya `LULUS`.

Bagian yang **belum teruji** dan wajib diperiksa pada percobaan pertama:

| Bagian | Yang diperiksa |
|---|---|
| Konduktansi kontak | Skrip memeriksanya sebelum solve. Untuk berkas lama: `python 18_Python_Solver/fem_mesh_ansys.py periksa <ds.dat>` |
| Rekap `rekap.csv` | Harus berisi 7 bagian untuk tiap waktu, sampai 1.242,8 s |
| Ukuran mesh | 7 dan 8 mm pernah menghasilkan mutu elemen minimum 0,002. Pakai 14, 10, 6, atau 5 mm |
| Batas ANSYS Student | Mesh 6 mm sekitar 97.000 node, mesh 5 mm sekitar 166.000 node. Batas struktural ANSYS Student 128.000 node/elemen, jadi pakai 6 mm |

**Tepi dasar sel.** Skrip memberi kontak udara–lantai 250 W/m²K. Dengan 100.000 W/m²K, FEM pada mesh 5–12 mm menaksir hantaran tepi 40–84% terlalu besar, sehingga suhu sel terlalu rendah. Nilai lain dapat dicoba lewat variabel `BT_TCC_AIR_FLOOR`. Rincian ada di `13_Validation/LAPORAN_VERIFIKASI_NUMERIK.md`.

## 2. Cara manual lewat GUI

1. Buka Workbench, lalu seret **Transient Thermal** ke Project Schematic.
2. **Engineering Data**: buat lima material dari `02_Material_Properties/MATERIAL_PROPERTY_REGISTER.csv`. Konduktivitas sel memakai **Orthotropic**: X = 0,52; Y = Z = 26,6 W/m·K.
3. **Geometry**: impor `BATTERY_PACK_THERMAL.scdoc`. Komponen PACK harus memakai Share Topology.
4. **Model**: tetapkan material tiap benda.
5. **Named Selections**: `Battery_Cell_01` sampai `Battery_Cell_06`, `Evaporator_01`, `Intercell_Air_Gap`, `Battery_Terminals` (permukaan atas sel), `Thermal_Contact_Surface` (dasar sel), `Ambient_Exposed_Surface`, dan `Cooling_Interface`. `Busbar` dan `Evaporator_02` tidak dibuat karena tidak ada di CAD.
6. **Connections**: kontak Bonded, Thermal Conductance **Manual**: 250 W/m²K untuk enam kontak sel–lantai dan satu kontak udara–lantai (`Air_Chamber_Lower`), 100.000 W/m²K untuk 13 kontak lainnya. Setelah solve, pastikan `ds.dat` memuat angka tersebut, bukan `_maxkxx/_ASMDIAG`.
7. **Mesh**: MultiZone, elemen linear, ukuran 6 mm.
8. **Analysis Settings**: Step End Time = waktu terakhir CSV. Auto Time Stepping On, Initial dan Maximum 5 s, Minimum 0,1 s, sama dengan skrip otomatis.
9. **Initial Temperature**: 20,71 °C untuk S01 dan skenario teoretis, 15,16 °C untuk X05.
10. **Internal Heat Generation**: satu untuk tiap sel. Pilih **Tabular Data**, lalu tempel kolom `Time_s` dan `q_CellN_Wm3`.
11. **Convection**: 8 W/m²K pada `Ambient_Exposed_Surface`, suhu ruang sama dengan suhu awal. Kelompok B: hapus benda `Jacket_*`, lalu tambahkan 500 W/m²K pada `Cooling_Interface`.
12. **Solution**: Temperature, Total Heat Flux, Directional Heat Flux, dan Probe suhu di pusat setiap sel (y = 73 mm, z = 0).
13. Solve, lalu **File > Archive** untuk membuat `.wbpz`.

## 3. Pembanding

Angka acuan S01-A untuk mesh 6 mm:

| Besaran | FEM Python, mesh ANSYS | FVM Python |
|---|---:|---:|
| Kenaikan suhu maksimum sel (K) | 0,727 | 0,732 |
| Kenaikan rata-rata sel, akhir uji (K) | 0,629 | 0,644 |
| Kenaikan rata-rata evaporator, akhir uji (K) | 0,164 | 0,155 |

ANSYS harus berada dalam 2% dari kolom FEM. `rekap.csv` hanya menyimpan 40 titik waktu, sehingga maksimumnya sekitar 0,722 K. Suhu sel sekitar 9% lebih rendah pada maksimum dan 16% lebih rendah pada rata-rata menandakan kontak otomatis seperti pada `study2`.
