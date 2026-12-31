"""Buat S01_A_ANSYS.dat: berkas input ANSYS (Mechanical APDL) yang lengkap untuk skenario S01_A.

  python buat_dat_ansys.py <ds.dat dasar> [keluaran.dat]

Dasarnya ds.dat yang ditulis ANSYS Mechanical 2024 R1 untuk proyek ini (mesh 6 mm, kontak manual). Yang diubah:
kontak udara-lantai 250 W/m2K, langkah waktu 5 s, judul, path, penyimpanan .db, dan bagian POST1 (post_dat.inp).
Di GUI model termuat lalu berhenti sebelum solve. Pada mode batch solve, rekap, dan gambar berjalan otomatis."""
import os, re, sys
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(ROOT, "18_Python_Solver"))
ACUAN = (0.7237, 0.6307, 0.1644)   # FEM Python pada mesh, kontak, dan langkah waktu yang sama: maksimum sel pada 40 waktu simpan, rata-rata sel akhir, evaporator akhir (K)


def buat(src, out):
    s = open(src, encoding="latin-1", newline="").read().replace("\r\n", "\n"); n0 = s.count("\n")
    def ganti(pola, baru, n=1):
        nonlocal s
        s, k = re.subn(pola, baru, s, flags=re.M)
        if k != n: raise SystemExit("Pola %r ditemukan %d kali, seharusnya %d. Berkas dasar tidak sesuai." % (pola, k, n))
    ganti(r"^! File used for geometry attach:.*\n", "! Disunting oleh 07_ANSYS_Mechanical/buat_dat_ansys.py: kontak udara-lantai 250 W/m2K, langkah 5 s, rekap, gambar.\n! GUI: File > Read Input from. Model termuat dan berhenti sebelum solve. Batch: solve dan rekap otomatis.\n")
    ganti(r"^\*DIM,_wb_\w+,string,248\n_wb_\w+\(1\) = '.*'\n", "", 3)
    ganti(r"^/title,.*$", "/title,S01_A pack LiFePO4 6S - eksperimen 25 Desember 2026")
    i = s.index('/com,*********** Create Contact "Contact Region 9" ***********'); j = s.index("/com,*********** Create Contact", i + 10)
    blok, k = re.subn(r"^(rmod,[ct]id,14,)100000\. ", r"\g<1>250.    ", s[i:j], flags=re.M)
    if k != 2: raise SystemExit("Kontak udara-lantai tidak ditemukan")
    s = s[:i] + blok + s[j:]
    ganti(r"^deltim,1,0\.1,1,OFF$", "deltim,5,1,5,OFF")
    ganti(r"^solve$", "save\nsolve")
    a = s.index("! ****** Begin Command Snippet ******"); b = s.index("! ****** End   Command Snippet ******")
    p = open(os.path.join(ROOT, "07_ANSYS_Mechanical", "post_dat.inp"), encoding="ascii").read()
    for k, v in enumerate(ACUAN, 1): p = p.replace("@A%d@" % k, "%.4f" % v)
    s = s[:a] + p + s[b:]
    ganti(r"^/wb,file,end .*$", "/wb,file,end               ! done with WB generated input\nfinish\n/exit,nosave")
    if re.search(r"[A-Za-z]:\\", s): raise SystemExit("Masih ada path komputer pada berkas")
    open(out, "w", encoding="latin-1", newline="").write(s.replace("\n", "\r\n")); print("%s | %.1f MB | %d baris (dasar %d)" % (out, os.path.getsize(out) / 1e6, s.count("\n"), n0))


def periksa(path):
    """Bandingkan isi berkas dengan data proyek: kontak, material, beban panas, konveksi, dan waktu."""
    import json, fem_mesh_ansys as F
    d = F.read_deck(path); t = [p["tcc"] for p in d["pairs"]]; assert not any(p["otomatis"] for p in d["pairs"]) and t.count(250.) == 7 and t.count(1e5) == 13, t
    s = open(path, encoding="latin-1").read(); P = json.load(open(os.path.join(ROOT, "02_Material_Properties", "material_parameters.json"))); M = P["materials"]
    for i, nama in re.findall(r"^!.*,\t(\w+),\tmatid,\t(\d+)$", s, re.M) and [(int(b), a) for a, b in re.findall(r"^!.*,\t(\w+),\tmatid,\t(\d+)$", s, re.M)]:
        v = {k: float(x) for k, x in re.findall(r"^MP,(\w+),%d,([\d.]+)," % i, s, re.M) if k != "UVID"}; m = M[nama]
        for k, x in (("DENS", m["rho"]), ("C", m["cp"]), ("KXX", m.get("kx", m.get("k"))), ("KYY", m.get("ky")), ("KZZ", m.get("kz"))): assert x is None or v[k] == x, (i, nama, k)
    c = np.genfromtxt(os.path.join(ROOT, "05_Thermal_Inputs", "Eksperimen", "S01_2_Wirewound_Thermal_Input.csv"), delimiter=",", names=True); beda = []
    for i, no in enumerate(re.findall(r"^bfe,\w+,hgen,,%_loadvari(\d+)%", s, re.M)):
        x = [float(v) for q in re.findall(r"^\*TAXIS,_loadvari%s\(\d+\),1,(.*)$" % no, s, re.M) for v in q.split(",")]; y = [float(v) for v in re.findall(r"^_loadvari%s\(\d+,1,1\) = (.*)$" % no, s, re.M)]
        q = c["q_Cell%d_Wm3" % (i + 1)]; assert len(x) == len(y) == len(c); beda.append((abs(np.array(x) - c["Time_s"]).max(), abs(np.array(y) - q).max() / q.max()))
    assert len(beda) == 6 and max(b[0] for b in beda) < 1e-3 and max(b[1] for b in beda) < 1e-4, beda
    assert re.search(r"^sf,all,conv,%g\.,20\.71$" % P["h_external_W_m2K"], s, re.M) and re.search(r"^tunif,20\.71$", s, re.M) and re.search(r"^time,1242\.782$", s, re.M)
    print("PERIKSA LULUS: 20 kontak manual (7 x 250, 13 x 100000), 22 material, 6 beban panas x %d waktu (beda relatif maks %.1e), konveksi, suhu awal, waktu akhir" % (len(c), max(b[1] for b in beda)))


if __name__ == "__main__":
    if len(sys.argv) < 2: sys.exit(__doc__)
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, "07_ANSYS_Mechanical", "S01_A_ANSYS.dat"); buat(sys.argv[1], out); periksa(out)
