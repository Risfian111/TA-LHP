"""Studi mesh V2: tabel ukuran, mutu, RAM, waktu, dan hasil untuk setiap level, lalu uji kebebasan mesh.

  python mesh_study/STUDI_MESH.py --ukur     ukur RAM puncak dan waktu per langkah tiap level (satu per satu, 3 langkah)
  python mesh_study/STUDI_MESH.py            susun mesh_study/studi_mesh.csv dan kebebasan_mesh.csv dari results/S01_A"""
import csv, json, os, subprocess, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); V2 = os.path.dirname(HERE); sys.path[:0] = [os.path.join(V2, d) for d in ("config", "python_fvm", "python_fem")]; UKUR = os.path.join(HERE, "ram_dan_waktu.csv"); LEVEL = ["M00", "M01", "M02", "M03", "M04", "M05"]; TOL = 0.01


def ram_puncak():
    """Working set puncak proses ini, dalam byte."""
    import ctypes; from ctypes import wintypes as w
    class P(ctypes.Structure): _fields_ = [("cb", w.DWORD), ("n", w.DWORD)] + [(k, ctypes.c_size_t) for k in "abcdefgh"]
    q = P(); q.cb = ctypes.sizeof(P); f = ctypes.windll.psapi.GetProcessMemoryInfo; f.argtypes = [w.HANDLE, ctypes.POINTER(P), w.DWORD]; g = ctypes.windll.kernel32.GetCurrentProcess; g.restype = w.HANDLE
    if not f(g(), ctypes.byref(q), q.cb): raise OSError("GetProcessMemoryInfo gagal")
    return q.a


def satu(solver, level):
    """Dijalankan di proses sendiri supaya RAM puncaknya milik kasus ini saja."""
    import numba; numba.set_num_threads(8); import model_v2 as mv; c = mv.konfigurasi(); t0 = time.time()
    if solver == "FVM": import jalankan_fvm as J; from fvm import Langkah; m = J.bangun(c, c["mesh"][level]); s = Langkah(m, 5.0, 20.71, 1e-8, bidang=m.bidang); w = np.where((m.body >= 1) & (m.body <= 6), m.vol / m.geo.v_sel, 0.0) * 0.4; n = m.vol.size
    else: import fem as F; m = F.ModelFEM(c, c["mesh"][level]); s = F.LangkahFEM(m, 5.0, 1e-8); w = np.full(6, 0.4); n = int(m.pakai.sum())
    a = time.time() - t0; q = []
    for _ in range(4): t = time.time(); s.maju(w); q.append(time.time() - t)
    print(json.dumps(dict(solver=solver, level=level, derajat_bebas=int(n), ram_puncak_MB=round(ram_puncak() / 1e6), waktu_siap_s=round(a, 1), waktu_per_langkah_s=round(float(np.mean(q[1:])), 3))))


def ukur():
    R = []
    for s in ("FVM", "FEM"):
        for l in LEVEL:
            if s == "FEM" and l == "M05": continue
            if not os.path.exists(os.path.join(V2, "results", "S01_A", s, l, "ringkasan.json")): continue
            r = subprocess.run([sys.executable, os.path.abspath(__file__), "--satu", s, l], capture_output=True, text=True, timeout=400); d = json.loads(r.stdout.strip().splitlines()[-1]) if r.returncode == 0 else dict(solver=s, level=l, gagal=r.stderr[-300:]); R.append(d); print(d, flush=True)
    with open(UKUR, "w", newline="", encoding="utf-8-sig") as f: w = csv.DictWriter(f, ["solver", "level", "derajat_bebas", "ram_puncak_MB", "waktu_siap_s", "waktu_per_langkah_s", "gagal"]); w.writeheader(); w.writerows(R)


