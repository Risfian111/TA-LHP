# Fluent (opsional)

Status: **NOT_RUN**. Tidak ada case, mesh fluida, atau hasil Fluent di folder ini.

Model termal V3 memakai konduktivitas efektif udara (konveksi celah dan radiasi) di dalam pack. Fluent baru diperlukan bila aliran udara, penguapan aseton, atau kerja LHP hendak dihitung. Data berikut belum ada:

| Data | Status |
|---|---|
| Volume dan tinggi isi aseton di evaporator | PENDING_DATA |
| Jenis sumbu: porositas, permeabilitas, jari-jari pori | PENDING_DATA |
| Suhu dan laju pendingin kondensor | PENDING_DATA |
| Tekanan kerja loop | PENDING_DATA |

Tanpa data itu, hasil Fluent tidak bisa disebut simulasi LHP yang tervalidasi. Kelompok B pada V3 hanya memakai koefisien parametrik h = 500 W/m²K.
