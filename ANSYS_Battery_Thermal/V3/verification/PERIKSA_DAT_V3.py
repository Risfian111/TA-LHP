"""Periksa deck ringkas V3 tanpa ANSYS: model dibangun hanya dari isi berkas, lalu dibandingkan dengan FEM V3 dan diselesaikan.
  python verification/PERIKSA_DAT_V3.py M01 [--solve]
Matriks elemen dari 18_Python_Solver/fem_mesh_ansys.py (V1), yang dulu sudah dibandingkan dengan hasil ANSYS."""
import csv, json, os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); V3 = os.path.dirname(HERE); sys.path[:0] = [HERE, os.path.join(V3, "config"), os.path.join(V3, "mechanical")]; import model_v3 as m3; sys.path.insert(0, os.path.join(m3.V2, "verification")); import PERIKSA_DAT as P2; import TULIS_DAT_V3 as W; from apdl_prep import Prep
mv = m3.mv; OUT = []


def cek(n, ok, b): OUT.append([n, "PASS" if ok else "FAIL", b]); print("%-4s %-56s %s" % (OUT[-1][1], n, b), flush=True)


def main(lv, solve):
    t0 = time.time(); path = os.path.join(V3, "mechanical", "dat", "S01_A_V3_%s.dat" % lv); r = W.tulis(lv, path); p = Prep(path); print("deck dibaca %.0f s: %d elemen, %d simpul, %d simpul yatim dihapus" % (time.time() - t0, len(p.E), len(p.no), p.orf), flush=True); cek("Jumlah elemen dan simpul sesuai penulis", len(p.E) == r["elemen"] and len(p.no) == r["simpul_dipakai"], "%d, %d" % (len(p.E), len(p.no)))
    kb = np.searchsorted(p.no, p.E); X = p.X; D = dict(X=X, mp={}, padat=[], kontak=[]); ty = np.unique(p.mat)
    for b in ty: k = p.mat == b; D["padat"].append((mv.NAMA[b], int(b), int(b), kb[k] + 1, None)); D["mp"][int(b)] = p.mp[int(b)]
    for (tc, rc, Fc), (tt, rt, Ft) in zip(*[iter(kelompok(p))] * 2):
        assert p.et[tc] == 174 and p.et[tt] == 170 and rc == rt; f = lambda F, t: np.c_[np.zeros((len(F), 1), int), np.full(len(F), t), np.full((len(F), 2), rc), np.zeros(len(F), int), np.searchsorted(p.no, F) + 1]; kf = {tuple(q) for q in np.round(X[np.searchsorted(p.no, Fc)].mean(1) * 1e6).astype(int)}; ctr = np.round(X[np.searchsorted(p.no, Ft)].mean(1) * 1e6).astype(int); pas = np.array([tuple(q) in kf for q in ctr]); D["kontak"].append(dict(nama="K%d" % rc, tid=tt, cid=tc, blok=[f(Fc, tc), f(Ft[pas], tt)], keyo=p.keyo[tc], r=p.rmod[tc])); print("  kontak %d: %d muka, target %d, TCC %g" % (rc, len(Fc), len(Ft), p.rmod[tc][14]))
    S = np.vstack([a for a, _, _ in p.sf]); D["surf"] = np.c_[np.zeros((len(S), 5), int), np.searchsorted(p.no, S) + 1]; D["h"], D["Tinf"] = p.sf[0][1:]; D["tunif"] = p.tunif; c = m3.konfigurasi(); lv_ = m3.level(lv, "FEM"); fem = W.fem; fem.mesh_yz.n = tuple(lv_["cincin"]); m = fem.ModelFEM(c, lv_); K, C, F, hs, vol, V_e, kon, Al = P2.rakit(D); s = W.susunan(m.G, m.x, m.P, m.Q)
    # Peta simpul FEM -> nomor deck, dari penomoran penulis
    N = np.zeros(m.n, np.int64); n2 = m.n2; nx = m.nx; ly = np.arange(nx + 1)[:, None] * s["S"]; N[:(nx + 1) * n2] = (ly + np.arange(n2)[None]).ravel(); i1 = np.flatnonzero(m.d[1] >= (nx + 1) * n2); N[m.d[1][i1]] = (i1 // n2) * s["S"] + s["r1"][i1 % n2]; i2 = np.flatnonzero(m.d[2] >= (nx + 1) * n2); k = i2 // n2; q = i2 % n2; N[m.d[2][i2]] = np.where(k == s["k0"], s["eL"][q], np.where(k == s["k1"], s["eR"][q], k * s["S"] + s["r2"][q])); pk = np.flatnonzero(m.pakai); g = np.searchsorted(p.no, N[pk] + 1); cek("Setiap simpul FEM ada di deck, satu lawan satu", (p.no[np.minimum(g, len(p.no) - 1)] == N[pk] + 1).all() and len(np.unique(g)) == len(p.no), "%d simpul" % len(g)); cek("Koordinat simpul sama", abs(X[g] - m.X[pk]).max() < 1e-9, "selisih maks %.1e m" % abs(X[g] - m.X[pk]).max())
    n = np.bincount(p.mat, minlength=mv.NB); f = np.bincount(m.body.astype(int).ravel(), minlength=mv.NB); cek("Jumlah elemen tiap benda = FEM", (n[:mv.NB] == f).all(), "%d benda aktif, paling sedikit %d elemen" % ((f > 0).sum(), f[f > 0].min())); d = lambda P, Q: abs(P - Q).max() / abs(Q).max(); K, C = K.tocsr()[g][:, g], C.tocsr()[g][:, g]
    cek("Matriks konduksi, kontak, konveksi = FEM V3", d(K, m.A[pk][:, pk]) < 1e-7, "selisih relatif %.1e" % d(K, m.A[pk][:, pk])); cek("Matriks kapasitas panas = FEM V3", d(C, m.C[pk][:, pk]) < 1e-7, "selisih relatif %.1e" % d(C, m.C[pk][:, pk])); cek("Volume enam sel", max(abs(vol[mv.NAMA[i]] / m.G.v_sel - 1) for i in mv.SEL) < 1e-7, "%.4f cm3" % (vol["Battery_Cell_01"] * 1e6)); cek("Luas konveksi luar", abs(Al / m.A_luar - 1) < 1e-9, "%.6f m2" % Al); cek("Muka kontak berpasangan persis", all(q["sama"] for q in kon), ", ".join("%.1f mm2" % (q["luas"] * 1e6) for q in kon)); cek("Kontak bonded, termal saja", all(q["keyo"][12] == 5 and q["keyo"][1] == 2 for q in kon), "3 pasang")
    E = np.vstack([q[3] for q in D["padat"]]) - 1; cek("Normal kontak dan target keluar", all(P2.luar(X, q["kontak"], E) and P2.luar(X, q["target"], E) for q in kon), "kaidah tangan kanan"); cek("Komponen sel dan evaporator benar", all((p.mat[p.cm[mv.NAMA[i].upper()]] == i).all() for i in mv.SEL) and set(p.mat[p.cm["EVAPORATOR_01"]]) == {b for b in mv.CU if f[b]}, "7 komponen"); ref = json.load(open(os.path.join(V3, "results", "S01_A", "FEM", lv, "ringkasan.json"), encoding="utf-8"))
    if solve:
        L = open(os.path.join(V3, "mechanical", "panas_CURRENT_JK_BMS.inp")).read().splitlines(); D["tabel_t"] = [float(v) for l in L if l.startswith("*taxis") for v in l.split(",")[3:]]; D["tabel_q"] = [float(l.split("=")[1]) for l in L if l.startswith("QSEL(")]; D["time"] = float(L[-1].split("=")[1]); D["dt"] = 5.0; D["nset"] = 50; D["cm"] = {mv.NAMA[i].upper(): {i} for i in mv.SEL}; D["cm"]["EVAPORATOR_01"] = {b for b in mv.CU if f[b]}; A = {"BTA1_": "%.5f" % ref["kenaikan_maks_K"], "BTA2_": "%.5f" % ref["kenaikan_rata_akhir_K"], "BTA3_": "%.5f" % ref["kenaikan_evaporator_akhir_K"], "TAKHIR_": "%.6g" % D["time"], "ESEL,S,MAT,,1,6": "ESEL,S,TYPE,,1,6"}; t = open(os.path.join(V3, "mechanical", "rekap_v3.inp")).read()
        for a, b in A.items(): t = t.replace(a, b)
        D["L"] = ("! Rekap tiap waktu\n" + t).splitlines(); P2.OUT = []; P2.V2 = os.path.join(V3); P2.solve(D, path, "S01_A"); OUT.extend(P2.OUT)


def kelompok(p):
    """Gabungkan ESURF yang bertipe sama secara berurutan."""
    o = []
    for t, r, F in p.surf:
        if o and o[-1][0] == t: o[-1] = (t, r, np.r_[o[-1][2], F])
        else: o.append((t, r, F))
    return o


if __name__ == "__main__":
    t0 = time.time(); lv = sys.argv[1]; main(lv, "--solve" in sys.argv); g = sum(o[1] == "FAIL" for o in OUT)
    with open(os.path.join(HERE, "periksa_dat_v3_%s.csv" % lv), "w", newline="", encoding="utf-8-sig") as f: w = csv.writer(f); w.writerow(["Pemeriksaan", "Status", "Bukti"]); w.writerows(OUT)
    print("%d pemeriksaan, %d FAIL, %.0f s" % (len(OUT), g, time.time() - t0)); sys.exit(bool(g))
