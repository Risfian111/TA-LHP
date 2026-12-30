"""Periksa berkas .dat ANSYS V2 tanpa ANSYS.

  python verification/PERIKSA_DAT.py mechanical/S01_A_V2_M01.dat --bagian matriks     rakit K, C, kontak, konveksi, beban HANYA dari isi berkas, bandingkan dengan FEM V2
  python verification/PERIKSA_DAT.py mechanical/S01_A_V2_M01.dat --bagian solve       selesaikan sistem dari berkas itu dengan pembebanan cara ANSYS, lalu jalankan bagian POST1 dengan apdl_mini

Matriks elemen dihitung dengan rutin V1 (18_Python_Solver/fem_mesh_ansys.py) yang sudah dibandingkan dengan hasil ANSYS sebenarnya."""
import csv, json, os, re, sys, time
import numpy as np, scipy.sparse as sp
V2 = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [os.path.join(V2, "python_fem"), os.path.join(V2, "config"), os.path.join(os.path.dirname(V2), "18_Python_Solver")]
from fem_mesh_ansys import hex_mats, quad_gauss
OUT = []


def cek(n, ok, bukti): OUT.append([n, "PASS" if ok else "FAIL", bukti]); print("%-4s %-52s %s" % (OUT[-1][1], n, bukti), flush=True)


def baca(path):
    """Baca berkas .dat menjadi struktur data. Tidak memakai informasi lain."""
    L = open(path, encoding="latin-1").read().split("\n"); L = [l.rstrip("\r") for l in L]; D = dict(padat=[], kontak=[], mp={}, tabel_t=[], tabel_q=[], cm={}, L=L); i = 0; n = len(L); pil = set(); sek = None; tid = cid = None

    def blok(i, kol): j = i; 
    def ambil(i):
        j = i
        while not L[j].startswith("-1"): j += 1
        return np.array([[int(l[k:k + 9]) for k in range(0, len(l), 9)] for l in L[i:j]]), j
    while i < n:
        l = L[i]; q = [a.strip() for a in l.split("!")[0].split(",")]; c = q[0].lower()
        if c == "nblock":
            N = int(q[3]); a = np.array([[float(l[9 + 20 * k:29 + 20 * k]) for k in range(3)] for l in L[i + 2:i + 2 + N]]); no = np.array([int(l[:9]) for l in L[i + 2:i + 2 + N]]); assert L[i + 2 + N].startswith("-1") and (no == np.arange(1, N + 1)).all(); D["X"] = a; i += 2 + N
        elif l.startswith("/com,***"): sek = l
        elif c == "eblock":
            e, i = ambil(i + 2)
            if q[1] == "19": assert len(e) == int(q[4]) and (e[:, 8] == 8).all(); D["padat"].append((re.search(r'"(.*)"', sek).group(1), e[0, 1], e[0, 0], e[:, 11:19], e[:, 10])); assert (e[:, :4] == e[0, 0]).all()
            elif "Konveksi" in sek: assert len(e) == int(q[4]); D["surf"] = e
            else: assert len(e) == int(q[4]); D["kontak"][-1]["blok"].append(e)
        elif c == "*set" and q[1] == "tid": tid = int(q[2])
        elif c == "*set" and q[1] == "cid": cid = int(q[2]); D["kontak"].append(dict(nama=re.search(r'"(.*)"', sek).group(1), tid=tid, cid=cid, blok=[], keyo={}, r={}))
        elif c == "keyo": D["kontak"][-1]["keyo"][int(q[2])] = int(q[3])
        elif c == "rmod": D["kontak"][-1]["r"][int(q[2])] = float(q[3])
        elif c == "mp": D["mp"].setdefault(int(q[2]), {})[q[1]] = float(q[3])
        elif c == "*taxis": D["tabel_t"] += [float(v) for v in q[3:]]
        elif c.startswith("qsel(") and "=" in l: D["tabel_q"].append(float(l.split("=")[1]))
        elif c == "esel": a = int(q[4]) if q[1].lower() in ("s", "a") else 0; b = int(q[5]) if len(q) > 5 else a; pil = set() if q[1].lower() == "all" else (set() if q[1].lower() == "s" else pil) | set(range(a, b + 1))
        elif c == "cm" and q[2] == "elem": D["cm"][q[1].upper()] = set(pil)
        elif c == "sf": D["h"], D["Tinf"] = float(q[3]), float(q[4])
        elif c == "bfe": D.setdefault("bfe", []).append(q[1].upper())
        elif c in ("tunif", "time"): D[c] = float(q[1])
        elif c == "deltim": D["dt"] = float(q[1])
        elif c == "outres" and q[1] == "nsol": D["nset"] = -int(q[2])
        i += 1
    return D


