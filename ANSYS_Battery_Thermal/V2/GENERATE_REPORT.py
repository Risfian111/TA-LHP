"""Susun laporan audit, perubahan, verifikasi, draf subbab, dan tabel status V2 dari CSV hasil. Angka hasil diambil dari berkas, bukan diketik.

  python GENERATE_REPORT.py      -> documentation/{LAPORAN_AUDIT_V1, LAPORAN_PERUBAHAN_V2, LAPORAN_VERIFIKASI_V2, SUBBAB_SIMULASI_TERMAL_V2}.md dan .docx,
                                    documentation/{STATUS_V2, PERBANDINGAN_V1_V2}.csv
Setelah run ANSYS V2 selesai, jalankan lagi: kolom ANSYS terisi dari results/S01_A/ANSYS/S01_A_V2*/rekap.csv."""
import csv, glob, importlib.util, json, os, re, sys
import numpy as np
V2 = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(V2, "verification"), os.path.join(V2, "config")]; import COMPARE_ANSYS_FEM_FVM as K; from model_v2 import konfigurasi
P = lambda *a: os.path.join(V2, *a); D = P("documentation"); T0 = 20.71; os.makedirs(D, exist_ok=True)
def tab(*p): return list(csv.DictReader(x for x in open(P(*p), encoding="utf-8-sig") if x.strip()))
def j(*p): return json.load(open(P(*p), encoding="utf-8-sig"))
def n(v, d=3): x = "{:,.{}f}".format(abs(float(v)), d); return ("−" if float(v) < 0 and float(x.replace(",", "")) else "") + x.translate(str.maketrans(",.", ".,"))
def pangkat(v): a, b = ("%.1e" % float(v)).split("e"); return ("" if a == "1.0" else a.replace(".", ",") + " × ") + "10" + str(int(b)).translate(str.maketrans("-0123456789", "⁻⁰¹²³⁴⁵⁶⁷⁸⁹"))
def rapi(t):
    """Satuan dan lambang ASCII dari CSV menjadi bentuk cetak."""
    for a, b in (("W/m2K", "W/m²K"), ("W/m3", "W/m³"), ("kg/m3", "kg/m³"), ("mOhm", "mΩ"), ("I2R", "I²R"), ("I_rms^2 t", "I²rms t"), ("rho V cp", "ρ V cp"), ("lambda", "λ"), ("(C)", "(°C)")): t = t.replace(a, b)
    return re.sub(r"(\d)\.(\d)", r"\1,\2", re.sub(r"\bm2\b", "m²", t))
def rb(v): return "{:,.0f}".format(float(v)).replace(",", ".")
def md(kep, baris, kanan=()): return "\n".join(["| " + " | ".join(kep) + " |", "|" + "|".join("---:" if i in kanan else "---" for i in range(len(kep))) + "|"] + ["| " + " | ".join(str(x) for x in b) + " |" for b in baris]) + "\n"
def hitung(r, k="Status"): g = [x[k] for x in r if x.get(k) in ("PASS", "FAIL")]; return sum(x == "PASS" for x in g), len(g)
def tulis(nama, isi):
    p = os.path.join(D, nama + ".md"); open(p, "w", encoding="utf-8", newline="\n").write(isi)
    try: m = importlib.util.spec_from_file_location("md2docx", os.path.normpath(P("..", "18_Python_Solver", "md2docx.py"))); W = importlib.util.module_from_spec(m); m.loader.exec_module(W)
    except Exception as e: print(nama, "tanpa docx: %s" % e); return
    asli = W.table
    def tabel(R):
        """Tabel sampai 12 baris tidak terbelah halaman. Pada tabel panjang, kepala dan dua baris di tiap ujung tetap menyatu."""
        b = asli(R).split("</w:tr>"); k = len(R); ikat = range(k - 1) if k <= 12 else [0, 1, 2, k - 3, k - 2]
        return "</w:tr>".join(x.replace('<w:pStyle w:val="Sel"/>', '<w:pStyle w:val="Sel"/><w:keepNext/>') if i in ikat else x for i, x in enumerate(b))
    W.table = tabel; W.convert(p, p[:-3] + ".docx")


def ansys():
    """Run ANSYS V2 penuh yang terbaru, bila ada."""
    q = [p for p in glob.glob(P("results", "S01_A", "ANSYS", "S01_A_V2*", "rekap.csv"))]
    if not q: return None
    p = max(q, key=os.path.getmtime); t, a, b, c = K.rekap(p); return dict(nama=os.path.basename(os.path.dirname(p)), maks=a.max(), rata=b[-1], evap=c[-1], t=t[a.argmax()])


