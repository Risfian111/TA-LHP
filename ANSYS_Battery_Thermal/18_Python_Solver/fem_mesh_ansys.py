"""FEM Python pada mesh yang dibaca dari berkas input ANSYS (ds.dat). BUKAN ANSYS.

Membaca simpul, elemen padat, pasangan kontak, dan permukaan konveksi dari ds.dat, lalu
menyelesaikan konduksi transien sendiri: heksahedral 8 simpul (Gauss 2x2x2, massa konsisten),
kontak q = TCC (Tkontak - Ttarget) pada titik Gauss 2x2, Euler implisit, PCG-Jacobi.
Gunanya: memeriksa hantaran kontak yang benar-benar dipakai, dan memberi angka acuan
untuk hasil ANSYS pada mesh yang sama.

  python fem_mesh_ansys.py periksa  <ds.dat>        hanya tampilkan TCC tiap kontak
  python fem_mesh_ansys.py uji      <ds.dat>        tiru run ANSYS yang ada, bandingkan
  python fem_mesh_ansys.py hitung   <ds.dat> <sel> <lain> <udara-lantai> <keluaran.csv> [dt] [akhir|rata]
"""
import json, os, re, sys, time
import numpy as np
import scipy.sparse as sp
from numba import njit, prange
from scipy.spatial import cKDTree

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G1 = 1 / np.sqrt(3.0)


# ------------------------------------------------------------ pembacaan ds.dat
def read_deck(path):
    """Kembalikan simpul, elemen tiap benda, 20 kontak, permukaan SURF152, dan TCC tertulis."""
    L = open(path, encoding="latin-1").read().splitlines()
    i, n = 0, len(L); xyz = None; bodies = []; pairs = []; surf = []; tcc = {}; maxk = None; sec = None
    def block(i, width):
        out = []
        while not L[i].startswith("-1"):
            s = L[i]; out.append([int(s[k:k + width]) for k in range(0, len(s.rstrip()), width)]); i += 1
        return out, i
    while i < n:
        s = L[i]
        if s.startswith("nblock"):
            i += 2; X = []
            while not L[i].startswith("-1"):
                q = L[i]; X.append((int(q[:9]), float(q[9:29]), float(q[29:49]), float(q[49:69]))); i += 1
            X = np.array(X); xyz = np.full((int(X[:, 0].max()) + 1, 3), np.nan); xyz[X[:, 0].astype(int)] = X[:, 1:]
        elif s.startswith("/com,*********** Elements for Body"):
            sec = ("body", re.search(r'"(.*)"', s).group(1).split("\\")[-1])
        elif s.startswith("/com,*********** Create Contact"):
            sec = ("con", re.search(r'"(.*)"', s).group(1)); pairs.append(dict(nama=sec[1], blok=[]))
        elif s.startswith("/com,*********** Create \"Konveksi"): sec = ("surf", "")
        elif s.startswith("*set,tid,"): pairs[-1]["tid"] = int(s.split(",")[2])
        elif s.startswith("*set,cid,"): pairs[-1]["cid"] = int(s.split(",")[2])
        elif s.startswith("*set,_maxkxx,"): maxk = float(s.split(",")[2])
        elif s.startswith("rmod,cid,14,"):
            v = s.split(",")[3].split("!")[0].strip(); pairs[-1]["tcc_tertulis"] = v; pairs[-1]["maxkxx"] = maxk
        elif s.startswith("eblock,19,solid"):
            e, i = block(i + 2, 9); e = np.array(e); bodies.append((sec[1], int(e[0, 0]), e[:, 11:19]))
        elif s.startswith("eblock,10") and sec[0] in ("con", "surf"):
            e, i = block(i + 2, 9); e = np.array(e)
            if sec[0] == "con": pairs[-1]["blok"].append((int(e[0, 1]), int(e[0, 2]), e[:, 5:9]))
            else: surf.append(e[:, 5:9])
        i += 1
    ok = ~np.isnan(xyz[:, 0]); d = np.linalg.norm(np.ptp(xyz[ok], axis=0))
    for p in pairs:
        v = p["tcc_tertulis"]; p["otomatis"] = "_maxkxx" in v; p["tcc"] = p["maxkxx"] / d if p["otomatis"] else float(v)
    return dict(xyz=xyz, bodies=bodies, pairs=pairs, surf=np.vstack(surf), diag=d)


