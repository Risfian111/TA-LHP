"""Mesh heksahedral konformal untuk FEM V2. Penampang y-z dimesh segi empat (grid O di sekeliling pipa sumbu, lingkaran mengikuti CAD),
lalu diekstrusi sepanjang x melewati semua bidang CAD. Tidak memakai mesh ANSYS maupun mesh FVM."""
import os, sys
import numpy as np
V2 = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(V2, "config"))
from model_v2 import *


def mesh_yz(G, y, z, sisi, n_cincin=2, n_luar=4, n_dalam=3):
    """y, z: garis grid (mm). sisi: setengah sisi petak pipa. -> simpul (n,2), segi empat (m,4), tanda pipa per elemen."""
    pet = [(a, b, G.ro, G.ri, 1) for a, b in G.pipa] + ([(G.lubang[0], G.lubang[1], G.rl, G.rl - 1.0, 3)] if G.lubang else []); P, Q, tag = [], [], []; no = {}

    def simpul(k, p):
        if k not in no: no[k] = len(P); P.append(p)
        return no[k]
    blok = []
    for a, b, *_ in pet:
        zc = np.sign(b) * (G.cz + G.t + G.g["pipa_jarak_dinding_dalam"]); r = lambda v, w: int(np.argmin(abs(v - w))); q = (r(y, a - sisi), r(y, a + sisi), r(z, zc - sisi), r(z, zc + sisi))
        if max(abs(y[q[0]] - a + sisi), abs(y[q[1]] - a - sisi), abs(z[q[2]] - zc + sisi), abs(z[q[3]] - zc - sisi)) > 1e-6: raise ValueError("Petak pipa tidak jatuh pada garis grid")
        blok.append(q)
    di = lambda j, k: any(a <= j < b and c <= k < d for a, b, c, d in blok)
    for j in range(len(y) - 1):
        for k in range(len(z) - 1):
            if not di(j, k): Q.append([simpul(("g", j + u, k + v), (y[j + u], z[k + v])) for u, v in ((0, 0), (1, 0), (1, 1), (0, 1))]); tag.append(0)
    for n, ((a, b, ro, ri, t), (j0, j1, k0, k1)) in enumerate(zip(pet, blok)):
        my, mz = j1 - j0, k1 - k0; N = 2 * (my + mz); f = np.sqrt((2 * np.pi / N) / np.sin(2 * np.pi / N)); ro, ri = ro * f, ri * f         # luas poligon = luas lingkaran
        kel = [(j0 + i, k0) for i in range(my)] + [(j1, k0 + i) for i in range(mz)] + [(j1 - i, k1) for i in range(my)] + [(j0, k1 - i) for i in range(mz)]
        th = np.concatenate([np.pi / 4 * (2 * np.arange(m) / m - 1) + s * np.pi / 2 for s, m in enumerate((my, mz, my, mz))]) - np.pi / 2           # sudut terhadap +y
        cir = np.stack([np.cos(th), np.sin(th)], 1); lu = np.array([(y[j], z[k]) for j, k in kel]); c = np.array([a, b]); h = 0.55 * ri; inti = []
        for i in range(N):                                                                         # batas inti persegi
            s, u = (0, i / my) if i < my else (1, (i - my) / mz) if i < my + mz else (2, (i - my - mz) / my) if i < 2 * my + mz else (3, (i - 2 * my - mz) / mz); inti.append([(-h + 2 * h * u, -h), (h, -h + 2 * h * u), (h - 2 * h * u, h), (-h, h - 2 * h * u)][s])
        inti = c + np.array(inti) * (1.0 - 0.0); lap = [("o", lu, c + ro * cir, n_luar)] + [("r", c + ro * cir, c + ri * cir, n_cincin)] + [("i", c + ri * cir, inti, n_dalam)]; ring = 0; kiri = [simpul(("g", *k), tuple(p)) for k, p in zip(kel, lu)]
        for jenis, A, B, nl in lap:
            s = np.arange(1, nl + 1) / nl
            if jenis == "o": s = 1 - (1 - s) ** 1.0
            for w in s:
                ring += 1; akhir = jenis == "i" and w == s[-1]; X = A + (B - A) * w
                if akhir: kanan = [simpul(("c", n, *(lambda i: (i, 0) if i <= my else (my, i - my) if i <= my + mz else (2 * my + mz - i, mz) if i <= 2 * my + mz else (0, N - i))(i)), tuple(X[i])) for i in range(N)]
                else: kanan = [simpul(("p", n, ring, i), tuple(X[i])) for i in range(N)]
                for i in range(N): Q.append([kiri[i], kiri[(i + 1) % N], kanan[(i + 1) % N], kanan[i]]); tag.append({"o": 0, "r": 1 if t == 1 else 3, "i": 2 if t == 1 else 3}[jenis])
                kiri = kanan
        for j in range(my):
            for k in range(mz):
                e = []
                for u, v in ((0, 0), (1, 0), (1, 1), (0, 1)): e.append(simpul(("c", n, j + u, k + v), (c[0] - h + 2 * h * (j + u) / my, c[1] - h + 2 * h * (k + v) / mz)))
                Q.append(e); tag.append(2 if t == 1 else 3)
    P, Q, tag = np.array(P), np.array(Q), np.array(tag, np.int8); d = P[Q]; A = .5 * ((d[:, 2, 0] - d[:, 0, 0]) * (d[:, 3, 1] - d[:, 1, 1]) - (d[:, 3, 0] - d[:, 1, 0]) * (d[:, 2, 1] - d[:, 0, 1])); Q[A < 0] = Q[A < 0][:, ::-1]
    if (abs(A) < 1e-9).any(): raise ValueError("Elemen berluas nol")
    return P, Q, tag


