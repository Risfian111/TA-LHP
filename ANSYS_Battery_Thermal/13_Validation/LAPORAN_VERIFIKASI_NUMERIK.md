# Verifikasi model termal transien 6S

**Ruang lingkup.** Angka dalam laporan ini berasal dari solver volume hingga (FVM) Python. Uji silang memakai solver elemen hingga (FEM) Python terpisah. Keduanya adalah pembanding independen untuk pekerjaan ANSYS. Rekaman S06 menjadi S01, sedangkan S05 menjadi X05. Huruf T menandai arus teoretis Simulink V8, dan akhiran B menandai pendinginan parametrik.

## Keputusan numerik

Dipilih grid dengan ukuran maksimum 5 mm dan langkah nominal 5 s. Pada S01_A, penghalusan ke 3,5 mm mengubah puncak sebesar 0,00075 K dan fluks rata-rata dasar maksimum sebesar 0,50 W/m². Pengurangan langkah ke 2,5 s mengubah puncak 0,00028 K. **Fluks lokal belum sepenuhnya konvergen**. Angka puncak lokal sensitif terhadap posisi pusat volume, terutama di dekat kontak.

### Studi ruang S01_A

| Batas grid (mm) | Volume kontrol | Titik sudut grid | Mutu min / rata-rata | Aspek maks | Puncak ΔT (K) | ΔT rata-rata akhir (K) | Fluks puncak lokal (W/m²) | Fluks dasar rata-rata maks (W/m²) | Waktu (s) |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 12 | 24.024 | 26.730 | 0,035 / 0,500 | 12 | 0,73238 | 0,64875 | 77,17 | 78,46 | 16,4 |
| 8 | 56.840 | 61.560 | 0,078 / 0,638 | 8 | 0,73300 | 0,64623 | 78,81 | 77,81 | 29,0 |
| 5 | 183.260 | 193.500 | 0,185 / 0,783 | 5 | 0,73172 | 0,64426 | 80,27 | 77,13 | 261,4 |
| 3,5 | 458.280 | 477.020 | 0,342 / 0,871 | 3,48 | 0,73097 | 0,64307 | 83,70 | 76,63 | 873,6 |

Titik sudut adalah hitungan geometris. FVM menyelesaikan satu suhu per volume kontrol aktif. Mutu balok dihitung sebagai 41,5692 V / [4(Δx² + Δy² + Δz²)]^(3/2), mendekati satu untuk kubus. Setiap ruas geometri dibagi sekurangnya dua volume, termasuk dinding 2 mm. Dinding makin tipis daripada ukuran nominal sehingga rasio aspek grid kasar meningkat. Grid 5 mm mengurangi biaya dibanding 3,5 mm. Selisih terhadap grid 3,5 mm sebesar 0,10% pada puncak ΔT, 0,18% pada rata-rata akhir dan 4,10% pada puncak fluks lokal. Urutan puncak ΔT tidak monoton, sehingga tidak digunakan ekstrapolasi Richardson maupun klaim orde konvergensi untuk pack.

Studi kedua memakai arus teoretis T03_A pada 12, 8 dan 5 mm. Puncak ΔT berturut-turut 14,1932, 14,1758 dan 14,1301 K. Dari 8 ke 5 mm, ΔT rata-rata akhir berubah dari 12,8834 ke 12,8329 K, sedangkan fluks dasar rata-rata maksimum dari 1.253,87 ke 1.239,47 W/m². Kasus ini tidak menguji grid 3,5 mm. Semua durasi komputasi bergantung beban CPU saat pengujian dan tidak boleh digunakan sebagai tolok ukur perangkat.

### Studi waktu S01_A

| Δt nominal (s) | Langkah | ΔT puncak (K) | ΔT rata-rata akhir (K) | Fluks lokal maks (W/m²) | Fluks dasar rata-rata maks (W/m²) | Waktu hitung (s) |
|---:|---:|---:|---:|---:|---:|---:|
| 40 | 31 | 0,72563 | 0,64159 | 79,57 | 76,49 | 3,8 |
| 20 | 62 | 0,72778 | 0,64311 | 79,89 | 76,79 | 4,6 |
| 10 | 124 | 0,73055 | 0,64387 | 80,05 | 76,94 | 7,3 |
| 5 | 249 | 0,73172 | 0,64426 | 80,27 | 77,13 | 10,8 |
| 2,5 | 497 | 0,73200 | 0,64445 | 80,32 | 77,18 | 16,6 |