def kept_sets(solve_out, pairs):
    """Nomor real pasangan yang dipertahankan ANSYS (kontak otomatis asimetris)."""
    if not solve_out or not os.path.exists(solve_out): return [p["cid"] for p in pairs]
    s = re.sub(r"\s+", " ", open(solve_out, encoding="latin-1").read())
    k = {int(a) for a, b in re.findall(r"real constant set (\d+) and contact element type \d+ has been set up\.(.{0,140})", s) if "keep the current pair" in b}
    return [p["cid"] if p["cid"] in k else p["tid"] for p in pairs]


# ------------------------------------------------------------------ perakitan
def _q4(r, s): return np.stack([(1 - r) * (1 - s), (1 + r) * (1 - s), (1 + r) * (1 + s), (1 - r) * (1 + s)], -1) / 4
def _dq4(r, s):
    return (np.stack([-(1 - s), (1 - s), (1 + s), -(1 + s)], -1) / 4, np.stack([-(1 - r), -(1 + r), (1 + r), (1 - r)], -1) / 4)


def quad_gauss(P):
    """P (ne,4,3) -> bentuk N (4 titik,4) dan luas berbobot (ne,4)."""
    g = np.array([(-G1, -G1), (G1, -G1), (G1, G1), (-G1, G1)]); N = _q4(g[:, 0], g[:, 1]); a, b = _dq4(g[:, 0], g[:, 1])
    J = np.cross(np.einsum("gk,ekd->egd", a, P), np.einsum("gk,ekd->egd", b, P)); return N, np.linalg.norm(J, axis=2)


def hex_mats(P, k, rc):
    sr = np.array([(-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1), (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)], float)
    ne = len(P); K = np.zeros((ne, 8, 8)); M = np.zeros((ne, 8, 8)); F = np.zeros((ne, 8)); V = np.zeros(ne)
    for g in sr * G1:
        f = 1 + sr * g; N = f.prod(1) / 8
        dN = np.stack([sr[:, 0] * f[:, 1] * f[:, 2], sr[:, 1] * f[:, 0] * f[:, 2], sr[:, 2] * f[:, 0] * f[:, 1]]) / 8
        J = np.einsum("ak,ekd->ead", dN, P); det = np.linalg.det(J)
        if (det <= 0).any(): raise ValueError("Jacobian tidak positif")
        B = np.einsum("ead,dk->eak", np.linalg.inv(J), dN)
        K += np.einsum("e,a,eai,eaj->eij", det, k, B, B); M += rc * det[:, None, None] * np.outer(N, N); F += det[:, None] * N; V += det
    return K, M, F, V