def susun():
    U = {(r["solver"], r["level"]): r for r in csv.DictReader(open(UKUR, encoding="utf-8-sig"))} if os.path.exists(UKUR) else {}; B, K = [], []; ku = ("kenaikan_maks_K", "kenaikan_rata_akhir_K", "kenaikan_evaporator_akhir_K")
    for s in ("FVM", "FEM"):
        D = {}
        for l in LEVEL:
            d = os.path.join(V2, "results", "S01_A", s, l)
            if not os.path.exists(os.path.join(d, "ringkasan.json")): B.append([s, l] + [""] * 17 + ["NOT_RUN"]); continue
            i = D[l] = json.load(open(os.path.join(d, "ringkasan.json"), encoding="utf-8")); u = U.get((s, l), {}); n = i.get("volume_kendali") or i["elemen"]; med = os.path.join(d, "_medan.npz")
            B.append([s, l, n, u.get("derajat_bebas", ""), "%.2f" % (1e3 * (14235408e-9 / n) ** (1 / 3)), "%.4f" % i["mutu_min"], "%.4f" % i["mutu_rata"], "%.3f" % i["jacobian_terskala_min"] if "jacobian_terskala_min" in i else "1.000", "%.1f" % i.get("rasio_aspek_maks", 0) if i.get("rasio_aspek_maks") else "", i["langkah"] if "langkah" in i else 249, *["%.5f" % i[k] for k in ku], "%.1f" % i["t_maks_s"], i["sel_terpanas"], u.get("ram_puncak_MB", ""), u.get("waktu_per_langkah_s", ""), "%.0f" % (os.path.getsize(med) / 1e6) if os.path.exists(med) else "", i["waktu_hitung_s"], "PASS"])
        L = list(D)
        for a, b in zip(L, L[1:]): e = [D[b][k] - D[a][k] for k in ku]; K.append([s, "%s ke %s" % (a, b), *["%.5f" % v for v in e], "%.2f" % (100 * abs(e[0]) / D[b][ku[0]]), "PASS" if max(map(abs, e)) <= TOL else "FAIL"])
        x = [(1 / (D[l].get("volume_kendali") or D[l]["elemen"])) ** (2 / 3) for l in L[-3:]]; ek = [float(np.polyfit(x, [D[l][k] for l in L[-3:]], 1)[1]) for k in ku]; K.append([s, "%s ke ekstrapolasi h = 0" % L[-1], *["%.5f" % (ek[j] - D[L[-1]][k]) for j, k in enumerate(ku)], "%.2f" % (100 * abs(ek[0] / D[L[-1]][ku[0]] - 1)), "PASS" if max(abs(ek[j] - D[L[-1]][k]) for j, k in enumerate(ku)) <= TOL else "FAIL"]); D["ek"] = ek; K.append([s, "Nilai ekstrapolasi (K)", *["%.5f" % v for v in ek], "", ""])
    with open(os.path.join(HERE, "studi_mesh.csv"), "w", newline="", encoding="utf-8-sig") as f: w = csv.writer(f); w.writerow(["Solver", "Level", "Elemen", "Derajat_bebas", "Ukuran_setara_mm", "Mutu_elemen_min", "Mutu_elemen_rata", "Jacobian_terskala_min", "Rasio_aspek_maks", "Langkah_waktu", "Kenaikan_maks_sel_K", "Kenaikan_rata_sel_akhir_K", "Kenaikan_evaporator_akhir_K", "Waktu_puncak_s", "Sel_terpanas", "RAM_puncak_MB", "Waktu_per_langkah_s", "Berkas_medan_MB", "Waktu_hitung_run_s", "Status"]); w.writerows(B)
    with open(os.path.join(HERE, "kebebasan_mesh.csv"), "w", newline="", encoding="utf-8-sig") as f: w = csv.writer(f); w.writerow(["Solver", "Perubahan", "Beda_maks_sel_K", "Beda_rata_sel_K", "Beda_evaporator_K", "Beda_maks_persen", "Status_batas_%g_K" % TOL]); w.writerows(K)
    for b in B: print(b)
    for k in K: print(k)


if __name__ == "__main__":
    if "--satu" in sys.argv: satu(*sys.argv[-2:])
    elif "--ukur" in sys.argv: ukur()
    else: susun()
