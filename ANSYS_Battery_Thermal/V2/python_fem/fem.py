"""Konduksi transien 3D dengan elemen hingga heksahedral trilinear (Galerkin, kapasitas konsisten). BUKAN ANSYS, bukan FVM.

Kontak: simpul rangkap pada antarmuka dan elemen permukaan q = h (Ta - Tb). Konveksi: matriks permukaan konsisten.
Waktu: Euler implisit. Penyelesai: gradien konjugat berprasyarat multigrid agregasi aljabar. SI, suhu relatif terhadap T0."""
import os, sys
import numpy as np
import scipy.sparse as sp
from numba import njit, prange
from scipy.sparse.linalg import splu
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mesh_hex import *

g1 = 1 / np.sqrt(3.0); GP = np.array([(-g1, -g1), (g1, -g1), (g1, g1), (-g1, g1)])


# ---------------------------------------------------------------- kernel
@njit(parallel=True, fastmath=True, cache=True)
def spmv(ip, ix, a, x, y):
    s = 0.0
    for i in prange(len(y)):
        t = 0.0
        for k in range(ip[i], ip[i + 1]): t += a[k] * x[ix[k]]
        y[i] = t; s += t * x[i]
    return s


@njit(parallel=True, fastmath=True, cache=True)
def sapu(ip, ix, a, Di, b, x, y, w):
    for i in prange(len(x)):
        t = 0.0
        for k in range(ip[i], ip[i + 1]): t += a[k] * x[ix[k]]
        y[i] = x[i] + w * (b[i] - t) * Di[i]


@njit(parallel=True, fastmath=True, cache=True)
def sisa(ip, ix, a, b, x, r):
    for i in prange(len(x)):
        t = 0.0
        for k in range(ip[i], ip[i + 1]): t += a[k] * x[ix[k]]
        r[i] = b[i] - t


@njit(parallel=True, fastmath=True, cache=True)
def perbarui(x, p, r, q, al):
    s = 0.0
    for i in prange(len(x)): x[i] += al * p[i]; r[i] -= al * q[i]; s += r[i] * r[i]
    return s


@njit(parallel=True, fastmath=True, cache=True)
def arah(p, z, be):
    for i in prange(len(p)): p[i] = z[i] + be * p[i]


@njit(parallel=True, fastmath=True, cache=True)
def dot(a, b):
    s = 0.0
    for i in prange(len(a)): s += a[i] * b[i]
    return s


@njit(parallel=True, fastmath=True, cache=True)
def pra_sapu(ip, ix, a, Di, b, x, r, w):
    """x = w D^-1 b, lalu r = b - A x."""
    for i in prange(len(x)): x[i] = w * Di[i] * b[i]
    for i in prange(len(x)):
        t = 0.0
        for k in range(ip[i], ip[i + 1]): t += a[k] * x[ix[k]]
        r[i] = b[i] - t


@njit(parallel=True, fastmath=True, cache=True)
def jumlah_agregat(pt, ur, r, b):
    for i in prange(len(b)):
        t = 0.0
        for k in range(pt[i], pt[i + 1]): t += r[ur[k]]
        b[i] = t


@njit(parallel=True, fastmath=True, cache=True)
def sebar(x, xc, inv):
    for i in prange(len(x)): x[i] += xc[inv[i]]


