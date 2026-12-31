"""Uji kedua solver V2 terhadap solusi yang diketahui, pada bentuk kotak baterai yang sebenarnya.

  python verification/UJI_KODE.py              -> verification/uji_kode.csv (semua uji, dijalankan serentak)
  python verification/UJI_KODE.py --uji 2      satu uji saja

FVM memakai mesh M01. FEM memakai mesh yang lebih kasar untuk uji transien dan M01 untuk uji tambal.

1. Moda peluruhan 3D ortotropik: seluruh kotak bermaterial sama, suhu awal cos cos cos, dinding adiabatik. Solusi: exp(-lambda t).
   Model FEM yang sama dipakai untuk uji tambal (patch): medan linear harus menghasilkan residu nol di semua simpul dalam.
2. Benda serbasama (lumped): konduktivitas sangat besar, sumber tetap, konveksi luar. Solusi: P/(hA) (1 - exp(-hA t/C)) dalam bentuk Euler implisit.
3. Dua massa dengan kontak: sel dan tembaga serbasama, udara dihilangkan. Solusi: rekursi Euler implisit 2 x 2.
   Acuannya menganggap tiap benda isotermal, jadi k buatan harus besar: selisih FVM turun sebanding 1/k (3,1; 1,6; 0,39; 0,08 mK pada
   k = 2,5e4; 5e4; 2e5; 1e6). Sisa 1,5 mK pada FEM berasal dari tepi celah tutup yang terikat ke tembaga pada mesh kasar.
4. Pelat 1D dengan sumber dan konveksi: orde ketelitian ruang FVM dari tiga grid.
"""
import csv, os, subprocess, sys, time
import numpy as np
V2 = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [os.path.join(V2, d) for d in ("config", "python_fvm", "python_fem")]; OUT = []; t0 = time.time(); D = os.path.join(V2, "verification"); KEPALA = ["Uji", "Solver", "Besaran", "Hasil", "Acuan", "Selisih", "Batas", "Satuan", "Status"]


def catat(uji, solver, besaran, hitung, acuan, batas, satuan):
    e = abs(hitung - acuan); ok = e <= batas; OUT.append([uji, solver, besaran, "%.8g" % hitung, "%.8g" % acuan, "%.3g" % e, "%.3g" % batas, satuan, "PASS" if ok else "FAIL"]); print("%-4s %-28s %-4s %-34s %.7g  acuan %.7g  selisih %.2e (batas %.1e)" % (OUT[-1][-1], uji, solver, besaran, hitung, acuan, e, batas), flush=True)


if "--uji" not in sys.argv:
    p = [subprocess.Popen([sys.executable, os.path.abspath(__file__), "--uji", str(i), "--utas", "3"]) for i in (1, 2, 3, 4)]; kode = [q.wait() for q in p]; rows = []
    for i in (1, 2, 3, 4):
        f = os.path.join(D, "_uji_%d.csv" % i); rows += list(csv.reader(open(f, encoding="utf-8")))if os.path.exists(f) else [["Uji %d" % i, "", "tidak selesai", "", "", "", "", "", "FAIL"]]
        if os.path.exists(f): os.remove(f)
    with open(os.path.join(D, "uji_kode.csv"), "w", newline="", encoding="utf-8-sig") as f: w = csv.writer(f); w.writerow(KEPALA); w.writerows(rows)
    g = sum(r[-1] != "PASS" for r in rows); print("%d pemeriksaan, %d FAIL, %.0f s" % (len(rows), g, time.time() - t0)); sys.exit(bool(g or any(kode)))

import numba
numba.set_num_threads(min(int(sys.argv[sys.argv.index("--utas") + 1]) if "--utas" in sys.argv else 4, numba.config.NUMBA_NUM_THREADS)); NO = int(sys.argv[sys.argv.index("--uji") + 1])
import model_v2 as mv, jalankan_fvm as V, fem as F
from fvm import Model, Langkah
KASAR = {"h": 22.0, "dinding": 1, "sel": 9.0, "atas": 15.0, "udara_dinding": 15.0}; lv = mv.konfigurasi()["mesh"]["M01"]; G = mv.Geo(mv.konfigurasi()); L = np.array([2 * G.X, G.ytop + G.t, 2 * G.Z]) * 1e-3; o = np.array([-G.X, -G.t, -G.Z]) * 1e-3; A = 2 * (L[0] + L[2]) * L[1] + L[0] * L[2]; kt = lambda v: {"kontak.sel_lantai_W_m2K": v, "kontak.udara_lantai_W_m2K": v, "kontak.tutup_cincin_W_m2K": v}


def ganti(K, RC):
    f = lambda c, G: (K, RC); V.material = f; F.material = f


