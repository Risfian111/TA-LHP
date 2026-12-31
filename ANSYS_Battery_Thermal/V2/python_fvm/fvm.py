"""Konduksi transien 3D dengan metode volume hingga pada grid Cartesian tak seragam. BUKAN ANSYS.

Material ortotropik, resistansi kontak pada muka mana pun, konveksi, sumber volumetrik berubah waktu.
Waktu: Euler implisit. Penyelesai: gradien konjugat dengan prasyarat multigrid agregasi
atau diagonal saja. Kedua prasyarat menuju solusi yang sama. SI, suhu relatif terhadap T0."""
import numpy as np
from numba import njit, prange


@njit(parallel=True, fastmath=True, cache=True)
def _kali(p, q, D, Gx, Gy, Gz):
    nx, ny, nz = p.shape; s = 0.0
    for i in prange(1, nx - 1):
        t = 0.0
        for j in range(1, ny - 1):
            for k in range(1, nz - 1):
                v = (D[i, j, k] * p[i, j, k] - Gx[i, j, k] * p[i - 1, j, k] - Gx[i + 1, j, k] * p[i + 1, j, k] - Gy[i, j, k] * p[i, j - 1, k]
                     - Gy[i, j + 1, k] * p[i, j + 1, k] - Gz[i, j, k] * p[i, j, k - 1] - Gz[i, j, k + 1] * p[i, j, k + 1])
                q[i, j, k] = v; t += v * p[i, j, k]
        s += t
    return s


@njit(parallel=True, fastmath=True, cache=True)
def _pcg(x, b, D, Gx, Gy, Gz, r, p, q, tol, maxit):
    nx, ny, nz = x.shape; _kali(x, q, D, Gx, Gy, Gz); rz = 0.0; bb = 0.0; rr = 0.0
    for i in prange(1, nx - 1):
        a = 0.0; c = 0.0; e = 0.0
        for j in range(1, ny - 1):
            for k in range(1, nz - 1):
                v = b[i, j, k] - q[i, j, k]; r[i, j, k] = v; p[i, j, k] = v / D[i, j, k]; a += v * p[i, j, k]; c += b[i, j, k] ** 2; e += v * v
        rz += a; bb += c; rr += e
    lim = tol * tol * bb; it = 0
    while rr > lim and it < maxit:
        al = rz / _kali(p, q, D, Gx, Gy, Gz); new = 0.0; rr = 0.0
        for i in prange(1, nx - 1):
            a = 0.0; e = 0.0
            for j in range(1, ny - 1):
                for k in range(1, nz - 1):
                    x[i, j, k] += al * p[i, j, k]; v = r[i, j, k] - al * q[i, j, k]; r[i, j, k] = v; a += v * v / D[i, j, k]; e += v * v
            new += a; rr += e
        be = new / rz; rz = new
        for i in prange(1, nx - 1):
            for j in range(1, ny - 1):
                for k in range(1, nz - 1): p[i, j, k] = r[i, j, k] / D[i, j, k] + be * p[i, j, k]
        it += 1
    return it, (rr / bb) ** 0.5 if bb > 0 else 0.0


@njit(parallel=True, fastmath=True, cache=True)
def _sisa(x, b, D, Gx, Gy, Gz, r):
    """r = b - A x. Kembalikan norma kuadrat r dan b."""
    nx, ny, nz = x.shape; _kali(x, r, D, Gx, Gy, Gz); rr = 0.0; bb = 0.0
    for i in prange(1, nx - 1):
        e = 0.0; c = 0.0
        for j in range(1, ny - 1):
            for k in range(1, nz - 1): v = b[i, j, k] - r[i, j, k]; r[i, j, k] = v; e += v * v; c += b[i, j, k] ** 2
        rr += e; bb += c
    return rr, bb


@njit(parallel=True, fastmath=True, cache=True)
def _batasi(r, ax, jy, kz, bc):
    """Jumlahkan sisa halus ke agregat kasar (berbantalan). ax: batas indeks x tiap agregat, jadi tiap utas menulis bagiannya sendiri."""
    for a in prange(len(ax) - 1):
        bc[a + 1] = 0.0
        for i in range(ax[a], ax[a + 1]):
            for j in range(len(jy)):
                for k in range(len(kz)): bc[a + 1, jy[j] + 1, kz[k] + 1] += r[i + 1, j + 1, k + 1]


@njit(parallel=True, fastmath=True, cache=True)
def _haluskan(x, b, D, Gx, Gy, Gz, r, w):
    """Satu sapuan Jacobi teredam: x += w (b - A x) / D."""
    nx, ny, nz = x.shape; _kali(x, r, D, Gx, Gy, Gz)
    for i in prange(1, nx - 1):
        for j in range(1, ny - 1):
            for k in range(1, nz - 1): x[i, j, k] += w * (b[i, j, k] - r[i, j, k]) / D[i, j, k]


