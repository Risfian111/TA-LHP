"""Studi tepi dasar sel: mengapa FEM dan FVM berbeda pada kontak acuan. BUKAN ANSYS.

Di garis pertemuan sel, udara dan lantai tembaga, udara menempel ke lantai
(100.000 W/m2K) sedangkan sel dipisahkan film kontak 250 W/m2K. Fluks melalui udara
di sudut itu naik seperti 1/r, sehingga hantaran totalnya bergantung pada ukuran grid
sampai skala k_udara/h, sekitar 1 mikrometer. Irisan 2D ini memperhalus sudut sampai
skala tersebut dengan dua diskretisasi terpisah, lalu mencari hantaran tepi per panjang
yang perlu ditambahkan pada grid produksi.

Pakai: python edge_study.py          irisan 2D dan koreksi, tulis CSV
"""
import csv, os
import numpy as np
import scipy.sparse as sp
from scipy.optimize import brentq
from scipy.sparse.linalg import spsolve
import pack

G, P = pack.defaults(); M = P["materials"]
H = G["cell_y"] * 1e-3; HC, HA = P["tcc_cell_floor_W_m2K"], P["tcc_bonded_W_m2K"]; KA = M["Air_Gap_Chamber"]["k"]; L = M["LFP_Cell_Effective"]
# (setengah lebar sel, lebar udara, k mendatar sel, sisi jauh isotermal?)
EDGE = {"x": (G["cell_x"] / 2e3, (G["pitch"] - G["cell_x"]) / 2e3, L["kx"], False),
        "z": (G["cell_z"] / 2e3, (G["chamber_z"] - G["cell_z"]) / 2e3, L["kz"], True)}


def even(a, h, mirror=1):
    """Ruas grid produksi: pack.grid membagi lebar penuh (mirror=2 bila di sini hanya setengahnya)."""
    n = max(2, int(np.ceil(a * mirror * 1e3 / h - 1e-9))); d = a * mirror / n
    f = np.arange(0, a - 1e-12, d) if mirror == 1 else a - np.arange(0, a + 1e-12, d)[::-1]
    return np.unique(np.round(np.r_[0, f, a], 12))


def graded(a, s0, big=1e-3, r=1.35):
    """Titik dari 0 ke a, halus di 0."""
    d, x = s0, [0.0]
    while x[-1] + d < a: x.append(x[-1] + d); d = min(d * r, big)
    if a - x[-1] < 0.5 * (x[-1] - x[-2]) and len(x) > 2: x.pop()
    return np.r_[x, a]


def mesh(edge, h=None, s0=None):
    a, b, k, iso = EDGE[edge]
    if h: return a - even(a, h, 2)[::-1], a + even(b, h, 1 if iso else 2)[0:] if iso else a + (b - even(b, h, 2)[::-1]), even(H, h)
    return a - graded(a, s0)[::-1], a + graded(b, s0), graded(H, s0)


def props(edge, x, y):
    a, b, k, iso = EDGE[edge]; c = 0.5 * (x[1:] + x[:-1]) < a
    return c, np.where(c, k, KA), np.where(c, L["ky"], KA), np.where(c, HC, HA), iso


def fvm(edge, x1, x2, y, g=0.0):
    """Hantaran per panjang (W/mK): panas total / suhu rata-rata sel, lantai 0 C."""
    x = np.unique(np.r_[x1, x2]); c, kx, ky, hb, iso = props(edge, x, y); dx, dy = np.diff(x), np.diff(y); nx, ny = len(dx), len(dy)
    n = lambda i, j: i * ny + j; I, J = np.meshgrid(np.arange(nx), np.arange(ny), indexing="ij"); r, q, v = [], [], []; D = np.zeros(nx * ny)
    def link(p, s, w): r.extend([p, s]); q.extend([s, p]); v.extend([-w, -w]); np.add.at(D, p, w); np.add.at(D, s, w)
    link(n(I, J)[:-1].ravel(), n(I, J)[1:].ravel(), (dy[None] / (dx[:-1] / 2 / kx[:-1] + dx[1:] / 2 / kx[1:])[:, None] * np.ones((nx - 1, ny))).ravel())
    link(n(I, J)[:, :-1].ravel(), n(I, J)[:, 1:].ravel(), (dx[:, None] * ky[:, None] / (0.5 * (dy[1:] + dy[:-1]))[None]).ravel())
    D[n(np.arange(nx), 0)] += dx / (1 / hb + dy[0] / 2 / ky)
    e = np.flatnonzero(c)[-1]; D[n(e, 0)] += g
    if iso: D[n(nx - 1, np.arange(ny))] += dy * kx[-1] / (dx[-1] / 2)
    A = sp.coo_matrix((np.concatenate(v), (np.concatenate(r), np.concatenate(q))), (nx * ny,) * 2).tocsc() + sp.diags(D)
    V = np.outer(dx, dy).ravel(); F = V * np.repeat(c, ny); T = spsolve(A.tocsc(), F)
    return F.sum() / ((T * F).sum() / F.sum())


