"""Model termal pack 6S di atas fvm.py: geometri CAD, material, syarat batas,
probe, neraca energi, dan penyimpanan hasil. BUKAN ANSYS."""
import copy, json, os, time
import numpy as np
from fvm import Model, Stepper, step_average, _stats, _flux

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LABEL = "Solver FVM Python mandiri, BUKAN ANSYS"
WALL, FLOOR, TOP, AIR, AIRTOP, JACKET = 7, 8, 9, 10, 11, 12
NB = 13
NAMES = {**{i: "Battery_Cell_%02d" % i for i in range(1, 7)}, WALL: "Evaporator_Wall", FLOOR: "Evaporator_Floor",
         TOP: "Evaporator_Top", AIR: "Air_Chamber", AIRTOP: "Air_Top", JACKET: "Jacket"}


def load_json(*p):
    return json.load(open(os.path.join(ROOT, *p), encoding="utf-8"))


def defaults():
    return load_json("01_Geometry", "geometry_parameters.json"), load_json("02_Material_Properties", "material_parameters.json")


def read_input(path):
    """Kembalikan t, arus, dan daya panas per sel (W) dari CSV GENERATE_THERMAL_INPUT."""
    d = np.genfromtxt(os.path.join(ROOT, "05_Thermal_Inputs", path), delimiter=",", names=True)
    t, I = d["Time_s"], d["Current_A"]
    W = np.column_stack([d["Q_Cell%d_W" % i] for i in range(1, 7)])
    q = np.column_stack([d["q_Cell%d_Wm3" % i] for i in range(1, 7)])
    g = defaults()[0]; V = g["cell_x"] * g["cell_y"] * g["cell_z"] * 1e-9
    if t.size < 2 or not np.isfinite(t).all() or t[0] != 0 or np.any(np.diff(t) <= 0):
        raise ValueError("Waktu harus mulai dari 0 dan naik ketat: " + path)
    if not np.isfinite(I).all() or not np.isfinite(W).all() or np.any(W < 0):
        raise ValueError("Arus atau panas tidak valid: " + path)
    if not np.allclose(q * V, W, rtol=1e-6, atol=1e-9) or not np.allclose(d["Q_Pack_W"], W.sum(1), rtol=1e-6, atol=1e-9):
        raise ValueError("Periksa konsistensi satuan, volume CAD dan daya pack: " + path)
    return t, I, W


def grid(g, h):
    """Bidang muka grid (mm). Semua bidang CAD menjadi muka grid; tiap ruas >= 2 volume."""
    t, X, Z, cx, cz = g["wall"], g["outer_x"] / 2, g["outer_z"] / 2, g["chamber_x"] / 2, g["chamber_z"] / 2
    xs = [g["cell_x0"] + g["pitch"] * i for i in range(6)]
    px = [-X, -X + t, -cx - t, -cx, cx, cx + t, X - t, X, g["partition_x"] - t / 2, g["partition_x"] + t / 2]
    px += xs + [x + g["cell_x"] for x in xs]
    py = [-t, 0.0, g["cell_y"], g["chamber_y"], g["chamber_y"] + t]
    pz = [-Z, -Z + t, -cz - t, -cz, -g["cell_z"] / 2, g["cell_z"] / 2, cz, cz + t, Z - t, Z]
    out = []
    for p in (px, py, pz):
        p = np.unique(np.round(p, 6)); f = [p[0]]
        for a, b in zip(p[:-1], p[1:]):
            n = max(2, int(np.ceil((b - a) / h - 1e-9)))
            f += list(a + (b - a) * np.arange(1, n + 1) / n)
        out.append(np.array(f))
    return out, xs