Durasi rekaman dibagi jumlah langkah bulat terdekat. S01_A berdurasi 1.242,782 s, sehingga Δt produksi 4,991092 s. Pada T03_A, 40, 20, 10 dan 5 s menghasilkan kenaikan puncak 14,08569, 14,11098, 14,12368 dan 14,13007 K. Seluruh studi waktu S01_A stabil dengan residu energi relatif di bawah 4 × 10⁻⁹. Lihat [tabel grid](../09_Mesh_Independence/) dan [tabel waktu](../10_Time_Step_Independence/).

Sumber per volume pada setiap langkah berasal dari integral eksak ruas linier daya pada semua simpul waktu CSV, dibagi durasi langkah lalu didistribusikan sesuai volume di tiap sel. Perhitungan ini mempertahankan energi transien yang lebih pendek dari 5 s. Suhu puncak di antara dua langkah tidak teramati. Kolom arus dan daya pada riwayat adalah sampel di batas langkah. Gunakan tabel masukan asli atau energi kumulatif untuk integrasi. Grafik G01–G03 menampilkan semua titik masukan.

## Metode, geometri dan titik pengamatan

Geometri disederhanakan menurut parameter rakitan V2. Enam badan berukuran 22 × 146 × 65 mm memiliki volume masing-masing 2,0878 × 10⁻⁴ m³. Nomor sel mengikuti urutan x menaik. Celah dan ketebalan mengikuti acuan CAD sementara. Kesesuaian dengan unit fisik, urutan terminal, sambungan dan pengkabelan sensor belum dipastikan. Busbar dan terminal tidak dimodelkan. Suhu dalam model adalah suhu kontinum efektif, sehingga model tidak dapat melokalisasi panas sambungan listrik ataupun gradien pada elektroda individual.

Untuk volume p digunakan Cₚ(Tₚⁿ⁺¹−Tₚⁿ)/Δt = Σ Gₚⱼ(Tⱼⁿ⁺¹−Tₚⁿ⁺¹) + Σ UA(T∞−Tₚⁿ⁺¹) + P̄ₚ, dengan Cₚ = ρcV. Setiap Gₚⱼ memakai luas muka dibagi jumlah dua resistansi setengah volume beserta resistansi kontak per luas. Integrasi Euler implisit dan gradien konjugat dengan prakondisi Jacobi menggunakan toleransi residu relatif 10⁻⁹. Udara diam direpresentasikan melalui konduktivitas efektif. Koefisien luar gabungan 8 W/(m²·K) bekerja di empat sisi dan tutup. Dasar luar dianggap adiabatik, sedangkan dasar setiap sel berhubungan dengan tembaga melalui konduktansi 250 W/(m²·K). Pada B, domain jaket udara dikeluarkan dan sisi vertikal dinding yang menghadap jaket menerima koefisien parametrik.

| Probe | Posisi (mm) |
|---|---|
| Pusat sel | x = −111, −66, −21, 24, 69, 114. y = 73 dan z = 0 |
| Sisi sel | x sama, y = 73 dan z = +32,5 |
| Dasar sel | x sama, y = 0⁺ dan z = 0 |
| Dinding evaporator | x sama, y = 73 dan z = +52,5 pada sisi tembaga |
| Hotspot | Suhu maksimum semua pusat volume di enam sel pada setiap saat |

Semua koordinat dalam kerangka rakitan. Pusat diperoleh dari interpolasi internal. Suhu muka direkonstruksi memakai fluks normal dan resistansi setengah volume. Selisih antarsel diukur dari rentang enam rata-rata volume sel pada saat sama. Selisih internal memakai rentang suhu volume pada satu sel. Fluks vektor memakai rata-rata dua muka berlawanan, dengan arah positif mengikuti sumbu model. Kolom maksimum komponen pada riwayat menyimpan nilai absolut. Vektor bertanda akhir tersedia di `medan_sel_akhir.csv`. Untuk `kontak_akhir.csv`, tanda positif berarti panas menuju tembaga.

## Neraca energi dan uji silang

Pada S01_A, energi sumber terintegrasi 2.670,481 J. Penyimpanan akhir sekitar 1.948,532 J di sel, 572,332 J di evaporator dan 3,457 J di udara. Lingkungan menerima 146,160 J. Residu relatif maksimum sepanjang waktu 2,17 × 10⁻⁹. Secara terpisah, integrasi fluks dari enam sel menghasilkan 489,207 J ke lantai, 189,881 J ke udara sisi dan 42,861 J ke atas. Ketiga aliran internal ini sudah termasuk di dalam transfer antarbagian dan tidak ditambahkan lagi dalam neraca global.

