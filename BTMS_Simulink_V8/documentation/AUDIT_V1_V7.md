# Audit Simulink V1–V7

Semua versi dijalankan ulang di MATLAB R2025b Update 1 pada 29 Desember 2026, pada salinan terpisah. Arsip di `BTMS_Simulink_V1_V7` tidak diubah. Ketujuh tahap berstatus OK, dan metrik V5, V6, serta V7 sama dengan hasil arsip.

Arsip hanya berisi script pembangun. Berkas SLX dibuat saat script dijalankan.

## Tabel audit

| Versi | Fungsi | Kekurangan | Penyebab | Rekomendasi | Status di V8 |
|---|---|---|---|---|---|
| V1 | Rint dasar: arus, SOC, Ah, dan drop ohmik | Tidak menghitung tegangan terminal, daya, dan energi | Tabel OCV tidak tersedia | Pakai tabel OCV dengan status sumber | Selesai |
| V2 | Sama dengan V1, dengan penamaan berkas lebih aman | Bukan model baru; persamaannya identik dengan V1 | Revisi hanya pada nama berkas | Jangan melaporkan V1 dan V2 sebagai dua model | Selesai, dicatat |
| V3 | Rint dengan OCV–SOC pada 8,8; 13,2; dan 17,6 A | OCV ilustratif, 4 mΩ per sel adalah asumsi, pack dianggap satu sumber, beban berupa arus tetap | Belum ada uji OCV; beban belum dimodelkan sebagai resistor | Enam sel terpisah dan beban R | Selesai; V3 dipertahankan sebagai set TEORI |
| V4 | Memutar ulang rekaman Cell 3 | Memakai arus INA226 mentah 7,01 A, padahal load tester mengalirkan 8,80 A. Ah, Wh, dan hambatan ikut salah | Jalur ukur INA226 melemahkan sinyal; arus acuan tidak dipakai | Simpan arus mentah dan arus acuan secara terpisah | Selesai |
| V5 | Sensitivitas Rint 24 dan 181 mΩ | Hambatan 181 mΩ terlalu besar 1,255 kali karena arus mentah. Hambatan diambil dari sesi yang sama dengan pembandingnya. Kasus 24 mΩ hanya mencakup 31% rekaman | Arus mentah; data identifikasi dan uji tidak dipisah | Parameter dari sesi lain, cakupan dilaporkan | Selesai |
| V6 | LUT empiris enam sel dari Cell 3 | Tidak bergantung pada arus, sehingga gagal saat beban berubah (RMSE pack 945 mV pada S06). Memakai muatan dari arus mentah | LUT hanya fungsi muatan | Pisahkan OCV dan drop I·R | Selesai |
| V7 | Diagnostik sel minimum dan sel terlemah | Hanya mengolah hasil V6; tidak menguji tunda dan histeresis | Tidak ada logika proteksi | Tambahkan logika proteksi dan pengujiannya | Selesai |

## Kesalahan pembacaan data

| Temuan | Bukti | Perbaikan |
|---|---|---|
| Arus INA226 lebih kecil daripada arus acuan | Rasio 1,255–1,277 pada sesi load tester dan 1,57–1,58 pada sesi wirewound | `validation/ketidaksesuaian_arus.csv`; dua kolom arus disimpan terpisah |
| Satu faktor koreksi tidak berlaku untuk semua sesi | Faktor firmware 1,57903 menghasilkan galat sekitar +24 sampai +26% pada sesi load tester | Faktor per sesi di `CONFIG_V8`, dengan status sumbernya |
| Kolom CSV Data Streamer tidak berjudul | Berkas mentah | Urutan dibuktikan dengan hubungan antarkolom; impor berhenti bila kecocokan di bawah 98% |
| Baris rusak | 7 pada Cell 2, 3 pada Cell 3, 10 pada CELL4 | Ditolak dan dicatat di `datasets/processed/baris_ditolak.csv` |
| CSV dashboard S05 kehilangan sekitar 668 sampel | Dibandingkan dengan payload mentah S05 (tanpa celah) | V8 memakai payload mentah |

## Identitas rekaman

Nama `cell 2`, `cell 3`, dan `CELL4` **bukan jumlah resistor**. Arusnya konstan, sedangkan arus beban resistor turun mengikuti tegangan.

| Berkas | Identitas | Dasar |
|---|---|---|
| cell 2 | Sesi M2, load tester 8,80 A | JK BMS terputus saat pemutusan; INA226 6,893 A |
| cell 3 | Sesi M3, load tester 8,80 A | UVP pada 4554–4556 s; INA226 7,01 A |
| CELL4 | **Belum dipastikan** | Tidak cocok dengan M1–M4; INA226 6,46 A. Arus acuannya ditaksir dengan faktor M4 |
| S04, S05, S06 | Beban wirewound 1–3 resistor | Metadata dan payload repo BTMS |

Keterangan sesi M1–M6 berasal dari `BTMS_Proteus_Final/09_Documentation/Audit_PHASE00.md`.