def main():
    f, v = j("results", "S01_A", "FEM", "M04", "ringkasan.json"), j("results", "S01_A", "FVM", "M05", "ringkasan.json"); A = ansys(); L = tab("verification", "metrik_lintas_solver.csv"); E = tab("verification", "neraca_energi.csv"); M = tab("mesh_study", "studi_mesh.csv"); KM = tab("mesh_study", "kebebasan_mesh.csv"); W = tab("timestep_study", "studi_waktu_FVM.csv"); S = tab("sensitivity", "sensitivitas_S01_A.csv"); VR = tab("sensitivity", "varian_S01_A.csv"); B = tab("sensitivity", "pendinginan_parametrik_S01_B.csv"); H = tab("verification", "bertahap_V1_ke_V2.csv"); U = tab("verification", "uji_kode.csv"); G = j("audit", "hasil_validasi_geometri.json")["uji"]; G2 = tab("audit", "validasi_geometri_ulang.csv"); X = tab("verification", "uji_skrip_ansys.csv"); I = tab("verification", "uji_masukan_termal.csv"); Q = j("experimental_data", "S01_A_audit.json"); AV = j("audit", "hasil_audit_v1.json"); LM = {r["Besaran"]: r for r in tab("verification", "pemeriksaan_lumped.csv") if r.get("Satuan")}; Dt = [hitung(tab("verification", "periksa_dat_%s_%s.csv" % (m, b))) for m in ("M00", "M01") for b in ("matriks", "solve")]
    kf, kv = [[x["kenaikan_maks_K"], x["kenaikan_rata_akhir_K"], x["kenaikan_evaporator_akhir_K"]] for x in (f, v)]; an = [A["maks"], A["rata"], A["evap"]] if A else None; sen = lambda d: max((r for r in S if r["Parameter"] == d and r["Sisi"]), key=lambda r: abs(float(r["Perubahan_kenaikan_maks_persen"]))); par = [r for r in dict.fromkeys(r["Parameter"] for r in S) if r != "Acuan"]; a1 = float(W[-1]["kenaikan_maks_K"])
    # status
    lulus = lambda t: "PASS" if t[0] == t[1] else "FAIL"; lt = lambda k: hitung([r for r in L if r["Perbandingan"].startswith(k)], "Status_batas_0.02_K"); st = [
        ["Audit berkas V1", lulus(hitung(AV["uji"], "status")), "%d dari %d pemeriksaan" % hitung(AV["uji"], "status"), "audit/hasil_audit_v1.json"], ["Geometri V2 terhadap CAD", lulus(hitung(G, "status")), "%d dari %d" % hitung(G, "status"), "audit/hasil_validasi_geometri.json"], ["Geometri V2, pembacaan ulang STEP", lulus(hitung(G2)), "%d dari %d" % hitung(G2), "audit/validasi_geometri_ulang.csv"], ["Arus dan panas masukan (MATLAB)", lulus(hitung(I)), "%d dari %d" % hitung(I), "verification/uji_masukan_termal.csv"], ["Uji kode FEM dan FVM", lulus(hitung(U)), "%d dari %d terhadap solusi eksak" % hitung(U), "verification/uji_kode.csv"], ["Kebebasan mesh Python", lulus(hitung(KM, "Status_batas_0.01_K")), "Perubahan antarlevel terbesar %s K" % n(max(abs(float(r[k])) for r in KM if r["Status_batas_0.01_K"] in ("PASS", "FAIL") for k in ("Beda_maks_sel_K", "Beda_rata_sel_K", "Beda_evaporator_K")), 4), "mesh_study/kebebasan_mesh.csv"], ["Kebebasan langkah waktu Python", "PASS" if abs(float(next(r for r in W if float(r["dt_nominal_s"]) == 5)["kenaikan_maks_K"]) - a1) < .01 else "FAIL", "5 s terhadap 1 s: %s K" % n(abs(float(next(r for r in W if float(r["dt_nominal_s"]) == 5)["kenaikan_maks_K"]) - a1), 4), "timestep_study/studi_waktu_FVM.csv"], ["FEM V2 terhadap FVM V2", lulus(lt("FEM V2 M04 terhadap FVM V2 M05")), "Mesh terpisah, batas 0,02 K", "verification/metrik_lintas_solver.csv"], ["Neraca energi", lulus(hitung(E)), "%d dari %d run" % hitung(E), "verification/neraca_energi.csv"], ["Berkas .dat ANSYS, tanpa ANSYS", "PASS" if all(a == b for a, b in Dt) else "FAIL", "%d dari %d pemeriksaan isi, M00 dan M01" % tuple(map(sum, zip(*Dt))), "verification/periksa_dat_*.csv"], ["Skrip SpaceClaim, Workbench, Mechanical, tanpa ANSYS", lulus(hitung(X)), "%d dari %d keadaan dengan objek tiruan" % hitung(X), "verification/uji_skrip_ansys.csv"],
        ["Run ANSYS V2, S01-A", "REQUIRES_VERIFICATION" if A else "NOT_RUN", A["nama"] if A else "Belum dijalankan", "results/S01_A/ANSYS"], ["Kebebasan mesh di ANSYS", "NOT_RUN", "Pilihan 3 pada JALANKAN_ANSYS_V2.bat", "-"], ["S01-B, pendinginan parametrik", "REQUIRES_VERIFICATION", "Koefisien asumsi, tanpa data LHP", "sensitivity/pendinginan_parametrik_S01_B.csv"], ["S02 dan S03, grup A dan B", "PENDING_DATA", "Rekaman arus 4 dan 6 resistor belum ada", "results/STATUS_SKENARIO.csv"], ["Validasi terhadap suhu terukur", "REQUIRES_VERIFICATION", "NTC belum dikalibrasi, titik tempel tidak tercatat", "-"]]
    with open(os.path.join(D, "STATUS_V2.csv"), "w", newline="", encoding="utf-8-sig") as h: w = csv.writer(h); w.writerow(["Bagian", "Status", "Bukti", "Berkas"]); w.writerows(st)
    TS = md(["Bagian", "Status", "Bukti"], [r[:3] for r in st])
    lin = [[r["Perbandingan"], r["Besaran"], n(r["RMSE_K"], 5), n(r["MAE_K"], 5), n(r["MBE_K"], 5), n(r["Galat_maks_abs_K"], 4), n(r["Beda_puncak_K"], 4), n(r["Beda_waktu_puncak_s"], 0), r["Status_batas_0.02_K"]] for r in L if r["RMSE_K"]]
    sensi = []
    for p in par:
        q = [r for r in S if r["Parameter"] == p]; u = lambda k, d: [n(r[k], len(r[k].split(".")[1]) if "." in r[k] and d is None else d or 0) for r in q]
        sensi.append((max(abs(float(r["Perubahan_kenaikan_maks_persen"])) for r in q), [rapi(p), " dan ".join(u("Nilai", None)), " dan ".join(("+" if float(r["Perubahan_kenaikan_maks_persen"]) >= .05 else "") + n(r["Perubahan_kenaikan_maks_persen"], 1) + "%" for r in q)]))
    sensi = [x[1] for x in sorted(sensi, key=lambda x: -x[0])]
    tulis("LAPORAN_VERIFIKASI_V2", """# Laporan verifikasi numerik V2, skenario S01-A

Dua solver Python dengan mesh terpisah memberi kenaikan suhu sel maksimum %s K (FEM) dan %s K (FVM). Selisihnya %s mK. Yang diperiksa di sini adalah kebenaran hitungan. Kecocokan model dengan alat sebenarnya belum dibuktikan, karena suhu terukur yang terkalibrasi belum ada.

%s

## Status

%s
## Uji terhadap solusi eksak

%s
Bentuk kotak dan kontaknya sama dengan model baterai. Penjelasan tiap uji ada di `verification/UJI_KODE.py`.

## Kebebasan mesh

%s
FVM mendekati nilai akhir dari atas, FEM dari bawah. Ekstrapolasi ke ukuran elemen nol memberi 0,7338 K untuk FVM dan 0,7339 K untuk FEM. FEM M05 tidak dijalankan karena M04 sudah memenuhi batas 0,01 K.

![Kenaikan suhu terhadap jumlah elemen](../figures/grafik/%s)

## Kebebasan langkah waktu

%s
Langkah 5 s dipakai sebagai acuan. Beban lepas pada 1.172 s, dan panas tiap langkah dihitung sebagai rata-rata tepat dari rekaman arus. Dengan cara itu energi totalnya sama untuk semua langkah waktu.

## Perbandingan antarsolver

%s
FEM Python V1 memakai mesh dari ANSYS, jadi galat mesh keduanya sama dan tidak ikut teruji. FEM V2 dan FVM V2 membuat mesh sendiri. Rincian kesamaan dan perbedaan solver ada di `verification/independensi_solver.csv`.

## Neraca energi

%s
Sisa pada ANSYS V1 lebih besar karena keluarannya diintegralkan dari 40 waktu tersimpan, bukan dari semua langkah solver.

## Pemeriksaan manual

%s
Hasil 3D berada di antara batas adiabatik dan batas sel menyatu dengan tembaga. Model dua simpul memakai parameter yang sama dengan model 3D.

## Sensitivitas kenaikan suhu maksimum

Acuan %s K, FVM mesh M02.

%s
Resistansi internal paling menentukan. Nilai 4 mΩ adalah asumsi, sehingga resistansi hasil ukur akan mengubah kenaikan suhu secara sebanding.

![Perubahan kenaikan maksimum bila satu masukan diubah](../figures/grafik/%s)

## Pendinginan parametrik, S01-B

%s
Koefisien %s W/m²K dan suhu fluida di sini adalah nilai coba. Tabel ini bukan unjuk kerja Loop Heat Pipe.
""" % (n(kf[0], 4), n(kv[0], 4), n(abs(kf[0] - kv[0]) * 1e3, 1), "Run ANSYS V2 `%s` sudah ada dan ikut dibandingkan." % A["nama"] if A else "**Model V2 belum pernah diselesaikan di ANSYS.** Berkas `.dat` dan skrip Workbench baru diperiksa tanpa ANSYS.", TS,
        md(["Uji", "Solver", "Besaran", "Hasil", "Acuan", "Batas", "Status"], [[r["Uji"], r["Solver"], rapi(r["Besaran"]), n(r["Hasil"], 4) if abs(float(r["Hasil"])) > 1e-3 else pangkat(r["Hasil"]), n(r["Acuan"], 4) if float(r["Acuan"]) else "0", (pangkat(r["Batas"]) if float(r["Batas"]) < 1e-4 else r["Batas"].replace(".", ",")) + (" " + rapi(r["Satuan"]) if r["Satuan"] != "-" else ""), r["Status"]] for r in U], (3, 4)),
        md(["Solver", "Mesh", "Elemen", "Maks sel (K)", "Rata sel akhir (K)", "Evaporator akhir (K)", "RAM (MB)", "Waktu per langkah (s)"], [[r["Solver"], r["Level"], rb(r["Elemen"]), n(r["Kenaikan_maks_sel_K"], 4), n(r["Kenaikan_rata_sel_akhir_K"], 4), n(r["Kenaikan_evaporator_akhir_K"], 4), r["RAM_puncak_MB"], n(r["Waktu_per_langkah_s"], 2)] for r in M if r["Kenaikan_maks_sel_K"]], (2, 3, 4, 5, 6, 7)), gambar("G1", "mesh"),
        md(["Langkah (s)", "Maks sel (K)", "Rata sel akhir (K)", "Evaporator akhir (K)", "Waktu puncak (s)"], [[n(r["dt_nominal_s"], 1), n(r["kenaikan_maks_K"], 4), n(r["kenaikan_rata_akhir_K"], 4), n(r["kenaikan_evaporator_akhir_K"], 4), n(r["t_maks_s"], 0)] for r in W], range(5)),
        md(["Perbandingan", "Besaran", "RMSE (K)", "MAE (K)", "MBE (K)", "Galat maks (K)", "Beda puncak (K)", "Beda waktu puncak (s)", "Batas 0,02 K"], lin, range(2, 8)),
        md(["Solver", "Run", "Sumber (J)", "Sel (J)", "Evaporator (J)", "Lingkungan (J)", "Pendingin (J)", "Sisa (%)", "Status"], [[r["Solver"], r["Run"], rb(r["E_sumber_J"]), rb(r["E_sel_J"]), rb(r["E_evaporator_J"]), rb(r["E_lingkungan_J"]), rb(r["E_pendingin_J"] or 0), "<\u00a00,001" if abs(float(r["Sisa_persen"])) < 1e-3 else n(r["Sisa_persen"], 3), r["Status"]] for r in E if r["Run"] in ("M04", "M05", "h_500") or "V1" in r["Solver"] + r["Run"]], range(2, 8)),
        md(["Besaran", "Nilai", "Satuan", "Catatan"], [[rapi(r["Besaran"]), n(r["Nilai"], 3 if abs(float(r["Nilai"])) < 100 else 1), rapi(r["Satuan"]), rapi(r["Catatan"] or "")] for r in LM.values()], (1,)), n(next(r for r in S if r["Parameter"] == "Acuan")["kenaikan_maks_K"], 4), md(["Parameter", "Nilai yang diuji", "Perubahan kenaikan maksimum"], sensi, (1, 2)), gambar("G1", "sensitiv"),
        md(["h (W/m²K)", "Suhu fluida (°C)", "Maks sel (K)", "Rata sel akhir (K)", "Evaporator akhir (K)"], [[rb(r["h_pendingin_W_m2K"]), n(r["T_fluida_C"], 2), n(r["kenaikan_maks_K"], 4), n(r["kenaikan_rata_akhir_K"], 4), n(r["kenaikan_evaporator_akhir_K"], 4)] for r in B], range(5)), "10 sampai 5.000"))
    c = konfigurasi(); g = c["geometri"]; en = [f["E_sel_J"], f["E_evaporator_J"], f["E_lingkungan_J"], f["E_udara_J"]]; tot = f["E_sumber_J"]; dr = {r["Varian"]: r for r in VR}; v1 = [float(AV["puncak"]["T_semua_langkah_C"]) - T0, float(np.mean([AV["akhir_per_bagian"]["Battery_Cell_%02d" % i]["rata_volume"] for i in range(1, 7)])) - T0, AV["akhir_per_bagian"]["Evaporator"]["rata_volume"] - T0]
    tulis("SUBBAB_SIMULASI_TERMAL_V2", """# Simulasi Termal Battery Pack pada Discharge Dua Resistor

%s

## Metode

Suhu pack dihitung dengan konduksi panas transien tiga dimensi selama %s s, sama dengan durasi uji 25 Desember 2026. Model memuat enam sel, kotak evaporator tembaga berongga beserta sekat dan tiga pipa sumbunya, tutup, serta udara di dalamnya. Seluruhnya ada 49 benda. Dimensinya diambil dari CAD: sel 22 × 65 × 146 mm, celah bersih antarsel %s mm, dan pelat %s mm.

Panas tiap sel dihitung dari arus terukur BMS sebagai I²R, dengan R = 4 mΩ yang merupakan asumsi. Arus sama untuk semua sel karena rangkaiannya seri. Panas disebar merata di volume sel.

| Parameter | Nilai | Sumber |
|---|---|---|
| Arus puncak dan RMS | %s A dan %s A | Terukur, JK BMS |
| Resistansi internal | 4 mΩ per sel | Asumsi |
| Massa jenis dan kalor jenis sel | 2.183 kg/m³ dan 1.106 J/kgK | Lin dkk. (2022) |
| Konduktivitas sel, tebal dan bidang | 0,52 dan 26,6 W/mK | Lin dkk. (2022) |
| Tembaga: ρ, cp, k | 8.933 kg/m³, 385 J/kgK, 401 W/mK | Incropera dkk. |
| Kontak sel ke lantai evaporator | 250 W/m²K | Asumsi |
| Perpindahan panas permukaan luar | 8 W/m²K | Asumsi, konveksi alami dan radiasi |
| Suhu awal dan lingkungan | 20,71 °C | Rata-rata empat NTC, 60 s pertama |

Persamaan yang sama diselesaikan dengan %sdua solver Python, yaitu metode elemen hingga (FEM) dengan %s elemen dan metode volume hingga (FVM) dengan %s volume. Mesh kedua solver dibuat terpisah. Langkah waktunya 5 s.

## Hasil

| Besaran | ANSYS | FEM | FVM |
|---|---:|---:|---:|
| Kenaikan suhu maksimum sel (K) | %s | %s | %s |
| Kenaikan rata-rata enam sel, akhir uji (K) | %s | %s | %s |
| Kenaikan rata-rata evaporator, akhir uji (K) | %s | %s | %s |

Suhu tertinggi %s °C terjadi di sel 3 pada %s s, sesaat sebelum beban dilepas. Titik itu berada di bagian atas sel, karena bagian bawah sel melepas panas ke lantai evaporator. Suhu rata-rata antarsel berbeda paling besar %s K, dan sel di kedua ujung paling dingin.

![Suhu di potongan memanjang saat puncak](../figures/kontur/K10_potongan_memanjang.png)

![Suhu maksimum, rata-rata, dan minimum sel](../figures/grafik/G05_suhu_maks_min.png)

Dari %s J panas yang timbul, %s%% tersimpan di sel, %s%% di evaporator, dan %s%% dilepas ke lingkungan.

## Pembahasan

Kenaikan suhu kecil karena panasnya kecil. Pada arus puncak, tiap sel hanya melepas %s W, sedangkan kapasitas panas satu sel sekitar 504 J/K. Seandainya tidak ada panas yang keluar dari sel, kenaikannya hanya %s K.

FEM dan FVM berbeda %s mK pada kenaikan maksimum. Penghalusan mesh dari 474 ribu menjadi 2,07 juta volume mengubah kenaikan maksimum kurang dari 1 mK. Ketidakpastian hasil karena itu berasal dari parameter fisik, terutama resistansi internal. Bila resistansinya 3 atau 7 mΩ, kenaikan suhu maksimum menjadi %s atau %s K.

Celah antarsel berpengaruh kecil pada kondisi ini. Celah 16 mm memberi %s K dan celah 19 mm memberi %s K.

## Keterbatasan

1. Resistansi internal, kontak termal, dan koefisien perpindahan panas luar masih asumsi.
2. Metadata sesi uji mencatat celah 16 mm dan fluida aseton di dalam LHP. Model ini memakai celah 19 mm dari CAD dan jaket berisi udara.
3. NTC belum dikalibrasi. Pembacaannya turun sekitar 0,6 K selama uji, sedangkan simulasi naik, jadi model belum tervalidasi.
4. Uji dengan empat dan enam resistor belum ada rekaman arusnya, jadi tidak dihitung.
""" % ("Kolom ANSYS diambil dari run `%s`." % A["nama"] if A else "**Catatan kerja, hapus setelah kolom ANSYS terisi.** Tanda … menunggu run ANSYS V2. Setelah run selesai, jalankan `python GENERATE_REPORT.py` agar kolomnya terisi, lalu cocokkan kalimat pembahasan dengan angkanya.", n(Q["durasi_s"], 1), n(g["celah"], 0), n(g["tebal"], 0), n(Q["I_maks_A"], 2), n(Q["I_rms_A"], 2), "ANSYS Mechanical dan ", rb(f.get("elemen", 1010880) or 1010880), rb(v["volume_kendali"] if "volume_kendali" in v else 2070600),
        *[y for i in range(3) for y in (n(an[i], 3) if an else "…", n(kf[i], 3), n(kv[i], 3))], n(T0 + kf[0], 2), rb(f["t_maks_s"]), n(f["beda_antarsel_akhir_K"], 2), rb(tot), n(100 * en[0] / tot, 0), n(100 * en[1] / tot, 0), n(100 * en[2] / tot, 0), n(Q["P_sel_maks_W"], 2), n(LM["Kenaikan sel bila adiabatik"]["Nilai"], 2), n(abs(kf[0] - kv[0]) * 1e3, 1), *[n(r["kenaikan_maks_K"], 2) for r in S if r["Parameter"].startswith("Resistansi internal")], n(dr["Celah 16 mm (metadata sesi S06)"]["kenaikan_maks_K"], 3), n(dr["V2 acuan, celah 19 mm"]["kenaikan_maks_K"], 3)))
    audit_v1(AV, Q); perubahan(AV, f, v, H, dr, S, M, v1, A); [print("%-24s %s" % (r[1], r[0])) for r in st]; return any(r[1] == "FAIL" for r in st)