def build(g, P, h, group="A"):
    """Susun Model. group A: jaket berisi udara. B: jaket dilepas, dindingnya didinginkan."""
    (x, y, z), xs = grid(g, h)
    c = [0.5 * (a[1:] + a[:-1]) for a in (x, y, z)]
    Xc, Yc, Zc = np.meshgrid(*c, indexing="ij")
    t, X, Z, cx, cz = g["wall"], g["outer_x"] / 2, g["outer_z"] / 2, g["chamber_x"] / 2, g["chamber_z"] / 2
    ax, az = abs(Xc), abs(Zc)
    body = np.full(Xc.shape, JACKET)
    body[(abs(Xc - g["partition_x"]) < t / 2) & (az > cz + t)] = WALL
    body[(ax < cx + t) & (az < cz + t)] = WALL
    cham = (ax < cx) & (az < cz)
    body[cham] = np.where(Yc[cham] < g["cell_y"], AIR, AIRTOP)
    for i, x0 in enumerate(xs):
        body[(Xc > x0) & (Xc < x0 + g["cell_x"]) & (az < g["cell_z"] / 2) & (Yc < g["cell_y"])] = i + 1
    body[(ax > X - t) | (az > Z - t)] = WALL
    body[Yc < 0] = FLOOR
    body[Yc > g["chamber_y"]] = TOP
    M = P["materials"]
    key = {**{i: "LFP_Cell_Effective" for i in range(1, 7)}, WALL: "Copper_Evaporator", FLOOR: "Copper_Evaporator",
           TOP: "Copper_Evaporator", AIR: "Air_Gap_Chamber", AIRTOP: "Air_Gap_Top", JACKET: "Air_Gap_Jacket"}
    K = np.ones((3, NB)); RC = np.ones(NB)
    for b, n in key.items():
        m = M[n]; K[:, b] = [m.get("kx", m.get("k")), m.get("ky", m.get("k")), m.get("kz", m.get("k"))]
        RC[b] = m["rho"] * m["cp"]
    act = body != JACKET if group == "B" else np.ones(body.shape, bool)
    # Resistansi kontak pada bidang y = 0 dan y = tinggi ruang.
    Rc = np.zeros((body.shape[0], body.shape[1] - 1, body.shape[2]))
    j0 = int(np.argmin(abs(y[1:-1]))); j1 = int(np.argmin(abs(y[1:-1] - g["chamber_y"])))
    air = P.get("tcc_air_floor_W_m2K", P["tcc_bonded_W_m2K"])      # hanya dibedakan pada uji silang FEM
    Rc[:, j0] = np.select([body[:, j0 + 1] <= 6, body[:, j0 + 1] >= AIR], [1 / P["tcc_cell_floor_W_m2K"], 1 / air], 1 / P["tcc_bonded_W_m2K"])
    Rc[:, j1] = 1 / P["tcc_bonded_W_m2K"]
    m = Model(x * 1e-3, y * 1e-3, z * 1e-3, body, [K[a][body] for a in range(3)], RC[body], act, {1: Rc})
    m.convection("luar", P["h_external_W_m2K"], P["T_ambient_C"],
                 [(0, -1, m.edge(0, -1)), (0, 1, m.edge(0, 1)), (2, -1, m.edge(2, -1)), (2, 1, m.edge(2, 1)), (1, 1, m.edge(1, 1))])
    if P.get("h_bottom_W_m2K"):               # baku: dasar evaporator adiabatik
        m.convection("dasar", P["h_bottom_W_m2K"], P["T_ambient_C"], [(1, -1, m.edge(1, -1))])
    if group == "B":
        faces = []
        for a in (0, 2):                      # dinding tegak yang menghadap jaket
            for s in (-1, 1):
                nb = np.roll(body, -s, axis=a) == JACKET
                nb[tuple(m.edge(a, s).nonzero())] = False
                faces.append((a, s, (body == WALL) & nb))
        m.convection("pendingin", P["h_lhp_W_m2K"], P["T_fluid_C"], faces)
    m.g, m.P, m.group, m.xs, m.h_mm, m.rc = g, P, group, xs, h, RC
    # Irisan indeks setiap sel.
    m.box = []
    for i in range(1, 7):
        w = np.nonzero(body == i)
        m.box.append(tuple(slice(int(v.min()), int(v.max()) + 1) for v in w))
    return m


