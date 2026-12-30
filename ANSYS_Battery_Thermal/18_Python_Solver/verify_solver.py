"""Verifikasi kode: solver FVM dibandingkan dengan solusi eksak dan sifat fisika.
Keluaran: 13_Validation/verifikasi_solver.csv"""
import csv, os, sys
import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import brentq
import pack
from fvm import Model, Stepper, step_average

OUT = []


def note(name, what, value, limit, unit=""):
    ok = bool(value <= limit)
    OUT.append([name, what, "%.3e" % value, "%.3e" % limit, unit, "LULUS" if ok else "GAGAL"])
    print("LULUS" if ok else "GAGAL", "|", name, "|", what, "| %.3e (batas %.1e) %s" % (value, limit, unit), flush=True)


def order(name, errs, low):
    p = np.log2(np.array(errs[:-1]) / np.array(errs[1:]))
    ok = bool(p.min() >= low)
    OUT.append([name, "orde konvergensi teramati", "%.2f" % p[-1], ">= %.2f" % low, "", "LULUS" if ok else "GAGAL"])
    print("LULUS" if ok else "GAGAL", "|", name, "| galat", ["%.2e" % e for e in errs], "orde", p.round(2), flush=True)


def block(n, L, k, rhoc, h, Tinf, axes=(0, 1, 2), layers=None):
    f = [np.linspace(-l / 2, l / 2, m + 1) for l, m in zip(L, n)]
    K = [np.full(n, v) for v in k]
    m = Model(*f, np.zeros(n, int), K, np.full(n, rhoc))
    m.convection("luar", h, Tinf, [(a, s, m.edge(a, s)) for a in axes for s in (-1, 1)])
    return m


def slab_source():
    """Pelat dengan sumber panas seragam, konveksi dua sisi, tunak."""
    q, L, h, Tinf = 2.5e4, 0.022, 50.0, 20.0
    for a in range(3):
        errs = []
        for n in (5, 10, 20):
            N, S = [2, 2, 2], [0.01] * 3; N[a] = n; S[a] = L; k = [30.0] * 3; k[a] = 0.52
            m = block(tuple(N), S, k, 1.0, h, Tinf, axes=(a,))
            st = Stepper(m, np.inf, Tinf, tol=1e-12); st.step(q * m.vol)
            x = m.c[a]; T = q / (2 * k[a]) * (L * L / 4 - x * x) + q * L / 2 / h
            s = [0, 0, 0]; s[a] = slice(None); errs.append(abs(st.T[tuple(s)] - T).max())
        order("Pelat bersumber panas, sumbu " + "xyz"[a], errs, 1.95)


def composite():
    """Tiga lapis dengan dua resistansi kontak, konveksi berbeda di tiap sisi, tunak."""
    n = 24; x = np.linspace(0, 0.03, n + 1); y = z = np.array([0, 0.01, 0.02])
    sh = (n, 2, 2); lay = np.repeat([0, 1, 2], 8)[:, None, None] * np.ones(sh, int)
    kv = np.array([401.0, 0.092, 0.52]); K = kv[lay]
    Rc = np.zeros((n - 1, 2, 2)); Rc[7] = 1 / 250.0; Rc[15] = 1 / 5000.0
    m = Model(x, y, z, lay, [K] * 3, np.ones(sh), None, {0: Rc})
    m.convection("a", 500.0, 80.0, [(0, -1, m.edge(0, -1))]); m.convection("b", 8.0, 20.0, [(0, 1, m.edge(0, 1))])
    st = Stepper(m, np.inf, 20.0, tol=1e-13); st.step(np.zeros(sh))
    R = [1 / 500.0, .01 / kv[0], 1 / 250.0, .01 / kv[1], 1 / 5000.0, .01 / kv[2], 1 / 8.0]
    q = 60.0 / sum(R); A = 4e-4
    note("Dinding berlapis + kontak", "galat relatif fluks", abs(st.heat_out("b") / A / q - 1), 1e-8)
    T1 = 80 - q * (R[0] + R[1] + R[2] + 0.5 * .00125 / kv[1])
    note("Dinding berlapis + kontak", "galat suhu setelah kontak", abs(st.T[8, 0, 0] + 20 - T1), 1e-6, "K")


def block_transient():
    """Blok ortotropik seukuran sel mendingin pada enam sisi: hasil kali tiga deret Fourier."""
    L = (0.022, 0.146, 0.065); k = (0.52, 26.6, 26.6); rc = 2183 * 1106.0; h, Ti, Tinf = 200.0, 60.0, 20.0

    def P(x, l, kk, t):
        l2 = l / 2; Bi = h * l2 / kk; s = 0
        for n in range(60):
            z = brentq(lambda u: u * np.sin(u) - Bi * np.cos(u), n * np.pi + 1e-12, (n + .5) * np.pi - 1e-12 + (0 if n else 0))
            s = s + 4 * np.sin(z) / (2 * z + np.sin(2 * z)) * np.exp(-z * z * kk / rc * t / l2 ** 2) * np.cos(z * x / l2)
        return s
    errs = []
    for r in (1, 2, 4, 8):
        m = block((6 * r, 8 * r, 6 * r), L, k, rc, h, Tinf); dt = 8.0 / r ** 2; st = Stepper(m, dt, Ti, tol=1e-11); e = 0
        for i in range(1, int(960 / dt) + 1):
            st.step(np.zeros(m.n)); t = i * dt
            if t in (240.0, 480.0, 960.0):
                X = (P(m.c[0], L[0], k[0], t)[:, None, None] * P(m.c[1], L[1], k[1], t)[None, :, None] * P(m.c[2], L[2], k[2], t)[None, None, :])
                e = max(e, abs(st.T + Ti - (Tinf + (Ti - Tinf) * X)).max())
        errs.append(e)
    order("Blok ortotropik 3D transien (dx/2, dt/4)", errs, 1.8)
    note("Blok ortotropik 3D transien (dx/2, dt/4)", "galat maks grid terhalus, rentang 40 K", errs[-1], 0.05, "K")