Puncak suhu S01_A sebesar 21,4417 °C pada 1.167,92 s di sel 3, sekitar (−21, 133,83, 0) mm. Temperatur awal dan lingkungan 20,71 °C adalah asumsi. Sel 4 hampir sama panasnya, sehingga urutan hotspot tidak layak dianggap pasti untuk alat fisik. Ulang hitung S01_A dengan dua utas memberikan beda puncak 2,13 × 10⁻¹¹ K terhadap ringkasan sebelumnya. Lihat [log reproduksi](../17_Test_Logs/python_revisi_reproduksi_S01_A.log).

Periksa [neraca akhir](neraca_energi.csv) dan [uji integritas](cek_hasil_FVM.csv). Residu solver dinormalisasi terhadap energi masuk total. Pembacaan ulang CSV memiliki pembulatan tujuh angka signifikan. Uji integritas memakai batas 10⁻⁶ pada solver dan 2 × 10⁻⁶ pada neraca yang disusun lagi dari CSV.

* [Tiga belas uji kode](verifikasi_solver.csv) mencakup pelat dengan sumber seragam, kontak berlapis, blok ortotropik transien, daya berubah, simetri, linearitas, prinsip maksimum dan batas adiabatik. Uji blok menghaluskan ruang dan waktu secara bersamaan. Hasil orde dua di sana tidak menyatakan Euler implisit berorde dua terhadap waktu.
* [Model dua simpul](perbandingan_lumped.csv) menggunakan kapasitas termal agregat sel 3.024,47 J/K dan tembaga 3.684,57 J/K. Konduktansi lantai dan celah dihitung dari dimensi, bukan hasil pencocokan. Eksponensial matriks menyelesaikan sistem dengan semua titik patah daya asli. Kenaikan rata-rata akhir S01_A sebesar 0,65701 K dibanding 0,64426 K pada FVM, beda +1,98%. Model ini mengabaikan kapasitas udara dan gradien internal.
* Uji FEM trilinear setengah domain memakai simetri z = 0. Untuk menyamakan perlakuan kontak sisi udara di lantai, kedua solver dalam uji ini menurunkan konduktansi udara–lantai ke 10⁻⁶ W/(m²·K). Ini kasus pembanding khusus. Selisih terbesar antara suhu rata-rata tiap sel pada seluruh waktu, dibagi kenaikan rata-rata akhir FEM, turun dari 1,30% ke 0,77% untuk [S01_A](uji_silang_FEM_S01_A.csv), dari 1,66% ke 0,99% untuk [T03_A](uji_silang_FEM_T03_A.csv), dan dari 2,88% ke 1,70% untuk [T03_B](uji_silang_FEM_T03_B.csv), ketika grid 12 mm diubah menjadi 8 mm.

### Perbedaan FEM dan FVM pada kontak acuan

Uji tambahan [S01_A dengan kontak acuan](uji_silang_FEM_S01_A_baseline.csv) mempertahankan 100.000 W/(m²·K) pada antarmuka udara–lantai dan 250 W/(m²·K) pada sel–lantai. Langkah nominal 10 s sama pada kedua solver.

| Grid (mm) | Kenaikan rata-rata akhir FEM / FVM (K) | Kenaikan puncak FEM / FVM (K) | Beda terbesar rata-rata satu sel (K) | Beda relatif (%) |
|---:|---:|---:|---:|---:|
| 12 | 0,55237 / 0,64837 | 0,68043 / 0,73123 | 0,09945 | 18,00 |
| 8 | 0,55979 / 0,64584 | 0,68184 / 0,73184 | 0,08912 | 15,92 |

**Penyebab selisih sudah ditemukan: tepi dasar sel.** Di garis pertemuan sel, udara dan lantai, udara menempel ke tembaga (100.000 W/(m²·K)) sedangkan sel dipisahkan film 250 W/(m²·K). Fluks melalui udara di sudut itu membesar mendekati 1/r, sehingga hantaran totalnya bergantung pada ukuran grid sampai skala k/h, sekitar 1 µm. Grid 5–12 mm tidak menangkapnya. Pada FEM, sel dan udara berbagi simpul di tepi sehingga hantarannya terlalu besar. Pada FVM hantarannya sedikit terlalu kecil.

[Irisan 2D](tepi_2D_konvergensi.csv) dengan kedua diskretisasi menunjukkan keduanya menuju nilai yang sama ketika sudut diperhalus.

| Hantaran sel ke lantai (W/(m·K)) | FVM 8 mm | FEM 8 mm | FVM 0,1 µm | FEM 0,1 µm |
|---|---:|---:|---:|---:|
| Tepi panjang, arah x | 1,956 | 2,910 | 2,094 | 2,096 |
| Tepi pendek, arah z | 6,304 | 10,781 | 6,506 | 6,510 |