class Probe:
    """Suhu pada titik konsisten: pusat sel, permukaan sisi, dasar, dan dinding evaporator."""

    def __init__(self, m):
        self.m = m; g = m.g; y0 = g["cell_y"] / 2 * 1e-3
        self.items = []
        kz = int(np.argmin(abs(m.f[2] - g["cell_z"] / 2 * 1e-3)))        # muka z = +32,5
        kw = int(np.argmin(abs(m.f[2] - g["chamber_z"] / 2 * 1e-3)))     # muka z = +52,5
        jf = int(np.argmin(abs(m.f[1])))                                 # muka y = 0
        for i in range(6):
            bx = m.box[i]; xc = (m.xs[i] + g["cell_x"] / 2) * 1e-3
            self.items.append(dict(
                center=[self._w(0, bx[0], xc), self._w(1, bx[1], y0), self._w(2, bx[2], 0.0)],
                side=(self._w(0, bx[0], xc), self._w(1, bx[1], y0), kz),
                base=(self._w(0, bx[0], xc), self._w(2, bx[2], 0.0), jf),
                wall=(self._w(0, slice(0, m.n[0]), xc), self._w(1, bx[1], y0), kw)))

    def _w(self, a, s, v):
        """Dua indeks dan bobot interpolasi linear di dalam benda yang sama."""
        c = self.m.c[a]; i = int(np.clip(np.searchsorted(c, v) - 1, s.start, s.stop - 2)); j = i + 1
        w = float(np.clip((v - c[i]) / (c[j] - c[i]), 0, 1))
        return [(i, 1 - w), (j, w)]

    def _face(self, T, a, idx, face, side):
        """Suhu permukaan pada muka 'face' dilihat dari sisi 'side' (-1: volume sebelum muka)."""
        m = self.m; p = list(idx); q = list(idx)
        p[a] = face - 1 if side < 0 else face; q[a] = face if side < 0 else face - 1
        pad = [v + 1 for v in idx]; pad[a] = face + 1
        flow = m.G[a][tuple(pad)] * (T[tuple(p)] - T[tuple(q)]) / m.area[a][tuple(p)]
        r = m.half[a][tuple(p)]
        return T[tuple(p)] - flow * r

    def __call__(self, T):
        cen, sid, bas, wal = [], [], [], []
        for d in self.items:
            a, b, c = d["center"]
            cen.append(sum(u * v * w * T[i, j, k] for i, u in a for j, v in b for k, w in c))
            a, b, f = d["side"]; sid.append(sum(u * v * self._face(T, 2, [i, j, 0], f, -1) for i, u in a for j, v in b))
            a, c, f = d["base"]; bas.append(sum(u * w * self._face(T, 1, [i, 0, k], f, 1) for i, u in a for k, w in c))
            a, b, f = d["wall"]; wal.append(sum(u * v * self._face(T, 2, [i, j, 0], f, 1) for i, u in a for j, v in b))
        return np.array(cen + sid + bas + wal)


def columns():
    s = range(1, 7)
    return (["Time_s", "Current_A", "Q_pack_W"] + ["Tavg_Cell%d_C" % i for i in s] + ["Tmaks_Cell%d_C" % i for i in s]
            + ["Tmin_Cell%d_C" % i for i in s] + ["Tpusat_Cell%d_C" % i for i in s] + ["Tsisi_Cell%d_C" % i for i in s]
            + ["Tdasar_Cell%d_C" % i for i in s] + ["Tdinding_dekat_Cell%d_C" % i for i in s]
            + ["Tavg_evaporator_C", "Tmaks_evaporator_C", "Tmin_evaporator_C", "Tavg_pack_C", "Tmaks_sel_C", "Tmin_sel_C",
               "dT_antarsel_K", "dT_dalam_sel_maks_K", "hotspot_x_mm", "hotspot_y_mm", "hotspot_z_mm",
               "fluks_maks_sel_Wm2", "fluks_x_maks_sel_Wm2", "fluks_y_maks_sel_Wm2", "fluks_z_maks_sel_Wm2", "fluks_rata_dasar_sel_Wm2",
               "Q_dasar_ke_lantai_W", "Q_sisi_ke_udara_W", "Q_atas_sel_W", "Q_keluar_lingkungan_W", "Q_pendingin_W",
               "E_bangkit_J", "E_sel_J", "E_evaporator_J", "E_udara_J", "E_keluar_lingkungan_J", "E_pendingin_J", "E_selisih_J", "iterasi"])