def fem(edge, x1, x2, y):
    """Elemen bilinear. Sel dan udara berbagi simpul pada tepi, seperti fem_check.py."""
    x = np.unique(np.r_[x1, x2]); c, kx, ky, hb, iso = props(edge, x, y); dx, dy = np.diff(x), np.diff(y); nx, ny = len(x), len(y)
    K1 = np.array([[1., -1], [-1, 1]]); M1 = np.array([[2., 1], [1, 2]]) / 6
    I, J = np.meshgrid(np.arange(nx - 1), np.arange(ny - 1), indexing="ij"); con = np.stack([((I + a) * ny + J + b).ravel() for a in (0, 1) for b in (0, 1)], 1)
    A, B = np.meshgrid(dx, dy, indexing="ij"); f = lambda w: w.ravel()[:, None, None]
    Ke = f(kx[:, None] * B / A) * np.kron(K1, M1) + f(ky[:, None] * A / B) * np.kron(M1, K1)
    K = sp.coo_matrix((Ke.ravel(), (np.repeat(con, 4, 1).ravel(), np.tile(con, (1, 4)).ravel())), (nx * ny,) * 2).tocsr()
    b = np.arange(nx) * ny; e = np.stack([b[:-1], b[1:]], 1); Kb = (hb * dx)[:, None, None] * M1
    K = K + sp.coo_matrix((Kb.ravel(), (np.repeat(e, 2, 1).ravel(), np.tile(e, (1, 2)).ravel())), (nx * ny,) * 2).tocsr()
    F = np.zeros(nx * ny); w = (A * B).ravel() * np.repeat(c, ny - 1); np.add.at(F, con, (w / 4)[:, None] * np.ones(4))
    use = np.ones(nx * ny, bool)
    if iso: use[(nx - 1) * ny:] = False
    T = np.zeros(nx * ny); T[use] = spsolve(K[use][:, use].tocsc(), F[use]); return w.sum() / ((T * F).sum() / w.sum())


def corrections(sizes=(12., 8., 5., 3.5), s0=1e-7):
    """{ukuran: {tepi: hantaran tambahan W/mK agar grid FVM kasar setara irisan yang konvergen}}"""
    out = {}
    for e in EDGE:
        ref = fvm(e, *mesh(e, s0=s0))
        for h in sizes: out.setdefault(h, {})[e] = brentq(lambda g: fvm(e, *mesh(e, h=h), g) - ref, -1.0, 5.0, xtol=1e-9)
    return out


def main():
    rows = []
    for e in EDGE:
        for h in (12., 8., 5., 3.5): m = mesh(e, h=h); rows.append([e, "seragam", h, fvm(e, *m), fem(e, *m)])
        for s in (1e-3, 1e-4, 1e-5, 1e-6, 1e-7): m = mesh(e, s0=s); rows.append([e, "bergradasi", s * 1e3, fvm(e, *m), fem(e, *m)])
    d = os.path.join(pack.ROOT, "13_Validation")
    with open(os.path.join(d, "tepi_2D_konvergensi.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["Tepi", "Grid", "Ukuran_terkecil_mm", "Hantaran_FVM_WmK", "Hantaran_FEM_WmK", "Beda_FEM_FVM_persen"])
        for r in rows: r.append(100 * (r[4] / r[3] - 1)); w.writerow(["%.7g" % v if isinstance(v, float) else v for v in r]); print("%s %-10s %8.4g mm | FVM %.5f | FEM %.5f | %+.2f%%" % tuple(r))
    c = corrections()
    with open(os.path.join(d, "tepi_2D_koreksi.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["Ukuran_mm", "Koreksi_tepi_x_WmK", "Koreksi_tepi_z_WmK"])
        for h, v in c.items(): w.writerow([h, "%.6g" % v["x"], "%.6g" % v["z"]]); print("koreksi", h, v)


if __name__ == "__main__": main()
