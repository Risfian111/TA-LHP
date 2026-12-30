"""Pembanding independen: elemen hingga heksahedral trilinear (setara rumusan SOLID termal
8 simpul), setengah model z >= 0, faktorisasi langsung. Tidak memakai kode fvm.py/pack.py
untuk grid, perakitan, maupun penyelesaian. BUKAN ANSYS."""
import json, os
import numpy as np
import scipy.sparse as sp
from scipy.sparse.linalg import splu

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def split(p, h):
    p = sorted(set(round(v, 6) for v in p)); f = [p[0]]
    for a, b in zip(p[:-1], p[1:]): f += list(np.linspace(a, b, max(2, int(np.ceil((b - a) / h - 1e-9))) + 1)[1:])
    return np.array(f)


def run(csvfile, T0, h, dt, group="A", override=None):
    g = json.load(open(os.path.join(ROOT, "01_Geometry", "geometry_parameters.json")))
    P = json.load(open(os.path.join(ROOT, "02_Material_Properties", "material_parameters.json"))); P.update(override or {}); M = P["materials"]
    w, X, Z, cx, cz, H, Y = g["wall"], g["outer_x"] / 2, g["outer_z"] / 2, g["chamber_x"] / 2, g["chamber_z"] / 2, g["cell_y"], g["chamber_y"]
    xs = [g["cell_x0"] + g["pitch"] * i for i in range(6)]; W, D = g["cell_x"], g["cell_z"] / 2; s0, s1 = g["partition_x"] - w / 2, g["partition_x"] + w / 2
    x = split([-X, -X + w, -cx - w, -cx, cx, cx + w, X - w, X, s0, s1] + xs + [a + W for a in xs], h)
    z = split([0, D, cz, cz + w, Z - w, Z], h)
    # Simpul rangkap pada y = 0 dan y = Y: lapisan tebal nol menjadi elemen kontak.
    a, b, c = split([-w, 0], h), split([0, H, Y], h), split([Y, Y + w], h); y = np.r_[a, b, c]
    dx, dy, dz = (np.diff(v) * 1e-3 for v in (x, y, z)); nx, ny, nz = len(x), len(y), len(z)
    xm, ym, zm = (0.5 * (v[1:] + v[:-1]) for v in (x, y, z)); ex, ey, ez = nx - 1, ny - 1, nz - 1
    ka, kc, kt, kj, kcu = (M[n].get("k") for n in ("Air_Gap_Chamber", "LFP_Cell_Effective", "Air_Gap_Top", "Air_Gap_Jacket", "Copper_Evaporator"))
    L = M["LFP_Cell_Effective"]; rc = lambda n: M[n]["rho"] * M[n]["cp"]
    kx = np.zeros((ex, ey, ez)); ky = kx.copy(); kz = kx.copy(); C = kx.copy(); cell = np.zeros((ex, ey, ez), int); cu = np.zeros((ex, ey, ez), bool)
    con = []; jacket = np.zeros((ex, ey, ez), bool)
    for i in range(ex):
        for k in range(ez):
            u, v = xm[i], zm[k]; nc = next((n + 1 for n, q in enumerate(xs) if q < u < q + W and v < D), 0)
            inroom = abs(u) < cx and v < cz
            wallhere = not inroom and (abs(u) > X - w or v > Z - w or (abs(u) < cx + w and v < cz + w) or (s0 < u < s1 and v > cz + w))
            for j in range(ey):
                if dy[j] == 0:
                    con.append((i, j, k, P["tcc_bonded_W_m2K"] if y[j] != 0 or wallhere else P["tcc_cell_floor_W_m2K"] if nc
                                else P.get("tcc_air_floor_W_m2K", P["tcc_bonded_W_m2K"]))); continue
                yy = ym[j]
                if yy < 0 or yy > Y or wallhere: q = (kcu,) * 3; r = rc("Copper_Evaporator"); cu[i, j, k] = True
                elif inroom and nc and yy < H: q = (L["kx"], L["ky"], L["kz"]); r = rc("LFP_Cell_Effective"); cell[i, j, k] = nc
                elif inroom: q = (ka,) * 3 if yy < H else (kt,) * 3; r = rc("Air_Gap_Chamber")
                else:
                    jacket[i, j, k] = True
                    if group == "B": continue
                    q = (kj,) * 3; r = rc("Air_Gap_Jacket")
                kx[i, j, k], ky[i, j, k], kz[i, j, k] = q; C[i, j, k] = r
    if group == "B": con = [q for q in con if not (jacket[q[0], min(q[1] + 1, ey - 1), q[2]] or jacket[q[0], max(q[1] - 1, 0), q[2]])]
    node = lambda i, j, k: (i * ny + j) * nz + k
    K1 = np.array([[1., -1], [-1, 1]]); M1 = np.array([[2., 1], [1, 2]]) / 6
    k3 = lambda a, b, c: np.kron(np.kron(a, b), c)
    KX, KY, KZ, MM = k3(K1, M1, M1), k3(M1, K1, M1), k3(M1, M1, K1), k3(M1, M1, M1)
    I, J, Kk = np.meshgrid(np.arange(ex), np.arange(ey), np.arange(ez), indexing="ij")
    con8 = np.stack([node(I + a, J + b, Kk + c).ravel() for a in (0, 1) for b in (0, 1) for c in (0, 1)], 1)
    A_, B_, C_ = np.meshgrid(dx, dy, dz, indexing="ij"); Vol = (A_ * B_ * C_).ravel(); ok = C.ravel() > 0
    f = lambda v: v.ravel()[ok][:, None, None]
    yy = np.where(B_ > 0, B_, 1.0)
    Ke = f(kx * B_ * C_ / A_) * KX + f(ky * A_ * C_ / yy) * KY + f(kz * A_ * B_ / C_) * KZ; Me = f(C * A_ * B_ * C_) * MM
    N = nx * ny * nz; e = con8[ok]; r_ = np.repeat(e, 8, 1).ravel(); c_ = np.tile(e, (1, 8)).ravel()
    K = sp.coo_matrix((Ke.ravel(), (r_, c_)), (N, N)).tocsr(); Mm = sp.coo_matrix((Me.ravel(), (r_, c_)), (N, N)).tocsr()
    ci = np.array([node(i, 0, k) * 0 + ((i * ey + j) * ez + k) for i, j, k, _ in con]); ce = con8[ci]
    val = np.array([q * dx[i] * dz[k] for i, j, k, q in con])[:, None, None] * KY
    K = K + sp.coo_matrix((val.ravel(), (np.repeat(ce, 8, 1).ravel(), np.tile(ce, (1, 8)).ravel())), (N, N)).tocsr()
    F0 = np.zeros(N); rows, cols, vals = [], [], []; Aout = 0.0
    M2 = np.kron(M1, M1); hout = []

    def film(nodes, area, hh, Tinf, out):
        nonlocal Aout
        rows.append(np.repeat(nodes, 4)); cols.append(np.tile(nodes, 4)); vals.append((hh * area * M2).ravel())
        F0[nodes] += hh * area / 4 * (Tinf - T0)
        if out: hout.append((nodes, area)); Aout += area
    solid = ok.reshape(ex, ey, ez)
    for j in range(ey):
        if dy[j] == 0: continue
        for k in range(ez):
            for i in (0, nx - 1):
                film(np.array([node(i, j, k), node(i, j, k + 1), node(i, j + 1, k), node(i, j + 1, k + 1)]), dy[j] * dz[k], P["h_external_W_m2K"], P["T_ambient_C"], True)
        for i in range(ex): film(np.array([node(i, j, nz - 1), node(i, j + 1, nz - 1), node(i + 1, j, nz - 1), node(i + 1, j + 1, nz - 1)]), dx[i] * dy[j], P["h_external_W_m2K"], P["T_ambient_C"], True)
    for i in range(ex):
        for k in range(ez): film(np.array([node(i, ny - 1, k), node(i, ny - 1, k + 1), node(i + 1, ny - 1, k), node(i + 1, ny - 1, k + 1)]), dx[i] * dz[k], P["h_external_W_m2K"], P["T_ambient_C"], True)
    Acool = 0.0
    if group == "B":
        for i in range(ex):
            for j in range(ey):
                for k in range(ez):
                    if not cu[i, j, k] or ym[j] < 0 or ym[j] > Y: continue
                    for di in (-1, 1):
                        if 0 <= i + di < ex and jacket[i + di, j, k]:
                            n = i + (di > 0); film(np.array([node(n, j, k), node(n, j, k + 1), node(n, j + 1, k), node(n, j + 1, k + 1)]), dy[j] * dz[k], P["h_lhp_W_m2K"], P["T_fluid_C"], False); Acool += dy[j] * dz[k]
                    for dk in (-1, 1):
                        if 0 <= k + dk < ez and jacket[i, j, k + dk]:
                            n = k + (dk > 0); film(np.array([node(i, j, n), node(i, j + 1, n), node(i + 1, j, n), node(i + 1, j + 1, n)]), dx[i] * dy[j], P["h_lhp_W_m2K"], P["T_fluid_C"], False); Acool += dx[i] * dy[j]
    K = K + sp.coo_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), (N, N)).tocsr()
    d = np.genfromtxt(os.path.join(ROOT, "05_Thermal_Inputs", csvfile), delimiter=",", names=True); t = d["Time_s"]
    n = int(round(t[-1] / dt)); dt = t[-1] / n; ed = np.linspace(0, t[-1], n + 1); fine = np.unique(np.r_[t, ed])
    vc = np.array([Vol[cell.ravel() == i].sum() for i in range(1, 7)]); Fc = []
    Pav = []
    for i in range(6):
        p = np.interp(fine, t, d["Q_Cell%d_W" % (i + 1)]); E = np.r_[0, np.cumsum(np.diff(fine) * .5 * (p[1:] + p[:-1]))]
        Pav.append(np.diff(np.interp(ed, fine, E)) / dt)
        v = np.zeros(N); m = cell.ravel() == i + 1; np.add.at(v, con8[m], (Vol[m] / 8 / (2 * vc[i]))[:, None] * np.ones(8)); Fc.append(v)
    use = np.flatnonzero(np.asarray((K + Mm).diagonal()) > 0); S = (Mm / dt + K)[use][:, use].tocsc(); Mu = Mm[use][:, use] / dt
    lu = splu(S, permc_spec="MMD_AT_PLUS_A", diag_pivot_thresh=0.0, options=dict(SymmetricMode=True))
    u = np.zeros(len(use)); Fc = np.array(Fc)[:, use]; F0 = F0[use]; Pav = np.array(Pav)
    full = np.zeros(N); cm = [cell.ravel() == i for i in range(1, 7)]; cn = [np.unique(con8[m]) for m in cm]; cuv = cu.ravel()
    out = [[0.0] + [T0] * 14]
    for s in range(n):
        u = lu.solve(Mu @ u + F0 + Pav[:, s] @ Fc); full[use] = u; el = full[con8].mean(1)
        out.append([ed[s + 1]] + [T0 + (el[m] * Vol[m]).sum() / Vol[m].sum() for m in cm] + [T0 + full[q].max() for q in cn]
                   + [T0 + (el[cuv] * Vol[cuv]).sum() / Vol[cuv].sum(), T0 + full[np.unique(con8[cuv])].max()])
    return np.array(out), dict(simpul=len(use), elemen=int(ok.sum()), nnz_LU=int(lu.L.nnz + lu.U.nnz), luas_luar_m2=2 * Aout, luas_pendingin_m2=2 * Acool,
                               volume_sel_mm3=float(2 * vc[0] * 1e9), volume_tembaga_mm3=float(2 * Vol[cuv].sum() * 1e9))