def solve(m, t, I, Pcell, T0, dt=5.0, tol=1e-9, frames=0, progress=None):
    """Jalankan satu skenario. Kembalikan (kolom, tabel, info, bidang tersimpan)."""
    n = max(1, int(round((t[-1] - t[0]) / dt))); edges = np.linspace(t[0], t[-1], n + 1); dt = (t[-1] - t[0]) / n
    Pav, cum = zip(*[step_average(t, Pcell[:, i], edges) for i in range(6)])
    Pav = np.array(Pav).T; Egen = np.array(cum).sum(0); Egen -= Egen[0]
    vcell = [m.vol[b].sum() for b in m.box]
    V = m.g["cell_x"] * m.g["cell_y"] * m.g["cell_z"] * 1e-9
    if not np.allclose(vcell, V, rtol=1e-10, atol=0) or any(not np.all(m.body[b] == k+1) for k,b in enumerate(m.box)):
        raise ValueError("Volume sel tidak sesuai atau saling memotong")
    S = np.zeros(m.n); sh = [m.vol[b] / v for b, v in zip(m.box, vcell)]
    st = Stepper(m, dt, T0, tol); pr = Probe(m); Tref = st.Tref
    q3 = [np.zeros(m.n) for _ in range(3)]
    cells = slice(1, 7); ev = [WALL, FLOOR, TOP]; amb = [n for n in m.bc if n != "pendingin"]
    jf = m.box[0][1].start
    A_base = sum(m.area[1][b[0], jf, b[2]].sum() for b in m.box)
    keep = set(int(round(v)) for v in np.linspace(0, n, frames)) if frames else set()
    keep |= set(int(round(v * n)) for v in (0, .25, .5, .75, 1))
    F, rows = {}, []; Eout = Ecool = 0.0; t0 = time.time(); itsum = 0
    Inow = np.interp(edges, t, I); Pnow = np.array([np.interp(edges, t, Pcell[:, i]) for i in range(6)]).sum(0)

    def record(k):
        T = st.T
        s, c, hi, lo, at = _stats(T, m.body, m.C, NB)
        with np.errstate(invalid="ignore", divide="ignore"): avg = s / c
        _flux(st.x, *m.G, *m.d, *q3)
        mag = [np.sqrt(q3[0][b] ** 2 + q3[1][b] ** 2 + q3[2][b] ** 2).max() for b in m.box]
        comp = [max(abs(q3[a][b]).max() for b in m.box) for a in range(3)]
        Qf = Qs = Qt = 0.0
        for b in m.box:
            X, Y, Z = b
            G = m.G[1][X.start + 1:X.stop + 1, Y.start + 1, Z.start + 1:Z.stop + 1]
            Qf += (G * (T[X, Y.start, Z] - T[X, Y.start - 1, Z])).sum()
            G = m.G[1][X.start + 1:X.stop + 1, Y.stop + 1, Z.start + 1:Z.stop + 1]
            Qt += (G * (T[X, Y.stop - 1, Z] - T[X, Y.stop, Z])).sum()
            for a in (0, 2):
                lo_, hi_ = [X, Y, Z], [X, Y, Z]; g1 = [slice(v.start + 1, v.stop + 1) for v in b]; g2 = list(g1)
                g1[a] = b[a].start + 1; g2[a] = b[a].stop + 1
                i1, o1, i2, o2 = list(b), list(b), list(b), list(b)
                i1[a] = b[a].start; o1[a] = b[a].start - 1; i2[a] = b[a].stop - 1; o2[a] = b[a].stop
                Qs += (m.G[a][tuple(g1)] * (T[tuple(i1)] - T[tuple(o1)])).sum() + (m.G[a][tuple(g2)] * (T[tuple(i2)] - T[tuple(o2)])).sum()
        w = int(np.argmax(hi[cells])) + 1; hs = [m.c[a][at[w, a]] * 1e3 for a in range(3)]
        Cev = c[ev].sum(); ca = avg[cells]
        E = [s[cells].sum(), s[ev].sum(), s[[AIR, AIRTOP, JACKET]].sum()]
        Qo = sum(st.heat_out(n) for n in amb); Qc = st.heat_out("pendingin") if "pendingin" in m.bc else 0.0
        rows.append(np.r_[edges[k] - edges[0], Inow[k], Pnow[k], ca + Tref, hi[cells] + Tref, lo[cells] + Tref, pr(T) + Tref,
                          s[ev].sum() / Cev + Tref, hi[ev].max() + Tref, lo[ev].min() + Tref, ca.mean() + Tref, hi[cells].max() + Tref,
                          lo[cells].min() + Tref, ca.max() - ca.min(), (hi[cells] - lo[cells]).max(), hs, max(mag), comp,
                          Qf / A_base, Qf, Qs, Qt, Qo, Qc, Egen[k], E, Eout, Ecool, Egen[k] - sum(E) - Eout - Ecool, st.iters])
        if k in keep: F[k] = (st.T + Tref).astype(np.float32)

    record(0)
    for k in range(1, n + 1):
        for b, w, p in zip(m.box, sh, Pav[k - 1]): S[b] = w * p
        st.step(S); itsum += st.iters
        Eout += dt * sum(st.heat_out(n) for n in amb)
        if "pendingin" in m.bc: Ecool += dt * st.heat_out("pendingin")
        record(k)
        if progress and k % progress == 0: print("  %d/%d  %.0f s" % (k, n, time.time() - t0), flush=True)
    R = np.array(rows); col = columns(); assert R.shape[1] == len(col)
    q = m.quality(); a = {c: R[:, i] for i, c in enumerate(col)}
    EE = a["E_bangkit_J"][-1]
    info = dict(solver=LABEL, volume_aktif=int(m.active.sum()), titik_grid=int(np.prod([v + 1 for v in m.n])), ukuran_mm=m.h_mm, dt_s=dt,
                langkah=n, waktu_hitung_s=round(time.time() - t0, 1), iterasi_total=int(itsum), mutu_min=q[0], mutu_rata=q[1], rasio_aspek_maks=q[2],
                T0_C=T0, T_lingkungan_C=m.bc["luar"]["Tinf"], durasi_s=float(edges[-1] - edges[0]),
                Tmaks_sel_C=float(a["Tmaks_sel_C"].max()), kenaikan_maks_K=float(a["Tmaks_sel_C"].max() - T0),
                Tavg_pack_akhir_C=float(a["Tavg_pack_C"][-1]), kenaikan_rata_akhir_K=float(a["Tavg_pack_C"][-1] - T0),
                dT_antarsel_maks_K=float(a["dT_antarsel_K"].max()), dT_dalam_sel_maks_K=float(a["dT_dalam_sel_maks_K"].max()),
                Tavg_evaporator_akhir_C=float(a["Tavg_evaporator_C"][-1]), fluks_maks_sel_Wm2=float(a["fluks_maks_sel_Wm2"].max()),
                E_bangkit_J=float(EE), selisih_energi_maks_J=float(abs(a["E_selisih_J"]).max()),
                selisih_energi_relatif=float(abs(a["E_selisih_J"]).max() / EE) if EE else 0.0)
    i = int(np.argmax(a["Tmaks_sel_C"]))
    info["hotspot"] = dict(waktu_s=float(a["Time_s"][i]), sel=int(np.argmax([a["Tmaks_Cell%d_C" % s][i] for s in range(1, 7)])) + 1,
                           x_mm=float(a["hotspot_x_mm"][i]), y_mm=float(a["hotspot_y_mm"][i]), z_mm=float(a["hotspot_z_mm"][i]))
    return col, R, info, (edges - edges[0], F)