def rakit(D):
    X = D["X"]; n = len(X); I, J, K, M = [], [], [], []; F = np.zeros((6, n)); vol = {}; V_e = []; mp = D["mp"]
    for nama, ty, mat, e, _ in D["padat"]:
        m = mp[mat]; e = e - 1; Ke, Me, Fe, V = hex_mats(X[e], np.array([m["KXX"], m["KYY"], m["KZZ"]]), m["DENS"] * m["C"]); I.append(np.repeat(e, 8, 1).ravel().astype(np.int32)); J.append(np.tile(e, (1, 8)).ravel().astype(np.int32)); K.append(Ke.ravel()); M.append(Me.ravel()); vol[nama] = V.sum(); V_e.append(V)
        if nama.startswith("Battery"): F[int(nama[-2:]) - 1] = np.bincount(e.ravel(), Fe.ravel(), n)
    I, J = np.concatenate(I), np.concatenate(J); Kt = sp.coo_matrix((np.concatenate(K), (I, J)), (n, n)).tocsr(); C = sp.coo_matrix((np.concatenate(M), (I, J)), (n, n)).tocsr(); kon = []
    for p in D["kontak"]:
        a, b = p["blok"]; assert (a[:, 1] == p["cid"]).all() and (b[:, 1] == p["tid"]).all() and (a[:, 2] == p["cid"]).all() and (b[:, 2] == p["cid"]).all(); a, b = a[:, 5:9] - 1, b[:, 5:9] - 1; key = lambda v: [tuple(r) for r in np.round(X[v] * 1e7).astype(np.int64)]; peta = dict(zip(key(np.unique(b)), np.unique(b))); t = np.array([[peta.get(k, -1) for k in key(r)] for r in a]); assert t.min() >= 0
        sama = sorted(map(tuple, np.sort(t, 1))) == sorted(map(tuple, np.sort(b, 1))); N, A = quad_gauss(X[a]); q = np.einsum("eg,gi,gj->eij", A, N, N) * p["r"][14]
        for r_, c_, s in ((a, a, 1), (t, t, 1), (a, t, -1), (t, a, -1)): Kt = Kt + sp.coo_matrix((s * q.ravel(), (np.repeat(r_, 4, 1).ravel(), np.tile(c_, (1, 4)).ravel())), (n, n)).tocsr()
        kon.append(dict(nama=p["nama"], luas=float(A.sum()), tcc=p["r"][14], sama=sama, kontak=a, target=b, keyo=p["keyo"]))
    s = D["surf"][:, 5:9] - 1; N, A = quad_gauss(X[s]); H = sp.coo_matrix((np.einsum("eg,gi,gj->eij", A, N, N).ravel(), (np.repeat(s, 4, 1).ravel(), np.tile(s, (1, 4)).ravel())), (n, n)).tocsr(); hs = np.bincount(s.ravel(), (A @ N).ravel(), n)
    return Kt + D["h"] * H, C, F, hs, vol, V_e, kon, A.sum()


def luar(X, muka, E):
    """Benar bila setiap muka bernormal keluar dari satu elemen padat yang memuatnya."""
    n = len(X); inc = sp.coo_matrix((np.ones(E.size), (np.repeat(np.arange(len(E)), 8), E.ravel())), (len(E), n)).tocsr(); fm = sp.coo_matrix((np.ones(muka.size), (np.repeat(np.arange(len(muka)), 4), muka.ravel())), (len(muka), n)).tocsr(); P = (fm @ inc.T).tocoo(); k = P.data == 4
    if not (np.bincount(P.row[k], minlength=len(muka)) == 1).all(): return False
    el = np.zeros(len(muka), int); el[P.row[k]] = P.col[k]; p = X[muka]; v = np.cross(p[:, 2] - p[:, 0], p[:, 3] - p[:, 1]); return bool((np.einsum("ij,ij->i", v, p.mean(1) - X[E[el]].mean(1)) > 0).all())