def garis(c, lv):
    """Garis grid x, y, z (mm) untuk level mesh."""
    G = Geo(c); r = lambda v: round(v, 4); ax, ay, az = ukuran_awal(G, lv); nw = lambda w: lv["dinding"] if w < G.t + 0.6 else 1; s = min(18.5, G.g["pipa_jarak_dinding_dalam"] - 1.5) if G.pipa else 0; py, pz = set(map(r, G.py)), set(map(r, G.pz)); wz = G.cz + G.t + G.g["pipa_jarak_dinding_dalam"]
    if G.pipa:
        s = G.g["pipa_jarak_dinding_dalam"]                                                      # petak menempel pada muka dinding dalam
        for a in sorted({a for a, _ in G.pipa} | {G.lubang[0]}): py |= {r(a - s), r(a + s)}
        for q in (-1, 1): pz.add(r(q * (wz + s)))
    x, y, z = [bidang(sorted(p), lv["h"], a, n_min=nw) for p, a in ((set(map(r, G.px)), ax), (py, ay), (pz, az))]
    if G.pipa:                                                                                    # petak pipa dibagi rata supaya grid O teratur
        m = max(6, int(np.ceil(2 * s / min(lv["h"], 5.0))));
        for a in sorted({a for a, _ in G.pipa} | {G.lubang[0]}): y = np.r_[y[y < a - s - 1e-6], np.linspace(a - s, a + s, m + 1), y[y > a + s + 1e-6]]
        for q in (-1, 1): b = q * (wz); z = np.r_[z[z < b - s - 1e-3], np.linspace(b - s, b + s, m + 1), z[z > b + s + 1e-3]]
        z[np.argmin(abs(z - (G.cz + G.t)))] = G.cz + G.t; z[np.argmin(abs(z + (G.cz + G.t)))] = -(G.cz + G.t)
    return G, x, y, z, s


def mutu_hex(P, Q, x):
    """Jacobian terskala minimum penampang, rasio aspek, dan Element Quality ANSYS (heksahedral ekstrusi)."""
    d = P[Q]; e = np.roll(d, -1, 1) - d; L = np.linalg.norm(e, axis=2); cr = e[:, :, 0] * np.roll(e, 1, 1)[:, :, 1] - e[:, :, 1] * np.roll(e, 1, 1)[:, :, 0]; sj = (abs(cr) / (L * np.roll(L, 1, 1))).min(1); A = .5 * abs((d[:, 2, 0] - d[:, 0, 0]) * (d[:, 3, 1] - d[:, 1, 1]) - (d[:, 3, 0] - d[:, 1, 0]) * (d[:, 2, 1] - d[:, 0, 1])); h = np.diff(x)
    V = A[:, None] * h; q = 41.5692 * V / (2 * (L ** 2).sum(1)[:, None] + 4 * h ** 2) ** 1.5; hi = np.maximum(L.max(1)[:, None], h); lo = np.minimum(L.min(1)[:, None], h)
    a = np.degrees(np.arcsin(np.clip(sj, 0, 1))); return dict(jacobian_terskala_min=float(sj.min()), jacobian_terskala_rata=float(sj.mean()), sudut_min_derajat=float(a.min()), mutu_min=float(q.min()), mutu_rata=float(q.mean()), rasio_aspek_maks=float((hi / lo).max()), mutu_di_bawah_0p1_persen=float(100 * (q < .1).mean()))