def locate(pts, Q):
    """Elemen target (bidang y tetap) dan koordinat lokal untuk tiap titik. -1 bila di luar."""
    c = Q.mean(1)[:, [0, 2]]; T = cKDTree(c); nb = T.query(pts[:, [0, 2]], k=min(24, len(Q)))[1]
    el = np.full(len(pts), -1); rs = np.zeros((len(pts), 2))
    for j in range(nb.shape[1]):
        w = np.flatnonzero(el < 0)
        if not len(w): break
        q = Q[nb[w, j]][:, :, [0, 2]]; x = pts[w][:, [0, 2]]; u = np.zeros((len(w), 2))
        for _ in range(12):
            N = _q4(u[:, 0], u[:, 1]); a, b = _dq4(u[:, 0], u[:, 1])
            R = x - np.einsum("pk,pkd->pd", N, q); J = np.stack([np.einsum("pk,pkd->pd", a, q), np.einsum("pk,pkd->pd", b, q)], 2)
            dt = J[:, 0, 0] * J[:, 1, 1] - J[:, 0, 1] * J[:, 1, 0]; dt = np.where(abs(dt) < 1e-30, 1e-30, dt)
            u[:, 0] += np.clip((R[:, 0] * J[:, 1, 1] - R[:, 1] * J[:, 0, 1]) / dt, -2, 2); u[:, 1] += np.clip((R[:, 1] * J[:, 0, 0] - R[:, 0] * J[:, 1, 0]) / dt, -2, 2)
        good = (abs(u) <= 1 + 1e-4).all(1); el[w[good]] = nb[w[good], j]; rs[w[good]] = np.clip(u[good], -1, 1)
    return el, rs


class Mesh:
    def __init__(self, deck, solve_out=None):
        self.d = deck; M = json.load(open(os.path.join(ROOT, "02_Material_Properties", "material_parameters.json"))); self.P = M; M = M["materials"]
        used = np.unique(np.concatenate([b[2].ravel() for b in deck["bodies"]])); self.map = np.full(len(deck["xyz"]), -1); self.map[used] = np.arange(len(used))
        self.X = deck["xyz"][used]; self.n = len(used); r, c, vk, vm = [], [], [], []; self.body = {}; self.F = []
        for name, _, e in deck["bodies"]:
            m = M["LFP_Cell_Effective" if name.startswith("Battery") else "Copper_Evaporator" if name.startswith("Evap") else "Air_Gap_Jacket" if name.startswith("Jacket")
                  else "Air_Gap_Top" if name.startswith("Air_Above") or name == "Air_Chamber_Upper" else "Air_Gap_Chamber"]
            e = self.map[e]; k = [m.get("kx", m.get("k")), m.get("ky", m.get("k")), m.get("kz", m.get("k"))]
            K, Me, F, V = hex_mats(self.X[e], np.array(k), m["rho"] * m["cp"])
            r.append(np.repeat(e, 8, 1).ravel()); c.append(np.tile(e, (1, 8)).ravel()); vk.append(K.ravel()); vm.append(Me.ravel())
            self.body[name] = dict(e=e, V=V, nod=np.unique(e), C=m["rho"] * m["cp"])
            if name.startswith("Battery"): self.F.append(np.bincount(e.ravel(), F.ravel(), self.n) / V.sum())
        r, c = np.concatenate(r), np.concatenate(c); S = (self.n, self.n)
        self.K = sp.coo_matrix((np.concatenate(vk), (r, c)), S).tocsr(); self.M = sp.coo_matrix((np.concatenate(vm), (r, c)), S).tocsr(); self.F = np.array(self.F)
        s = self.map[deck["surf"]]; N, A = quad_gauss(self.X[s]); h = np.einsum("eg,gi,gj->eij", A, N, N); self.Aout = A.sum()
        self.H = sp.coo_matrix((h.ravel(), (np.repeat(s, 4, 1).ravel(), np.tile(s, (1, 4)).ravel())), S).tocsr(); self.hs = np.bincount(s.ravel(), (A @ N).ravel(), self.n)
        # Kontak: matriks per pasangan untuk TCC = 1.
        self.con = []
        for p, keep in zip(deck["pairs"], kept_sets(solve_out, deck["pairs"])):
            other = p["tid"] if keep == p["cid"] else p["cid"]
            cs = self.map[np.vstack([q for t, rl, q in p["blok"] if t == p["cid"] and rl == keep])]; tg = self.map[np.vstack([q for t, rl, q in p["blok"] if t == p["tid"] and rl == keep])]
            N, A = quad_gauss(self.X[cs]); pt = np.einsum("gi,eid->egd", N, self.X[cs]).reshape(-1, 3); el, rs = locate(pt, self.X[tg]); hit = el >= 0
            Nt = _q4(rs[:, 0], rs[:, 1])[hit]; Nc = np.tile(N, (len(cs), 1))[hit]; idx = np.hstack([np.repeat(cs, 4, 0)[hit], tg[el[hit]]]); v = np.hstack([Nc, -Nt]); a = A.ravel()[hit]
            q = np.einsum("p,pi,pj->pij", a, v, v)
            m = sp.coo_matrix((q.ravel(), (np.repeat(idx, 8, 1).ravel(), np.tile(idx, (1, 8)).ravel())), S).tocsr()
            own = lambda f: next(b for b in self.body if np.isin(f[0], self.body[b]["nod"]).all() and np.isin(f.ravel(), self.body[b]["nod"]).all())
            self.con.append(dict(nama=p["nama"], m=m, luas=a.sum(), luar=int((~hit).sum()), kontak=own(cs), target=own(tg), y=float(pt[:, 1].mean() * 1e3), tcc=p["tcc"], otomatis=p["otomatis"], idx=idx, v=v, a=a))

    def pairs_of(self, body):
        return [c for c in self.con if body in (c["kontak"], c["target"])]


