"""Tentukan ukuran elemen M01-M08 supaya jumlah elemen FEM dan FVM mendekati target. Menghitung grid sungguhan, tidak menyelesaikan apa pun.
  python mesh/TENTUKAN_LEVEL.py     -> config/mesh_levels.json"""
import json, os, sys, time
import numpy as np
V3 = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(V3, "config")); import model_v3 as m3
fem, J, mh = m3.pasang(); mv = m3.mv; c = m3.konfigurasi()
TARGET = dict(M01=250e3, M02=500e3, M03=1e6, M04=2e6, M05=5e6, M06=10e6, M07=20e6, M08=30e6); LAPIS = dict(M01=2, M02=2, M03=4, M04=4, M05=6, M06=8, M07=10, M08=12)
DASAR = dict(h=4.3, sel=.9, atas=2.6, udara_dinding=1.9)


def lv(s, n):
    d = {k: round(v * s, 5) for k, v in DASAR.items()}; d["dinding"] = LAPIS[n]; h = d["h"]; r = lambda v, a: max(a, int(round(v)))
    d["cincin"] = [r(LAPIS[n] / 2, 2), r(9 / min(h, 3), 4), r(6 / min(h, 3), 3)]; return d


def n_fem(d):
    G, x, y, z, s = mh.garis(c, d); luar, cin, dalam = d["cincin"][1], d["cincin"][0], d["cincin"][2]; w = [(i, j) for i, j in G.pipa] + [G.lubang]; n = 0; tot = (len(y) - 1) * (len(z) - 1); wz = G.cz + G.t + G.g["pipa_jarak_dinding_dalam"]
    for a, b in w: zc = np.sign(b) * wz; my = ((y >= a - s - 1e-6) & (y <= a + s + 1e-6)).sum() - 1; mz = ((z >= zc - s - 1e-3) & (z <= zc + s + 1e-3)).sum() - 1; tot += -my * mz + 2 * (my + mz) * (luar + cin + dalam) + my * mz
    return int(tot * (len(x) - 1))


def n_fvm(d):
    """Sama dengan pembuatan grid pada jalankan_fvm.bangun, tanpa merakit matriks."""
    class Henti(Exception): pass
    def tangkap(x, y, z, *a, **k): raise Henti((len(x) - 1) * (len(y) - 1) * (len(z) - 1))
    A, b, t = J.Model, J.benda, J.tanda_pipa; J.Model = tangkap; J.benda = lambda G, x, y, z, *a: np.zeros(1, int)
    try: J.bangun(c, d)
    except Henti as e: return int(e.args[0])
    finally: J.Model, J.benda = A, b


H = {}
for n, T in TARGET.items():
    H[n] = dict(target_elemen=int(T))
    for nama, f in (("FEM", n_fem), ("FVM", n_fvm)):
        a, b = .15, 3.5
        for _ in range(22):
            s = (a * b) ** .5; k = f(lv(s, n)); a, b = (s, b) if k > T else (a, s)
        d = lv(b, n); H[n][nama] = dict(d, elemen=f(d))
    print(n, int(T), {k: (H[n][k]["elemen"], H[n][k]["h"], H[n][k]["cincin"]) for k in ("FEM", "FVM")}, flush=True)
json.dump({"_catatan": "Dibuat mesh/TENTUKAN_LEVEL.py. target_elemen adalah rencana; elemen adalah jumlah grid yang dihitung. Berhasil atau tidaknya tiap level ada di mesh_independence/, bukan di sini. FEM juga dipakai deck ANSYS APDL.", "level": H}, open(os.path.join(V3, "config", "mesh_levels.json"), "w", encoding="utf-8"), indent=1)