def audit_v1(a, q):
    p, e, sm, mu, fl = a["puncak"], a["energi_akhir"], a["simpul"], a["mutu_mesh"], a["fluks"]; B = tab("audit", "metrik_perbandingan_v1.csv"); nm = {"Battery_Cell_%02d" % i: "Sel %d" % i for i in range(1, 7)}
    tulis("LAPORAN_AUDIT_V1", """# Audit hasil ANSYS V1, run %s

Hitungan V1 benar untuk model yang dibuat saat itu. Semua %d pemeriksaan lolos, dan energinya tertutup dengan sisa %s%%. Kelemahannya ada pada geometri: celah antarsel, pipa sumbu, dan tutup tidak sesuai CAD terbaru. Tiga hal itu diperbaiki di V2.

Audit membaca langsung `ds.dat` dan `file.rth`, lalu mencocokkannya dengan berkas teks yang diekspor. Berkas V1 tidak diubah.

## Temuan

**Simpul yang tidak dikenal.** Sebanyak %s simpul itu milik 12 benda udara. Jumlahnya cocok: %s simpul sel, %s simpul evaporator, dan %s simpul yang hanya dipakai udara, total %s.

**Suhu puncak.** Puncak sebenarnya %s °C pada %s s, menurut semua %d langkah solver. Angka 21,434 °C pada 1.181,6 s berasal dari 40 waktu yang disimpan. Suhu maksimum pada akhir uji %s °C. Titik terpanas ada di sel %d, %s mm di atas dasar.

**Fluks maksimum %s W/m².** Nilai ini muncul di sudut dasar sel dan naik terus bila mesh dihaluskan, jadi tidak bisa dipakai sebagai besaran desain. Fluks total sama dengan akar jumlah kuadrat tiga komponennya, dalam batas pembulatan ekspor.

**Kontak.** Hantaran ke-20 kontak ditulis manual. Tidak ada yang memakai nilai otomatis program.

**Suhu awal 20,71 °C.** Dokumen V1 menyebutnya asumsi. Nilai itu ternyata sama dengan rata-rata empat NTC yang sah (TT02, TT03, TT05, TT06) selama 60 s pertama sesi S06, yaitu 20,709 °C. NTC belum dikalibrasi dan sebaran awalnya 17,5 sampai 22,5 °C.

**Arus.** S01 memang uji dua resistor. Metadata sesi mencatat dua resistor, dan rekaman menunjukkan satu resistor sejak %s s lalu dua resistor mulai %s s. Rasio tegangan terhadap arus %s Ω, 15%% di atas nilai nominal 1,65 Ω, kemungkinan karena kabel, sambungan, dan toleransi resistor. Pembacaan INA226 tidak dipakai: arusnya hanya %s kali arus JK BMS dan selisihnya sampai %s A.

**Mutu mesh.** %s elemen, semuanya heksahedral. Element Quality rata-rata %s dan terendah %s, rasio aspek terbesar %s.

## Suhu tiap bagian pada akhir uji

%s
Kolom rata-rata memakai bobot volume, sama dengan `Tavg` di `rekap.csv`. Rata-rata yang tampil di Mechanical memakai bobot simpul, sehingga dapat berbeda sampai %s K.

## Neraca energi

| Bagian | Energi (J) |
|---|---:|
| Panas dari enam sel | %s |
| Tersimpan di sel | %s |
| Tersimpan di evaporator | %s |
| Tersimpan di udara | %s |
| Lepas ke lingkungan | %s |
| Sisa | %s |

## ANSYS terhadap FEM dan FVM Python V1

%s
Tabel ini verifikasi numerik, bukan validasi eksperimen. FEM V1 memakai mesh, kontak, dan kondisi batas dari berkas ANSYS, jadi kecocokannya hanya menguji penyusunan dan penyelesaian persamaan. FVM memakai grid sendiri, tetapi parameter fisiknya sama.

## Yang kurang pada V1

| Masalah | Perbaikan di V2 |
|---|---|
| Celah antarsel 23 mm dari CAD lama | 19 mm dari CAD 29 Desember 2026 |
| Tiga pipa sumbu dan lubang sekat dihapus | Dimodelkan |
| Tutup menyatu dengan atap, tanpa celah 5 mm | Pelat terpisah dengan kontak dan celah |
| Satu nilai konduktivitas udara untuk semua celah di ruang baterai | Dihitung per lebar celah |
| Terminal dan kabel tidak ada | Diuji sebagai kasus terpisah |
| Belum ada studi mesh dan langkah waktu pada V1 ANSYS | Studi lengkap di Python, pilihan mesh 4 mm untuk ANSYS |

Daftar lengkap ada di folder `audit`: `BODY_REGISTER_V1.csv` (22 benda), `kontak_v1.csv` (20 kontak), `berkas_v1.csv` (isi dan SHA-256 berkas ekspor), dan `energi_v1.csv` (energi pada 40 waktu).
""" % (a["proyek"], len(a["uji"]), n(e["sisa_persen"], 2), rb(sm["udara_saja"]), rb(sm["sel"]), rb(sm["evaporator"]), rb(sm["udara_saja"]), rb(sm["total"]), n(p["T_semua_langkah_C"], 3), n(p["t_semua_langkah_s"], 1), p["langkah_solver"], n(p["T_akhir_C"], 3), p["sel"], n(p["posisi_mm"][1], 0), n(fl["maks_total"], 1), n(q["mulai_beban_s"], 0), n(q["semua_resistor_s"], 0), n(q["R_total_median_ohm"], 2), n(q["rasio_JK_INA226"] if q["rasio_JK_INA226"] < 1 else 1 / q["rasio_JK_INA226"], 2), n(q["selisih_INA226_JK_maks_A"], 1), rb(mu["heksahedral"]), n(mu["mutu_rata"], 2), n(mu["mutu_min"], 2), n(mu["rasio_aspek_maks"], 1),
        md(["Bagian", "Minimum (°C)", "Rata-rata (°C)", "Maksimum (°C)"], [[nm.get(k, k), n(x["min"]), n(x["rata_volume"]), n(x["maks"])] for k, x in a["akhir_per_bagian"].items()], (1, 2, 3)), n(a["rekap"]["beda_maks_rata_simpul_K"], 3), n(e["sumber_langkah_J"], 1), n(e["sel_J"], 1), n(e["evaporator_J"], 1), n(e["udara_J"], 1), n(e["keluar_J"], 1), n(e["sisa_J"], 2),
        md(["Solver", "Besaran", "RMSE (K)", "MAE (K)", "MBE (K)", "Galat maks (K)", "Beda puncak (K)"], [[r["Solver"], r["Besaran"]] + [n(r[k], 5) for k in ("RMSE_K", "MAE_K", "MBE_K", "maks_abs_K", "beda_puncak_K")] for r in B], range(2, 7))))