@njit(parallel=True, fastmath=True, cache=True)
def _awal(x, b, D, w):
    nx, ny, nz = x.shape
    for i in prange(1, nx - 1):
        for j in range(1, ny - 1):
            for k in range(1, nz - 1): x[i, j, k] = w * b[i, j, k] / D[i, j, k]


@njit(parallel=True, fastmath=True, cache=True)
def _sebar(x, xc, ix, jy, kz, al):
    for i in prange(len(ix)):
        for j in range(len(jy)):
            for k in range(len(kz)): x[i + 1, j + 1, k + 1] += al * xc[ix[i] + 1, jy[j] + 1, kz[k] + 1]


@njit(parallel=True, fastmath=True, cache=True)
def _dot(a, b):
    nx, ny, nz = a.shape; s = 0.0
    for i in prange(1, nx - 1):
        e = 0.0
        for j in range(1, ny - 1):
            for k in range(1, nz - 1): e += a[i, j, k] * b[i, j, k]
        s += e
    return s


@njit(parallel=True, fastmath=True, cache=True)
def _arah(p, z, be):
    nx, ny, nz = p.shape
    for i in prange(1, nx - 1):
        for j in range(1, ny - 1):
            for k in range(1, nz - 1): p[i, j, k] = z[i, j, k] + be * p[i, j, k]


@njit(parallel=True, fastmath=True, cache=True)
def _perbarui(x, p, r, q, al):
    nx, ny, nz = x.shape; rr = 0.0
    for i in prange(1, nx - 1):
        e = 0.0
        for j in range(1, ny - 1):
            for k in range(1, nz - 1): x[i, j, k] += al * p[i, j, k]; v = r[i, j, k] - al * q[i, j, k]; r[i, j, k] = v; e += v * v
        rr += e
    return rr


class Multigrid:
    """Prasyarat V(1,1) simetris. Tiap tingkat menggabungkan sel bertetangga sampai lebar tertentu tanpa melintasi bidang CAD utama,
    sehingga operatornya tetap 7 titik dan memakai kernel yang sama. Tingkat terakhir difaktorkan langsung."""

    def __init__(self, m, D, bidang, lebar, w=0.9, al=1.0):
        from scipy.sparse import coo_matrix; from scipy.sparse.linalg import splu
        self.w, self.al = w, al; q = (slice(1, -1),) * 3; jum = lambda G: G[0][q] + G[0][2:, 1:-1, 1:-1] + G[1][q] + G[1][1:-1, 2:, 1:-1] + G[2][q] + G[2][1:-1, 1:-1, 2:]; E = np.where(m.aktif, D[q] - jum(m.G), 0.0); f = [np.array(v) for v in m.f]; self.lv = [dict(D=D, G=m.G, r=np.zeros_like(D), x=np.zeros_like(D))]
        for H in lebar:
            idx, st = [], []
            for a in range(3):
                g = [0]; mulai = f[a][0]
                for i in range(1, len(f[a]) - 1): 
                    if f[a][i + 1] - mulai > H * 1.0001 or np.abs(bidang[a] - f[a][i]).min() < 1e-9: g.append(i); mulai = f[a][i]
                g = np.array(g); st.append(g); k = np.zeros(len(f[a]) - 1, np.int64); k[g[1:]] = 1; idx.append(np.cumsum(k))
            if all(len(g) == len(v) - 1 for g, v in zip(st, f)): continue
            red = lambda A: np.add.reduceat(np.add.reduceat(np.add.reduceat(A, st[0], 0), st[1], 1), st[2], 2); L = self.lv[-1]; Gc = []; n = [len(g) for g in st]
            for a, G in enumerate(L["G"]):
                cut = np.zeros(len(f[a]) - 1, bool); cut[st[a]] = True; cut[0] = False; s = [None] * 3; s[a] = slice(None); P = np.zeros([v + 2 for v in n]); P[q] = red(np.where(cut[tuple(s)], G[q], 0.0)); Gc.append(P)
            E = red(E); Dc = np.ones([v + 2 for v in n]); d = E + jum(Gc); Dc[q] = np.where(d > 0, d, 1.0); L.update(i=idx, ax=np.r_[st[0], len(idx[0])]); f = [v[np.r_[g, len(v) - 1]] for v, g in zip(f, st)]; self.lv.append(dict(D=Dc, G=Gc, r=np.zeros_like(Dc), x=np.zeros_like(Dc), b=np.zeros_like(Dc)))
        L = self.lv[-1]; n = [v - 2 for v in L["D"].shape]; no = np.arange(np.prod(n)).reshape(n); I, J, V = [no.ravel()], [no.ravel()], [L["D"][q].ravel()]
        for a, G in enumerate(L["G"]):
            hi = [slice(None)] * 3; lo = [slice(None)] * 3; hi[a] = slice(1, None); lo[a] = slice(0, -1); g = G[q][tuple(hi)].ravel(); A_, B_ = no[tuple(lo)].ravel(), no[tuple(hi)].ravel(); I += [A_, B_]; J += [B_, A_]; V += [-g, -g]
        self.lu = splu(coo_matrix((np.concatenate(V), (np.concatenate(I), np.concatenate(J)))).tocsc(), permc_spec="MMD_AT_PLUS_A", options=dict(SymmetricMode=True)); self.q = q; self.ukuran = [int(np.prod([v - 2 for v in L["D"].shape])) for L in self.lv]

    def _v(self, l, b):
        L = self.lv[l]; x = L["x"]
        if l == len(self.lv) - 1: x[self.q] = self.lu.solve(b[self.q].ravel()).reshape([v - 2 for v in x.shape]); return x
        _awal(x, b, L["D"], self.w); _sisa(x, b, L["D"], *L["G"], L["r"]); N = self.lv[l + 1]; _batasi(L["r"], L["ax"], L["i"][1], L["i"][2], N["b"]); _sebar(x, self._v(l + 1, N["b"]), *L["i"], self.al); _haluskan(x, b, L["D"], *L["G"], L["r"], self.w); return x

    def __call__(self, r): return self._v(0, r)