class Agregasi:
    """Prasyarat V(1,1). Agregat = simpul sebenda dalam kotak yang melebar dua kali tiap tingkat; arah tipis digabung lebih dahulu."""

    def __init__(self, A, X, benda, target=(3e-3, 6e-3, 12e-3, 24e-3, 48e-3)):
        self.lv = []; lo = np.array([X[benda == b].min(0) if (benda == b).any() else np.zeros(3) for b in range(NB)]); hi = np.array([X[benda == b].max(0) if (benda == b).any() else np.ones(3) for b in range(NB)]); L = np.maximum(hi - lo, 1e-9); n = np.maximum(1, np.round(L / target[0])).astype(np.int64); idx = np.minimum((X - lo[benda]) / L[benda] * n[benda], n[benda] - 1).astype(np.int64); b = benda.astype(np.int64)
        for H in target:
            if H != target[0]:
                for a in range(3): g = L[:, a] / n[:, a] < H / 1.4; idx[:, a] = np.where(g[b], idx[:, a] // 2, idx[:, a]); n[:, a] = np.where(g, (n[:, a] + 1) // 2, n[:, a])
            k = ((b * 4096 + idx[:, 0]) * 4096 + idx[:, 1]) * 4096 + idx[:, 2]; u, f, inv = np.unique(k, return_index=True, return_inverse=True)
            if len(u) > 0.8 * A.shape[0]: continue
            P = sp.csr_matrix((np.ones(len(inv)), (np.arange(len(inv)), inv.ravel())), (len(inv), len(u))); self.lv.append(self._t(A, inv.ravel())); A = (P.T @ (A @ P)).tocsr(); A.sort_indices(); idx, b = idx[f], b[f]
            if len(u) < 2500: break
        self.lv.append(self._t(A, None)); self.lu = splu(A.tocsc(), permc_spec="MMD_AT_PLUS_A", options=dict(SymmetricMode=True)); self.ukuran = [len(l["x"]) for l in self.lv]

    def _t(self, A, inv):
        """Redaman Jacobi w = 1,7 / lambda_maks(D^-1 A), dari metode pangkat. Pada heksahedral pipih lambda_maks mencapai 4,5."""
        n = A.shape[0]; L = dict(ip=A.indptr.astype(np.int32), ix=A.indices.astype(np.int32), a=A.data, Di=1 / A.diagonal(), inv=inv, x=np.zeros(n), y=np.zeros(n), r=np.zeros(n)); v = np.random.default_rng(0).standard_normal(n); lam = 1.0
        for _ in range(25): spmv(L["ip"], L["ix"], L["a"], v, L["y"]); u = L["y"] * L["Di"]; lam = np.sqrt((u @ u) / (v @ v)); v = u / np.sqrt(u @ u)
        L["w"] = 1.7 / (1.05 * lam); L["lam"] = float(lam)
        if inv is not None: L["inv"] = inv.astype(np.int32); L["ur"] = np.argsort(inv, kind="stable").astype(np.int32); L["pt"] = np.r_[0, np.cumsum(np.bincount(inv))].astype(np.int32); L["bc"] = np.zeros(len(L["pt"]) - 1)
        return L

    def v(self, l, b):
        L = self.lv[l]
        if L["inv"] is None: return self.lu.solve(b)
        M = L["ip"], L["ix"], L["a"]; pra_sapu(*M, L["Di"], b, L["x"], L["r"], L["w"]); jumlah_agregat(L["pt"], L["ur"], L["r"], L["bc"]); sebar(L["x"], self.v(l + 1, L["bc"]), L["inv"]); sapu(*M, L["Di"], b, L["x"], L["y"], L["w"]); return L["y"]

    def __call__(self, r): return self.v(0, r)


# --------------------------------------------------------------- perakitan
def q4(P, Q):
    """Matriks bilinear per elemen penampang (sumbu y, z): M = int NN, Kyy, Kzz, luas."""
    r, s = GP.T; N = np.stack([(1 - r) * (1 - s), (1 + r) * (1 - s), (1 + r) * (1 + s), (1 - r) * (1 + s)], 1) / 4; a = np.stack([-(1 - s), 1 - s, 1 + s, -(1 + s)], 1) / 4; b = np.stack([-(1 - r), -(1 + r), 1 + r, 1 - r], 1) / 4; X = P[Q] * 1e-3; m = len(Q); M = np.zeros((m, 4, 4)); Ky = M.copy(); Kz = M.copy(); A = np.zeros(m)
    for g in range(4):
        J = np.stack([a[g] @ X, b[g] @ X], 1); det = J[:, 0, 0] * J[:, 1, 1] - J[:, 0, 1] * J[:, 1, 0]
        if (det <= 0).any(): raise ValueError("Jacobian tidak positif")
        dy = (J[:, 1, 1, None] * a[g] - J[:, 0, 1, None] * b[g]) / det[:, None]; dz = (-J[:, 1, 0, None] * a[g] + J[:, 0, 0, None] * b[g]) / det[:, None]; M += det[:, None, None] * np.outer(N[g], N[g]); Ky += det[:, None, None] * dy[:, :, None] * dy[:, None]; Kz += det[:, None, None] * dz[:, :, None] * dz[:, None]; A += det
    return M, Ky, Kz, A


class ModelFEM:
    def __init__(self, c, lv):
        G, x, y, z, s = garis(c, lv); P, Q, tag = mesh_yz(G, y, z, s); self.G, self.x, self.P, self.Q, self.c = G, x, P, Q, c; nx, n2 = len(x) - 1, len(P); self.nx, self.n2 = nx, n2; h = np.diff(x) * 1e-3; ce = P[Q].mean(1); xc = .5 * (x[1:] + x[:-1])
        q = np.where(tag == 1, 1, np.where(tag == 2, 2, np.where(tag == 3, 3, 0))).astype(np.int8); self.body = B = np.stack([benda(G, np.full(len(Q), v), ce[:, 0], ce[:, 1], q) for v in xc]); K, RC = material(c, G); self.K, self.RC = K, RC; R = kontak(c); M2, Ky, Kz, A2 = q4(P, Q); self.A2 = A2; ii = np.repeat(Q, 4, 1).ravel(); jj = np.tile(Q, (1, 4)).ravel()
        # Kelompok: 0 = kotak tembaga dan jaket, 1 = isi ruang baterai, 2 = tutup. Simpul antarmuka berkontak digandakan.
        kel = np.zeros(NB, int); kel[SEL + [GAP, SIDE, ENDL, ENDR, HEAD, SLOT]] = 1; kel[LID] = 2; N0 = n2 * (nx + 1); X, Y, Z = np.repeat(x, n2), np.tile(P[:, 0], nx + 1), np.tile(P[:, 1], nx + 1); e = 1e-6; dasar = (abs(X) < G.cx - e) & (abs(Z) < G.cz - e) & (abs(Y) < e); tut = (Y > G.H - e) & (abs(X) < G.cx + e) & (Z > G.g["tutup_z0"] - e) & (Z < G.g["tutup_z1"] + e) & ((abs(abs(X) - G.cx) < e) | (abs(abs(Z) - G.cz) < e))
        i1, i2 = np.flatnonzero(dasar), np.flatnonzero(tut); d = [np.arange(N0) for _ in range(3)]; d[1][i1] = N0 + np.arange(len(i1)); d[2][i2] = N0 + len(i1) + np.arange(len(i2)); self.d = d; self.n = n = N0 + len(i1) + len(i2); self.X = np.stack([np.r_[X, X[i1], X[i2]], np.r_[Y, Y[i1], Y[i2]], np.r_[Z, Z[i1], Z[i2]]], 1) * 1e-3
        blok = np.flatnonzero(np.r_[True, (B[1:] != B[:-1]).any(1), True]); Kt = Ct = None; self.cb = np.zeros((NB, n)); self.simpul_benda = {}
        one = lambda i, v: sp.coo_matrix((v, i), (nx + 1, nx + 1)).tocsr()
        for a, b in zip(blok[:-1], blok[1:]):
            l = np.arange(a, b); I = np.r_[l, l, l + 1, l + 1]; J = np.r_[l, l + 1, l, l + 1]; S1 = one((I, J), np.r_[1 / h[l], -1 / h[l], -1 / h[l], 1 / h[l]]); M1 = one((I, J), np.r_[h[l] / 3, h[l] / 6, h[l] / 6, h[l] / 3]); m1 = np.bincount(np.r_[l, l + 1], np.r_[h[l], h[l]] / 2, nx + 1); bd = B[a]
            for g in np.unique(kel[bd]):
                w = (kel[bd] == g).astype(float); T = lambda E: sp.coo_matrix((E.ravel(), (ii, jj)), (n2, n2)).tocsr(); k = [w * K[a_][bd] for a_ in range(3)]; Kg = sp.kron(S1, T(M2 * k[0][:, None, None]), "csr") + sp.kron(M1, T(Ky * k[1][:, None, None] + Kz * k[2][:, None, None]), "csr"); Cg = sp.kron(M1, T(M2 * (w * RC[bd])[:, None, None]), "csr")
                Kg, Cg = [self._pindah(E, d[g], n) for E in (Kg, Cg)]; Kt = Kg if Kt is None else Kt + Kg; Ct = Cg if Ct is None else Ct + Cg
            for i in np.unique(bd):
                w = bd == i; f = np.bincount(Q[w].ravel(), np.repeat(M2[w].sum(2) * RC[i], 1, 0).ravel(), n2); v = np.outer(m1, f).ravel(); np.add.at(self.cb[i], d[kel[i]], v); nn = np.unique(Q[w]); lay = np.arange(a, b + 1); self.simpul_benda.setdefault(int(i), []).append(d[kel[i]][(lay[:, None] * n2 + nn[None]).ravel()])
        self.simpul_benda = {i: np.unique(np.concatenate(v)) for i, v in self.simpul_benda.items()}; I, J, V = [], [], []; self.Fb = np.zeros((6, n)); self.luas_kontak = {}; self.kel = kel; self.muka_kontak = []; self.muka_luar = []    # muka disimpan untuk penulis berkas ANSYS: simpul dof sisi kontak, sisi target, h

        def tambah(a, b, m, h_):                          # a, b: dof (ne, 4) dua sisi; m: massa permukaan (ne, 4, 4)
            for p, q_, s_ in ((a, a, 1), (b, b, 1), (a, b, -1), (b, a, -1)): I.append(np.repeat(p, 4, 1).ravel()); J.append(np.tile(q_, (1, 4)).ravel()); V.append(s_ * (m * h_[:, None, None]).ravel())
        m1d = np.array([[2, 1], [1, 2]]) / 6
        def muka_x(edge, hx, i):                          # edge: (ne,2) simpul penampang; tiap sisi x lapis i
            p = np.stack([i[:, None] * n2 + edge[None, :, 0], i[:, None] * n2 + edge[None, :, 1], (i + 1)[:, None] * n2 + edge[None, :, 1], (i + 1)[:, None] * n2 + edge[None, :, 0]], -1).reshape(-1, 4); L = np.linalg.norm(P[edge[:, 1]] - P[edge[:, 0]], axis=1) * 1e-3; m = np.zeros((4, 4)); sg = [(0, 0), (0, 1), (1, 1), (1, 0)]
            for u in range(4):
                for v in range(4): m[u, v] = m1d[sg[u][0], sg[v][0]] * m1d[sg[u][1], sg[v][1]]
            return p, np.outer(hx, L).ravel()[:, None, None] * m
        E = np.sort(np.concatenate([Q[:, [i, (i + 1) % 4]] for i in range(4)]), 1); eq = np.tile(np.arange(len(Q)), 4); uE, uf, cn = np.unique(E, axis=0, return_index=True, return_counts=True)
        def sisi(f): m = f(P[uE[:, 0]]) & f(P[uE[:, 1]]); return uE[m]
        # Lantai ruang baterai
        ed = sisi(lambda p: (abs(p[:, 0]) < e) & (abs(p[:, 1]) < G.cz + e)); lay = np.flatnonzero(abs(xc) < G.cx); p, m = muka_x(ed, h[lay], lay); zc = P[ed].mean(1)[:, 1]; XX = np.repeat(xc[lay], len(ed)); ZZ = np.tile(zc, len(lay)); ba = benda(G, XX, np.full(len(XX), .01), ZZ, np.zeros(len(XX), np.int8)); hc = 1 / R[FLOOR, ba]; tambah(d[1][p], d[0][p], m, hc); self.muka_kontak += [("Kontak_Sel_%02d_Lantai" % i if i <= 6 else "Kontak_Udara_Lantai", d[1][p[w]], d[0][p[w]], float(hc[w][0])) for i, w in [(i, ba == i) for i in SEL] + [(7, ba > 6)]]
        self.wk = []
        for i in range(6): w = ba == i + 1; f = np.zeros(n); v = (m[w].sum(2) * hc[w][:, None]).ravel(); np.add.at(f, d[1][p[w]].ravel(), v); np.add.at(f, d[0][p[w]].ravel(), -v); self.wk.append(f); self.luas_kontak["sel_%d" % (i + 1)] = float(m[w].sum())
        # Tepi tutup terhadap cincin
        ht = 1 / R[LID, RING]
        for i, xs in ((0, -G.cx), (1, G.cx)):
            k = int(np.argmin(abs(x - xs))); w = np.flatnonzero(B[int(np.flatnonzero(abs(xc) < G.cx)[0])] == LID); p = k * n2 + Q[w]; tambah(d[2][p], d[0][p], M2[w], np.full(len(w), ht)); self.muka_kontak.append(("Kontak_Tutup_Cincin", d[2][p], d[0][p], ht)); self.luas_kontak["tutup_x%d" % i] = float(A2[w].sum())
        for zt in {G.g["tutup_z0"], G.g["tutup_z1"]}:
            if abs(abs(zt) - G.cz) < e: ed = sisi(lambda p: (abs(p[:, 1] - zt) < e) & (p[:, 0] > G.H - e)); p, m = muka_x(ed, h[lay], lay); tambah(d[2][p], d[0][p], m, np.full(len(p), ht)); self.muka_kontak.append(("Kontak_Tutup_Cincin", d[2][p], d[0][p], ht)); self.luas_kontak["tutup_z%.0f" % zt] = float(m.sum())
        # Konveksi luar: matriks H dan vektor hs per koefisien satuan
        Hi, Hj, Hv, hs = [], [], [], np.zeros(n)
        def konv(p, m, grup): p = d[grup][p]; self.muka_luar.append(p); Hi.append(np.repeat(p, 4, 1).ravel()); Hj.append(np.tile(p, (1, 4)).ravel()); Hv.append(m.ravel()); np.add.at(hs, p.ravel(), m.sum(2).ravel())
        for k in (0, nx): konv(k * n2 + Q, M2, 0)
        al = np.arange(nx)
        for zt in (-G.Z, G.Z): konv(*muka_x(sisi(lambda p: abs(p[:, 1] - zt) < e), h, al), 0)
        ed = sisi(lambda p: abs(p[:, 0] - G.ytop) < e); p, m = muka_x(ed, h, al); bt = kel[benda(G, np.repeat(xc, len(ed)), np.full(len(p), G.ytop - .01), np.tile(P[ed].mean(1)[:, 1], nx), np.zeros(len(p), np.int8))]
        for g in np.unique(bt): konv(p[bt == g], m[bt == g], g)
        cat = np.concatenate; self.H = sp.coo_matrix((cat(Hv), (cat(Hi), cat(Hj))), (n, n)).tocsr(); self.hs = hs; self.A_luar = float(hs.sum()); self.hd = np.zeros(n)
        if c["batas"].get("h_dasar_W_m2K"): p, m = muka_x(sisi(lambda p: abs(p[:, 0] + G.t) < e), h, al); f = c["batas"]["h_dasar_W_m2K"] / c["batas"]["h_luar_W_m2K"]; Hb = sp.coo_matrix(((m * f).ravel(), (np.repeat(p, 4, 1).ravel(), np.tile(p, (1, 4)).ravel())), (n, n)).tocsr(); self.H = self.H + Hb; np.add.at(self.hs, p.ravel(), (m * f).sum(2).ravel())
        self.A = (Kt + sp.coo_matrix((cat(V), (cat(I), cat(J))), (n, n)).tocsr() + c["batas"]["h_luar_W_m2K"] * self.H).tocsr(); self.C = Ct.tocsr(); self.fsel = np.array([self.cb[i] / self.cb[i].sum() for i in SEL]); self.elemen = nx * len(Q); self.mutu = mutu_hex(P, Q, x); k = K.max(0); dom = np.full(n, -1); best = np.zeros(n)
        for i, v in self.simpul_benda.items(): w = v[k[i] > best[v]]; dom[w] = i; best[w] = k[i]
        pakai = dom >= 0; self.pakai = pakai; self.dom = np.where(pakai, dom, 0)
        if not pakai.all(): D = sp.diags((~pakai).astype(float)); self.A = (self.A + D).tocsr()
        self.volume = {i: float(self.cb[i].sum() / RC[i]) for i in self.simpul_benda}

    @staticmethod
    def _pindah(E, d, n):
        E = E.tocoo(); r = sp.coo_matrix((E.data, (d[E.row], d[E.col])), (n, n)).tocsr(); r.eliminate_zeros(); return r


class LangkahFEM:
    def __init__(self, m, dt, tol=1e-8, maxit=3000):
        self.m, self.dt, self.tol, self.maxit = m, dt, tol, maxit; A = (m.A + m.C / dt).tocsr(); A.sort_indices(); C = m.C.tocsr(); C.sort_indices(); self.Aa = A.indptr.astype(np.int32), A.indices.astype(np.int32), A.data; self.Cc = C.indptr.astype(np.int32), C.indices.astype(np.int32), C.data; self.K = Agregasi(A, m.X, m.dom); n = m.n; self.u, self.lama, self.b, self.r, self.p, self.q, self.w = [np.zeros(n) for _ in range(7)]; self.iter = 0; S = m.c["suhu"]; self.f0 = m.c["batas"]["h_luar_W_m2K"] * m.hs * (S["T_lingkungan_C"] - S["T0_C"])

    def maju(self, Psel):
        spmv(*self.Cc, self.u, self.b); self.b /= self.dt; self.b += self.f0 + Psel @ self.m.fsel; g = 2 * self.u - self.lama; self.lama[:] = self.u; self.u[:] = g; sisa(*self.Aa, self.b, self.u, self.r); rr = dot(self.r, self.r); lim = self.tol ** 2 * dot(self.b, self.b); it = 0; rz = 1.0
        while rr > lim and it < self.maxit:
            z = self.K(self.r); new = dot(self.r, z); arah(self.p, z, new / rz if it else 0.0); rz = new; rr = perbarui(self.u, self.p, self.r, self.q, rz / spmv(*self.Aa, self.p, self.q)); it += 1
        self.iter = it; self.res = float((rr / max(dot(self.b, self.b), 1e-300)) ** .5)
        if it >= self.maxit: raise RuntimeError("PCG tidak konvergen")