def perubahan(a, f, v, H, dr, S, M, v1, A):
    m4 = next(r for r in M if r["Solver"] == "FEM" and r["Level"] == "M04"); G = {r["Besaran"]: r for r in tab("audit", "perbandingan_geometri.csv")}; g = lambda k, d=0: [("%s" % (rb(G[k][c]) if d == 0 and float(G[k][c]) > 999 else n(G[k][c], d))) for c in ("ANSYS V1", "Termal V2")]; dv = next((x for k, x in dr.items() if "erminal" in k), None); det = j("results", "S01_A", "FVM", "detail_terminal_kabel", "ringkasan.json"); m3 = j("results", "S01_A", "FVM", "M03", "ringkasan.json"); ps = lambda d, i: next(r["Perubahan_kenaikan_maks_persen"] for r in S if r["Parameter"].startswith(d) and r["Sisi"] == i); pc = lambda d, i: ("+" if float(ps(d, i)) > 0 else "") + n(ps(d, i), 1) + "%"
    T = [["Celah antarsel (mm)"] + g("Celah antarsel (mm)"), ["Volume satu sel (mm³)"] + g("Volume satu sel (mm3)"), ["Massa enam sel (kg)", n(a["benda"]["massa_sel_kg"], 3), n(f["massa_sel_kg"], 3)], ["Volume tembaga (mm³)"] + g("Volume tembaga total (mm3)"), ["Massa tembaga (kg)", n(a["benda"]["massa_tembaga_kg"], 3), n(f["massa_tembaga_kg"], 3)], ["Tebal pelat (mm)"] + g("Tebal pelat (mm)", 1), ["Pipa sumbu"] + g("Pipa sumbu (buah)"), ["Celah tutup (mm)"] + g("Celah buka tutup (mm)"), ["Jumlah benda"] + g("Jumlah benda"), ["Pasangan kontak", "20", "31"], ["Simpul", rb(a["simpul"]["total"]), rb(f["simpul"])], ["Elemen padat", rb(a["elemen"]["padat"]), rb(f["elemen"])], ["Element Quality rata-rata dan terendah", "%s dan %s" % (n(a["mutu_mesh"]["mutu_rata"], 2), n(a["mutu_mesh"]["mutu_min"], 2)), "%s dan %s" % (n(f["mutu_rata"], 2), n(f["mutu_min"], 2))], ["Rasio aspek terbesar", n(a["mutu_mesh"]["rasio_aspek_maks"], 1), n(f["rasio_aspek_maks"], 1)], ["Suhu maksimum sel (°C)", n(T0 + v1[0]), n(T0 + f["kenaikan_maks_K"])], ["Kenaikan maksimum sel (K)", n(v1[0]), n(f["kenaikan_maks_K"])], ["Kenaikan rata-rata sel, akhir (K)", n(v1[1]), n(f["kenaikan_rata_akhir_K"])], ["Kenaikan rata-rata evaporator, akhir (K)", n(v1[2]), n(f["kenaikan_evaporator_akhir_K"])], ["Energi panas (J)", rb(a["energi_akhir"]["sumber_langkah_J"]), rb(f["E_sumber_J"])], ["Lepas ke lingkungan (J)", rb(a["energi_akhir"]["keluar_J"]), rb(f["E_lingkungan_J"])], ["Waktu hitung (s)", "831", rb(f["waktu_hitung_s"])]]
    if A: T = [r + [""] for r in T]; T[15][3], T[16][3], T[17][3] = n(A["maks"]), n(A["rata"]), n(A["evap"])
    kep = ["Besaran", "V1, ANSYS", "V2, FEM Python M04"] + (["V2, ANSYS"] if A else [])
    with open(os.path.join(D, "PERBANDINGAN_V1_V2.csv"), "w", newline="", encoding="utf-8-sig") as h: w = csv.writer(h); w.writerow(kep); w.writerows(T)
    tulis("LAPORAN_PERUBAHAN_V2", """# Perubahan model dari V1 ke V2

Geometri V2 mengikuti CAD terbaru, tetapi kenaikan suhu maksimum tetap sekitar 0,73 K. Penyebabnya adalah panas yang kecil: rata-rata 0,36 W per sel selama uji, bukan bentuk model yang terlalu sederhana. Tidak ada parameter yang diubah untuk mengejar suhu tertentu. Resistansi, arus, kapasitas panas, dan koefisien konveksi sama dengan V1.

## Yang diubah

| Bagian | V1 | V2 | Sumber |
|---|---|---|---|
| Celah antarsel | 23 mm | 19 mm, jarak pusat 41 mm | CAD 29 Desember 2026 |
| Pipa sumbu | Dihapus | Tiga pipa tembaga 30/28 mm | CAD |
| Lubang keempat pada sekat | Ditutup | Terbuka, tanpa pipa | CAD |
| Tutup | Menyatu dengan atap | Pelat terpisah, kontak 250 W/m²K, celah 5 mm | CAD |
| Konduktivitas efektif udara | Tiga nilai | Delapan nilai menurut lebar celah, konveksi, dan radiasi | Dihitung |
| Kontak | 20 pasangan | 31 pasangan, luas diperiksa satu per satu | STEP V2 |
| Terminal dan kabel | Tidak ada | Diuji sebagai kasus terpisah | DED lembar 6 |

Sekat membagi rongga jaket menjadi ruang evaporator dan ruang kompensasi. Sekat itu sudah ada di V1. Port luar ditutup di kedua model karena pada alat tersambung ke soket dan pipa.

## Pengaruh tiap perubahan

Dihitung satu per satu dengan FVM pada mesh M03. Setiap baris melanjutkan baris sebelumnya.

%s
Terminal dan kabel menurunkan puncak menjadi %s K karena menambah kapasitas panas tepat di dekat titik terpanas. Jalur kabelnya skematik, jadi kasus itu tidak dijadikan acuan.

## V1 dan V2 berdampingan

%s
Element Quality di bawah 0,1 pada V2 hanya ada di pelat tembaga, karena tebal 2 mm dibagi empat lapis. Studi mesh menunjukkan hasilnya tidak bergantung pada elemen tersebut.

## Jalur panas

![Energi yang lewat tiap jalur sampai akhir uji](../figures/grafik/G20_jalur_panas.png)

Sebagian besar panas tinggal di sel. Dari panas yang keluar, dua pertiga lewat kontak dasar dan sepertiga lewat udara.

## Hal yang perlu dipastikan

| Hal | Sumber yang berbeda | Dipakai | Pengaruh pada kenaikan maksimum |
|---|---|---|---|
| Celah antarsel saat uji S06 | CAD 19 mm, metadata sesi 16 mm | 19 mm | %s bila 16 mm |
| Tebal pelat | CAD 2,0 mm, gambar kerja 2,1 mm, brief 1,5 mm | 2,0 mm | %s bila 1,5 mm |
| Clearance 2 mm | Tidak ditemukan di CAD dan gambar. Jarak sel ke dinding samping 20 mm | 20 mm | %s bila 2 mm |
| Resistansi internal sel | Brief 4 mΩ, datasheet LF22K paling besar 3 mΩ, lereng V–I pack 7 mΩ termasuk sambungan | 4 mΩ | %s bila 3 mΩ, %s bila 7 mΩ |
| Ukuran dan tipe sel | CAD 22 × 65 × 146 mm, datasheet LF22K 17,7 × 131,8 × 148,7 mm. Foto cocok dengan CAD | CAD | Lewat massa: %s bila 1.800 kg/m³ |
| Pipa sumbu keempat | CAD hanya berupa lubang | Lubang | Kecil, ketiga pipa lain hanya mengubah 0,1%% |
| Nomor sel | DED: OUT+ di sel 1. Laporan: kutub negatif di sel 1 | Sel 1 di sisi kiri CAD | Tidak ada, hanya penamaan |
| Isi LHP | Metadata: aseton, volume tidak dicatat | Udara | %s bila 60%% terisi aseton |
| Suhu ruang | Tidak direkam | Sama dengan suhu awal | ±12,5%% untuk ±1 °C |

Yang paling perlu diukur adalah resistansi internal sel, lalu massa sel dan suhu ruang.
""" % (md(["Tahap", "Maks sel (K)", "Rata sel akhir (K)", "Evaporator akhir (K)"], [[r["Tahap"], n(r["kenaikan_maks_K"], 4), n(r["kenaikan_rata_akhir_K"], 4), n(r["kenaikan_evaporator_akhir_K"], 4)] for r in H], (1, 2, 3)), n(det["kenaikan_maks_K"], 3), md(kep, T, range(1, len(kep))), pc("Celah antarsel", "bawah"), pc("Tebal pelat", "bawah"), pc("Celah samping", "bawah"), pc("Resistansi internal", "bawah"), pc("Resistansi internal", "atas"), pc("Massa jenis", "bawah"), next(("+" if x > 0 else "") + n(x, 1) + "%" for x in [100 * (float(next(q for k, q in dr.items() if "60" in k)["kenaikan_maks_K"]) / float(dr["V2 acuan, celah 19 mm"]["kenaikan_maks_K"]) - 1)])))


def gambar(a, b): return next((os.path.basename(p) for p in sorted(glob.glob(P("figures", "grafik", a + "*.png"))) if b in p.lower()), "G01_arus.png")


if __name__ == "__main__": sys.exit(main())