@njit(parallel=True, fastmath=True, cache=True)
def _pcg(ip, ix, dat, Di, b, x, tol, maxit):
    n = len(b); r = np.empty(n); p = np.empty(n); q = np.empty(n); rz = 0.0; bb = 0.0; rr = 0.0
    for i in prange(n):
        s = 0.0
        for k in range(ip[i], ip[i + 1]): s += dat[k] * x[ix[k]]
        r[i] = b[i] - s; p[i] = r[i] * Di[i]; rz += r[i] * p[i]; bb += b[i] * b[i] * Di[i]
    rr = rz; it = 0; lim = tol * tol * bb
    while rr > lim and it < maxit:
        pq = 0.0
        for i in prange(n):
            s = 0.0
            for k in range(ip[i], ip[i + 1]): s += dat[k] * p[ix[k]]
            q[i] = s; pq += s * p[i]
        al = rz / pq; new = 0.0
        for i in prange(n):
            x[i] += al * p[i]; r[i] -= al * q[i]; new += r[i] * r[i] * Di[i]
        be = new / rz; rz = new; rr = new
        for i in prange(n): p[i] = r[i] * Di[i] + be * p[i]
        it += 1
    return it


def tcc_model(m, cell=None, other=None, air_floor=None):
    """TCC tiap pasangan. None = pakai nilai pada ds.dat."""
    out = []
    for c in m.con:
        b = {c["kontak"], c["target"]}; v = c["tcc"]
        if any(x.startswith("Battery") for x in b): v = v if cell is None else cell
        elif "Air_Chamber_Lower" in b and abs(c["y"]) < 1: v = air_floor if air_floor is not None else v if other is None else other
        else: v = v if other is None else other
        out.append(float(v))
    return out