def lumped_real_load():
    """Benda konduktivitas sangat tinggi dengan daya rekaman S05: harus sama dengan ODE lumped."""
    t, I, Q = pack.read_input("Eksperimen/X05_3_Wirewound_Thermal_Input.csv"); Pw = Q.sum(1)
    L = (0.1, 0.1, 0.1); rc = 3.0e6; h, T0, Tinf = 8.0, 15.0, 25.0; dt = t[-1] / 621
    m = block((4, 4, 4), L, (1e5,) * 3, rc, h, Tinf); st = Stepper(m, dt, T0, tol=1e-12)
    ed = np.linspace(0, t[-1], 622); av, _ = step_average(t, Pw, ed); C, hA = rc * 1e-3, h * 0.06
    # Solusi eksak ODE untuk daya linear sepotong-sepotong, tiap interval data.
    T = T0 - Tinf; ex = [T]
    for i in range(len(t) - 1):
        d = t[i + 1] - t[i]; s = (Pw[i + 1] - Pw[i]) / d; a = hA / C; g = np.exp(-a * d)
        T = T * g + Pw[i] / hA * (1 - g) + s / hA * (d - (1 - g) / a); ex.append(T)
    ex = np.array(ex) + Tinf; e = 0
    for i in range(621):
        st.step(av[i] * m.vol / m.vol.sum()); e = max(e, abs(st.T[0, 0, 0] + T0 - np.interp(ed[i + 1], t, ex)))
    note("Benda lumped dengan daya rekaman S05", "galat suhu maks, dt 5 s", e, 0.01, "K")


def pack_properties():
    g, P = pack.defaults(); t, I, Q = pack.read_input("Teoritis/TEORI_S03_6_Wirewound_Thermal_Input.csv")
    c = {n: i for i, n in enumerate(pack.columns())}
    m = pack.build(g, P, 10.0); A = pack.solve(m, t, I, Q, 20.71, 10.0); T = A[3][1][max(A[3][1])]
    note("Pack: neraca energi", "selisih relatif terbesar", A[2]["selisih_energi_relatif"], 1e-6)
    note("Pack: simetri terhadap z = 0", "beda suhu terbesar", abs(T - T[:, :, ::-1]).max(), 1e-4, "K")
    B = pack.solve(m, t, I * 2 ** .5, 2 * Q, 20.71, 10.0)
    r = (B[1][-1, c["Tavg_pack_C"]] - 20.71) / (A[1][-1, c["Tavg_pack_C"]] - 20.71)
    note("Pack: linearitas (panas x2)", "|rasio kenaikan - 2|", abs(r - 2), 1e-6)
    P2 = pack.copy.deepcopy(P); P2["T_ambient_C"] = 35.0; m2 = pack.build(g, P2, 10.0)
    D = pack.solve(m2, t, I * 0, Q * 0, 15.0, 10.0)[1]
    lo = min(D[:, c["Tmin_sel_C"]].min(), D[:, c["Tmin_evaporator_C"]].min()); hi = max(D[:, c["Tmaks_sel_C"]].max(), D[:, c["Tmaks_evaporator_C"]].max())
    note("Pack: prinsip maksimum tanpa panas", "pelanggaran rentang 15-35 C", max(15 - lo, hi - 35, 0), 1e-6, "K")
    P3 = pack.copy.deepcopy(P); P3["h_external_W_m2K"] = 1e-12; m3 = pack.build(g, P3, 10.0); E = pack.solve(m3, t, I, Q, 20.71, 10.0)
    mean = E[2]["E_bangkit_J"] / m3.C.sum(); f = E[3][1][max(E[3][1])]
    note("Pack: batas adiabatik", "beda kenaikan rata-rata terhadap E/C", abs((f - 20.71) * m3.C).sum() and abs(((f - 20.71) * m3.C).sum() / m3.C.sum() - mean), 1e-4, "K")


if __name__ == "__main__":
    for f in (slab_source, composite, block_transient, lumped_real_load, pack_properties): f()
    p = os.path.join(pack.ROOT, "13_Validation"); os.makedirs(p, exist_ok=True)
    with open(os.path.join(p, "verifikasi_solver.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh); w.writerow(["Uji", "Besaran", "Nilai", "Batas", "Satuan", "Status"]); w.writerows(OUT)
    sys.exit(0 if all(r[-1] == "LULUS" for r in OUT) else 1)
