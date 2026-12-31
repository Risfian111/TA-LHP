# S01-A: 2 resistor, tanpa pendinginan aktif

**Status: tersedia, dari arus terukur** (uji 25 Desember 2026, sesi BTMS S06; satu lalu dua resistor; 1.243 s).

- Hasil solver Python: [../Python_FVM/S01_A](../Python_FVM/S01_A)
- Hasil FEM Python pada mesh ANSYS: [../Python_FEM_mesh_ANSYS](../Python_FEM_mesh_ANSYS)
- Pembanding teoretis yang terpisah: [../Python_FVM/T01_A](../Python_FVM/T01_A)
- Hasil ANSYS V1 dengan geometri lama: run `S01_A_20261230_234220`, lolos pemeriksaan, lihat [auditnya](../../V2/documentation/LAPORAN_AUDIT_V1.md)
- `study2` tidak sah karena hantaran kontaknya keliru, lihat [statusnya](../Mechanical/study2_S01_A/STATUS.md)
- Model terbaru: [V2](../../V2/documentation/PANDUAN_V2.md). Run ANSYS V2 `S01_A_V2_6mm_20261231_083953` selesai, kebebasan mesh di ANSYS belum diuji