![Konvergensi hantaran tepi](../14_Figures/G21_tepi_dasar_sel.png)

Dua pemeriksaan 3D mendukung penjelasan ini:

1. Hantaran tepi setara FEM 8 mm yang disuntikkan ke FVM memberi kenaikan rata-rata S01_A 0,566 K, mendekati hasil FEM 3D 0,560 K. Tanpa suntikan, FVM memberi 0,646 K. Efek tepi menjelaskan sekitar 93% selisih.
2. Dengan [koreksi tepi yang konvergen](tepi_2D_koreksi.csv), kenaikan puncak S01_A pada grid 12, 8 dan 5 mm menjadi 0,725, 0,726 dan 0,727 K.

### FEM Python pada mesh ANSYS

`fem_mesh_ansys.py` membaca simpul, elemen, pasangan kontak, dan permukaan konveksi dari `ds.dat`, lalu menyelesaikannya tanpa ANSYS. Kode ini diperiksa terhadap dua run ANSYS S01_A yang ada, dengan langkah waktu yang sama.

| Run ANSYS | Hantaran kontak yang dipakai | Titik waktu | Beda terbesar suhu maksimum (K) |
|---|---|---:|---:|
| `study2`, selesai | 8,94 × 10⁶ W/m²K pada semua kontak | 252 | 0,0015 |
| `Battery_Pack_Thermal`, berhenti pada 176 s | 250 dan 100.000 W/m²K | 177 | 0,0010 |

**`study2` tidak sah sebagai hasil S01_A.** Nilai kontak manual tidak tertulis pada input solvernya. Setelah kodenya terperiksa, kontak yang benar dihitung pada mesh yang sama, 97.186 simpul dan langkah 5 s.

| Kasus | Kontak udara–lantai (W/m²K) | Puncak ΔT (K) | ΔT rata-rata akhir (K) | ΔT evaporator akhir (K) |
|---|---:|---:|---:|---:|
| FEM, kontak acuan | 100.000 | 0,687 | 0,563 | 0,205 |
| FEM, udara–lantai disamakan dengan sel–lantai | 250 | 0,727 | 0,629 | 0,164 |
| FVM 5 mm | 100.000 | 0,732 | 0,644 | 0,155 |
| FVM 5 mm | 250 | 0,732 | 0,645 | 0,155 |
| FVM 5 mm, koreksi tepi | 100.000 | 0,727 | 0,635 | 0,161 |

Kontak acuan pada mesh 6 mm mengulang efek tepi yang dijelaskan di atas. Pada [FEM terstruktur](../17_Test_Logs/python_fem_udara_lantai_250.log) 12 dan 8 mm dengan langkah 10 s, puncaknya 0,6804 dan 0,6818 K. Nilai yang hampir sama antarmesh itu tetap terlalu rendah, jadi studi mesh kasar tidak menampakkan biasnya. Dengan 250 W/m²K, puncaknya 0,7209 dan 0,7206 K. Kontak udara–lantai 250 W/m²K menghilangkannya. Hasil FEM kemudian berbeda 0,1% pada puncak dan 0,8% pada rata-rata akhir terhadap FVM dengan koreksi tepi. Pada FVM, perubahan kontak itu menggeser suhu sel kurang dari 0,05%. Karena itu skrip ANSYS memakai 250 W/m²K. Hasil produksi FVM tidak diubah.

Data: [riwayat FEM](../11_Simulation_Results/Python_FEM_mesh_ANSYS), [log `study2`](../17_Test_Logs/python_fem_mesh_ansys_study2.log), dan [log kontak manual](../17_Test_Logs/python_fem_mesh_ansys_kontak_manual.log).

### Bias hasil produksi akibat tepi

| Skenario | Grid (mm) | Puncak tanpa / dengan koreksi (K) | Rata-rata akhir tanpa / dengan koreksi (K) |
|---|---:|---:|---:|
| S01_A | 5 | 0,732 / 0,727 | 0,644 / 0,635 |
| S01_B | 8 | 0,711 / 0,703 | 0,607 / 0,592 |
| T03_A | 8 | 14,169 / 13,969 | 12,878 / 12,623 |
| T03_B | 8 | 12,642 / 12,320 | 11,006 / 10,599 |

Hasil produksi **belum** memakai koreksi ini dan karenanya terlalu tinggi 0,7–2,6% pada puncak serta 1,5–3,8% pada rata-rata akhir. Bias ini jauh lebih kecil daripada pengaruh asumsi resistansi. Koreksi dihitung dari irisan 2D dengan lantai isotermal dan mengabaikan sudut tegak sel. Celah tepi pada alat juga tidak setajam model, sehingga koreksi ini adalah perbaikan numerik, bukan hasil ukur.