def uji1():
    c = mv.konfigurasi({**kt(1e5), "batas.h_luar_W_m2K": 1e-9}); k3 = np.array([2.0, 5.0, 9.0]); rc = 2.0e6; ganti(np.tile(k3[:, None], (1, mv.NB)), np.full(mv.NB, rc)); lam = (k3 * (np.pi / L) ** 2).sum() / rc; n = 20; dt = 0.7 / lam / n; be = (1 + lam * dt) ** -n
    moda = lambda x, y, z: np.cos(np.pi * (x - o[0]) / L[0]) * np.cos(np.pi * (y - o[1]) / L[1]) * np.cos(np.pi * (z - o[2]) / L[2])
    m = V.bangun(c, lv); s = Langkah(m, dt, 20.71, 1e-9, bidang=m.bidang); f0 = moda(m.c[0][:, None, None], m.c[1][None, :, None], m.c[2][None, None]); s.x[1:-1, 1:-1, 1:-1] = f0; s.lama[:] = s.x
    for _ in range(n): s.maju(0.0)
    catat("Peluruhan ortotropik 3D", "FVM", "amplitudo pada t = 0,7/lambda", float((s.T * f0 * m.vol).sum() / (f0 ** 2 * m.vol).sum()), be, 5e-3, "-")
    M = F.ModelFEM(c, KASAR); s = F.LangkahFEM(M, dt, 1e-9); f0 = moda(*M.X.T); s.u[:] = f0; s.lama[:] = f0; C1 = np.asarray(M.C.sum(1)).ravel()
    for _ in range(n): s.maju(np.zeros(6))
    catat("Peluruhan ortotropik 3D", "FEM", "amplitudo pada t = 0,7/lambda", float((s.u * f0 * C1).sum() / (f0 ** 2 * C1).sum()), be, 1e-2, "-")
    # Uji tambal: K u untuk u linear, sumbangan konveksi dikeluarkan, simpul rangkap dijumlahkan
    del s, m; M = F.ModelFEM(c, lv); a = np.array([3.0, -7.0, 11.0]); u = M.X @ a; r = M.A @ u - c["batas"]["h_luar_W_m2K"] * (M.H @ u); N0 = M.n2 * (M.nx + 1); r0 = r[:N0].copy()
    for d in M.d[1:]: j = np.flatnonzero(d >= N0); r0[j] += r[d[j]]
    X = M.X[:N0] * 1e3; e = 1e-4; luar = (abs(abs(X[:, 0]) - G.X) < e) | (abs(abs(X[:, 2]) - G.Z) < e) | (abs(X[:, 1] + G.t) < e) | (abs(X[:, 1] - G.ytop) < e); skala = abs(k3 * a).max() * (8e-3) ** 2
    catat("Uji tambal medan linear", "FEM", "residu simpul dalam / fluks elemen", float(abs(r0[~luar]).max() / skala), 0.0, 1e-6, "-")
    muka = np.zeros(N0); np.add.at(muka, (M.nx * M.n2 + M.Q).ravel(), F.q4(M.P, M.Q)[0].sum(2).ravel()); t = (abs(X[:, 0] - G.X) < e) & ~((abs(abs(X[:, 2]) - G.Z) < e) | (abs(X[:, 1] + G.t) < e) | (abs(X[:, 1] - G.ytop) < e))
    catat("Uji tambal medan linear", "FEM", "galat fluks normal muka x+ relatif", float(abs(r0[t] / (k3[0] * a[0] * muka[t]) - 1).max()), 0.0, 1e-6, "-")


def uji2():
    c = mv.konfigurasi(kt(1e7)); C0 = 2.0e5; ganti(np.full((3, mv.NB), 5e4), np.full(mv.NB, C0)); h = c["batas"]["h_luar_W_m2K"]; Ct = C0 * L.prod(); P = 3.0; dt = 60.0; n = 20; y = 0.0
    for _ in range(n): y = (y * Ct / dt + 6 * P) / (Ct / dt + h * A)
    m = V.bangun(c, lv); s = Langkah(m, dt, 20.71, 1e-10, bidang=m.bidang); w = np.where((m.body >= 1) & (m.body <= 6), m.vol / m.geo.v_sel, 0.0) * P
    for _ in range(n): s.maju(w)
    catat("Benda serbasama", "FVM", "kenaikan rata-rata setelah 1200 s", float((s.T * m.C).sum() / m.C.sum()), y, 5e-4 * y, "K"); catat("Benda serbasama", "FVM", "luas konveksi", m.bc["luar"]["A"], A, 1e-9, "m2")
    M = F.ModelFEM(c, KASAR); s = F.LangkahFEM(M, dt, 1e-10); C1 = np.asarray(M.C.sum(1)).ravel()
    for _ in range(n): s.maju(np.full(6, P))
    catat("Benda serbasama", "FEM", "kenaikan rata-rata setelah 1200 s", float((s.u * C1).sum() / C1.sum()), y, 5e-4 * y, "K"); catat("Benda serbasama", "FEM", "luas konveksi", M.A_luar, A, 1e-9, "m2"); catat("Benda serbasama", "FEM", "kapasitas panas total", float(C1.sum()), Ct, 1e-6 * Ct, "J/K")