def run(m, times, csvfile, tcc, T0=20.71, Tamb=20.71, h=8.0, load="akhir", tol=1e-9, talk=0, simpan=()):
    """simpan: indeks langkah yang bidang suhunya disimpan ke info["bidang"].
    times: waktu akhir tiap langkah. load 'akhir' = q(t akhir langkah), cara ANSYS; 'rata' = integral eksak."""
    d = np.genfromtxt(os.path.join(ROOT, "05_Thermal_Inputs", csvfile), delimiter=",", names=True); t = d["Time_s"]; Pw = np.array([d["Q_Cell%d_W" % i] for i in range(1, 7)])
    times = np.asarray(times, float); ed = np.r_[0.0, times]; dt = np.diff(ed)
    if load == "akhir": P = np.array([np.interp(times, t, p) for p in Pw])
    else:
        fine = np.unique(np.r_[t, ed]); P = []
        for p in Pw:
            f = np.interp(fine, t, p); E = np.r_[0, np.cumsum(np.diff(fine) * .5 * (f[1:] + f[:-1]))]; P.append(np.diff(np.interp(ed, fine, E)) / dt)
        P = np.array(P)
    Kc = sum(v * c["m"] for v, c in zip(tcc, m.con)); K0 = (m.K + Kc + h * m.H).tocsr(); F0 = h * m.hs * (Tamb - T0)
    u = np.zeros(m.n); old = u.copy(); cells = ["Battery_Cell_%02d" % i for i in range(1, 7)]; cu = [b for b in m.body if b.startswith("Evap")]; mats = {}; rows = []; F = {}; Eg = Eo = 0.0; its = 0; t0 = time.time()
    cent = lambda b: u[m.body[b]["e"]].mean(1)
    for s, (te, dd) in enumerate(zip(times, dt)):
        key = round(dd, 4)
        if key not in mats:
            A = (m.M / dd + K0).tocsr(); A.sort_indices()
            if len(mats) > 3: mats.pop(next(iter(mats)))
            mats[key] = (A.indptr, A.indices, A.data, 1 / A.diagonal(), dd)
        ip, ix, dat, Di, dk = mats[key]; b = m.M @ u / dk + F0 + P[:, s] @ m.F; g = u + (u - old) * (dd / dt[s - 1] if s else 0); old = u.copy(); u = g; its += _pcg(ip, ix, dat, Di, b, u, tol, 20000)
        Eg += P[:, s].sum() * dd; Eo += dd * h * (m.hs @ u - (Tamb - T0) * m.Aout)
        av = [float(cent(q) @ m.body[q]["V"] / m.body[q]["V"].sum()) for q in cells]; hi = [u[m.body[q]["nod"]].max() for q in cells]; lo = [u[m.body[q]["nod"]].min() for q in cells]
        ev = sum(cent(q) @ m.body[q]["V"] for q in cu) / sum(m.body[q]["V"].sum() for q in cu); evm = max(u[m.body[q]["nod"]].max() for q in cu)
        rows.append([te] + [T0 + v for v in av + hi + lo] + [T0 + ev, T0 + evm, T0 + u.max(), T0 + u.min(), Eg, Eo])
        if s in simpan: F[s] = u.copy()
        if talk and (s + 1) % talk == 0: print("  %d/%d t=%.1f its=%d %.0f s" % (s + 1, len(times), te, its, time.time() - t0), flush=True)
    R = np.array(rows); ones = np.ones(m.n); E = {b: float(ones @ (0 * u)) for b in ()}
    store = float(ones @ (m.M @ u)); info = dict(simpul=m.n, langkah=len(times), iterasi=its, waktu_s=round(time.time() - t0, 1), E_bangkit_J=Eg, E_simpan_J=store, E_keluar_J=Eo, sisa_relatif=(Eg - store - Eo) / Eg)
    info["E_sel_J"] = float(sum(m.body[q]["C"] * (cent(q) @ m.body[q]["V"]) for q in cells)); info["E_tembaga_J"] = float(sum(m.body[q]["C"] * (cent(q) @ m.body[q]["V"]) for q in cu))
    Q = {}
    for v, c in zip(tcc, m.con):
        if any(x.startswith("Battery") for x in (c["kontak"], c["target"])): Q[c["kontak"]] = float(v * (c["a"] @ np.einsum("pi,pi->p", c["v"], u[c["idx"]])))
    info["Q_kontak_sel_akhir_W"] = Q; info["u"] = u; info["bidang"] = F
    return R, info


COL = ["Time_s"] + ["%s_Cell%d_C" % (p, i) for p in ("Tavg", "Tmaks", "Tmin") for i in range(1, 7)] + ["Tavg_evaporator_C", "Tmaks_evaporator_C", "Tmaks_model_C", "Tmin_model_C", "E_bangkit_J", "E_keluar_J"]


