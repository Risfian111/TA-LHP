# Panduan menjalankan di ANSYS

**Status: skrip tersedia, hasil ANSYS belum ada.** Berkas `.wbpj` dan `.wbpz` belum disertakan. Keduanya hanya boleh dibuat oleh ANSYS Workbench, dan harus dijalankan pada instalasi berlisensi resmi, misalnya komputer lab atau ANSYS Student.

## 1. Cara otomatis

Skrip ditulis untuk ANSYS 2024 R1 (v241). Versi lain mungkin perlu penyesuaian nama API.

1. Buat geometri: `powershell -File 01_Geometry/run_spaceclaim.ps1`. Hasilnya `BATTERY_PACK_THERMAL.scdoc` dengan 22 benda.
2. Jalankan `python START_THERMAL_SIMULATION.py ansys`.
3. Periksa `17_Test_Logs/mechanical_*.log`.

Bagian yang **belum teruji** dan wajib diperiksa pada percobaan pertama:

| Bagian | Yang diperiksa |
|---|---|
| Konduktansi kontak | Pada berkas input solver, nilai 250 dan 100.000 W/m²K harus muncul, bukan nilai `_maxkxx/_ASMDIAG` |
| Rekap suhu permukaan luar | Kolom suhu dan luas permukaan luar pada `rekap.csv` tidak boleh nol. Bila nol, neraca energi tidak tertutup |
| Ukuran mesh | 7 dan 8 mm pernah menghasilkan mutu elemen minimum 0,002. Pakai 14, 10, 6, atau 5 mm |
| Batas ANSYS Student | Mesh 6 mm sekitar 97.000 node, mesh 5 mm sekitar 166.000 node. Cocokkan dengan batas versi yang dipakai |

**Tepi dasar sel.** Kontak udara–lantai 100.000 W/m²K bertemu simpul sel di tepi dasar. Pada mesh 5–12 mm, FEM dapat menaksir hantaran tepi 40–84% terlalu besar, sehingga suhu sel terlalu rendah. Pilih salah satu: haluskan mesh di tepi itu, atau turunkan kontak udara–lantai ke nilai sangat kecil lalu bandingkan. Rincian ada di `13_Validation/LAPORAN_VERIFIKASI_NUMERIK.md`.

## 2. Cara manual lewat GUI

1. Buka Workbench, lalu seret **Transient Thermal** ke Project Schematic.
2. **Engineering Data**: buat lima material dari `02_Material_Properties/MATERIAL_PROPERTY_REGISTER.csv`. Konduktivitas sel memakai **Orthotropic**: X = 0,52; Y = Z = 26,6 W/m·K.
3. **Geometry**: impor `BATTERY_PACK_THERMAL.scdoc`. Komponen PACK harus memakai Share Topology.
4. **Model**: tetapkan material tiap benda.
5. **Named Selections**: `Battery_Cell_01` sampai `Battery_Cell_06`, `Evaporator_01`, `Intercell_Air_Gap`, `Battery_Terminals` (permukaan atas sel), `Thermal_Contact_Surface` (dasar sel), `Ambient_Exposed_Surface`, dan `Cooling_Interface`. `Busbar` dan `Evaporator_02` tidak dibuat karena tidak ada di CAD.
6. **Connections**: kontak Bonded, Thermal Conductance **Manual**: 250 W/m²K untuk sel–lantai, 100.000 W/m²K untuk lainnya.
7. **Mesh**: MultiZone, elemen linear, ukuran 6 mm.
8. **Analysis Settings**: Step End Time = waktu terakhir CSV. Auto Time Stepping On, Initial dan Maximum 1 s, Minimum 0,1 s, sama dengan skrip otomatis.
9. **Initial Temperature**: 20,71 °C untuk S01 dan skenario teoretis, 15,16 °C untuk X05.
10. **Internal Heat Generation**: satu untuk tiap sel. Pilih **Tabular Data**, lalu tempel kolom `Time_s` dan `q_CellN_Wm3`.
11. **Convection**: 8 W/m²K pada `Ambient_Exposed_Surface`, suhu ruang sama dengan suhu awal. Kelompok B: hapus benda `Jacket_*`, lalu tambahkan 500 W/m²K pada `Cooling_Interface`.
12. **Solution**: Temperature, Total Heat Flux, Directional Heat Flux, dan Probe suhu di pusat setiap sel (y = 73 mm, z = 0).
13. Solve, lalu **File > Archive** untuk membuat `.wbpz`.

## 3. Pembanding

Hasil ANSYS dapat dibandingkan dengan solver Python. Selisih kenaikan suhu rata-rata sel yang wajar sekitar 1–3% bila tepi dasar sel ditangani, dan dapat mencapai 16–18% bila tidak. Selisih yang jauh lebih besar biasanya berasal dari kontak, satuan panas, atau benda udara yang tertinggal.