def matriks(D, path, skenario, level):
    from fem import ModelFEM, konfigurasi, SEL, CU, NAMA
    c = konfigurasi(json.load(open(os.path.join(V2, "config", "scenarios.json"), encoding="utf-8"))["skenario"][skenario]["ubah"]); K, C, F, hs, vol, V_e, kon, Al = rakit(D); m = ModelFEM(c, c["mesh"][level]); pk = np.flatnonzero(m.pakai); E = np.vstack([p[3] for p in D["padat"]]) - 1; X = D["X"]; G = m.G
    cek("Jumlah simpul dan elemen sama dengan mesh FEM", len(X) == len(pk) and len(E) == m.elemen, "%d simpul, %d elemen padat, %d benda" % (len(X), len(E), len(D["padat"]))); cek("Nomor elemen unik dan semua simpul terpakai", len(np.unique(np.concatenate([p[4] for p in D["padat"]] + [b[:, 0] for q in D["kontak"] for b in q["blok"]] + [D["surf"][:, 0]]))) == len(E) + sum(len(b) for q in D["kontak"] for b in q["blok"]) + len(D["surf"]) and len(np.unique(E)) == len(X), "total %d elemen" % (len(E) + sum(len(b) for q in D["kontak"] for b in q["blok"]) + len(D["surf"])))
    d = lambda P, Q: abs(P - Q).max() / abs(Q).max(); cek("Matriks konduksi + kontak + konveksi = FEM V2", d(K, m.A[pk][:, pk]) < 1e-7, "selisih relatif maks %.1e" % d(K, m.A[pk][:, pk])); cek("Matriks kapasitas panas = FEM V2", d(C, m.C[pk][:, pk]) < 1e-7, "selisih relatif maks %.1e" % d(C, m.C[pk][:, pk]))
    v = c["material"]["LFP_Cell_Effective"]; dC = (F / G.v_sel); cek("Vektor panas per watt = FEM V2", abs(dC - m.fsel[:, pk]).max() < 1e-7 * abs(m.fsel).max(), "selisih maks %.1e" % abs(dC - m.fsel[:, pk]).max()); cek("Volume sel 208,78 cm3", max(abs(vol["Battery_Cell_%02d" % i] / G.v_sel - 1) for i in range(1, 7)) < 1e-7, "%.4f cm3 per sel" % (vol["Battery_Cell_01"] * 1e6))
    cek("Kontak: muka kontak dan target berimpit", all(k["sama"] for k in kon), "%d pasangan" % len(kon)); cek("Kontak: normal kontak dan target keluar dari bendanya", all(luar(X, k["kontak"], E) and luar(X, k["target"], E) for k in kon), "kaidah tangan kanan, sama dengan deck V1"); cek("Konveksi: normal SURF152 keluar", luar(X, D["surf"][:, 5:9] - 1, E), "luas %.6f m2 (FEM %.6f)" % (Al, m.A_luar))
    k = c["kontak"]; t = {q["nama"]: q for q in kon}; L_sel = [t["Kontak_Sel_%02d_Lantai" % i]["luas"] for i in range(1, 7)]; cek("Kontak: TCC dan luas", all(abs(q["tcc"] - (k["tutup_cincin_W_m2K"] if "Tutup" in q["nama"] else k["udara_lantai_W_m2K"] if "Udara" in q["nama"] else k["sel_lantai_W_m2K"])) < 1e-9 for q in kon) and max(abs(a - 22 * 65e-6) for a in L_sel) < 1e-9 and abs(sum(L_sel) + t["Kontak_Udara_Lantai"]["luas"] - .304 * .105) < 1e-9, "dasar sel %.1f mm2 x 6, udara %.1f mm2, tutup %.1f mm2" % (L_sel[0] * 1e6, t["Kontak_Udara_Lantai"]["luas"] * 1e6, t["Kontak_Tutup_Cincin"]["luas"] * 1e6)); cek("Kontak: bonded always, hanya termal", all(q["keyo"][12] == 5 and q["keyo"][1] == 2 and q["keyo"][9] == 1 for q in kon), "KEYOPT(12)=5, KEYOPT(1)=2, KEYOPT(9)=1")
    d = np.genfromtxt(os.path.join(V2, "thermal_inputs", json.load(open(os.path.join(V2, "config", "scenarios.json"), encoding="utf-8"))["skenario"][skenario]["masukan"]), delimiter=",", names=True, encoding="utf-8-sig"); q = d["q_Cell1_Wm3"]; cek("Tabel panas = CSV masukan", len(D["tabel_t"]) == len(D["tabel_q"]) == len(q) and abs(np.array(D["tabel_t"]) - d["Time_s"]).max() < 1e-4 and abs(np.array(D["tabel_q"]) - q).max() < 1e-5, "%d titik, q maks %.2f W/m3" % (len(q), max(D["tabel_q"]))); cek("Panas dipasang pada enam sel saja", sorted(D["bfe"]) == ["BATTERY_CELL_%02d" % i for i in range(1, 7)] and all(D["cm"]["BATTERY_CELL_%02d" % i] == {[p[1] for p in D["padat"] if p[0] == "Battery_Cell_%02d" % i][0]} for i in range(1, 7)), ", ".join(D["bfe"][:2]) + ", ..."); cek("Komponen evaporator = semua benda tembaga", D["cm"]["EVAPORATOR_01"] == {p[1] for p in D["padat"] if p[0].startswith("Cu_")}, "tipe %s" % sorted(D["cm"]["EVAPORATOR_01"])); cek("Konveksi, suhu awal, waktu akhir, langkah", D["h"] == c["batas"]["h_luar_W_m2K"] and D["Tinf"] == c["suhu"]["T_lingkungan_C"] and D["tunif"] == c["suhu"]["T0_C"] and abs(D["time"] - d["Time_s"][-1]) < 1e-3, "h %g, T %g C, T0 %g C, %g s, dt %g s" % (D["h"], D["Tinf"], D["tunif"], D["time"], D["dt"]))


