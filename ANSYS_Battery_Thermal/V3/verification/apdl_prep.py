"""Pembaca bagian /PREP7 dari deck V3: nblock, eblock, NGEN, EGEN, NSEL, ESEL (CENT, MAT, TYPE), NSLE, EMODIF, ESURF, SF, dan material.
Perintah yang tidak dikenal menghasilkan galat. Bukan ANSYS; hanya memastikan isi berkas membentuk model yang dimaksud."""
import numpy as np
MUKA = np.array([[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]])


class Prep:
    def __init__(s, path):
        s.no = np.zeros(0, np.int64); s.X = np.zeros((0, 3)); s.E = np.zeros((0, 8), np.int64); s.ty = np.zeros(0, int); s.mat = np.zeros(0, int); s.mp = {}; s.cm = {}; s.surf = []; s.sf = []; s.P = {}; s.keyo = {}; s.rmod = {}; s.et = {}; s.aktif = {}; s.tunif = None; s.orf = 0; s.jalan(open(path, encoding="ascii").read().splitlines())

    def _urut(s): i = np.argsort(s.no, kind="stable"); s.no, s.X, s.ns = s.no[i], s.X[i], s.ns[i]; assert (np.diff(s.no) > 0).all(), "nomor simpul ganda"
    def xyz(s, n): i = np.searchsorted(s.no, n); assert (s.no[np.minimum(i, len(s.no) - 1)] == n).all(), "simpul tidak ada"; return s.X[i]

    def jalan(s, L):
        i = 0; s.ns = np.zeros(0, bool); s.es = np.zeros(0, bool); bulk = []
        def ratakan():
            if bulk: s.no = np.concatenate([s.no] + [b[0] for b in bulk]); s.X = np.concatenate([s.X] + [b[1] for b in bulk]); s.ns = np.ones(len(s.no), bool); s._urut(); bulk.clear()
        eno = []
        while i < len(L):
            l = L[i].split("!")[0].strip(); i += 1
            if not l or l[0] == "/" or l.startswith(("*cf", "*vw", "(", "'", "*dim", "*get", "*else", "*endif", "finish", "SHPP")): continue
            q = [a.strip() for a in l.split(",")]; c = q[0].lower(); fl = lambda v: float(s.P.get(v, v))
            if c == "nblock": n = int(q[3]); a = L[i + 1:i + 1 + n]; assert L[i + 1 + n].startswith("-1"); b = (np.array([int(r[:9]) for r in a]), np.array([[float(r[9 + 20 * k:29 + 20 * k]) for k in range(3)] for r in a])); bulk.append(b); s.dasar = b if n and b[0][0] == 1 else s.dasar; i += n + 2
            elif c == "ngen": _, it, inc, a, b, d, dx = q[:7]; assert int(it) == 2 and int(d) == 1; n0, x0 = s.dasar; assert int(a) == n0[0] and int(b) == n0[-1]; bulk.append((n0 + int(inc), x0 + [float(dx), 0, 0]))
            elif c == "eblock":
                ratakan(); n = int(q[4]); a = np.array([[int(r[k:k + 9]) for k in range(0, 171, 9)] for r in L[i + 1:i + 1 + n]]); assert L[i + 1 + n].startswith("-1") and (a[:, 8] == 8).all(); s.E = np.r_[s.E, a[:, 11:]]; s.mat = np.r_[s.mat, a[:, 0]]; s.ty = np.r_[s.ty, a[:, 1]]; assert (a[:, 10] == np.arange(len(s.E) - n + 1, len(s.E) + 1)).all(), "nomor elemen tidak bersambung"; i += n + 2
            elif c == "egen": it, inc, a, b, d = map(int, q[1:6]); assert d == 1 and b == len(s.E); r = np.arange(a - 1, b); s.E = np.concatenate([s.E] + [s.E[r] + inc * k for k in range(1, it)]); s.mat = np.r_[s.mat, np.tile(s.mat[r], it - 1)]; s.ty = np.r_[s.ty, np.tile(s.ty[r], it - 1)]
            elif c == "allsel": s.es = np.ones(len(s.E), bool); s.ns = np.ones(len(s.no), bool)
            elif c == "nsle": pak = np.zeros(len(s.no), bool); e = s.E if not len(s.es) else s.E[s.es]; j = np.searchsorted(s.no, np.unique(e)); assert (s.no[j] == np.unique(e)).all(), "elemen memakai simpul yang tidak ada"; pak[j] = True; s.ns = pak
            elif c == "nsel":
                k = q[1].lower()
                if k == "all": s.ns[:] = True
                elif k == "inve": s.ns = ~s.ns
                else: assert q[2] == "loc"; v = s.X[:, "xyz".index(q[3])]; p = (v >= float(q[4])) & (v <= float(q[5])); s.ns = p if k == "s" else s.ns & p; assert k in "sr"
            elif c == "ndele": s.orf = int(s.ns.sum()); k = ~s.ns; s.no, s.X, s.ns = s.no[k], s.X[k], np.ones(k.sum(), bool); s.C = s.xyz(s.E.ravel()).reshape(-1, 8, 3).mean(1)
            elif c == "esel":
                k = q[1].lower()
                if k == "all": s.es = np.ones(len(s.E), bool); continue
                if q[2] == "cent": v = s.C[:, "xyz".index(q[3])]; p = (v >= float(q[4])) & (v <= float(q[5]))
                else: v = dict(mat=s.mat, type=s.ty)[q[2]]; a = fl(q[4]) if q[4] != "I_" else 0; p = (v >= a) & (v <= (float(q[5]) if len(q) > 5 else a))
                s.es = p if k == "s" else s.es & p if k == "r" else s.es | p
            elif c == "emodif": assert q[1:3] == ["all", "mat"]; assert s.es.any(), "EMODIF tanpa elemen: " + L[i - 3]; s.mat[s.es] = int(q[3])
            elif c == "mp": s.mp.setdefault(int(q[2]), {})[q[1].upper()] = float(q[3])
            elif c == "*set": s.P[q[1]] = float(q[2])
            elif c in ("type", "real", "mat"): s.aktif[c] = int(fl(q[1]))
            elif c == "et": s.et[int(fl(q[1]))] = int(q[2])
            elif c == "keyo": s.keyo.setdefault(int(fl(q[1])), {})[int(q[2])] = int(q[3])
            elif c == "rmod": s.rmod.setdefault(int(fl(q[1])), {})[int(q[2])] = float(q[3])
            elif c == "r": pass
            elif c == "esurf":                                   # muka bebas elemen terpilih, semua simpul terpilih
                F = s.E[s.es][:, MUKA].reshape(-1, 4); on = s.ns[np.searchsorted(s.no, F)].all(1); F = F[on]; k = np.sort(F, 1); _, a, n = np.unique(k, axis=0, return_index=True, return_counts=True); F = F[a[n == 1]]; assert len(F), "ESURF kosong"; s.surf.append((s.aktif["type"], s.aktif["real"], F))
            elif c == "cm": s.cm[q[1].upper()] = np.flatnonzero(s.es)
            elif c == "tunif": s.tunif = float(q[1])
            elif c == "sf": F = s.E[:, MUKA].reshape(-1, 4); on = s.ns[np.searchsorted(s.no, F)].all(1); s.sf.append((F[on], float(q[3]), float(q[4])))
            elif c == "toffst": s.toffst = float(q[1])
            elif c == "*do": 
                while not L[i].startswith("*enddo"): i += 1
                i += 1
            elif c == "*if": 
                while not L[i].startswith("*endif"): i += 1
                i += 1
            else: raise SystemExit("perintah tidak dikenal: " + l)