def pcg_mg(x, b, D, G, r, p, q, tol, maxit, K):
    rr, bb = _sisa(x, b, D, *G, r); lim = tol * tol * bb; it = 0; rz = 1.0
    while rr > lim and it < maxit:
        z = K(r); new = _dot(r, z); _arah(p, z, new / rz if it else 0.0); rz = new; rr = _perbarui(x, p, r, q, rz / _kali(p, q, D, *G)); it += 1
    return it, (rr / bb) ** .5 if bb > 0 else 0.0


@njit(parallel=True, cache=True)
def _stat(x, body, C, nb):
    """Per benda: jumlah C T, maksimum, minimum, indeks maksimum. x berbantalan satu lapis."""
    nx = body.shape[0]; s = np.zeros((nx, nb)); hi = np.full((nx, nb), -1e30); lo = np.full((nx, nb), 1e30); at = np.zeros((nx, nb), np.int64)
    for i in prange(nx):
        for j in range(body.shape[1]):
            for k in range(body.shape[2]):
                b = body[i, j, k]; t = x[i + 1, j + 1, k + 1]; s[i, b] += C[i, j, k] * t
                if t > hi[i, b]: hi[i, b] = t; at[i, b] = (i * body.shape[1] + j) * body.shape[2] + k
                if t < lo[i, b]: lo[i, b] = t
    S = np.zeros(nb); Hh = np.full(nb, -1e30); Ll = np.full(nb, 1e30); A = np.zeros(nb, np.int64)
    for i in range(nx):
        for b in range(nb):
            S[b] += s[i, b]
            if hi[i, b] > Hh[b]: Hh[b] = hi[i, b]; A[b] = at[i, b]
            if lo[i, b] < Ll[b]: Ll[b] = lo[i, b]
    return S, Hh, Ll, A