def read_nlh(path):
    return np.array([[float(x) for x in l.split()] for l in open(path) if re.match(r"^\s+[\d.E+-]+\s+[\d.E+-]+\s+[\d.E+-]+\s*$", l)])


if __name__ == "__main__":
    a, deck = sys.argv[1], read_deck(sys.argv[2])
    for p in deck["pairs"]: print("%-18s TCC %12.6g W/m2K %s" % (p["nama"], p["tcc"], "OTOMATIS, nilai manual TIDAK dipakai" if p["otomatis"] else "manual"))
    if a == "periksa": sys.exit(1 if any(p["otomatis"] for p in deck["pairs"]) else 0)
    if a == "hitung":
        D = os.path.dirname(sys.argv[2]); m = Mesh(deck, os.path.join(D, "solve.out")); v = [float(x) for x in sys.argv[3:6]]; dt = float(sys.argv[7]) if len(sys.argv) > 7 else 5.0
        end = 1242.782; ts = np.linspace(0, end, int(round(end / dt)) + 1)[1:]; tc = tcc_model(m, *v)
        R, info = run(m, ts, "Eksperimen/S01_2_Wirewound_Thermal_Input.csv", tc, load=sys.argv[8] if len(sys.argv) > 8 else "akhir", tol=1e-7); info.pop("u"); info.pop("bidang")
        np.savetxt(sys.argv[6], np.vstack([np.r_[0, [20.71] * 22, 0, 0], R]), "%.7g", ",", header=",".join(COL), comments="")
        info.update(TCC_sel=v[0], TCC_lain=v[1], TCC_udara_lantai=v[2], kenaikan_maks_K=float(R[:, 7:13].max() - 20.71), waktu_maks_s=float(R[R[:, 7:13].max(1).argmax(), 0]), sel_maks=int(R[R[:, 7:13].max(1).argmax(), 7:13].argmax()) + 1,
                    kenaikan_rata_akhir_K=float(R[-1, 1:7].mean() - 20.71), kenaikan_evaporator_akhir_K=float(R[-1, 19] - 20.71)); print(json.dumps(info, indent=1)); json.dump(info, open(sys.argv[6][:-4] + ".json", "w"), indent=1); sys.exit()
    D = os.path.dirname(sys.argv[2]); t0 = time.time(); m = Mesh(deck, os.path.join(D, "solve.out")); print("simpul %d, luas luar %.6f m2, perakitan %.0f s" % (m.n, m.Aout, time.time() - t0))
    for c in m.con: print("  %-18s %-22s -> %-22s y=%6.1f mm luas %.6f m2, titik di luar target %d" % (c["nama"], c["kontak"], c["target"], c["y"], c["luas"], c["luar"]))
    H = read_nlh(os.path.join(D, "file.nlh")); R, info = run(m, H[:, 0], "Eksperimen/S01_2_Wirewound_Thermal_Input.csv", tcc_model(m), tol=1e-7, talk=50)
    e = R[:, 21] - H[:, 1]; info.pop("u"); info.pop("bidang"); print(json.dumps(info, indent=1))
    rk = os.path.join(D, "rekap.csv")
    if os.path.exists(rk):
        from bandingkan_ansys import baca
        ta, av, hi, ev = baca(rk); f = lambda c: np.interp(ta[-1], R[:, 0], c)
        print("Akhir uji, Python / ANSYS: rata-rata sel %.4f / %.4f K, evaporator %.4f / %.4f K" % (f(R[:, 1:7].mean(1)) - 20.71, av[-1].mean(), f(R[:, 19]) - 20.71, ev[-1]))
    print("Suhu maksimum model: beda terbesar Python - ANSYS %.6f K dari kenaikan puncak ANSYS %.6f K (%.3f%%), %d titik" % (abs(e).max(), H[:, 1].max() - 20.71, 100 * abs(e).max() / (H[:, 1].max() - 20.71), len(H)))