Perbedaan puncak A dan B pada S01 sekitar 0,021 K tanpa koreksi dan 0,023 K dengan koreksi. Beda sekecil itu tetap tidak dapat dipakai untuk menilai LHP. Ulangi dengan `python edge_study.py`, `python edge_3d.py S01_A 12,8 fem` dan `python cross_check.py S01_A 12,8 baseline` dari `18_Python_Solver`.

Tabel uji kode, uji silang FEM dengan kontak dimodifikasi, grid dan waktu S01_A serta sembilan riwayat berasal dari paket awal ruang kerja. Pada revisi ini S01_A dihitung ulang, FEM kontak acuan, penghalusan T03_A dan studi pendinginan dijalankan, seluruh riwayat diperiksa terhadap CSV, dan perbandingan NTC, model dua simpul serta visualisasi dibuat ulang.

## Perbandingan indikatif dengan NTC

Suhu probe sisi diselaraskan secara linier ke waktu rekaman tanpa ekstrapolasi. TT02, TT03, TT05 dan TT06 digunakan untuk S01. TT04 juga digunakan pada X05. Indeks kanal disandingkan dengan nomor sel sebagai hipotesis lokasi. Tanpa kepastian titik tempel, suhu lingkungan, isolasi sensor dan kalibrasi, **validasi eksperimen belum terpenuhi**. Nilai firmware dijadikan pembanding utama. Rekonstruksi kurva B3950 di CSV adalah analisis alternatif dengan pembagi ideal 10 kΩ dan suplai 5 V, tanpa klaim kalibrasi.

Untuk setiap kanal, acuan kenaikan adalah rata-rata 30 s pertama masing-masing seri. Galat e = prediksi − rekaman. RMSE = √mean(e²), MAE = mean(|e|), MBE = mean(e) dan maksimum = max(|e|). Galat kenaikan akhir membandingkan rata-rata kenaikan selama 30 s terakhir. Tabel berikut menyajikan galat kenaikan suhu berdasarkan firmware.

| Kanal S01 | Naik ukur (K) | Naik model (K) | RMSE (K) | MAE (K) | MBE (K) | Maks absolut (K) | Galat akhir (K) |
|---|---:|---:|---:|---:|---:|---:|---:|
| TT02 | −0,649 | 0,678 | 0,726 | 0,619 | 0,606 | 1,483 | 1,327 |
| TT03 | −0,562 | 0,680 | 0,716 | 0,612 | 0,593 | 1,436 | 1,242 |
| TT05 | −0,615 | 0,676 | 0,785 | 0,669 | 0,645 | 1,701 | 1,291 |
| TT06 | −0,664 | 0,654 | 0,834 | 0,688 | 0,646 | 1,951 | 1,318 |

Keempat kanal S01 menunjukkan penurunan sementara model memanas. Pada X05, kanal yang dipilih naik 13,50–22,43 K, jauh di atas hasil model 2,52–2,68 K. Penyebab selisih belum dapat dipisahkan. Alasannya dapat mencakup respons sensor, suhu sekitar, pemanasan sambungan, riwayat awal dan ketidakpastian resistansi sel. Menyetel parameter agar kurva berimpit tanpa data pendukung akan menutupi ketidakpastian ini. Metrik lengkap suhu dan kenaikan kedua sesi tersedia pada [perbandingan per kanal](perbandingan_NTC.csv).

## Membaca gambar dan menjalankan pemeriksaan

Kontur memakai skala seragam per kelompok pembanding S01_A–B, seluruh T01–T03 A–B, serta X05_A sendiri karena suhu acuan berbeda. Pada B, area jaket putih dikeluarkan dari komputasi. Snapshot persentase dan latar hotspot memakai interpolasi waktu antarbidang tersimpan untuk tampilan. Nilai dan lokasi puncak berasal dari riwayat tiap langkah. Animasi memperlihatkan bidang tersimpan dan mempertahankan bingkai akhir selama satu detik tambahan. Medan akhir memakai float32, sedangkan animasi menyimpan kenaikan float16. Gunakan CSV dan ringkasan numerik untuk analisis kuantitatif.

Dari akar proyek, jalankan `python 18_Python_Solver/check_results.py` untuk memeriksa data yang sudah tersedia tanpa cache. Untuk membuat ulang gambar, jalankan terlebih dahulu tahap skenario agar cache tersedia, lalu tahap studi dan gambar pada entry point utama. Hasil Python tidak membuktikan konvergensi mesh maupun langkah waktu model Mechanical yang terpisah.