def solve(D, path, skenario):
    import numba; numba.set_num_threads(min(6, numba.config.NUMBA_NUM_THREADS))
    from fem import Agregasi, spmv, sisa, dot, arah, perbarui, NB
    from apdl_mini import Apdl
    K, C, F, hs, vol, V_e, kon, Al = rakit(D); X = D["X"]; n = len(X); N = int(round(D["time"] / D["dt"])); e = np.linspace(0, D["time"], N + 1); dt = e[1]; q = np.interp(e, D["tabel_t"], D["tabel_q"]); E = np.vstack([p[3] for p in D["padat"]]) - 1; tipe = np.concatenate([np.full(len(p[3]), p[1]) for p in D["padat"]]); dom = np.zeros(n, int); kx = np.zeros(n)
    for p in D["padat"]: v = np.unique(p[3]) - 1; k = max(D["mp"][p[2]][a] for a in ("KXX", "KYY", "KZZ")); w = v[k > kx[v]]; dom[w] = p[1]; kx[w] = k
    A = (K + C / dt).tocsr(); A.sort_indices(); P = Agregasi(A, X, dom); ip, ix, a = A.indptr.astype(np.int32), A.indices.astype(np.int32), A.data; u = np.zeros(n); lama = u.copy(); r, p_, q_ = np.zeros(n), np.zeros(n), np.zeros(n); f1 = F.sum(0); f0 = D["h"] * hs * (D["Tinf"] - D["tunif"]); st = {int(np.argmin(abs(e - D["time"] * k / D["nset"]))) for k in range(1, D["nset"] + 1)}; U, t, puncak = [], [], 0.0; t0 = time.time(); ns = np.unique(E[tipe <= 6])
    for k in range(1, N + 1):
        b = C @ u / dt + f0 + q[k] * f1; g = 2 * u - lama; lama = u; u = g; sisa(ip, ix, a, b, u, r); rr = dot(r, r); lim = 1e-14 * dot(b, b); it = 0; rz = 1.0       # panas pada akhir langkah, sama dengan ANSYS
        while rr > lim: z = P(r); baru = dot(r, z); arah(p_, z, baru / rz if it else 0.0); rz = baru; rr = perbarui(u, p_, r, q_, rz / spmv(ip, ix, a, p_, q_)); it += 1; assert it < 500
        puncak = max(puncak, u[ns].max())
        if k in st: U.append(u + D["tunif"]); t.append(e[k])
    U, t = np.array(U), np.array(t); print("solve dari berkas: %d langkah, %.0f s, kenaikan puncak semua langkah %.5f K" % (N, time.time() - t0, puncak), flush=True); i0 = next(i for i, l in enumerate(D["L"]) if l.startswith("! Rekap tiap waktu")); i1 = max(i for i, l in enumerate(D["L"]) if l.startswith("finish")); kk = np.array([[D["mp"][p[2]][a] for a in ("KXX", "KYY", "KZZ")] for p in D["padat"]]); O = os.path.join(V2, "verification", "_post_apdl"); os.makedirs(O, exist_ok=True)
    ap = Apdl(D["L"][i0:i1], X, t, U, E, tipe, np.concatenate(V_e), D["cm"], kk, O); ap.jalan(); txt = open(os.path.join(O, "hasil_%s.txt" % skenario)).read(); print(txt.rstrip()); rk = np.genfromtxt(os.path.join(O, "rekap.csv"), delimiter=",", skip_header=1); sel = rk[(rk[:, 1] < 7) & (rk[:, 0] == rk[-1, 0])]; avg = [(U[-1][E[tipe == i]].mean(1) * np.concatenate(V_e)[tipe == i]).sum() / np.concatenate(V_e)[tipe == i].sum() for i in range(1, 7)]
    cek("POST1: semua perintah dikenali dan rekap lengkap", len(rk) == 7 * D["nset"] == 7 * len(t), "%d baris" % len(rk)); cek("POST1: rata-rata sel = hitungan numpy", abs(sel[:, 2] - avg).max() < 1e-5, "selisih maks %.1e C" % abs(sel[:, 2] - avg).max()); cek("POST1: maksimum sel = hitungan numpy", abs(rk[rk[:, 1] < 7][:, 3].max() - U[:, ns].max()) < 1e-5, "%.4f C" % rk[rk[:, 1] < 7][:, 3].max()); cek("Hasil dari berkas lolos pemeriksaan 2 persen di POST1", "TIDAK LULUS" not in txt and "LULUS" in txt, txt.strip().split("\n")[1].strip()); json.dump(dict(kenaikan_puncak_semua_langkah_K=puncak, kenaikan_puncak_40_waktu_K=float(U[:, ns].max() - D["tunif"]), kenaikan_rata_akhir_K=float(np.mean(avg) - D["tunif"]), kenaikan_evaporator_akhir_K=float(rk[-1, 2] - D["tunif"])), open(os.path.join(O, "ringkasan.json"), "w"), indent=1)


if __name__ == "__main__":
    path = sys.argv[1]; m = re.match(r"(S\d\d_\w)_V2_(M\d\d)", os.path.basename(path)); b = sys.argv[sys.argv.index("--bagian") + 1]; t0 = time.time(); D = baca(path); print("dibaca %.0f s" % (time.time() - t0), flush=True); matriks(D, path, *m.groups()) if b == "matriks" else solve(D, path, m.group(1)); g = sum(o[1] == "FAIL" for o in OUT)
    with open(os.path.join(V2, "verification", "periksa_dat_%s_%s.csv" % (m.group(2), b)), "w", newline="", encoding="utf-8-sig") as f: w = csv.writer(f); w.writerow(["Pemeriksaan", "Status", "Bukti"]); w.writerows(OUT)
    print("%d pemeriksaan, %d FAIL, %.0f s" % (len(OUT), g, time.time() - t0)); sys.exit(bool(g))