def uji3():
    c = mv.konfigurasi({"kontak.udara_lantai_W_m2K": 1e-6, "kontak.tutup_cincin_W_m2K": 1e6}); K = np.full((3, mv.NB), 1e-6); RC = np.full(mv.NB, 1.0); K[:, mv.SEL] = 1e6; RC[mv.SEL] = 2183 * 1106.; K[:, mv.CU] = 1e6; RC[mv.CU] = 8933 * 385.; ganti(K, RC); h, hc = c["batas"]["h_luar_W_m2K"], c["kontak"]["sel_lantai_W_m2K"]; Ak = 6 * 22e-3 * 65e-3; dt = 60.0; n = 20; P = 3.0

    def dua(Cs, Cc, Ac):                             # Ac: luas konveksi tembaga; celah tutup berisi udara tanpa konduksi
        B = np.array([[Cs / dt + hc * Ak, -hc * Ak], [-hc * Ak, Cc / dt + hc * Ak + h * Ac]]); v = np.zeros(2)
        for _ in range(n): v = np.linalg.solve(B, np.array([Cs, Cc]) / dt * v + [6 * P, 0])
        return v
    Ac = A - (2 * G.cx) * (2 * G.cz - (G.g["tutup_z1"] - G.g["tutup_z0"])) * 1e-6
    m = V.bangun(c, lv); s = Langkah(m, dt, 20.71, 1e-10, bidang=m.bidang); sel = (m.body >= 1) & (m.body <= 6); cu = np.isin(m.body, mv.CU); y = dua(float(m.C[sel].sum()), float(m.C[cu].sum()), Ac); w = np.where(sel, m.vol / m.geo.v_sel, 0.0) * P
    for _ in range(n): s.maju(w)
    catat("Dua massa dengan kontak", "FVM", "kenaikan sel setelah 1200 s", float((s.T * m.C)[sel].sum() / m.C[sel].sum()), y[0], 2e-3 * y[0], "K"); catat("Dua massa dengan kontak", "FVM", "kenaikan tembaga setelah 1200 s", float((s.T * m.C)[cu].sum() / m.C[cu].sum()), y[1], 2e-3 * y[1], "K")
    M = F.ModelFEM(c, KASAR); s = F.LangkahFEM(M, dt, 1e-10); Cs, Cc = M.cb[mv.SEL].sum(), M.cb[mv.CU].sum(); y = dua(Cs, Cc, Ac)
    for _ in range(n): s.maju(np.full(6, P))
    catat("Dua massa dengan kontak", "FEM", "kenaikan sel setelah 1200 s", float(M.cb[mv.SEL].sum(0) @ s.u / Cs), y[0], 2e-3 * y[0], "K"); catat("Dua massa dengan kontak", "FEM", "kenaikan tembaga setelah 1200 s", float(M.cb[mv.CU].sum(0) @ s.u / Cc), y[1], 2e-3 * y[1], "K")


def uji4():
    Lx, kk, hh, qv = 0.05, 0.52, 20.0, 2000.0; er = []
    for N in (8, 16, 32):
        x = np.linspace(0, Lx, N + 1); m = Model(x, np.array([0, .01]), np.array([0, .01]), np.ones((N, 1, 1), int), np.full((3, 2), kk), np.full(2, 2e6)); m.konveksi("luar", hh, 20.0, [(0, m.tepi(0, 1))]); s = Langkah(m, np.inf, 20.0, 1e-13); s.maju(qv * m.vol); er.append(abs(s.T.ravel() - (qv * Lx / hh + qv / (2 * kk) * (Lx ** 2 - m.c[0] ** 2))).max())
    catat("Pelat 1D tunak dengan sumber", "FVM", "orde ruang teramati", float(np.log2(er[1] / er[2])), 2.0, 0.1, "-"); catat("Pelat 1D tunak dengan sumber", "FVM", "galat maksimum, 32 volume", er[2], 0.0, 0.01, "K")


{1: uji1, 2: uji2, 3: uji3, 4: uji4}[NO]()
with open(os.path.join(D, "_uji_%d.csv" % NO), "w", newline="", encoding="utf-8") as f: csv.writer(f).writerows(OUT)
