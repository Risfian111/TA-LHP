"""Solver konduksi panas transien 3D dengan metode volume hingga (FVM).

BUKAN ANSYS. Kode mandiri: grid Cartesian tak seragam yang bidangnya berimpit
dengan bidang CAD, material ortotropik, resistansi kontak, konveksi, dan sumber
panas yang berubah terhadap waktu. Waktu: Euler implisit. Sistem linear: gradien
konjugat berprasyarat Jacobi. Satuan SI; suhu dalam derajat C.
"""
import numpy as np
from numba import njit, prange


# ------------------------------------------------------------------ kernel
@njit(parallel=True, fastmath=True, cache=True)
def _apply(p, q, D, Gx, Gy, Gz):
    nx, ny, nz = p.shape
    s = 0.0
    for i in prange(1, nx - 1):
        t = 0.0
        for j in range(1, ny - 1):
            for k in range(1, nz - 1):
                v = (D[i, j, k] * p[i, j, k]
                     - Gx[i, j, k] * p[i - 1, j, k] - Gx[i + 1, j, k] * p[i + 1, j, k]
                     - Gy[i, j, k] * p[i, j - 1, k] - Gy[i, j + 1, k] * p[i, j + 1, k]
                     - Gz[i, j, k] * p[i, j, k - 1] - Gz[i, j, k + 1] * p[i, j, k + 1])
                q[i, j, k] = v
                t += v * p[i, j, k]
        s += t
    return s


@njit(parallel=True, fastmath=True, cache=True)
def _pcg(x, b, D, Gx, Gy, Gz, r, p, q, tol, maxit):
    nx, ny, nz = x.shape
    _apply(x, q, D, Gx, Gy, Gz)
    rz = 0.0; bb = 0.0; rr = 0.0
    for i in prange(1, nx - 1):
        a = 0.0; c = 0.0; e = 0.0
        for j in range(1, ny - 1):
            for k in range(1, nz - 1):
                v = b[i, j, k] - q[i, j, k]
                r[i, j, k] = v
                p[i, j, k] = v / D[i, j, k]
                a += v * p[i, j, k]; c += b[i, j, k] ** 2; e += v * v
        rz += a; bb += c; rr += e
    lim = tol * tol * bb
    it = 0
    while rr > lim and it < maxit:
        al = rz / _apply(p, q, D, Gx, Gy, Gz)
        new = 0.0; rr = 0.0
        for i in prange(1, nx - 1):
            a = 0.0; e = 0.0
            for j in range(1, ny - 1):
                for k in range(1, nz - 1):
                    x[i, j, k] += al * p[i, j, k]
                    v = r[i, j, k] - al * q[i, j, k]
                    r[i, j, k] = v
                    a += v * v / D[i, j, k]; e += v * v
            new += a; rr += e
        be = new / rz; rz = new
        for i in prange(1, nx - 1):
            for j in range(1, ny - 1):
                for k in range(1, nz - 1):
                    p[i, j, k] = r[i, j, k] / D[i, j, k] + be * p[i, j, k]
        it += 1
    return it, (rr / bb) ** 0.5 if bb > 0 else 0.0


@njit(cache=True)
def _stats(T, body, C, nb):
    """Per benda: jumlah C*T, jumlah C, maks, min, dan indeks maks."""
    s = np.zeros(nb); c = np.zeros(nb)
    hi = np.full(nb, -1e30); lo = np.full(nb, 1e30); at = np.zeros((nb, 3), np.int64)
    nx, ny, nz = body.shape
    for i in range(nx):
        for j in range(ny):
            for k in range(nz):
                b = body[i, j, k]; t = T[i, j, k]
                s[b] += C[i, j, k] * t; c[b] += C[i, j, k]
                if t > hi[b]:
                    hi[b] = t; at[b, 0] = i; at[b, 1] = j; at[b, 2] = k
                if t < lo[b]: lo[b] = t
    return s, c, hi, lo, at


@njit(parallel=True, cache=True)
def _flux(T, Gx, Gy, Gz, dx, dy, dz, qx, qy, qz):
    """Fluks panas (W/m2) di pusat volume: rata-rata fluks dua muka berhadapan."""
    nx, ny, nz = qx.shape
    for i in prange(nx):
        for j in range(ny):
            for k in range(nz):
                a, b, c = i + 1, j + 1, k + 1
                t = T[a, b, c]
                qx[i, j, k] = 0.5 * (Gx[a, b, c] * (T[a - 1, b, c] - t) + Gx[a + 1, b, c] * (t - T[a + 1, b, c])) / (dy[j] * dz[k])
                qy[i, j, k] = 0.5 * (Gy[a, b, c] * (T[a, b - 1, c] - t) + Gy[a, b + 1, c] * (t - T[a, b + 1, c])) / (dx[i] * dz[k])
                qz[i, j, k] = 0.5 * (Gz[a, b, c] * (T[a, b, c - 1] - t) + Gz[a, b, c + 1] * (t - T[a, b, c + 1])) / (dx[i] * dy[j])