class Model:
    """x, y, z: bidang muka (m). K: (3, nb) konduktivitas per benda, RC: rho cp per benda, R: (nb, nb) resistansi kontak per luas."""

    def __init__(self, x, y, z, body, K, RC, R=None, mati=()):
        self.f = [np.asarray(a, float) for a in (x, y, z)]; self.d = [np.diff(a) for a in self.f]; self.c = [.5 * (a[1:] + a[:-1]) for a in self.f]; self.body = body.astype(np.int64); self.n = body.shape; self.nb = len(RC)
        dx, dy, dz = self.d; self.vol = dx[:, None, None] * dy[None, :, None] * dz[None, None, :]; self.aktif = ~np.isin(body, list(mati)); self.C = np.where(self.aktif, RC[self.body] * self.vol, 0.0); self.RC = RC
        self.luas = [np.broadcast_to((dy[:, None] * dz[None])[None], self.n), np.broadcast_to((dx[:, None] * dz[None])[:, None], self.n), np.broadcast_to((dx[:, None] * dy[None])[:, :, None], self.n)]
        self.half = []; self.G = []
        for a in range(3):
            s = [None] * 3; s[a] = slice(None); h = .5 * self.d[a][tuple(s)] / K[a][self.body]; self.half.append(h); lo = [slice(None)] * 3; hi = [slice(None)] * 3; lo[a] = slice(0, -1); hi[a] = slice(1, None); lo, hi = tuple(lo), tuple(hi)
            r = h[lo] + h[hi]
            if R is not None: r = r + R[self.body[lo], self.body[hi]]
            G = np.zeros([n + 2 for n in self.n]); t = [slice(1, -1)] * 3; t[a] = slice(2, -1); G[tuple(t)] = np.where(self.aktif[lo] & self.aktif[hi], self.luas[a][lo] / r, 0.0); self.G.append(G)
        self.bc = {}

    def tepi(self, a, sisi):
        m = np.zeros(self.n, bool); s = [slice(None)] * 3; s[a] = 0 if sisi < 0 else -1; m[tuple(s)] = True; return m

    def konveksi(self, nama, h, Tinf, muka):
        i, UA, A = [], [], []
        for a, topeng in muka: m = topeng & self.aktif; i.append(np.flatnonzero(m)); ar = self.luas[a][m]; UA.append(ar / (1 / h + self.half[a][m])); A.append(ar)
        self.bc[nama] = dict(h=h, T=Tinf, i=np.concatenate(i), UA=np.concatenate(UA), A=float(np.concatenate(A).sum()))

    def diagonal(self, dt):
        Gx, Gy, Gz = self.G; q = (slice(1, -1),) * 3; S = Gx[q] + Gx[2:, 1:-1, 1:-1] + Gy[q] + Gy[1:-1, 2:, 1:-1] + Gz[q] + Gz[1:-1, 1:-1, 2:]; f = S.ravel()
        for b in self.bc.values(): np.add.at(f, b["i"], b["UA"])
        D = np.ones_like(Gx); D[q] = np.where(self.aktif, S + (self.C / dt if np.isfinite(dt) else 0.0), 1.0); return D

    def mutu(self):
        dx, dy, dz = self.d; e = 4 * (dx[:, None, None] ** 2 + dy[None, :, None] ** 2 + dz[None, None] ** 2); q = (41.5692 * self.vol / e ** 1.5)[self.aktif]; L = np.stack(np.broadcast_arrays(dx[:, None, None], dy[None, :, None], dz[None, None]))
        r = (L.max(0) / L.min(0))[self.aktif]; g = max(float(np.maximum(d[1:] / d[:-1], d[:-1] / d[1:]).max()) for d in self.d); return dict(mutu_min=float(q.min()), mutu_rata=float(q.mean()), rasio_aspek_maks=float(r.max()), rasio_ukuran_maks=g)


class Langkah:
    def __init__(self, m, dt, T0, tol=1e-8, maxit=20000, bidang=None, lebar=(2.5e-3, 5e-3, 10e-3, 20e-3, 40e-3)):
        self.m, self.dt, self.T0, self.tol, self.maxit = m, dt, float(T0), tol, maxit; s = m.G[0].shape; self.x = np.zeros(s); self.lama = np.zeros(s); self.w = [np.zeros(s) for _ in range(3)]; self.b = np.zeros(s); self.D = m.diagonal(dt); self.tetap = np.zeros(m.n); f = self.tetap.ravel()
        for b in m.bc.values(): np.add.at(f, b["i"], b["UA"] * (b["T"] - self.T0))
        self.iter = 0; self.res = 0.0; self.K = Multigrid(m, self.D, bidang, lebar) if bidang is not None else None

    @property
    def T(self): return self.x[1:-1, 1:-1, 1:-1]

    def maju(self, S):
        q = (slice(1, -1),) * 3; self.b[q] = (self.m.C / self.dt * self.T if np.isfinite(self.dt) else 0.0) + S + self.tetap; g = 2 * self.x - self.lama; self.lama[:] = self.x; self.x[:] = g
        self.iter, self.res = pcg_mg(self.x, self.b, self.D, self.m.G, *self.w, self.tol, self.maxit, self.K) if self.K else _pcg(self.x, self.b, self.D, *self.m.G, *self.w, self.tol, self.maxit)
        if self.iter >= self.maxit: raise RuntimeError("PCG tidak konvergen, residu %.1e" % self.res)

    def keluar(self, nama): b = self.m.bc[nama]; return float((b["UA"] * (self.T.ravel()[b["i"]] - (b["T"] - self.T0))).sum())


def rata_langkah(t, P, e):
    """Integral eksak P(t) linear sepotong-sepotong pada batas langkah e -> rata-rata tiap langkah, kumulatif."""
    E = np.r_[0.0, np.cumsum(np.diff(t) * .5 * (P[1:] + P[:-1]))]; i = np.clip(np.searchsorted(t, e, side="right") - 1, 0, len(t) - 2); u = e - t[i]; k = E[i] + P[i] * u + .5 * (P[i + 1] - P[i]) / (t[i + 1] - t[i]) * u * u; return np.diff(k) / np.diff(e), k
