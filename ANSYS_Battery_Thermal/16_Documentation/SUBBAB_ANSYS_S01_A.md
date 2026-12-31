# Simulasi ANSYS Mechanical untuk Skenario S01-A

**Draf V1, sudah digantikan `V2/documentation/SUBBAB_SIMULASI_TERMAL_V2`.** Geometri di sini memakai celah antarsel 23 mm dari CAD lama.

**Catatan kerja, hapus setelah kolom ANSYS terisi.** Tanda … menunggu run ANSYS pada instalasi berlisensi resmi. Isi dari keluaran `bandingkan_ansys.py`, lalu cocokkan kalimat pembahasan dengan angkanya. Hasil `study2` tidak boleh dipakai karena hantaran kontaknya keliru.

## Metode

Skenario S01-A dihitung dengan analisis *Transient Thermal* pada ANSYS Mechanical. Geometri, material, dan panas masukan sama dengan solver volume hingga (FVM) Python. Mesh dan kondisi batas yang sama juga diselesaikan dengan solver elemen hingga (FEM) Python yang terpisah sebagai pembanding.

| Pengaturan | Nilai |
|---|---|
| Ukuran mesh | 6 mm, 97.186 simpul |
| Durasi | 1.242,8 s |
| Langkah waktu | Maksimum 5 s, Euler implisit |
| Panas masukan | I²R tiap sel, R = 4 mΩ (asumsi), arus terukur 25 Desember 2026 |
| Suhu awal dan lingkungan | 20,71 °C (asumsi) |
| Konveksi permukaan luar | 8 W/m²K |
| Kontak sel–lantai | 250 W/m²K |
| Kontak udara–lantai | 250 W/m²K |
| Kontak lainnya | 100.000 W/m²K |

Kontak udara–lantai dibuat sama dengan kontak sel–lantai agar hantaran di tepi dasar sel tidak ditaksir terlalu besar. Dengan 100.000 W/m²K, kenaikan suhu maksimum pada mesh 6 mm hanya 0,687 K, sedangkan solusi dengan tepi yang sudah konvergen memberi 0,727 K. Dengan 250 W/m²K, FEM Python pada mesh 6, 8, dan 12 mm memberi 0,721–0,727 K. Pada FVM, perubahan kontak ini menggeser suhu sel kurang dari 0,05%.

## Hasil

| Besaran | ANSYS | FEM Python, mesh sama | FVM Python |
|---|---:|---:|---:|
| Kenaikan suhu maksimum sel (K) | … | 0,727 | 0,732 |
| Kenaikan rata-rata keenam sel, akhir uji (K) | … | 0,629 | 0,644 |
| Kenaikan rata-rata evaporator, akhir uji (K) | … | 0,164 | 0,155 |
| Sel terpanas | … | Sel 3 | Sel 3 |

![Kenaikan suhu S01-A menurut FEM pada mesh ANSYS dan FVM Python](../14_Figures/G22_FEM_mesh_ANSYS_terhadap_FVM_S01_A.png)

## Pembahasan

FEM Python memberi suhu maksimum 21,44 °C pada sel 3, sekitar 1.163 s setelah uji dimulai. Beban dilepas pada sekitar 1.172 s, lalu sel mulai mendingin.

FEM dan FVM berbeda 0,6% pada kenaikan maksimum dan 2,3% pada kenaikan rata-rata sel. Bila tepi dasar sel pada FVM dikoreksi, selisihnya menjadi 0,1% dan 0,8%. Dua metode yang terpisah memberi hasil yang hampir sama, sehingga kesalahan numerik jauh lebih kecil daripada ketidakpastian resistansi internal sel.

Sampai akhir uji, panas 2.671 J pada hasil FEM terbagi sebagai berikut:

| Tujuan | Energi (J) | Bagian |
|---|---:|---:|
| Tersimpan di sel | 1.904 | 71,3% |
| Tersimpan di evaporator | 606 | 22,7% |
| Lepas ke lingkungan | 158 | 5,9% |
| Tersimpan di udara | 4 | 0,1% |

## Keterbatasan

1. Hanya skenario S01-A yang disiapkan untuk ANSYS.
2. Resistansi internal, koefisien konveksi, dan hantaran kontak masih berupa asumsi.
3. Kecocokan antarsolver hanya memeriksa perhitungan, bukan kesesuaian dengan alat.
4. Model belum tervalidasi. Pada S01, pembacaan NTC turun sekitar 0,6 K, sedangkan simulasi naik.