# ------------------------------------------------------------------- model
class Model:
    """x, y, z: bidang muka (m). k = (kx, ky, kz), rhoc: larik per volume.
    Rc: {sumbu: larik resistansi kontak per luas pada muka} (m2K/W)."""

    def __init__(self, x, y, z, body, k, rhoc, active=None, Rc=None):
        self.f = [np.asarray(a, float) for a in (x, y, z)]
        self.d = [np.diff(a) for a in self.f]
        self.c = [0.5 * (a[1:] + a[:-1]) for a in self.f]
        self.n = body.shape
        self.body = body.astype(np.int64)
        self.active = np.ones(self.n, bool) if active is None else active
        dx, dy, dz = self.d
        self.vol = dx[:, None, None] * dy[None, :, None] * dz[None, None, :]
        self.C = np.where(self.active, rhoc * self.vol, 0.0)
        self.k = k
        self.area = [np.broadcast_to((dy[:, None] * dz[None, :])[None], self.n),
                     np.broadcast_to((dx[:, None] * dz[None, :])[:, None, :], self.n),
                     np.broadcast_to((dx[:, None] * dy[None, :])[:, :, None], self.n)]
        self.half = []                       # resistansi setengah volume per luas
        for a in range(3):
            s = [None] * 3; s[a] = slice(None)
            self.half.append(0.5 * self.d[a][tuple(s)] / k[a])
        pad = tuple(n + 2 for n in self.n)
        self.G = []
        for a in range(3):
            G = np.zeros(pad)
            lo = [slice(None)] * 3; hi = [slice(None)] * 3
            lo[a] = slice(0, -1); hi[a] = slice(1, None)
            lo, hi = tuple(lo), tuple(hi)
            R = self.half[a][lo] + self.half[a][hi]
            if Rc and a in Rc: R = R + Rc[a]
            g = np.where(self.active[lo] & self.active[hi], self.area[a][lo] / R, 0.0)
            t = [slice(1, -1)] * 3; t[a] = slice(2, -1)
            G[tuple(t)] = g
            self.G.append(G)
        self.bc = {}

    def convection(self, name, h, Tinf, faces):
        """faces: daftar (sumbu, sisi, topeng 3D) dengan sisi -1 atau +1."""
        idx, UA, A = [], [], []
        for a, side, mask in faces:
            m = mask & self.active
            idx.append(np.flatnonzero(m)); ar = self.area[a][m]
            UA.append(ar / (1.0 / h + self.half[a][m])); A.append(ar)
        self.bc[name] = dict(h=h, Tinf=Tinf, idx=np.concatenate(idx), UA=np.concatenate(UA), A=np.concatenate(A).sum())

    def edge(self, a, side):
        m = np.zeros(self.n, bool); s = [slice(None)] * 3
        s[a] = 0 if side < 0 else -1; m[tuple(s)] = True
        return m

    def matrix(self, dt):
        Gx, Gy, Gz = self.G
        inn = (slice(1, -1),) * 3
        S = (Gx[inn] + Gx[2:, 1:-1, 1:-1] + Gy[inn] + Gy[1:-1, 2:, 1:-1] + Gz[inn] + Gz[1:-1, 1:-1, 2:]).copy()
        f = S.ravel()
        for b in self.bc.values(): np.add.at(f, b["idx"], b["UA"])
        D = np.ones_like(Gx)
        D[inn] = np.where(self.active, S + (self.C / dt if np.isfinite(dt) else 0.0), 1.0)
        return D

    def quality(self):
        """Mutu elemen seperti Element Quality: 1 = kubus sempurna."""
        dx, dy, dz = self.d
        e = 4 * (dx[:, None, None] ** 2 + dy[None, :, None] ** 2 + dz[None, None, :] ** 2)
        q = (41.5692 * self.vol / e ** 1.5)[self.active]
        lo = np.minimum(np.minimum(dx[:, None, None], dy[None, :, None]), dz[None, None, :])
        hi = np.maximum(np.maximum(dx[:, None, None], dy[None, :, None]), dz[None, None, :])
        return float(q.min()), float(q.mean()), float((hi / lo)[self.active].max())


class Stepper:
    """Integrasi waktu Euler implisit. T dan suhu lingkungan relatif terhadap Tref."""

    def __init__(self, m, dt, T0, tol=1e-9, maxit=5000):
        self.m, self.dt, self.tol, self.maxit = m, dt, tol, maxit
        self.Tref = float(T0)
        pad = m.G[0].shape
        self.x = np.zeros(pad); self.old = np.zeros(pad)
        self.w = [np.zeros(pad) for _ in range(3)]
        self.D = m.matrix(dt)
        self.fix = np.zeros(m.n)
        f = self.fix.ravel()
        for b in m.bc.values(): np.add.at(f, b["idx"], b["UA"] * (b["Tinf"] - self.Tref))
        self.b = np.zeros(pad); self.iters = 0; self.res = 0.0

    @property
    def T(self):
        return self.x[1:-1, 1:-1, 1:-1]          # relatif terhadap Tref

    def step(self, S):
        """S: sumber panas rata-rata selama langkah ini, W per volume (3D)."""
        inn = (slice(1, -1),) * 3
        if np.isfinite(self.dt): self.b[inn] = self.m.C / self.dt * self.T + S + self.fix
        else: self.b[inn] = S + self.fix
        guess = 2 * self.x - self.old            # tebakan awal: ekstrapolasi linear
        self.old[:] = self.x; self.x[:] = guess
        self.iters, self.res = _pcg(self.x, self.b, self.D, *self.m.G, *self.w, self.tol, self.maxit)
        if self.iters >= self.maxit: raise RuntimeError("PCG tidak konvergen, residu %.2e" % self.res)

    def heat_out(self, name):
        b = self.m.bc[name]
        return float((b["UA"] * (self.T.ravel()[b["idx"]] - (b["Tinf"] - self.Tref))).sum())


def step_average(t, P, edges):
    """Rata-rata eksak fungsi linear sepotong-sepotong P(t) pada tiap langkah."""
    E = np.r_[0.0, np.cumsum(np.diff(t) * 0.5 * (P[1:] + P[:-1]))]
    i = np.clip(np.searchsorted(t, edges, side="right") - 1, 0, len(t) - 2)
    u = edges - t[i]; s = (P[i + 1] - P[i]) / (t[i + 1] - t[i])
    cum = E[i] + P[i] * u + 0.5 * s * u * u
    return np.diff(cum) / np.diff(edges), cum
